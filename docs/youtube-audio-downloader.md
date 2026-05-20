# youtube-audio-downloader スキル ドキュメント

## 概要
ユーザーからYouTube URLを受け取り、最高音質で音声を抽出し、プロジェクト直下の `youtube_music/` ディレクトリに `.mp3` 形式で保存するエージェント用スキルです。

## 構成
- `.agent/skills/youtube-audio-downloader/SKILL.md`: エージェントの挙動を定義するプロンプト兼ドキュメント。セキュリティ上、コマンド実行前の確認プロセスと `ffmpeg` などの依存チェックスペースが含まれています。
- `.agent/skills/youtube-audio-downloader/scripts/download.py`: 実際の音声ダウンロード処理を行うPythonスクリプト。`yt-dlp` を使用。
- `.agent/skills/youtube-audio-downloader/requirements.txt`: Python側の依存関係 (`yt-dlp`) を指定。
- `.agent/skills/youtube-audio-downloader/examples/success_example.md`: 成功時の対話例を記載。

## エージェントの動作フロー
1. ユーザーからURLを取得。
2. システムに `ffmpeg` がインストールされているか確認し、無い場合はインストール許可（`brew install ffmpeg` 等）をユーザーに求める。
3. 保存先である `youtube_music/` フォルダの有無を確認し、なければ作成。
4. **【重要】** `download.py` の実行（ダウンロード・外部アクセス処理）の許可をユーザーに求める。
5. スクリプト実行後、保存されたファイル名をユーザーに通知。

## 実行要件
- OSのターミナル（`which ffmpeg` が利用できる環境）
- Python 3.x
- プロジェクト直下の仮想環境 (`.venv`)
  - `uv venv` で作成し、`yt-dlp` がインストールされていること
- `yt-dlp` パッケージ
