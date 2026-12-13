"""接收查看器上传的视频或图片二进制并落盘（仅本地调试用）。

用法：
    python tools/recv_server.py 8002 "D:\\...\\_tmp_record"

页面端调用：
    fetch("http://localhost:8002/save?name=demo.webm", {method: "POST", body: blob})
"""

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
        name = os.path.basename((qs.get("name") or ["recv.bin"])[0]) or "recv.bin"
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, name)
        with open(path, "wb") as f:
            f.write(raw)
        body = (path + " " + str(len(raw))).encode("utf-8")
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8002
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()