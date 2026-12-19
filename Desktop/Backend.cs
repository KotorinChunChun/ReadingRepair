using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json.Nodes;
namespace ReadingRepair.Desktop;

internal sealed class Backend
{
    public string Workspace { get; }
    public string SettingsFile { get; }
    public Backend()
    {
        var args=Environment.GetCommandLineArgs();
        string? Option(string name) { var i=Array.IndexOf(args,name); return i>=0 && i+1<args.Length ? args[i+1] : null; }
        var folder=new DirectoryInfo(AppContext.BaseDirectory);
        while(folder!=null && !File.Exists(Path.Combine(folder.FullName,"backend","application.py")) && !File.Exists(Path.Combine(folder.FullName,"backend","ReadingRepair.Backend.exe"))) folder=folder.Parent;
        Workspace=Path.GetFullPath(Option("--workspace") ?? Environment.GetEnvironmentVariable("READINGREPAIR_WORKSPACE") ?? folder?.FullName ?? throw new InvalidOperationException("作業フォルダーを指定してください。"));
        SettingsFile=Path.GetFullPath(Option("--settings") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"ReadingRepair","settings.json"));
    }
    string Python()
    {
        if(File.Exists(SettingsFile))
        {
            try { var value=JsonNode.Parse(File.ReadAllText(SettingsFile))?["python"]?.GetValue<string>(); if(!string.IsNullOrWhiteSpace(value) && File.Exists(value) && !Path.GetFileName(value).Equals("ReadingRepair.Backend.exe",StringComparison.OrdinalIgnoreCase)) return value; } catch { }
        }
        var local=Path.Combine(Workspace,".venv","Scripts","python.exe");
        if(File.Exists(local))return local;
        var path=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","Python","Python312","python.exe");
        return File.Exists(path) ? path : "python";
    }
    ProcessStartInfo CreateStartInfo(string command, bool hasInput, string? job, string[] options)
    {
        var bundled = Path.Combine(Workspace, "backend", "ReadingRepair.Backend.exe");
        var useBundle = File.Exists(bundled);
        var start = new ProcessStartInfo(useBundle ? bundled : Python())
        {
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardInputEncoding = new UTF8Encoding(false),
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8,
            WorkingDirectory = Workspace
        };
        if (!useBundle)
        {
            foreach (var argument in new[] { "-X", "utf8", "-u", Path.Combine(Workspace, "backend", "application.py") })
                start.ArgumentList.Add(argument);
        }
        foreach (var argument in new[] { command, "--workspace", Workspace, "--settings", SettingsFile })
            start.ArgumentList.Add(argument);
        if (job != null)
        {
            start.ArgumentList.Add("--job");
            start.ArgumentList.Add(job);
        }
        if (hasInput) start.ArgumentList.Add("--stdin");
        foreach (var option in options) start.ArgumentList.Add(option);
        return start;
    }

    static async Task<(JsonNode? Result, string? Error)> ReadMessages(TextReader output, Action<JsonObject>? progress)
    {
        JsonNode? result = null;
        string? error = null;
        while (await output.ReadLineAsync() is { } line)
        {
            JsonObject? item;
            try { item = JsonNode.Parse(line) as JsonObject; }
            catch (System.Text.Json.JsonException) { continue; }
            if (item == null) continue;
            switch (item["type"]?.GetValue<string>())
            {
                case "result":
                    result = item["result"]?.DeepClone();
                    break;
                case "error":
                    error = item["message"]?.GetValue<string>();
                    break;
                default:
                    progress?.Invoke(item);
                    break;
            }
        }
        return (result, error);
    }

    public async Task<JsonNode> Call(string command, JsonNode? payload = null, string? job = null,
        Action<JsonObject>? progress = null, params string[] options)
    {
        var start = CreateStartInfo(command, payload != null, job, options);
        using var process = Process.Start(start) ?? throw new InvalidOperationException("共通処理を起動できませんでした。");
        // 標準エラーの詰まりを防ぎ、画面にはCLIの構造化されたエラーだけを渡す。
        var errors = process.StandardError.BaseStream.CopyToAsync(Stream.Null);
        if (payload != null) await process.StandardInput.WriteAsync(payload.ToJsonString());
        process.StandardInput.Close();
        var (result, error) = await ReadMessages(process.StandardOutput, progress);
        await process.WaitForExitAsync();
        await errors;
        if (error != null) throw new InvalidOperationException(error);
        return result ?? throw new InvalidOperationException("処理結果を取得できませんでした。Pythonと設定を確認してください。");
    }
}
