# -*- coding: utf-8 -*-
"""
pytestのテストスイート共通設定・フィクスチャ定義。
仕様:
1. テストセッションの開始時に、自動的に「Creopyson JSON-RPC Mockサーバー」をバックグラウンドプロセスとして起動する。
2. すべてのテストが終了した段階で、起動したMockサーバープロセスを安全に強制終了（terminate）する。
3. これにより、ローカル環境において実機への依存なしに自動結合テスト（TDD）を実行可能にする。
"""
import subprocess
import time
import pytest
import socket

def is_port_in_use(port: int) -> bool:
    """指定されたポートが既に使用されているか確認する"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

@pytest.fixture(scope="session", autouse=True)
def run_mock_creopyson_server():
    """
    テストセッションの間、バックグラウンドでCreopyson Mockサーバーを自動起動・停止する。
    """
    port = 9056
    proc = None
    
    # ポートが既に使われている場合は起動をスキップ（手動起動している場合などを考慮）
    if not is_port_in_use(port):
        proc = subprocess.Popen(
            [".venv/bin/python", "tests/creopyson_mock_server.py", str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        # サーバー起動のための短い待機時間
        time.sleep(0.5)
        
    yield
    
    # 起動したプロセスが存在する場合は終了処理を行う
    if proc:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
