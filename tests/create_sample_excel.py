# -*- coding: utf-8 -*-
"""
Creoモデルツリー生成用のサンプルExcelデータを作成するスクリプト。
"""
import os
import pandas as pd

def create_sample_excel():
    # テスト用データの定義
    # Parts no: モデル名
    # 0, 1, 2: 階層レベル（xが立っている箇所が該当レベル）
    # Material: 材料名（.mtlファイル名と対応）
    # Description_JA, Designer, Cost: マッピングパラメータ用のExcel列
    data = [
        ["MAIN_ASSY", "x", "", "", "", "メインアセンブリ", "Tanaka", 0],
        ["SUB_ASSY_A", "", "x", "", "", "サブアセンブリA", "Sato", 0],
        ["PART_A1", "", "", "x", "SUS304", "プレートA1", "Sato", 1500],
        ["PART_A2", "", "", "x", "AL5052", "ブラケットA2", "Tanaka", 2300],
        ["PART_B", "", "x", "", "SUS304", "シャフトB", "Watanabe", 3200],
        ["BASE_PLATE", "x", "", "", "STEEL", "ベースプレート", "Tanaka", 8500],
    ]
    
    columns = ["Parts no", "0", "1", "2", "Material", "Description_JA", "Designer", "Cost"]
    df = pd.DataFrame(data, columns=columns)
    
    # 出力ディレクトリの作成
    output_dir = "tests/test_data"
    os.makedirs(output_dir, exist_ok=True)
    
    output_path = os.path.join(output_dir, "sample_parts_tree.xlsx")
    df.to_excel(output_path, index=False)
    print(f"Excel file successfully created at: {output_path}")

if __name__ == "__main__":
    create_sample_excel()
