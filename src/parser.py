# -*- coding: utf-8 -*-
"""
Excelの部品構成表からモデルツリー階層構造をパースするモジュール。
仕様:
1. Excelファイルを読み込み、階層レベルを表す列（"0", "1", "2" など）に "x" または "X" が記述されている位置から、パーツの階層レベルを取得する。
2. 各パーツに対して、品番 (Parts no)、材料名 (Material)、およびその他の任意の列（Description_JA, Designer, Cost等）をパラメータとして取得する。
3. 上から順に走査し、各レベルより小さい直近のノードを親アセンブリとして紐付ける。
4. すべてのノードの走査終了後、子供（下位ノード）を持っているノードをアセンブリ (is_assembly = True) とし、持たないノードをパーツ (is_assembly = False) と自動判定する。
"""
import pandas as pd
import numpy as np

class Node:
    """
    モデルツリーを構成する個々のパーツ/アセンブリを表現するノードクラス。
    """
    def __init__(self, name: str, level: int, material: str = "", raw_params: dict = None):
        self.name = name                 # パーツ名/品番 (Creoのモデル名に対応)
        self.level = level               # 階層レベル (0, 1, 2...)
        self.material = material         # 材料名
        self.raw_params = raw_params or {} # カスタムパラメータ（辞書形式）
        self.parent = None               # 親アセンブリ名 (親ノードの名前)
        self.children = []               # 子コンポーネント名のリスト
        self.is_assembly = False         # アセンブリかどうかのフラグ

    def to_dict(self):
        """
        フロントエンドへのAPI送信用に辞書オブジェクトへ変換する。
        """
        return {
            "name": self.name,
            "level": self.level,
            "material": self.material,
            "parent": self.parent,
            "children": self.children,
            "is_assembly": self.is_assembly,
            "raw_params": self.raw_params
        }

def parse_parts_tree(excel_path: str) -> list[Node]:
    """
    Excelファイルを読み込み、親子構造をパースしたNodeオブジェクトのリストを返却する。
    """
    # Excelの読み込み
    # すべての列を文字列として処理し、のちほど適切に数値等へ変換する
    df = pd.read_excel(excel_path, dtype=str)
    
    # 欠損値を空文字に置換
    df = df.fillna("")
    
    nodes = []
    # 各レベルにおける直近のノード名を保持する辞書 (レベル -> ノード名)
    last_node_by_level = {}
    
    # Excel列のうち、数値に変換可能な列（階層レベル列）を検出する
    level_cols = []
    param_cols = []
    for col in df.columns:
        if col.strip().isdigit():
            level_cols.append(col)
        elif col != "Parts no" and col != "Material":
            param_cols.append(col)
            
    # 階層レベル列を数値順にソート (例: '0', '1', '2'...)
    level_cols = sorted(level_cols, key=int)
    
    # 1. 各行を読み込み、基本情報とレベルをパース
    for _, row in df.iterrows():
        name = str(row["Parts no"]).strip()
        if not name:
            continue
            
        # レベルの特定
        node_level = -1
        for col in level_cols:
            val = str(row[col]).strip().lower()
            if val == "x":
                node_level = int(col)
                break
                
        if node_level == -1:
            raise ValueError(f"行 {name} において、階層レベルが正しく指定されていません。")
            
        # 材料名の取得
        material = str(row.get("Material", "")).strip()
        
        # その他のカスタムパラメータの取得と数値型等への変換
        raw_params = {}
        for col in param_cols:
            val = str(row[col]).strip()
            # 数値への変換を試みる
            if val.isdigit():
                raw_params[col] = int(val)
            else:
                try:
                    raw_params[col] = float(val)
                except ValueError:
                    raw_params[col] = val
                    
        # ノードを作成
        node = Node(name=name, level=node_level, material=material, raw_params=raw_params)
        nodes.append(node)
        
        # 直近のノード情報を更新
        last_node_by_level[node_level] = name
        
        # 親の紐付け
        if node_level > 0:
            parent_level = node_level - 1
            if parent_level in last_node_by_level:
                node.parent = last_node_by_level[parent_level]
            else:
                # 親が見つからない場合は、直近のより上位のレベルを探す
                found = False
                for pl in range(parent_level - 1, -1, -1):
                    if pl in last_node_by_level:
                        node.parent = last_node_by_level[pl]
                        found = True
                        break
                if not found:
                    raise ValueError(f"行 {name} (レベル {node_level}) の親アセンブリが見つかりません。")

    # 2. 親子関係 (children) の構築
    node_map = {node.name: node for node in nodes}
    for node in nodes:
        if node.parent and node.parent in node_map:
            parent_node = node_map[node.parent]
            if node.name not in parent_node.children:
                parent_node.children.append(node.name)
                
    # 3. アセンブリ / パーツ の自動判定
    for node in nodes:
        if len(node.children) > 0:
            node.is_assembly = True
        else:
            node.is_assembly = False
            
    return nodes
