# get-yutai-info スキル仕様書

## 概要
Gokigen Life .TOKYOのサイトから当月を含む3ヶ月先まで（計4ヶ月分）の株主優待情報を取得し、CSVファイルとして出力するスキル。

## ファイル構造
- `.agent/skills/get-yutai-info/SKILL.md`: スキルの使い方や要件を記述したマニュアル
- `.agent/skills/get-yutai-info/scripts/get_yutai.py`: メインの実行スクリプト
- `.agent/skills/get-yutai-info/scripts/yutai.py`: Web API呼び出しとデータ整形・CSV出力を行うモジュール
- `.agent/skills/get-yutai-info/requirements.txt`: 依存ライブラリ一覧（requestsのみ）
- `.agent/skills/get-yutai-info/tests/test_yutai.py`: TDDに基づくユニットテスト

## 仕様詳細
- **データ取得方法**: スクレイピングではなく、内部で使用されているAPI(`ForZaiko2.php`)を利用してJSON形式で高速にデータを取得する。対象月ごとにPOSTリクエストを実行（`month={月}`を送信）。
- **データ抽出・整形**: APIのレスポンスのうち、`code`フィールドが"0000"のものはリストの見出し行として扱われているため除外する。
必要なフィールド（銘柄コード、銘柄名、権利確定日、株価、配当、利回り、優待種別、優待内容など）だけを抽出してCSV用データとして整形。各月のデータを一つのリストに統合する。
- **出力**: 整形済みデータを指定したCSVファイル（デフォルトは `yutai_info.csv`）に出力する。ファイルの文字コードはUTF-8とする。

## テスト
`python -m unittest tests.test_yutai` を用いて、モックを用いた通信のシミュレーションと整形処理、ファイル書き込みのユニットテストを実施する。テスト駆動開発（TDD）に基づき、実装前に失敗するテストを作成して動作を確認済み。
