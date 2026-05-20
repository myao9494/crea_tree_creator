# Creo Tree Creator

ExcelのパーツBOM表からPTC Creo Parametric のモデルツリーを自動生成するツールです。  
Creopyson（Creo REST API ブリッジ）を介して、アセンブリ・パーツの作成、パラメータ設定、材料割り当てまでを自動化します。

---

## 主な機能

| 機能 | 説明 |
|------|------|
| BOMツリー生成 | Excelの階層列を解析し、ASM / PRT を自動判定してCreoにツリーを生成 |
| パラメータ設定 | Excel列名とCreoパラメータ名のマッピングにより一括設定 |
| 材料割り当て | MTLファイルフォルダを指定してパーツに材料を自動割り当て |
| テンプレートコピー | ASM / PRT それぞれのテンプレートファイルからモデルを複製 |
| 接続ステータス表示 | CreosonサーバーおよびCreo本体の接続状態をリアルタイム表示 |

---

## 必要条件

| ソフトウェア | バージョン | 備考 |
|-------------|-----------|------|
| Python | 3.10 以上 | pip が使えれば OK |
| PTC Creo Parametric | 7.0 以上 | Creo本体 |
| Creoson Server | 2.x | [公式サイト](http://creoson.com/) からダウンロード |

> **会社環境（社内ネットワーク制限がある場合）**  
> `pip` のみが使えれば動作します。`npm` / `node.js` は不要です。  
> フロントエンドはビルド済みファイル（`frontend/dist/`）が同梱されています。

---

## クイックスタート

### Windows（推奨）

```
start.bat をダブルクリック
```

または コマンドプロンプト / PowerShell から：

```bat
start.bat
```

### Mac / Linux

```bash
bash start.sh
```

起動後、ブラウザで以下のURLを開いてください：

```
http://localhost:8777
```

---

## 起動スクリプトの動作

`start.bat` / `start.sh` は以下を自動で行います：

```
[1/3] 仮想環境のセットアップ
      .venv が存在しなければ自動作成
      pip install -r requirements.txt を自動実行

[2/3] ポート 8777 の解放
      使用中のプロセスを強制終了してから起動

[3/3] FastAPI サーバー起動
      http://localhost:8777 でUIを配信
```

---

## 使い方

### 1. Creovsonサーバーの起動

PTC公式の Creoson Server を起動してください。  
デフォルトポートは `9056` です。

### 2. アプリを起動

`start.bat`（Windows）または `start.sh`（Mac）を実行。

### 3. ハンバーガーメニューから設定

| 設定項目 | 内容 |
|---------|------|
| Creopyson ホスト / ポート | CreosonサーバーのIPとポート（デフォルト: localhost:9056） |
| Creo 起動コマンド | Creo.exe のフルパス（例: `C:\PTC\Creo8\bin\creo.bat`） |
| テンプレート（ASM） | アセンブリ用テンプレートファイルのパス |
| テンプレート（PRT） | パーツ用テンプレートファイルのパス |
| 材料フォルダ | MTLファイルが格納されているフォルダのパス |
| パラメータマッピング | `Excel列名:Creoパラメータ名` の形式で改行区切りで入力 |

### 4. パラメータマッピングの設定方法

テキストエリアに以下の形式で入力します（改行区切り）：

```
品名:DESCRIPTION
設計者:DESIGNER
材質:MATERIAL
コスト:COST
```

### 5. ExcelファイルをアップロードしてBOMプレビュー

Excel BOM表をドラッグ＆ドロップするとツリーのプレビューが表示されます。

**Excelの形式例：**

| 階層 | 品番 | 品名 | 材質 |
|------|------|------|------|
| 1 | ASM-001 | メインアセンブリ | — |
| 1x2 | PRT-001 | フレーム | STEEL |
| 1x2x3 | PRT-002 | ブラケット | AL2024 |

- **階層列**: `1`, `1x2`, `1x2x3` のように `x` で親子関係を表現
- 子を持つ行 → アセンブリ（ASM）、子を持たない行 → パーツ（PRT）として自動判定

### 6. Creoモデルツリーを生成

「Creoモデルツリーを生成」ボタンをクリックするとCreo上で自動生成が開始されます。

---

## フロントエンドのビルド（開発者向け）

会社へ配布する前に自宅環境でビルドを実行し、コミットしてください。

```bash
cd frontend
npm install
npm run build
```

```bash
git add frontend/dist/
git commit -m "frontend: ビルド更新"
git push
```

---

## ディレクトリ構成

```
creoson/
├── start.bat              # Windows 起動スクリプト ★
├── start.sh               # Mac/Linux 起動スクリプト ★
├── requirements.txt       # Python依存パッケージ
├── claude.md              # 仕様書
├── src/
│   ├── main.py            # FastAPI サーバー
│   ├── parser.py          # Excel BOM パーサー
│   └── creopyson_wrapper.py  # Creopyson APIラッパー
├── frontend/
│   ├── src/               # Reactソースコード
│   ├── dist/              # ビルド済みUI（Git管理・会社配布用）
│   └── package.json
├── tests/
│   ├── creopyson_mock_server.py  # 開発用Mockサーバー
│   └── test_data/
└── docs/                  # ドキュメント
```

---

## 開発環境のセットアップ（自宅・開発者向け）

```bash
# Python 仮想環境
uv venv .venv
uv pip install -r requirements.txt

# テスト実行
PYTHONPATH=. .venv/bin/pytest tests/ -v

# Mockサーバー起動（Creosonなし開発用）
.venv/bin/python tests/creopyson_mock_server.py

# バックエンド起動
PYTHONPATH=. .venv/bin/uvicorn src.main:app --host 127.0.0.1 --port 8777 --reload

# フロントエンド開発サーバー（別ターミナル）
cd frontend && npm run dev
```

---

## API ドキュメント

サーバー起動後、以下のURLで Swagger UI が表示されます：

```
http://localhost:8777/docs
```

---

## トラブルシューティング

| 症状 | 対処 |
|------|------|
| `Python が見つかりません` | Python 3.10以上をインストールし、PATHに追加してください |
| ポート8777が開かない | セキュリティソフトのファイアウォール設定を確認してください |
| Creonysonに接続できない | Creoson Serverが起動しているか確認してください（デフォルト: `localhost:9056`） |
| Creoが見つからない | ハンバーガーメニューのCreo起動コマンドに正しいパスを設定してください |
