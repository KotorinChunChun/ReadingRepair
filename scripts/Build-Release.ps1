#requires -Version 7.0
param(
    [string]$OutputRoot=(Join-Path $PSScriptRoot '../release'),
    [string]$PythonExecutable=(Join-Path $PSScriptRoot '../.venv/Scripts/python.exe'),
    [string]$SQLiteArchive
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$releaseRoot=[IO.Path]::GetFullPath($OutputRoot)
. (Join-Path $PSScriptRoot 'ReleaseVersion.ps1')
$definition=Get-ReleaseDefinition $root
$productVersion=$definition.version
$archive=Join-Path $releaseRoot ('ReadingRepair-v'+$productVersion+'-win-x64.zip')
if(Test-Path -LiteralPath $archive){throw '既存の配布ZIPは上書きしません。'}
$buildId=Get-Date -Format 'yyyyMMdd-HHmmss'
$stage=Join-Path $releaseRoot ('build-'+$buildId)
$bundle=Join-Path $stage 'ReadingRepair'
if(Test-Path -LiteralPath $stage){throw '新しい配布先を指定してください。'}
[IO.Directory]::CreateDirectory($bundle)|Out-Null
$python=[IO.Path]::GetFullPath($PythonExecutable)
$env:PYTHONUTF8='1'
$sqliteVersion='3.54.1'
if(!$SQLiteArchive){
    $SQLiteArchive=Join-Path $stage 'sqlite-dll-win-x64-3540100.zip'
    Invoke-WebRequest -Uri 'https://www.sqlite.org/2026/sqlite-dll-win-x64-3540100.zip' -OutFile $SQLiteArchive
}
$SQLiteArchive=(Resolve-Path -LiteralPath $SQLiteArchive).Path
& $python -m PyInstaller --noconfirm --clean --name ReadingRepair.Backend --onedir --console --distpath (Join-Path $stage 'python-dist') --workpath (Join-Path $stage 'python-build') --specpath $stage --paths (Join-Path $root 'backend') --collect-all faster_whisper --collect-all ctranslate2 --collect-all tokenizers --collect-all onnxruntime --collect-all av --copy-metadata huggingface-hub --copy-metadata faster-whisper (Join-Path $root 'backend/application.py')
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
Copy-Item -LiteralPath (Join-Path $stage 'python-dist/ReadingRepair.Backend') -Destination (Join-Path $bundle 'backend') -Recurse
$sqliteDll=Join-Path $bundle 'backend/_internal/sqlite3.dll'
if(!(Test-Path -LiteralPath $sqliteDll -PathType Leaf)){throw '置換対象のSQLite DLLがありません。'}
# 公式アーカイブの固定ハッシュを照合し、必要なDLLだけを取り出す。
& $python -c "from pathlib import Path; import hashlib,sys,zipfile; archive,dll=map(Path,sys.argv[1:]); sys.exit('SQLite ZIP hash mismatch') if hashlib.sha3_256(archive.read_bytes()).hexdigest() != 'c2d09c8babb9399277055c057c97a53f1ffd7c5f11d0c1f2118ffdfa39f2daa4' else None; dll.write_bytes(zipfile.ZipFile(archive).read('sqlite3.dll'))" $SQLiteArchive $sqliteDll
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
foreach($file in @('Invoke-LabLlm.ps1','CodexClient.psm1')){Copy-Item -LiteralPath (Join-Path $root ('backend/'+$file)) -Destination (Join-Path $bundle 'backend')}
dotnet publish (Join-Path $root 'Desktop/ReadingRepair.Desktop.csproj') -c Release -r win-x64 --self-contained true -m:1 -p:NuGetAudit=false -o $bundle --nologo
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
dotnet publish (Join-Path $root 'Registration/Registration.csproj') -c Release -r win-x64 --self-contained true -m:1 -p:NuGetAudit=false -o (Join-Path $bundle 'registration') --nologo
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
foreach($file in @('LICENSE','THIRD-PARTY-NOTICES.md','Invoke-ReadingRepair.ps1','Start-ReadingRepair.ps1','tts.env.example','reviewers.env.example','sample.txt','requirements-build.txt','tool.json')){Copy-Item -LiteralPath (Join-Path $root $file) -Destination $bundle}
foreach ($file in 'ReadingRepair.exe','registration/ReadingRepair.Registration.exe') {
    $info=[Diagnostics.FileVersionInfo]::GetVersionInfo((Join-Path $bundle $file))
    if ((Get-FileReleaseVersion $info) -cne $productVersion) {throw "EXEの製品版が一致しません：$file"}
}
$definition.executable='ReadingRepair.exe'
$definition|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $bundle 'tool.json') -Encoding utf8
& (Join-Path $PSScriptRoot 'Copy-SetupAssets.ps1') -Destination $bundle
& $python (Join-Path $root 'scripts/collect_licenses.py') $bundle
if($LASTEXITCODE -ne 0){exit $LASTEXITCODE}
# 配布物からしか起動しない。利用者のデータは参照しないversion照合。
$version=& (Join-Path $bundle 'backend/ReadingRepair.Backend.exe') version
if($LASTEXITCODE -ne 0){throw '同梱backendを起動できません。'}
$backendVersion=($version|ConvertFrom-Json).result
if($backendVersion.version -ne $productVersion -or $backendVersion.sqlite_version -ne $sqliteVersion){throw '同梱backendとSQLiteのバージョンを確認できません。'}
# 配布に不要なデバッグ情報とONNX開発ツールを、新規生成領域だけから除外する。
$bundlePrefix=[IO.Path]::GetFullPath($bundle)+[IO.Path]::DirectorySeparatorChar
$excluded=@(Get-ChildItem -LiteralPath $bundle -Recurse -File -Filter '*.pdb')
$onnxTools=Join-Path $bundle 'backend/_internal/onnxruntime/tools'
if(Test-Path -LiteralPath $onnxTools){$excluded+=Get-Item -LiteralPath $onnxTools}
foreach($item in $excluded){
    if(!$item.FullName.StartsWith($bundlePrefix,[StringComparison]::OrdinalIgnoreCase)){throw '生成領域外の削除を拒否しました。'}
    Remove-Item -LiteralPath $item.FullName -Recurse
}
# 自己完結.NETの再配布に必要な通知を、採用したNuGetパッケージから集約する。
$nugetRoot=if($env:NUGET_PACKAGES){$env:NUGET_PACKAGES}else{Join-Path $env:USERPROFILE '.nuget/packages'}
foreach($configuration in Get-ChildItem -LiteralPath $bundle -Recurse -File -Filter '*.runtimeconfig.json'){
    $options=(Get-Content -LiteralPath $configuration.FullName -Raw|ConvertFrom-Json).runtimeOptions
    foreach($framework in $options.includedFrameworks){
        $package=Join-Path $nugetRoot ($framework.name.ToLowerInvariant()+'.runtime.win-x64/'+$framework.version)
        $licenses=@(Get-ChildItem -LiteralPath $package -File|Where-Object Name -Match '^(LICENSE|THIRD-PARTY-NOTICES)(\.TXT)?$')
        if(!$licenses.Count){throw 'ランタイムのライセンスを確認できません。'}
        $target=Join-Path $bundle ('runtime-licenses/'+$framework.name+'/'+$framework.version)
        [IO.Directory]::CreateDirectory($target)|Out-Null
        foreach($license in $licenses){Copy-Item -LiteralPath $license.FullName -Destination $target -Force}
    }
}
Compress-Archive -Path $bundle -DestinationPath $archive -CompressionLevel Optimal
$hash=(Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
$hash+'  '+[IO.Path]::GetFileName($archive)|Set-Content -LiteralPath (Join-Path $releaseRoot 'SHA256SUMS.txt') -Encoding utf8
@{version=$productVersion;bundle=$bundle;archive=$archive;sha256=$hash}|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $releaseRoot 'build-result.json') -Encoding utf8
Get-Content -LiteralPath (Join-Path $releaseRoot 'build-result.json')
