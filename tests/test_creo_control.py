# -*- coding: utf-8 -*-
"""
Creoの起動指示および接続ステータスチェックに関するAPI統合テスト。
仕様:
1. GET /api/creo/status にアクセスした際、CreosonおよびCreo本体の二重接続状態（True/False）が取得できること。
2. POST /api/creo/start に起動コマンドを送信した際、正常にCreo起動命令が実行されること。
"""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_creo_status_endpoint():
    """
    Creoの接続ステータスチェックエンドポイントが正しく応答することを検証する。
    Mockサーバー稼働環境を想定し、両方の接続がTrueで返ってくることを確認。
    """
    response = client.get("/api/creo/status")
    assert response.status_code == 200
    data = response.json()
    assert "creoson_connected" in data
    assert "creo_connected" in data
    assert data["creoson_connected"] is True
    assert data["creo_connected"] is True

def test_creo_start_endpoint():
    """
    Creoの起動指示エンドポイントが正常に応答することを検証する。
    """
    payload = {
        "command": "C:\\ptc\\Creo\\Parametric\\bin\\parametric.bat",
        "host": "localhost",
        "port": 9056
      }
    response = client.post("/api/creo/start", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "message" in data
