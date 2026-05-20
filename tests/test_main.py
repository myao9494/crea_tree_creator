# -*- coding: utf-8 -*-
"""
FastAPIバックエンドサーバーのAPIエンドポイント統合テストコード。
仕様:
1. "/api/preview" エンドポイントに対してExcelファイルをPOSTし、返却されるプレビュー用のパーツ構造（ノードリスト）を検証する。
2. "/api/execute" エンドポイントに対して、マッピング辞書やプレビュー結果のノードを含む実行リクエストをPOSTし、Mockサーバー経由でCreoツリー生成フロー全体が正常終了（success）することを検証する。
"""
import pytest
from fastapi.testclient import TestClient
import os

from src.main import app

client = TestClient(app)
TEST_EXCEL_PATH = "tests/test_data/sample_parts_tree.xlsx"

def test_api_preview():
    """
    Excelファイルのアップロードとプレビュー解析APIの正常系テスト。
    """
    assert os.path.exists(TEST_EXCEL_PATH), f"Excel not found: {TEST_EXCEL_PATH}"
    
    with open(TEST_EXCEL_PATH, "rb") as f:
        response = client.post(
            "/api/preview",
            files={"file": (os.path.basename(TEST_EXCEL_PATH), f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        )
        
    assert response.status_code == 200
    nodes = response.json()
    assert isinstance(nodes, list)
    assert len(nodes) == 6
    
    # 構造の簡易チェック
    node_map = {n["name"]: n for n in nodes}
    assert "MAIN_ASSY" in node_map
    assert node_map["MAIN_ASSY"]["is_assembly"] is True
    assert node_map["PART_A1"]["is_assembly"] is False
    assert node_map["PART_A1"]["parent"] == "SUB_ASSY_A"

def test_api_execute():
    """
    ツリー生成実行APIの正常系テスト。
    注意: conftest.pyによりMockサーバーが起動しているため、実際に接続して成功レスポンスを得る。
    """
    # 1. まずプレビューを実行してノードリストを取得
    with open(TEST_EXCEL_PATH, "rb") as f:
        prev_res = client.post(
            "/api/preview",
            files={"file": (os.path.basename(TEST_EXCEL_PATH), f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        )
    assert prev_res.status_code == 200
    nodes = prev_res.json()
    
    # 2. 実行APIの呼び出し
    req_data = {
        "host": "localhost",
        "port": 9056,
        "template_prt": "C:/templates/dummy_template.prt",
        "template_asm": "C:/templates/dummy_template.asm",
        "material_dir": "C:/materials",
        "mapping": {
            "Description_JA": "DESCRIPTION",
            "Designer": "DESIGNER",
            "Cost": "COST"
        },
        "nodes": nodes
    }
    
    response = client.post("/api/execute", json=req_data)
    
    assert response.status_code == 200
    res_json = response.json()
    assert res_json["status"] == "success"
    assert "Creoモデルツリーの自動生成およびプロパティ設定が正常に完了しました。" in res_json["message"]
    
    # 実行ログのStep数が妥当であるか検証
    logs = res_json["logs"]
    assert len(logs) > 0
    
    # 例: PART_A1 のモデル作成成功ログが含まれていること
    create_logs = [l for l in logs if l["step"] == "create_model" and l["name"] == "PART_A1"]
    assert len(create_logs) == 1
    assert create_logs[0]["success"] is True
    
    # アセンブルの成功ログが含まれていること
    assemble_logs = [l for l in logs if l["step"] == "assemble" and l["child"] == "PART_A1"]
    assert len(assemble_logs) == 1
    assert assemble_logs[0]["success"] is True
    assert assemble_logs[0]["parent"] == "SUB_ASSY_A"
