# -*- coding: utf-8 -*-
"""
ExcelからCreoモデルツリーを自動生成するためのFastAPIバックエンドサーバー。
仕様:
1. Excelファイルを受け取り、階層構造およびアセンブリ/パーツ判定を行った結果をフロントエンドへ返却するプレビューAPIを提供。
2. マッピング辞書、接続設定、テンプレートパス、材料フォルダ、およびツリーノードリストを受け取り、実際にCreopysonを介してCreo上にツリーを自動生成する実行APIを提供。
3. 実行APIでは、テンプレートのコピー ➡ パラメータ適用 ➡ 材料割り当て ➡ アセンブルの順で処理を行う。
4. 会社環境（npm 不可）向けに、ビルド済みの frontend/dist/ を静的ファイルとして配信する。
   手順: 自宅で `npm run build` → コミット → 会社で git pull → uvicorn 起動のみでUI利用可能。
"""
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import shutil
from typing import List, Dict, Any

from src.parser import parse_parts_tree, Node
from src.creopyson_wrapper import CreoWrapper

# frontend/dist/ のパス（プロジェクトルートからの相対パス）
_DIST_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")

app = FastAPI(title="Creopyson Creo Model Tree Generator API")

# Reactフロントエンドとの連携を許可するため、CORSを設定（開発環境用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 一時ファイルの格納先
UPLOAD_DIR = "tests/test_data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class ExecuteRequest(BaseModel):
    """
    ツリー自動生成実行時のリクエストモデル。
    """
    host: str = "localhost"
    port: int = 9056
    template_prt: str
    template_asm: str
    material_dir: str
    mapping: Dict[str, str] # Excel列名 -> Creoパラメータ名
    nodes: List[Dict[str, Any]] # プレビューで返却したノードリストの配列

class CreoStartRequest(BaseModel):
    """
    Creo起動時のリクエストモデル。
    """
    command: str
    host: str = "localhost"
    port: int = 9056

@app.post("/api/preview")
async def preview_excel(file: UploadFile = File(...)):
    """
    アップロードされたExcelを解析し、ツリープレビュー用のノードリストを返却する。
    """
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Excelファイル（.xlsx または .xls）をアップロードしてください。")

    # 一時ファイルとして保存
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Excel解析エンジンの呼び出し
        nodes = parse_parts_tree(file_path)
        
        # クライアントが処理しやすいよう辞書リストに変換して返却
        return [node.to_dict() for node in nodes]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Excelの解析に失敗しました: {str(e)}")
    finally:
        # 一時ファイルの削除
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass

@app.post("/api/execute")
async def execute_generation(req: ExecuteRequest):
    """
    設定されたマッピングとツリー構造を元に、Creopysonを介してCreoでツリー生成を実行する。
    """
    # 1. 接続の確立
    wrapper = CreoWrapper(host=req.host, port=req.port)
    if not wrapper.connect():
        raise HTTPException(status_code=503, detail=f"Creopysonサーバー ({req.host}:{req.port}) への接続に失敗しました。")

    results = []
    try:
        # Step 1: 各モデル（ASM/PRT）をテンプレートからコピーして新規作成
        for n_data in req.nodes:
            name = n_data["name"]
            is_assembly = n_data["is_assembly"]
            template = req.template_asm if is_assembly else req.template_prt
            
            success = wrapper.create_from_template(
                model_name=name,
                is_assembly=is_assembly,
                template_path=template
            )
            results.append({"step": "create_model", "name": name, "success": success})
            if not success:
                # 失敗した場合は処理を中断
                raise RuntimeError(f"モデル {name} のコピー作成に失敗しました。")

        # Step 2: 各モデルへのパラメータ設定および材料の割り当て
        for n_data in req.nodes:
            name = n_data["name"]
            is_assembly = n_data["is_assembly"]
            material = n_data.get("material", "")
            raw_params = n_data.get("raw_params", {})
            
            # マッピングに従って適用するパラメータ辞書を作成
            creo_params = {}
            for excel_col, creo_param in req.mapping.items():
                if excel_col in raw_params and raw_params[excel_col] != "":
                    creo_params[creo_param] = raw_params[excel_col]
                    
            if creo_params:
                success = wrapper.set_parameters(name, creo_params, is_assembly)
                results.append({"step": "set_parameters", "name": name, "success": success})
                
            # 材料の割り当て（パーツのみ、かつ材料指定がある場合）
            if not is_assembly and material:
                success = wrapper.apply_material(
                    model_name=name,
                    material_name=material,
                    material_dir=req.material_dir,
                    is_assembly=False
                )
                results.append({"step": "apply_material", "name": name, "material": material, "success": success})

        # Step 3: 親子関係に基づくアセンブル（組み立て）
        # ※ 親がいるノードに対して順次アセンブルを実行
        for n_data in req.nodes:
            name = n_data["name"]
            parent = n_data.get("parent")
            is_assembly = n_data["is_assembly"]
            
            if parent:
                success = wrapper.assemble_component(
                    parent_name=parent,
                    child_name=name,
                    child_is_assembly=is_assembly
                )
                results.append({"step": "assemble", "parent": parent, "child": name, "success": success})
                if not success:
                    raise RuntimeError(f"コンポーネント {name} の {parent} へのアセンブルに失敗しました。")

        return {
            "status": "success",
            "message": "Creoモデルツリーの自動生成およびプロパティ設定が正常に完了しました。",
            "logs": results
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"実行エラー: {str(e)}")
    finally:
        # 切断
        wrapper.disconnect()

@app.get("/api/creo/status")
async def get_creo_status(host: str = "localhost", port: int = 9056):
    """
    CreosonサーバーおよびCreo CAD本体の接続ステータスを取得する。
    """
    wrapper = CreoWrapper(host=host, port=port)
    try:
        creoson_connected = wrapper.connect()
        creo_connected = wrapper.is_creo_connected() if creoson_connected else False
        return {
            "creoson_connected": creoson_connected,
            "creo_connected": creo_connected
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ステータス取得エラー: {str(e)}")
    finally:
        wrapper.disconnect()

@app.post("/api/creo/start")
async def start_creo(req: CreoStartRequest):
    """
    Creo Parametricを直接起動する。
    """
    wrapper = CreoWrapper(host=req.host, port=req.port)
    if not wrapper.connect():
        raise HTTPException(status_code=503, detail=f"Creopysonサーバー ({req.host}:{req.port}) への接続に失敗したため、起動コマンドを送信できません。")
    
    try:
        success = wrapper.start_creo(req.command)
        if not success:
            raise RuntimeError("Creoの起動コマンド送信に失敗しました。")
        return {
            "status": "success",
            "message": "Creo起動コマンドが正常に送信されました。"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"起動実行エラー: {str(e)}")
    finally:
        wrapper.disconnect()

# ---------------------------------------------------------------------------
# 静的ファイル配信（会社環境向け: npm 不可のため dist/ を Git 管理して配信）
# frontend/dist/ が存在する場合のみマウントする
# 開発時は Vite 開発サーバー（port 5173）が別途起動するため不要。
# ---------------------------------------------------------------------------
if os.path.isdir(_DIST_DIR):
    # SPA のルーティング用: /assets/ などの静的リソースをマウント
    app.mount("/assets", StaticFiles(directory=os.path.join(_DIST_DIR, "assets")), name="assets")

    @app.get("/", include_in_schema=False)
    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str = ""):
        """SPA (Single Page Application) のエントリポイントを配信する。"""
        # APIパスは除外
        if full_path.startswith("api/") or full_path.startswith("docs") or full_path.startswith("openapi"):
            from fastapi import HTTPException as _HTTPException
            raise _HTTPException(status_code=404, detail="Not Found")
        index_path = os.path.join(_DIST_DIR, "index.html")
        return FileResponse(index_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="127.0.0.1", port=8777, reload=True)
