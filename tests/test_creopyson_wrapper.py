# -*- coding: utf-8 -*-
"""
Creopysonを介してCreoのモデル操作を行うラッパーモジュールのテストコード。
仕様:
1. Creopysonサーバー（Mockまたは実機）との接続を確立・切断できる。
2. 指定されたテンプレートファイル（.asm / .prt）をコピーし、指定名で新規モデルを作成できる。
3. 作成されたモデルに対し、マッピング定義に従ってパラメータを新規作成・更新できる。
4. 指定フォルダ内の材料ファイル（.mtl）を読み込み、対象モデルに材料を割り当てられる。
5. 親アセンブリに対して子コンポーネントをアセンブルできる。
"""
import pytest
import os
from src.creopyson_wrapper import CreoWrapper

# Mock接続情報
MOCK_HOST = "localhost"
MOCK_PORT = 9056

# テンプレートダミーパス
DUMMY_TEMPLATE_PRT = "C:/templates/dummy_template.prt"
DUMMY_TEMPLATE_ASM = "C:/templates/dummy_template.asm"
DUMMY_MATERIAL_DIR = "C:/materials"

@pytest.fixture
def creo_client():
    """
    CreoWrapperのインスタンスを初期化するフィクスチャ。
    注意: このテストを実行する前に、Mockサーバーが起動している必要があります。
    """
    # テスト時はMockサーバーのポートに向ける
    client = CreoWrapper(host=MOCK_HOST, port=MOCK_PORT)
    # 本来はconnect()を行うが、テストケース内で接続を確認する
    return client

def test_wrapper_connection(creo_client):
    """
    接続および接続確認メソッドが正常に動作することを検証。
    """
    # 接続確認
    assert creo_client.connect() is True
    assert creo_client.is_connected() is True
    
    # 切断確認
    creo_client.disconnect()
    assert creo_client.is_connected() is False

def test_create_parts_from_template(creo_client):
    """
    テンプレートファイルをコピーしてモデル（PRT/ASM）を作成する処理の検証。
    """
    creo_client.connect()
    
    # 1. 部品の作成
    prt_name = "PART_A1"
    success_prt = creo_client.create_from_template(
        model_name=prt_name,
        is_assembly=False,
        template_path=DUMMY_TEMPLATE_PRT
    )
    assert success_prt is True
    
    # 2. アセンブリの作成
    asm_name = "SUB_ASSY_A"
    success_asm = creo_client.create_from_template(
        model_name=asm_name,
        is_assembly=True,
        template_path=DUMMY_TEMPLATE_ASM
    )
    assert success_asm is True

def test_set_parameters(creo_client):
    """
    モデルパラメータの一括設定が正しく呼び出されることを検証。
    """
    creo_client.connect()
    
    model_name = "PART_A1"
    parameters = {
        "DESCRIPTION": "プレートA1",
        "DESIGNER": "Sato",
        "COST": 1500
    }
    
    success = creo_client.set_parameters(model_name, parameters)
    assert success is True

def test_apply_material(creo_client):
    """
    材料設定ファイル（.mtl）の割り当て処理の検証。
    """
    creo_client.connect()
    
    model_name = "PART_A1"
    material_name = "SUS304"
    
    success = creo_client.apply_material(
        model_name=model_name,
        material_name=material_name,
        material_dir=DUMMY_MATERIAL_DIR
    )
    assert success is True

def test_assemble_component(creo_client):
    """
    アセンブリに部品を組み込む処理の検証。
    """
    creo_client.connect()
    
    parent_asm = "SUB_ASSY_A"
    child_component = "PART_A1"
    
    success = creo_client.assemble_component(
        parent_name=parent_asm,
        child_name=child_component
    )
    assert success is True
