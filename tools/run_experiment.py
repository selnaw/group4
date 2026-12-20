"""通过本地查看器生成实验图片、参数和测量证据。"""
import argparse
import base64
import csv
import io
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "experiments" / "figures"
MODELS = ["desk_complex", "appliance_complex", "mechanical_complex"]
VIEWS = ["front", "side", "top"]
MODES = ["outline", "uniform", "emphasis", "compare"]


def serve(route):
    # 仅在浏览器内拦截本地文件请求，无需起服务器或开放端口。
    name = urlparse(route.request.url).path.lstrip("/")
    local_pattern = (
        r"cartoon_line_viewer\.html|core/\w+\.js|models/\w+\.glb|experiments/measure\.js|"
        r"vendor/three/three\.module\.js|vendor/three/addons/[\w/-]+\.js|vendor/jszip/jszip\.js"
    )
    if re.fullmatch(local_pattern, name):
        mime = {
            ".html": "text/html; charset=utf-8",
            ".js": "text/javascript",
            ".glb": "model/gltf-binary",
        }
        route.fulfill(path=ROOT / name, content_type=mime[Path(name).suffix])
    else:
        route.fulfill(status=404)


def png(path, url, size):
    data = base64.b64decode(url.split(",", 1)[1], validate=True)
    with Image.open(io.BytesIO(data)) as im:
        if im.format != "PNG" or im.size != size:
            raise ValueError(f"图片尺寸或格式错误 {path}")
        im.verify()
    path.write_bytes(data)


def capture(folder, options, channel):
    ids = []
    evidence = folder / "evidence"
    evidence.mkdir()

    def save(frame):
        key = frame["imageId"]
        if not re.fullmatch(r"\w+", key) or key in ids:
            raise ValueError(f"无效或重复的 imageId {key}")
        png(folder / f"{key}.png", frame["dataUrl"], (1600, 1000))
        for pane in frame["panes"]:
            side = pane["side"]
            if side not in ("full", "left", "right", "reference"):
                raise ValueError(side)
            size = (800 if side in ("left", "right") else 1600, 1000)
            png(evidence / f"{key}_{side}.png", pane["data"], size)
        ids.append(key)
        print(len(ids), key, flush=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=channel, args=["--disable-background-timer-throttling"])
        page = browser.new_page()
        page.on("pageerror", lambda err: print(err))
        page.on("console", lambda msg: print(msg.text) if msg.type == "error" else None)
        page.route("http://127.0.0.1/**", serve)
        page.expose_function("saveFrame", save)
        page.goto("http://127.0.0.1/cartoon_line_viewer.html")
        page.wait_for_function("window.exportExperiment && document.querySelector('#partList button')", timeout=60000)
        params = page.evaluate("opts => window.exportExperiment(opts, window.saveFrame)", options)
        browser.close()
    rows = list(csv.DictReader(io.StringIO(params)))
    expected = [(m, v, mode) for m in options["models"] for v in options["views"] for mode in options["modes"]]
    if ([(r["model"], r["view"], r["mode"]) for r in rows] != expected
            or ids != [r["imageId"] for r in rows]):
        raise ValueError("渲染结果与任务清单不符")
    (folder / "params.csv").write_bytes(params.encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ARCHIVE)
    parser.add_argument("--browser", default="chrome", choices=["chrome", "msedge", "chromium"])
    parser.add_argument("--models", nargs="+", choices=MODELS, default=MODELS)
    parser.add_argument("--views", nargs="+", choices=VIEWS, default=VIEWS)
    parser.add_argument("--modes", nargs="+", choices=MODES, default=MODES)
    parser.add_argument("--angles", nargs=2, type=int, default=[25, 76], metavar=("LOW", "HIGH"))
    parser.add_argument("--images-only", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if out == ARCHIVE and (args.models != MODELS or args.views != VIEWS or args.modes != MODES
                           or args.angles != [25, 76] or args.images_only):
        parser.error("自定义实验请用 --out 指定独立目录，避免覆盖标准实验")
    if out != ARCHIVE and out.exists() and any(out.iterdir()):
        parser.error("请指定新的或空的自定义输出目录")
    options = dict(models=args.models, views=args.views, modes=args.modes, lowAngle=args.angles[0],
                   highAngle=args.angles[1], measure=not args.images_only)
    # 完整批次通过检查后才更新存档，不在旧数据上增量计算。
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        capture(folder, options, args.browser)
        if options["measure"]:
            from metrics import analyze
            analyze(folder)
        shutil.copytree(folder, out, dirs_exist_ok=True)
    print(out)


if __name__ == "__main__":
    main()
