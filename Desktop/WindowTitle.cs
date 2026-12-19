namespace ReadingRepair.Desktop;
internal static class WindowTitle
{
    public static string Version
    {
        get
        {
            var version = typeof(WindowTitle).Assembly.GetName().Version!;
            return version.ToString(version.Revision > 0 ? 4 : 3);
        }
    }

    public static string Create(string? page=null)
    {
        var title=$"ReadingRepair - ver {Version}";
        return string.IsNullOrWhiteSpace(page) ? title : $"{page} - {title}";
    }
}
