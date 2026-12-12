# -*- coding: utf-8 -*-
"""
D 模块 · 指标脚本（T17）。

口径（写清可复算，供报告结果章引用）：

  边段数（几何口径，来自 experiments/stats/<imageId>.json，与查看器同款拓扑）：
    - targetVisibleEdges = 目标零件可见边段数
        = 目标件的 silhouette + lowCrease + boundary（强调模式，选中件用低阈值，不透明度 1.0）
    - uniformEdges       = 同零件在统一模式下的边段数
        = 目标件的 silhouette + lowCrease + boundary（统一模式，全部用低阈值）
    - retention          = targetVisibleEdges / uniformEdges
        因选中件在两种模式下都用低阈值、相机相同，retention 预期 ≈ 1.0，
        用于确认强调规则没有削弱选中件自身的边（确认性指标）。

  像素口径（来自 experiments/masks/ 与 experiments/linemaps/）：
    - 目标遮罩 = 只渲染选中件白色填充、其余隐藏、黑底，得到的白色区域。
    - 线像素图 = 所有线条画成不透明白、填充只写深度不写颜色、黑底，得到「实际画出的线」。
    - offTargetPixels   = 线像素图中、落在目标遮罩之外的白像素数（掩码先做 2px 膨胀，
                          以包含选中件自身 2px 宽的外轮廓，避免把目标轮廓误判为线噪声）。
    - offTargetWeighted = offTargetPixels × 0.32
                          因为非选中件的线统一 0.32 不透明度（README 9.1），
                          加权和即为像素数乘该不透明度。

用法：python tools/metrics.py  （需先跑 tools/render_batch.py 产出 images/stats/masks/linemaps）
输出：experiments/指标表.csv
"""
import csv
import json
import os

from PIL import Image, ImageFilter

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAT_DIR = os.path.join(PROJECT, "experiments", "stats")
MASK_DIR = os.path.join(PROJECT, "experiments", "masks")
LINEMAP_DIR = os.path.join(PROJECT, "experiments", "linemaps")
OUT = os.path.join(PROJECT, "experiments", "指标表.csv")

LINE_OPACITY = 0.32  # 非选中件线不透明度，README 9.1 全组统一


def load_stats(image_id):
    with open(os.path.join(STAT_DIR, image_id + ".json"), encoding="utf-8") as f:
        return json.load(f)["stats"]


def part_edges(part):
    # 一个零件画出的边段数 = 外轮廓 + 折痕(低阈值) + 边界
    return part["silhouette"] + part["lowCrease"] + part["boundary"]


def count_off_target(mask_path, linemap_path):
    mask = Image.open(mask_path).convert("L")
    linemap = Image.open(linemap_path).convert("L")
    # 掩码膨胀 2px，纳入选中件自身 2px 外轮廓
    mask = mask.filter(ImageFilter.MaxFilter(5))
    mask_px = mask.load()
    line_px = linemap.load()
    w, h = linemap.size
    off = 0
    for y in range(h):
        for x in range(w):
            # 线像素阈值 64：线像素图黑底(0)，1px 折痕经抗锯齿后约 128 灰，
            # 128 阈值会漏掉折痕线，故放宽到 64（覆盖 1px 折痕的半亮度）。
            if line_px[x, y] > 64 and mask_px[x, y] <= 128:
                off += 1
    return off


def main():
    with open(PARAM := os.path.join(PROJECT, "experiments", "参数表.csv"),
              encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    # 只需强调模式的行；其余模式里 uniform 用作 uniformEdges 来源
    emphasis = [r for r in rows if r["mode"] == "emphasis"]
    header = ["imageId", "model", "view", "selectedPart",
              "targetVisibleEdges", "uniformEdges", "retention",
              "offTargetPixels", "offTargetWeighted",
              "clickAccuracy", "clickTimeMs"]
    out_rows = []
    for r in emphasis:
        model, view, selected = r["model"], r["view"], r["selectedPart"]
        emp_id = r["imageId"]
        uni_id = f"{model}_{view}_uniform_none"

        emp_stats = {p["name"]: p for p in load_stats(emp_id)}
        uni_stats = {p["name"]: p for p in load_stats(uni_id)}
        target_vis = part_edges(emp_stats[selected])
        uniform = part_edges(uni_stats[selected])
        retention = round(target_vis / uniform, 4) if uniform else None

        off = count_off_target(
            os.path.join(MASK_DIR, emp_id + ".png"),
            os.path.join(LINEMAP_DIR, emp_id + ".png"),
        )
        off_weighted = round(off * LINE_OPACITY, 1)

        out_rows.append([emp_id, model, view, selected,
                         target_vis, uniform, retention,
                         off, off_weighted, "", ""])

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(out_rows)
    print("WROTE:", OUT, "ROWS:", len(out_rows))
    for row in out_rows:
        print("  ", row[0], "retention=", row[6], "offTarget=", row[7], "weighted=", row[8])


if __name__ == "__main__":
    main()
