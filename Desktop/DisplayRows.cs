using System.Text.Json.Nodes;

namespace ReadingRepair.Desktop;

public sealed class SettingRow
{
    public string Key { get; set; } = "";
    public string Label { get; set; } = "";
    public string Value { get; set; } = "";
}

public sealed record CandidateAudio(string Surface, bool HasBefore, bool HasAfter);

public sealed class QuestionRow
{
    public CandidateAudio? Audio { get; set; }
    public string Id { get; set; } = "";
    public string Label { get; set; } = "";
    public JsonObject Data { get; set; } = new();
    public string ProposedReading { get; set; } = "";
    public string ProposalLabel => "採用する読み：" + ProposedReading;
    public string DecisionState { get; set; } = "";

    static string Text(JsonNode? value) => value?.ToString() ?? "";
    static string Readings(JsonNode? values) => string.Join(" / ", values?.AsArray().Select(Text) ?? []);

    internal JsonNode? FindAnswer(JsonArray? answers) =>
        answers?.FirstOrDefault(answer => Text(answer?["id"]) == Id);

    internal static QuestionRow From(JsonObject question, JsonArray? answers)
    {
        var row = new QuestionRow
        {
            Id = Text(question["id"]),
            Label = Text(question["surface"]) + "　" + Readings(question["choices"]),
            Data = question
        };
        var answer = row.FindAnswer(answers);
        var reading = Text(answer?["reading"]);
        row.ProposedReading = reading.Length > 0 ? reading :
            Text(question["primary_readings"]?.AsArray().FirstOrDefault() ?? question["choices"]?.AsArray().FirstOrDefault());
        row.DecisionState = answer == null ? "未回答" :
            Text(answer["action"]) == "accept" ? "採用済み：" + reading : "不採用（登録しない）";
        return row;
    }

    static string FormatOpinion(JsonNode? item)
    {
        var status = Text(item?["status"]) switch
        {
            "ok" => "応答取得",
            "unavailable" => "照会失敗",
            "disabled" => "無効",
            "not_configured" => "キー未設定",
            var other => other
        };
        if (item?["http_status"] != null)
            status += " HTTP " + Text(item["http_status"]);
        var opinion = item?["opinion"];
        return $"{Text(item?["provider"])}（{Text(item?["model"])}）：{Text(opinion?["reading"])}　{Text(opinion?["reason"])}（{status}）";
    }

    internal string OpinionText()
    {
        var tts = Readings(Data["tts_readings"]);
        var explanation = Text(Data["tts_status"]) switch
        {
            "recalculated" => "保存済みTTS解析を再照合",
            "unsupported" => "選択したエンジンは発音解析に非対応。文字起こしの結果を参照してください。",
            "unmapped" => "解析は取得済みですが対象語に対応づけできません",
            "not_recorded" => "TTS解析が未取得",
            _ => "TTS解析の発音"
        };
        var asr = Text(Data["asr_provider"]) == "transcription-server"
            ? "TranscriptionServer " + Text(Data["asr_model"]) : "ローカルWhisper";
        var transcript = Data["whisper_recorded"]?.GetValue<bool>() == true ? Text(Data["whisper_text"]) : "未実施";
        var lines = new List<string>
        {
            $"一次LLMの仮説（{Text(Data["primary_model"])}）：" + Readings(Data["primary_readings"]),
            $"TTSの発音：{(tts.Length > 0 ? tts : "未確定")}（{explanation}）",
            $"{asr}の文字起こし：{transcript}"
        };
        lines.AddRange(Data["opinions"]?.AsArray().Select(FormatOpinion) ?? []);
        lines.AddRange(Data["votes"]?.AsArray().Select(v => $"有効票：{Text(v?["provider"])} → {Text(v?["reading"])}") ?? []);
        lines.AddRange(Data["abstentions"]?.AsArray().Select(v => $"棄権：{Text(v?["provider"])}（{Text(v?["reason"])}）") ?? []);
        lines.Add("判定理由：" + Text(Data["reason"]));
        return string.Join(Environment.NewLine, lines);
    }
}

public sealed class HistoryRow
{
    public string Id { get; set; } = "";
    public string Label { get; set; } = "";
    public string State { get; set; } = "";
    public string Before { get; set; } = "";
    public string After { get; set; } = "";
    public string Original { get; set; } = "";
}

public sealed class DiagnosticRow
{
    public string Name { get; set; } = "";
    public string State { get; set; } = "";
    public string Detail { get; set; } = "";
}

public sealed class DictionaryRow
{
    public string Priority { get; set; } = "";
    public string Surface { get; set; } = "";
    public string Reading { get; set; } = "";
    public string Accent { get; set; } = "";
    public string State { get; set; } = "";
}

public sealed class DictionaryCheckRow
{
    public string Surface { get; set; } = "";
    public string Reading { get; set; } = "";
    public string State { get; set; } = "";
    public string Existing { get; set; } = "";
}

public sealed class LlmCallRow
{
    public string Id { get; set; } = "";
    public string Label { get; set; } = "";
    public JsonObject Data { get; set; } = new();
}
