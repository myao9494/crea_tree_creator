# -*- coding: utf-8 -*-
"""
CreopysonのJSON-RPC 2.0サーバーをシミュレートするMockサーバー。
仕様:
1. HTTP POSTリクエストを受信し、JSON-RPC 2.0形式のリクエストを解析する。
2. methodパラメータに応じ、Creo Parametric/Creopysonサーバーと同等の模擬レスポンスを返却する。
3. 開発およびpytestを用いた自動テストで、バックグラウンドプロセスとして起動・利用されることを想定する。
"""
import json
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler

class CreopysonMockHandler(BaseHTTPRequestHandler):
    """
    CreopysonのJSON-RPCリクエストを処理し、モックレスポンスを返すハンドラ。
    """
    def log_message(self, format, *args):
        # テスト実行時の標準出力を汚さないようにログ出力を抑制する
        pass

    def do_POST(self):
        # コンテンツ長を取得してリクエストボディを読み込む
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            req = json.loads(post_data.decode('utf-8'))
        except Exception:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Invalid JSON")
            return

        command = req.get("command", "")
        function = req.get("function", "")
        data = req.get("data", {})

        # デフォルトのステータス構造
        status_data = {
            "error": False,
            "message": "success"
        }
        
        response_data = {
            "status": status_data
        }

        # コマンド・ファンクションに応じたモックレスポンスの分岐
        if command == "connection" and function == "connect":
            response_data["sessionId"] = "mock-session-12345"
        elif command == "connection" and function == "is_connected":
            # 接続確認用のモック
            response_data["data"] = {
                "connected": True
            }
        elif command == "connection" and function == "start":
            # Creo起動用のモック
            response_data["data"] = {
                "message": "Creo started successfully"
            }
        elif command == "file" and function == "copy":
            new_name = data.get("new_name", "copied_model")
            response_data["data"] = {
                "file": new_name
            }
        elif command == "parameter" and function == "set":
            response_data["data"] = {}
        elif command == "file" and function == "load_material_file":
            response_data["data"] = {
                "files": [data.get("file", "unknown_model")]
            }
        elif command == "file" and function == "set_cur_material":
            response_data["data"] = {
                "files": [data.get("file", "unknown_model")]
            }
        elif command == "file" and function == "assemble":
            response_data["data"] = {}

        # レスポンスの返却
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response_data).encode('utf-8'))

def run_mock_server(port=9056):
    """
    指定されたポートでMockサーバーを起動する。
    """
    server_address = ('', port)
    httpd = HTTPServer(server_address, CreopysonMockHandler)
    print(f"Creopyson Mock Server started on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Mock Server...")
        httpd.server_close()

if __name__ == "__main__":
    port = 9056
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    run_mock_server(port)
