# -*- coding: utf-8 -*-
"""
D 模块 · 批量出图（T16）。

读取 experiments/参数表.csv，逐行驱动查看器生成 36 张 PNG 与逐零件边段统计 JSON。
自起本地 HTTP 服务，无需手动 `python -m http.server`。

依赖：pip install playwright  （用系统 Chrome，无需 playwright install chromium）

用法（一条命令）：
    python tools/render_batch.py

输出：
    experiments/images/<imageId>.png   36 张对比图
    experiments/stats/<imageId>.json   每张图逐零件边段数（供 T17 指标脚本复算）
"""
import base64
import csv
import functools
import http.server
import json
import os
import socketserver
import threading

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARAM_CSV = os.path.join(PROJECT, "experiments", "参数表.csv")
IMG_DIR = os.path.join(PROJECT, "experiments", "images")
STAT_DIR = os.path.join(PROJECT, "experiments", "stats")
MASK_DIR = os.path.join(PROJECT, "experiments", "masks")
LINEMAP_DIR = os.path.join(PROJECT, "experiments", "linemaps")


def start_server(directory, port=0):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=directory)
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def parse_vec(s):
    return [float(x) for x in s.strip("[]").split(",")]


def read_rows():
    with open(PARAM_CSV, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    from playwright.sync_api import sync_playwright

    os.makedirs(IMG_DIR, exist_ok=True)
    os.makedirs(STAT_DIR, exist_ok=True)
    os.makedirs(MASK_DIR, exist_ok=True)
    os.makedirs(LINEMAP_DIR, exist_ok=True)
    rows = read_rows()

    httpd, port = start_server(PROJECT)
    url = f"http://127.0.0.1:{port}/cartoon_line_viewer.html"
    print("SERVING:", url)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                channel="chrome",
                headless=True,
                args=["--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"],
            )
            page = browser.new_page(viewport={"width": 1900, "height": 1000}, device_scale_factor=1)
            page.goto(url, wait_until="load")
            page.wait_for_function(
                "window.__batch && document.getElementById('statParts').textContent !== '-'",
                timeout=60000,
            )

            for i, row in enumerate(rows, 1):
                params = {
                    "model": row["model"],
                    "mode": row["mode"],
                    "selectedPart": row["selectedPart"] or None,
                    "cameraPos": parse_vec(row["cameraPos"]),
                    "cameraTarget": parse_vec(row["cameraTarget"]),
                    "lowAngle": int(row["lowAngle"]),
                    "highAngle": int(row["highAngle"]),
                }
                result = page.evaluate("(p) => window.__batch.render(p)", params)
                image_id = row["imageId"]

                png_path = os.path.join(IMG_DIR, image_id + ".png")
                with open(png_path, "wb") as f:
                    f.write(base64.b64decode(result["dataUrl"].split(",", 1)[1]))

                stat_path = os.path.join(STAT_DIR, image_id + ".json")
                with open(stat_path, "w", encoding="utf-8") as f:
                    json.dump({"params": params, "stats": result["stats"]},
                              f, ensure_ascii=False, indent=2)

                # 强调模式额外输出目标遮罩与线像素图，供 T17 指标脚本复算 offTargetPixels
                if params["mode"] == "emphasis" and params["selectedPart"]:
                    mask_url = page.evaluate(
                        "(n) => window.__batch.renderMask(n)", params["selectedPart"])
                    with open(os.path.join(MASK_DIR, image_id + ".png"), "wb") as f:
                        f.write(base64.b64decode(mask_url.split(",", 1)[1]))
                    linemap_url = page.evaluate("() => window.__batch.renderLineMap()")
                    with open(os.path.join(LINEMAP_DIR, image_id + ".png"), "wb") as f:
                        f.write(base64.b64decode(linemap_url.split(",", 1)[1]))

                print(f"[{i}/{len(rows)}] {image_id}  parts={len(result['stats'])}")
            browser.close()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
