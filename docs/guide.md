# ReadingRepair の使い方

## KotorinToysから導入

KotorinToysで「状態を更新」し、ReadingRepairを選んで「インストール」を実行します。公開版・容量・SHA-256の確認後、現在ユーザーのPrograms/ReadingRepairへ導入します。自動起動は有効にしません。Pythonと.NETの実行環境を同梱し、既存の設定・履歴はLocalAppData/ReadingRepairへ保持します。

[GitHub Releases](https://github.com/KotorinChunChun/ReadingRepair/releases/latest)から対象版の`ReadingRepair-<版>-setup.exe`を直接取得することもできます。ZIP版もログイン不要で利用できます。導入方式にかかわらず、TTS・文字起こし・Codex CLIの初期設定が必要です。

## 準備

Windows 11 x64を対象とします。配布ZIPは任意のフォルダーへ展開して使えます。旧VoisonaTalkAIやKotorinToys本体のソースは不要です。

初回は[モデル取得・接続・辞書作成を含む手順](first-run.md)を参照してください。配布版を使う場合、Pythonや.NET SDKの別インストールは不要です。Whisperライブラリとモデル本体は別で、モデルは外部に配置します。

1. PowerShell 7とCodex CLIを用意し、`codex login`で一次LLMを使用可能にします。
2. 既定のローカルWhisperを使う場合は、faster-whisper形式のモデルを「設定」のWhisperモデルに指定します。モデルは配布しません。TranscriptionServerを使う場合は、次節で接続先とモデルを設定します。
3. `tts.env.example`と`reviewers.env.example`をソース外へコピーし、キーを設定します。既定先は`C:/AI/env/ReadingRepair/tts.env`と`reviewers.env`です。
4. 「設定」でTTSエンジン、ボイス、接続ファイル、外部モデル、辞書を指定して保存します。「依存を診断」で接続を確認します。

VoiSona Talkは起動済みのローカルREST APIを使用します。ネイティブ辞書への新規登録だけはVoiSonaの画面をUIA/SendMessageで操作します。既存辞書を書き換えるために直接ファイル編集することはありません。

初回でネイティブ辞書がない場合は`Initialize-VoisonaDictionary.ps1`で空の辞書を新規作成できます。既存ファイルは保持します。登録ヘルパーは通常表示の背面ウィンドウへメッセージを送り、最小化中なら復元します。実マウス・キーボードでの入力は使いません。

HTTP TTSは[エンジン接続](tts-engines.md)を参照してください。API固有の設定は利用者が指定します。

## TranscriptionServerで文字起こし

「設定」の「文字起こし方式」に `transcription-server` を入力し、URLとモデルIDを設定します。既定のURLは `http://127.0.0.1:8769` です。v0.1.17以降のプロトコル3に対応します。モデルIDはサーバーの `/v1/models` が返す `engine/model` 形式です。「依存を診断」を開くと、サーバーの版・認証・受付と、日本語に対応する指定モデルを確認できます。モデルIDが空の場合は利用可能な候補を表示します。

同じPCと信頼LANではサーバーが発行する一時トークンを自動で取得します。Bearer認証の公開運用ではHTTPSのURLを指定し、接続キーを起動環境の `READINGREPAIR_TRANSCRIPTION_SERVER_API_KEY` に設定します。認証情報は設定や履歴に保存しません。

新しく作る実行から設定が反映されます。音声化したWAVだけを認識サーバーに送ります。サーバー側では認識ジョブと音声が保管されます。検証結果に文字起こしの方式とモデルIDが残ります。従来の認識を使う場合は「文字起こし方式」を `local-whisper` に設定します。

CLIでは隔離した設定JSONに次の値を指定して `doctor` や `transcribe` を実行できます。モデルIDは接続先で利用できるものを指定してください。

```json
{
  "asr_provider": "transcription-server",
  "transcription_server_url": "http://127.0.0.1:8769",
  "transcription_server_model": "whisper/small"
}
```

## 変換と確認

「変換の開始」は原文を保存し、登録済み読みの事前適用と未確定区間だけの一次LLM照会、WAV生成、選択した方式での文字起こし、差分比較を行います。未確定語は必要な原文の文脈だけを添えてGemini・Sarashinaへ独立照会します。一次LLMを含む有効な同読み2票以上を仮採用し、採用候補を辞書と照合して登録・再生成します。照会失敗と判断不能は棄権です。

`doctor`の`ready=true`だけでは独立した2票が揃うとは限りません。外部モデルが未設定なら、TTSとの差がある候補は確認待ちになります。実際の本人回答と指定読みを記録し、AIの推測を本人の回答や独立モデルの票として扱わないでください。

確認待ちの語は各行の「採用」「不採用」で保存できます。文脈を限定したいときは「舞台の上手」のような語句と全体の読みを指定します。全候補の回答後、「回答を反映して再開」で登録・再生成へ進みます。不採用は登録しない判断であり、元の読みが正しいことの確定とは区別します。

「検証のみ」は辞書への追加前に停止します。「候補を適用して再開」で追加・再生成できます。競合がある場合は既存辞書を上書きせず止まります。

「確認待ち」では候補の「登録前 ▶」「登録後 ▶」から保存済みの音声を聞き比べられます。該当区間を絞れない場合は全文を再生します。未生成の側は再生できません。原文の「舞台の上手」のように対象語を含む範囲を選び、右クリックまたは Shift+F10 で「選択範囲を登録語句に使用」を選びます。読みも語句全体に合わせてください。範囲の選択だけで辞書は変わりません。

手動追加などで履歴の原文に関係する辞書項目が変わった場合は「変換」の「最新辞書で再生成」で試聴用の音声を作れます。変更前の評価用音声と結果を残し、読みの判定はやり直しません。比較できる辞書記録がない場合は変更の有無を判定できません。

「テスト再生」は選択した履歴の登録後音声を優先して再生します。履歴から登録前後の音声を個別に再生できます。進行ログとHTMLには工程の入力、文字起こし、問題、採用根拠、登録結果、評価を保存します。「LLM送受信」ではモデルごとの実プロンプトと応答を確認できます。共有するときは原文・辞書・応答が含まれることを確認してください。

## 辞書

「ユーザー辞書」は現在選択したエンジンの登録状態を表示します。追加は表記・読みを入力し「重複・競合を確認」から「確認した候補を追加」の順です。この手動追加だけでは原文を再生成しません。

VoiSonaは既存ネイティブ辞書を使います。HTTP TTSは専用JSON辞書を使い、長い語句を優先して音声化直前に置換します。プロファイルとAPI用辞書パスを分けてサービスごとの読みを管理できます。アクセント・音程の制御には対応しません。

## CLI

pwshで展開先（開発時はリポジトリ）へ移動して実行します。設定ファイルを分離すると試験と通常利用を混在させずに済みます。

```powershell
./Invoke-ReadingRepair.ps1 doctor
./Invoke-ReadingRepair.ps1 engines
./Invoke-ReadingRepair.ps1 create -TextFile ./sample.txt
./Invoke-ReadingRepair.ps1 execute -Job <実行ID>
./Invoke-ReadingRepair.ps1 status -Job <実行ID>
./Invoke-ReadingRepair.ps1 log -Job <実行ID>
./Invoke-ReadingRepair.ps1 llm-log -Job <実行ID>
./Invoke-ReadingRepair.ps1 answer -Job <実行ID> -RequestFile ./answers.json
./Invoke-ReadingRepair.ps1 execute -Job <実行ID> -RetryReviewers
./Invoke-ReadingRepair.ps1 audio -Job <実行ID> -Phase after -Play
./Invoke-ReadingRepair.ps1 dictionary
./Invoke-ReadingRepair.ps1 check-dictionary -RequestFile ./candidates.json
./Invoke-ReadingRepair.ps1 add-dictionary -RequestFile ./checked-candidates.json
./Invoke-ReadingRepair.ps1 synthesize -TextFile ./sample.txt -OutputFile ./preview.wav -Play
./Invoke-ReadingRepair.ps1 transcribe -AudioFile ./preview.wav
```

APIキーはCLI引数・JSON要求へ入れません。設定変更は`save-settings -RequestFile`、読み回答はジョブの`answers-template.json`の形式を使います。手動追加には`check-dictionary`が返す`dictionary_sha256`と候補`entries`を渡します。

独立した設定で試すときは、すべてのコマンドへ同じ`-SettingsFile`を渡し、`runs_root`も試験用へ分離します。`synthesize`は音声を作るだけで、自動修復を行いません。自動修復は`create -Mode repair`と`execute`を使用します。部分登録やLLM結果の形式検証で止まった場合の[確認・再開手順](first-run.md#失敗後の確認と再開)も参照してください。

`backend/ReadingRepair.Backend.exe`は同じコマンドを直接受け付け、JSON Linesで進行と結果を返します。`--settings <ファイル>`、`--workspace <展開先>`、`--request <JSON>`を指定できます。GUIはこのCLIと同じ処理を呼びます。

## 保存と終了

通常データは`%LOCALAPPDATA%/ReadingRepair`です。履歴の保存先は設定可能です。変換中は停止ボタンで安全な区切りまで待ってから閉じます。自動起動予約は作成しません。

KotorinToysの管理契約2に対応し、通常起動は画面を表示、`--startup`または`--hidden`は無表示です。ユーザーSID別パイプでstatus/show/stopを受け付け、変換中のstopは拒否します。

## CLI更新後の辞書一覧

起動中のGUIは辞書の内容を定期確認し、CLIの更新処理が終了すると自動で一覧を更新します。更新中は前の一覧を保持し、入力中の候補は残します。辞書が変わった場合は「重複・競合を確認」を再実行してから候補を追加してください。

辞書全件はLLMへ送信しません。登録済み語はローカルで確定し、独立したモデル票に数えません。登録済みの期待読みと実測が異なる場合も不一致を残します。詳細は[読み照会の入力と検証](reading-prompts.md)を参照してください。

v0.0.3ではLLM入力の形式を変更しています。以前の版で作った未完了ジョブは、新しい実行として処理し直してください。過去の原文・音声・評価・履歴は保持されます。

## 辞書のGit自動同期

VoiSona Talkの辞書更新後は、連携を有効にすると一連の処理終了時に独立辞書リポジトリへ自動同期・コミットできます。設定と再試行は[辞書Git連携](dictionary-git-sync.md)を参照してください。
