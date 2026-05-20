# Agent_Skills 仕様書

## プロジェクト概要
各株・投資関連の情報を収集し、LLMに投入するプロンプトを自動生成・分析するためのスキル群を開発する。

## 実装スキル

### 1. get-stock-codes
株探などの複数のサイトから注目銘柄の4桁コードを収集し、重複を排除して出力するスキル。

### 2. analyze-stock-news
株探のニュースアクセスランキングから上位ニュースの情報を取得し、プロのストック・アナリストとしての分析をAIに依頼するためのプロンプトをマークダウンファイルとして生成するスキル。
詳細は `docs/analyze-stock-news.md` 参照。

### 3. get-yutai-info
Gokigen Life .TOKYOのサイトから当月〜3ヶ月先までの株主優待情報を取得し、CSVファイル（yutai_info.csv）に出力するスキル。
詳細は `docs/get-yutai-info.md` 参照。

### 4. video-processor
`moto_movie` 内の動画を1.5倍速・720pに圧縮し、iPhone向けに最適化して `movie_shori` に出力するスキル。
詳細は `docs/video-processor.md` 参照。

### 5. creopyson-model-tree-generator
Excelの部品構成表（階層マーク付き）からCreopysonを用いてCreo Parametric上にモデルツリーを自動生成し、材料（.mtl）の割り当ておよびプロパティを設定するスキル。
仕様更新:
* Creo起動コマンドのI/F（UIおよびFastAPI API）を追加し、Creoson経由でCreo Parametricを直接起動・制御可能。
* CreosonおよびCreo本体の接続ステータスを二重検知・視覚表示。
* コピペ対応のため、パラメータマッピングUIを行追加型から改行区切りのテキストエリア形式に変更。
詳細は `docs/creopyson-model-tree-generator.md` 参照。

## 開発方針
- 原則としてテスト駆動開発（TDD）で進める。
- 実装コードの前にテストのみを用意し、失敗を確認してから実装を進めること。
- ドキュメントは `docs/` ディレクトリにまとめ、常に最新化する。
- 各ソースコードの冒頭には日本語での仕様コメントを付与すること。

