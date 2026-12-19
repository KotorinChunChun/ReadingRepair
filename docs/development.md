# 開発・検証・配布

## 開発起動

Python 3.12、.NET 10 SDK、PowerShell 7を使用します。旧VoisonaTalkAIやKotorinToys親のソースはビルド依存ではありません。

```powershell
Set-Location '<ReadingRepairのチェックアウト先>'
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-build.txt
./Start-ReadingRepair.ps1
```

## 検証

```powershell
$env:PYTHONUTF8='1'
$testRoot = Join-Path ([IO.Path]::GetTempPath()) ('ReadingRepair-regression-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $testRoot | Out-Null
$previousLocal = $env:LOCALAPPDATA
$previousRoaming = $env:APPDATA
try {
    $env:LOCALAPPDATA = Join-Path $testRoot 'Local'
    $env:APPDATA = Join-Path $testRoot 'Roaming'
    ./.venv/Scripts/python.exe -B -m unittest discover -s backend -p 'test_*.py' -q
    if ($LASTEXITCODE -ne 0) { throw 'バックエンド回帰が失敗しました。' }
}
finally {
    $env:LOCALAPPDATA = $previousLocal
    $env:APPDATA = $previousRoaming
    $resolved = [IO.Path]::GetFullPath($testRoot)
    $temporary = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\', '/')
    if ((Split-Path -Parent $resolved) -eq $temporary -and
        (Split-Path -Leaf $resolved) -match '^ReadingRepair-regression-[0-9a-f]{32}$') {
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
```

一部の回帰試験はアプリのロック保存先を使うため、通常利用のLocalAppDataではなく一時領域へ分離して実行します。.NET側の検証は.NET 10 SDKがある開発環境で行います。

```powershell
dotnet build Desktop/ReadingRepair.Desktop.csproj -p:NuGetAudit=false
dotnet build Registration/Registration.csproj -p:NuGetAudit=false
./Registration/bin/Debug/net10.0-windows/ReadingRepair.Registration.exe self-test
./scripts/Test-Desktop.ps1
./scripts/Test-DictionarySync.ps1
```

HTTP TTS試験はローカルサーバーで実POST/WAVを使い、認識とLLMは架空応答です。実辞書へは登録しません。VoiSona接続・本物のWhisper・実音声の確認は別の実接続試験として記録します。

faster-whisper 1.2.1はPyAV 19で廃止された引数を使うため、本版は検証したPyAVを固定します。[上流の報告](https://github.com/SYSTRAN/faster-whisper/issues/1589)とローカル実測を版別報告へ記録します。

## 配布

```powershell
./scripts/Build-Release.ps1
```

専用の新規出力フォルダーへ.NET自己完結win-x64版、PyInstallerのPython backend、一次LLM呼出し用PowerShell、説明書、空設定例、ライセンスを許可リストで配置します。モデル・利用者設定・原文・辞書・ログ・キーを含めません。ZIPとSHA-256はreleaseへ出力し、版別logsへ検証結果を保存します。

初回導入の資料・補助スクリプトは`Copy-SetupAssets.ps1`の共通コピー経路からZIPとsetupの両payloadへ配置します。`docs/first-run.md`、`Install-WhisperModel.ps1`、`Initialize-VoisonaDictionary.ps1`が配布先でも読める・実行できることを、`scripts/Test-SetupAssets.ps1`で確認します。補助スクリプトの既存ファイル保持・取得失敗時の動作は`scripts/Test-SetupHelpers.ps1`で検証します。

```powershell
./scripts/Test-SetupHelpers.ps1
./scripts/Test-SetupAssets.ps1
```

資料・補助スクリプトはv0.0.2以降のZIP/setupへ同梱します。公開済みv0.0.1のタグ・ZIP・setupを置き換えず、モデルの取得は利用者による補助実行時だけに行います。インストール直後の完全自動修復には、外部モデルを含む接続設定と同読み2票以上が必要で、`doctor.ready=true`と区別します。

公開は`gh repo create`／`git push`／`gh release create`を、リリース許可があるときだけ行います。配布物を別配置へ展開し、doctor・合成・文字起こし・CLI・管理IPCを確認してから公開します。リリース後はGitHubから再取得したZIPのハッシュを照合します。公開したZIPとsetupは認証なしで再取得して容量・ハッシュを照合します。

## CLIとGUIの辞書同期

CLIによる辞書更新後のGUIへの反映は、[CLI辞書更新後のGUI同期規定](cli-gui-dictionary-sync.md)を実装時の必須要件とします。

## 管理連携

WPFのDispatcherを使う管理契約2の実装を子内に保持します。SID別・CurrentUserOnlyのパイプ、操作期限、要求サイズ、expectedPid、同一セッションと実行パスの検査を備えます。変換中はstopを拒否し、自動起動予約は作成しません。

`--instance-id`と`--settings`を試験で指定し、通常利用のプロセス・設定と隔離します。`--smoke-report`は初期化後の実WPFツリーからタイトル・ボタン説明をJSONへ記録する試験用入口です。


## アプリアイコン

pwshで ./scripts/New-AppIcon.ps1 を実行すると、Desktop/assetsへICOとプレビューPNGを生成します。ICOはWPF、EXE、セットアップが参照します。

## KotorinToys用インストーラー

scripts/Build-Release.ps1はtool.jsonの製品版を使い、新しいZIPとSHA256SUMS.txtを生成します。既存ZIPは上書きしません。別の仮想環境を使う場合は-PythonExecutableで指定します。SQLite DLLはハッシュ固定の公式Windows x64 ZIPから採用し、同梱CLIの実行結果で確認します。公式ZIPを取得済みなら -SQLiteArchive で指定できます。

scripts/Build-Installer.ps1は、同じ版のZIPと明示したSHA-256、自己完結型の共通Maintenance、署名確認済みInno Setupコンパイラー、同じ採用ソースの.NET発行物を入力にします。backend・EXE・製品定義の版を照合し、標準Inno EXE・ReadingRepair-packages.json・ReadingRepair-SHA256SUMS.txtを新規出力へ生成します。

```powershell
$build=Get-Content ./release/build-result.json -Raw | ConvertFrom-Json
./scripts/Build-Installer.ps1 -PortableArchive $build.archive -ExpectedArchiveSha256 $build.sha256 -MaintenanceDirectory <共通Maintenanceの自己完結出力> -Compiler <署名確認済みISCC.exe> -ApplicationDirectory $build.bundle -RegistrationDirectory (Join-Path $build.bundle registration)
```

共通Maintenanceと標準テンプレートの採用ソースはKotorinToysの公開mainです。installer/product.issは採用した標準テンプレートのコピーを保持します。導入時はKotorinToys本体のインストールを必要とせず、setupだけで現在ユーザーへ導入できます。配布入力の秘密検査・本体の公開台帳照合を行ってから公開します。既存v0.0.1のタグ・ZIP・setupは変更しません。

辞書自動反映の試験は、新規の隔離HTTP辞書と別プロセスのCLI、実WPF一覧を使用します。実VoiSona辞書や既存設定は変更せず、CLIロック保持中の更新抑止、入力保持、確認結果の無効化、破損後の再試行、同サイズ・同日時の変更、終了時の監視停止を確認します。

## 訂正公開

軽微な不具合や配布物の不備には、元の `vX.Y.Z` 系列ブランチを使います。最初の訂正番号は `vX.Y.Z.1` とし、既に第4成分がある場合は1つ増やします。公開前の作り直しは同じ番号で行い、一度公開した番号は再利用しません。修正コミットに訂正タグを付け、修正を `main` にも反映します。

ビルド前に、その系列の `tool.json` の `version` を設定します。CLIと.NET、ポータブルZIP、Innoセットアップ、導入登録、配布台帳に同じ版を使います。`scripts/Test-Desktop.ps1 -Executable <発行版EXE>` で管理IPCと画面の版が実行ファイルと一致することを確認します。通常の3成分版も同じ手順でビルドできます。

公開前に、同じ製品IDの新規導入と旧版からの更新を隔離環境で試し、設定・履歴の保持、配布形式・署名の区分、SHA-256を照合します。ReadingRepairは未署名の標準Innoセットアップと製品別台帳を配布します。

公開を承認された場合は、KotorinToysリポジトリの `docs/development/corrected-releases.md` に従います。4成分に対応した本体が先に配布されていることを確認します。旧Releaseの本文・配布区分を控えて先に取り下げ、旧タグを保持したまま親の取り下げ台帳と公開索引に反映します。新Releaseは旧版の配布区分を引き継ぎ、本文を訂正後の仕様と配布情報に揃えます。
