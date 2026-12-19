function Get-ReleaseDefinition([string]$Root) {
    $definition = Get-Content -LiteralPath (Join-Path $Root 'tool.json') -Raw | ConvertFrom-Json
    if ($definition.id -cne 'reading-repair' -or $definition.name -cne 'ReadingRepair' -or
        $definition.appId -cne 'KotorinToys.ReadingRepair') {
        throw 'ReadingRepairの製品定義が一致しません。'
    }

    $numeric = $null
    if ($definition.version -isnot [string] -or $definition.version -cnotmatch '\A(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2,3}\z' -or
        ![version]::TryParse($definition.version, [ref]$numeric) -or $numeric.Revision -eq 0 -or
        ($definition.version.Split('.') | Where-Object { [int]$_ -ge [uint16]::MaxValue })) {
        throw '製品版は各成分が0～65534の3成分、または正の第4成分を持つ4成分で指定してください。'
    }
    return $definition
}

function Get-FileReleaseVersion([Diagnostics.FileVersionInfo]$Info) {
    $version = [version]::new($Info.FileMajorPart, $Info.FileMinorPart, $Info.FileBuildPart, $Info.FilePrivatePart)
    return $version.ToString($version.Revision -gt 0 ? 4 : 3)
}
