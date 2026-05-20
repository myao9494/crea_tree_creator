#!/usr/bin/env bash
# =============================================================================
# start.sh - Creo Tree Creator 起動スクリプト
#
# 機能:
#   1. Python 仮想環境 (.venv) が存在しない場合は自動作成し、依存パッケージをインストール
#   2. ポート 8777 を使用しているプロセスが存在する場合は強制終了してからサーバーを起動
#   3. FastAPI サーバーをポート 8777 で起動
#
# 使い方:
#   bash start.sh
#   または
#   chmod +x start.sh && ./start.sh
#
# 会社環境（npm 不可）での利用:
#   pip のみで動作します。フロントエンドはビルド済みの frontend/dist/ を配信します。
# =============================================================================

set -e  # エラー発生時に即座に終了

# スクリプト自身のディレクトリをプロジェクトルートとして使用
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PORT=8777
VENV_DIR=".venv"
REQUIREMENTS="requirements.txt"

echo "============================================="
echo "  Creo Tree Creator - 起動スクリプト"
echo "============================================="
echo ""

# -------------------------------------------------------
# Step 1: 仮想環境のセットアップ
# -------------------------------------------------------
echo "[1/3] 仮想環境を確認しています..."

if [ ! -d "$VENV_DIR" ]; then
    echo "      仮想環境が見つかりません。作成します..."

    # uv が使えるなら uv を優先、なければ python3 を使用
    if command -v uv &>/dev/null; then
        echo "      uv を使用して仮想環境を作成します。"
        uv venv "$VENV_DIR" --python 3.12
    else
        echo "      python3 を使用して仮想環境を作成します。"
        python3 -m venv "$VENV_DIR"
    fi
    echo "      仮想環境を作成しました: $VENV_DIR"
fi

# pip で依存パッケージをインストール
PYTHON="$VENV_DIR/bin/python"
PIP="$VENV_DIR/bin/pip"

# uv venv は pip を含まない場合があるため ensurepip で補完
if [ ! -f "$PIP" ]; then
    echo "      pip が見つかりません。ensurepip でインストールします..."
    "$PYTHON" -m ensurepip --upgrade
fi

if [ -f "$REQUIREMENTS" ]; then
    echo "      依存パッケージをインストールしています (requirements.txt)..."
    "$PIP" install -r "$REQUIREMENTS" --quiet
    echo "      インストール完了。"
else
    echo "      警告: requirements.txt が見つかりません。スキップします。"
fi

echo "      [OK] 仮想環境セットアップ完了"
echo ""

# -------------------------------------------------------
# Step 2: ポート 8777 の解放
# -------------------------------------------------------
echo "[2/3] ポート $PORT を確認しています..."

PID=$(lsof -ti tcp:$PORT 2>/dev/null || true)

if [ -n "$PID" ]; then
    echo "      ポート $PORT を使用しているプロセス (PID: $PID) を停止します..."
    kill -9 $PID 2>/dev/null || true
    sleep 1
    echo "      [OK] プロセスを停止しました。"
else
    echo "      [OK] ポート $PORT は空いています。"
fi

echo ""

# -------------------------------------------------------
# Step 3: FastAPI サーバーの起動
# -------------------------------------------------------
echo "[3/3] FastAPI サーバーを起動しています..."
echo ""
echo "  URL: http://localhost:$PORT"
echo "  API ドキュメント: http://localhost:$PORT/docs"
echo ""
echo "  停止するには Ctrl+C を押してください。"
echo "============================================="
echo ""

PYTHONPATH="$SCRIPT_DIR" "$VENV_DIR/bin/uvicorn" src.main:app \
    --host 0.0.0.0 \
    --port $PORT \
    --reload
