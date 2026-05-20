# -*- coding: utf-8 -*-
"""
Excelから部品構成ツリーを解析するモジュールのテストコード。
仕様:
1. Excelファイルを読み込み、階層レベル列（0, 1, 2...）のマークから各パーツの階層レベルを取得する。
2. 上から順に走査し、各パーツの親子関係（どのパーツがどのアセンブリの子供か）を正しく構築する。
3. 子供（子アセンブリまたは子パーツ）を持つパーツを「アセンブリ」、持たないパーツを「パーツ」と自動判定する。
"""
import os
import pytest
from src.parser import parse_parts_tree, Node

# テスト用のExcelファイルのパス
TEST_EXCEL_PATH = "tests/test_data/sample_parts_tree.xlsx"

def test_parse_parts_tree_structure():
    """
    Excel部品構成表から正しくツリー構造がパースされ、親子関係が構築できるかをテストする。
    """
    # 実行前にファイルが存在することを確認
    assert os.path.exists(TEST_EXCEL_PATH), f"Test excel file not found: {TEST_EXCEL_PATH}"
    
    # パース処理を実行
    nodes = parse_parts_tree(TEST_EXCEL_PATH)
    
    # 戻り値はノードのリストであることを確認
    assert isinstance(nodes, list)
    assert len(nodes) == 6
    
    # 各パーツの判定結果と親子関係の検証用マッピングを作成
    node_map = {node.name: node for node in nodes}
    
    # 1. パーツ/アセンブリの自動判定チェック
    # 子供を持つ MAIN_ASSY と SUB_ASSY_A はアセンブリであるべき
    assert node_map["MAIN_ASSY"].is_assembly is True
    assert node_map["SUB_ASSY_A"].is_assembly is True
    
    # 子供を持たない PART_A1, PART_A2, PART_B, BASE_PLATE はパーツであるべき
    assert node_map["PART_A1"].is_assembly is False
    assert node_map["PART_A2"].is_assembly is False
    assert node_map["PART_B"].is_assembly is False
    assert node_map["BASE_PLATE"].is_assembly is False
    
    # 2. 親子関係の構築チェック
    # MAIN_ASSY の直属の子供は SUB_ASSY_A と PART_B
    assert node_map["MAIN_ASSY"].children == ["SUB_ASSY_A", "PART_B"]
    
    # SUB_ASSY_A の直属の子供は PART_A1 と PART_A2
    assert node_map["SUB_ASSY_A"].children == ["PART_A1", "PART_A2"]
    
    # ルート要素（親なし）は MAIN_ASSY と BASE_PLATE
    assert node_map["MAIN_ASSY"].parent is None
    assert node_map["BASE_PLATE"].parent is None
    
    # PART_A1 の親は SUB_ASSY_A
    assert node_map["PART_A1"].parent == "SUB_ASSY_A"
    
    # PART_B の親は MAIN_ASSY
    assert node_map["PART_B"].parent == "MAIN_ASSY"

def test_parse_parameters():
    """
    Excelのパラメータ（材料、説明、設計担当、コスト）が各ノードに正しく取り込まれているかをテストする。
    """
    nodes = parse_parts_tree(TEST_EXCEL_PATH)
    node_map = {node.name: node for node in nodes}
    
    # 材料の設定確認
    assert node_map["MAIN_ASSY"].material == ""
    assert node_map["PART_A1"].material == "SUS304"
    assert node_map["PART_A2"].material == "AL5052"
    assert node_map["BASE_PLATE"].material == "STEEL"
    
    # カスタムパラメータの辞書確認（Excelの列値をそのまま保持していること）
    assert node_map["PART_A1"].raw_params["Description_JA"] == "プレートA1"
    assert node_map["PART_A1"].raw_params["Designer"] == "Sato"
    assert node_map["PART_A1"].raw_params["Cost"] == 1500
    
    assert node_map["BASE_PLATE"].raw_params["Description_JA"] == "ベースプレート"
    assert node_map["BASE_PLATE"].raw_params["Designer"] == "Tanaka"
    assert node_map["BASE_PLATE"].raw_params["Cost"] == 8500
