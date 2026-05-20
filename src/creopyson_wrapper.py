# -*- coding: utf-8 -*-
"""
Creopysonを介してCreo Parametricの各種操作（モデル生成、パラメータ設定、材料割り当て、アセンブル）を行うラッパーモジュール。
仕様:
1. creopyson.Client を用いて指定ホスト・ポートのCreopysonサーバーに接続する。
2. テンプレートモデル（.asm / .prt）をコピーして新規モデル名でファイルを作成する。
3. モデルに対して、パラメータ名・値のペアを一括で設定する。
4. 材料名とフォルダパスから .mtl ファイルをロードし、対象モデルに材料を割り当てる。
5. アセンブリに対して部品/子アセンブリをアセンブルする。
6. モデル名指定時、アセンブリは ".asm"、パーツは ".prt" の拡張子を自動補完してCreoに指示を送る。
"""
import creopyson
import os

class CreoWrapper:
    """
    Creo / Creopysonサーバーとの通信および各種CAD操作をカプセル化するラッパークラス。
    """
    def __init__(self, host: str = "localhost", port: int = 9056):
        self.host = host
        self.port = port
        self.client = None
        self._is_connected = False

    def connect(self) -> bool:
        """
        Creopysonサーバーに接続し、セッションを開始する。
        """
        try:
            self.client = creopyson.Client(ip_adress=self.host, port=self.port)
            self.client.connect()
            # 接続成功時にsessionIdが取得できる
            if hasattr(self.client, "sessionId") and self.client.sessionId:
                self._is_connected = True
                return True
        except Exception as e:
            print(f"Failed to connect to Creopyson server: {e}")
            self._is_connected = False
            
        return self._is_connected

    def disconnect(self):
        """
        接続を解除する。
        """
        if self.client and self._is_connected:
            try:
                self.client.disconnect()
            except Exception:
                pass
        self._is_connected = False

    def is_connected(self) -> bool:
        """
        現在の接続状態を返す。
        """
        return self._is_connected

    def start_creo(self, start_command: str) -> bool:
        """
        Creopysonサーバーを介してCreo Parametricを直接起動する。
        """
        if not self._is_connected:
            self.connect()
            
        if not self._is_connected:
            return False

        try:
            self.client._creoson_post(
                command="connection",
                function="start",
                data={"command": start_command}
            )
            return True
        except Exception as e:
            print(f"Error starting Creo Parametric: {e}")
        return False

    def is_creo_connected(self) -> bool:
        """
        CreopysonサーバーとCreo CAD本体との接続状況を返す。
        """
        if not self._is_connected:
            return False
        try:
            res = self.client._creoson_post(
                command="connection",
                function="is_connected"
            )
            if isinstance(res, dict) and "connected" in res:
                return res["connected"]
        except Exception as e:
            print(f"Error checking Creo connection status: {e}")
        return False

    def _ensure_extension(self, name: str, is_assembly: bool) -> str:
        """
        モデル名に拡張子（.asm または .prt）がついていない場合、自動で補完する。
        """
        name_lower = name.lower()
        if is_assembly:
            if not name_lower.endswith(".asm"):
                return f"{name}.asm"
        else:
            if not name_lower.endswith(".prt"):
                return f"{name}.prt"
        return name

    def create_from_template(self, model_name: str, is_assembly: bool, template_path: str) -> bool:
        """
        指定されたテンプレートファイルをコピーして新規モデル（.prt / .asm）を作成する。
        注意: creopysonのClientには直接 file_copy が無いため、低レベルAPIの _creoson_post を使用して file:copy コマンドを実行する。
        """
        if not self._is_connected:
            raise ConnectionError("Not connected to Creopyson server.")

        # 拡張子の調整
        new_model_name = self._ensure_extension(model_name, is_assembly)
        
        try:
            # Creopysonの file:copy コマンドを実行
            res = self.client._creoson_post(
                command="file",
                function="copy",
                data={
                    "file": template_path,
                    "new_name": new_model_name
                }
            )
            # 戻り値は {"file": "..."} のような辞書が返る
            if isinstance(res, dict) and "file" in res:
                return True
        except Exception as e:
            print(f"Error creating model from template ({model_name}): {e}")
            
        return False

    def set_parameters(self, model_name: str, parameters: dict, is_assembly: bool = False) -> bool:
        """
        指定したモデルに対して、マッピングされたパラメータ（プロパティ）を新規作成・更新する。
        """
        if not self._is_connected:
            raise ConnectionError("Not connected to Creopyson server.")

        # 拡張子の自動調整（どちらか不明な場合は、.prtと.asm両方の可能性を考慮して拡張子付きで指定）
        target_model = model_name
        if not target_model.lower().endswith((".prt", ".asm")):
            target_model = self._ensure_extension(model_name, is_assembly)

        try:
            for name, value in parameters.items():
                # パラメータの値に応じて型を推測する
                # parameter_set(client, name, value, file_)
                self.client.parameter_set(
                    name=name,
                    value=value,
                    file_=target_model
                )
            return True
        except Exception as e:
            print(f"Error setting parameters for model {model_name}: {e}")
            
        return False

    def apply_material(self, model_name: str, material_name: str, material_dir: str, is_assembly: bool = False) -> bool:
        """
        指定フォルダから材料定義ファイル (.mtl) をロードし、対象モデルに材料を適用する。
        """
        if not self._is_connected:
            raise ConnectionError("Not connected to Creopyson server.")

        target_model = self._ensure_extension(model_name, is_assembly)
        # 材料ファイル名 (例: SUS304 -> SUS304.mtl)
        material_file = material_name
        if not material_file.lower().endswith(".mtl"):
            material_file = f"{material_name}.mtl"

        try:
            # 1. 材料ファイルをロードする
            self.client.file_load_material_file(
                material=material_file,
                dirname=material_dir,
                file_=target_model
            )
            # 2. ロードした材料をモデルに割り当てる (アクティブにする)
            self.client.file_set_cur_material(
                material=material_name, # 割り当て時は拡張子なしの材料名
                file_=target_model
            )
            return True
        except Exception as e:
            print(f"Error applying material {material_name} to model {model_name}: {e}")
            
        return False

    def assemble_component(self, parent_name: str, child_name: str, child_is_assembly: bool = False) -> bool:
        """
        親アセンブリに対し、子コンポーネント（パーツまたはアセンブリ）をアセンブル（配置）する。
        """
        if not self._is_connected:
            raise ConnectionError("Not connected to Creopyson server.")

        parent_asm = self._ensure_extension(parent_name, is_assembly=True)
        child_comp = self._ensure_extension(child_name, is_assembly=child_is_assembly)

        try:
            # file_assemble(client, file_, into_asm)
            self.client.file_assemble(
                file_=child_comp,
                into_asm=parent_asm
            )
            return True
        except Exception as e:
            print(f"Error assembling {child_name} into {parent_name}: {e}")
            
        return False
