"""从同批次的目标 ID 和线条覆盖图离线复算，无需浏览器。"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np
from PIL import Image


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        out = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def read_evidence(folder, key, side, size):
    path = folder / "evidence" / f"{key}_{side}.png"
    with Image.open(path) as img:
        if img.size != size:
            raise ValueError(f"证据图尺寸错误 {path}")
        rgb = np.asarray(img.convert("RGB"))
    ids = rgb[:, :, 0].astype(np.uint16) * 256 + rgb[:, :, 1]
    edges = np.unique(ids[(ids != 0) & (ids != 65535)]).size
    return ids > 0, edges, rgb[:, :, 2]


def measure(sample, reference):
    mask, baseline, _ = reference
    _, edges, lines = sample
    outside = lines[~mask]
    return dict(targetVisibleEdges=edges, uniformEdges=baseline,
                retention=round(edges / baseline, 6) if baseline else None,
                offTargetPixels=int(np.count_nonzero(outside)),
                offTargetWeighted=round(float(outside.sum()) / 255, 4),
                maskPixels=int(mask.sum()), clickAccuracy=None, clickTimeMs=None)


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["mode"], row["pane"]].append(row)
    result = []
    for (mode, pane), group in groups.items():
        retention = [r["retention"] for r in group if r["retention"] is not None]
        result.append(dict(mode=mode, pane=pane, count=len(group), validRetention=len(retention),
                           meanRetention=round(mean(retention), 6) if retention else None,
                           meanOffTargetPixels=round(mean(r["offTargetPixels"] for r in group), 2),
                           meanOffTargetWeighted=round(mean(r["offTargetWeighted"] for r in group), 2)))
    return result


def chart(folder, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next((f for f in ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC"] if f in fonts), None)
    if font:
        plt.rcParams["font.family"] = font
    names = {"outline": "纯轮廓", "uniform": "统一", "emphasis": "强调", "left": "并排左 · 统一", "right": "并排右 · 强调"}
    keys = [r["mode"] if r["pane"] == "full" else r["pane"] for r in summary]
    labels = [names[k] if font else k for k in keys]
    colors = [{"outline": "#8491A7", "uniform": "#3067AE", "emphasis": "#008779",
               "left": "#3067AE", "right": "#008779"}[k] for k in keys]
    has_full = any(r["pane"] == "full" for r in summary)
    y = np.array([i + (0.42 if k in ("left", "right") and has_full else 0)
                  for i, k in enumerate(keys)])
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.1), sharey=True)
    fig.subplots_adjust(left=0.14, right=0.98, bottom=0.18, top=0.70, wspace=0.13)
    fig.text(0.04, 0.89, "目标边缘留存与目标外线条" if font else "Visible target edges and off-target lines",
             fontsize=17, fontweight="bold", color="#142946")
    titles = ["目标边缘留存率", "目标外线像素", "目标外线像素 · 不透明度加权"] if font else [
        "Edge retention", "Outside pixels", "Opacity-weighted pixels"]
    for i, (ax, field) in enumerate(zip(axes, ["meanRetention", "meanOffTargetPixels", "meanOffTargetWeighted"])):
        vals = [r[field] for r in summary]
        bars = ax.barh(y, [v or 0 for v in vals], color=colors, height=0.54)
        ax.bar_label(bars, labels=["N/A" if v is None else (f"{v:.1%}" if not i else f"{v:,.1f}")
                                   for v in vals], padding=5, color="#172E49")
        ax.set_xlim(0, 1.38 * max(1, max(v or 0 for v in vals)))
        ax.set_title(titles[i], loc="left", pad=10, fontsize=11)
        ax.set_yticks(y, labels)
        ax.set_xticks([])
        ax.tick_params(length=0, pad=9, labelcolor="#172E49")
        ax.spines[:].set_visible(False)
        if "left" in keys and keys.index("left"):
            ax.axhline(y[keys.index("left")] - .71, color="#CDD9E5", lw=.8)
    axes[0].invert_yaxis()
    note = ("各行取模型与视角组合的均值。单图宽 1600 px，并排每栏宽 800 px，只在相同取景内比较。"
            if font else "Mean by model and view. Compare only within a framing (full 1600 px or pane 800 px).")
    fig.text(0.04, 0.055, note, fontsize=10, color="#4A627D")
    (folder / "charts").mkdir(exist_ok=True)
    fig.savefig(folder / "charts" / "summary.png", dpi=145)
    plt.close(fig)


def analyze(folder):
    with (folder / "params.csv").open(encoding="utf-8-sig", newline="") as stream:
        params = list(csv.DictReader(stream))
    ids = {r["imageId"] for r in params}
    if not ids or len(ids) != len(params) or ids != {p.stem for p in folder.glob("*_complex_*.png")}:
        raise ValueError("参数与出图清单不匹配或 imageId 重复")
    masks = folder / "masks"
    masks.mkdir(exist_ok=True)
    rows = []
    camera_by_view = {}
    saved = set()
    for p in params:
        model, view, mode, part = (p[k] for k in ("model", "view", "mode", "selectedPart"))
        key = p["imageId"]
        if key != "_".join([model, view, mode, part]) or not key.replace("_", "").isalnum():
            raise ValueError(f"参数与命名不匹配 {key}")
        pair = mode == "compare"
        framing = "pane" if pair else "full"
        width = 800 if pair else 1600
        with Image.open(folder / f"{key}.png") as img:
            if img.size != (1600, 1000) or img.size != (int(p["width"]), int(p["height"])) or int(p["paneWidth"]) != width:
                raise ValueError(f"画幅错误 {key}")
        camera = {k: v for k, v in p.items() if k not in ("imageId", "mode")}
        group = model, view, framing
        if camera_by_view.setdefault(group, camera) != camera:
            raise ValueError(f"配对视角或渲染参数不一致 {key}")
        uniform = "_".join([model, view, "uniform", part])
        ref_key, ref_side = (key, "left") if pair else ((uniform, "full") if uniform in ids else (key, "reference"))
        size = width, 1000
        reference = read_evidence(folder, ref_key, ref_side, size)
        if group not in saved:
            Image.fromarray(reference[0]).save(masks / f"{model}_{view}_{framing}_{part}.png")
            saved.add(group)
        for side in (["left", "right"] if pair else ["full"]):
            sample = reference if (key, side) == (ref_key, ref_side) else read_evidence(folder, key, side, size)
            row = dict(imageId=key, model=model, view=view, mode=mode, pane=side, selectedPart=part)
            rows.append({**row, **measure(sample, reference)})
    summary = summarize(rows)
    write_table(folder / "metrics.csv", rows)
    write_table(folder / "summary.csv", summary)
    chart(folder, summary)
    for line in summary:
        print(line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=Path(__file__).resolve().parents[1] / "experiments/figures")
    analyze(parser.parse_args().folder)
