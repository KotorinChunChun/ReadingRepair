読みの候補ごとに辞書登録前後の音声を聞き比べ、必要な範囲だけを辞書登録の対象にできます。手動で辞書を直した後も、元の評価を残したまま試聴用の音声を作り直せます。

[アプリの概要・使い方（README）](https://github.com/KotorinChunChun/ReadingRepair/blob/v0.0.6/README.md)

## ダウンロード

Windows 11 x64 用です。.NET と Python を同梱しています。PowerShell 7、TTS、ローカル Whisper モデルまたは TranscriptionServer、一次判定用の Codex CLI などは別途用意してください。

- `ReadingRepair-0.0.6-setup.exe` — 新規導入・更新用
- `ReadingRepair-v0.0.6-win-x64.zip` — 展開して使うポータブル版
- `ReadingRepair-packages.json` — KotorinToys 用の配布台帳
- `ReadingRepair-SHA256SUMS.txt` と `SHA256SUMS.txt` — 順にセットアップと ZIP の照合用

セットアップは未署名です。[Microsoft Edge でのダウンロード手順](https://github.com/KotorinChunChun/KotorinToys/blob/main/docs/github-release-download-edge.md)

## インストール・更新

- 処理を終えて ReadingRepair を閉じ、セットアップを実行してください。ポータブル版は新しいフォルダーに展開し、`ReadingRepair.exe` を起動します。
- KotorinToys では「状態を更新」後に v0.0.6 が表示されてから「インストール」または「更新」を選びます。

## 確認範囲

v0.0.5 の設定・辞書・履歴を引き続き使えます。区間を特定できない場合は全文を再生します。辞書の比較記録がない古い履歴では、再生成の要否を自動判定できません。

## 主な変更

- 「確認待ち」の候補から「登録前 ▶」「登録後 ▶」で該当箇所を試聴できます。
- 原文から対象語を含む範囲を選び、右クリックまたは Shift+F10 で登録語句に指定できます。
- 履歴の原文に関係する辞書変更があると「最新辞書で再生成」を表示します。試聴用の再生成では評価済みの音声や結果を上書きしません。

[使い方](https://github.com/KotorinChunChun/ReadingRepair/blob/v0.0.6/docs/guide.md) · [不具合を報告](https://github.com/KotorinChunChun/ReadingRepair/issues)
