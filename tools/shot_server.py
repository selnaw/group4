"""接收查看器画布 PNG 并落盘的小服务（仅本地调试用）。

用法：
    python tools/shot_server.py 8001 "D:\\...\\docs\\viewer_shots"

页面端调用：
    fetch("http://localhost:8001/save?name=xxx", {method: "POST", body: canvas.toDataURL("image/png")})
"""

import base64
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else "."


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        qs = parse_qs(urlparse(self.path).query)
        name = (qs.get("name") or ["shot.png"])[0]
        name = os.path.basename(name) or "shot.png"
        if not name.lower().endswith(".png"):
            name += ".png"
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("ascii", "ignore")
        if raw.startswith("data:"):
            raw = raw.split(",", 1)[1]
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, name)
        with open(path, "wb") as f:
            f.write(base64.b64decode(raw))
        body = path.encode("utf-8")
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
