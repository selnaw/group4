# -*- coding: utf-8 -*-
"""
D 模块 · 生成冻结参数表 experiments/参数表.csv（36 行 = 3 模型 × 3 视角 × 4 模式）。

标定原则（配合 tools/calibrate_thresholds.py 的实测角度分布）：
  - 低阈值统一 25°：选中件保留细节折痕。
  - 高阈值按模型标定到「硬转折起跳点」，使非选中件只留硬边：
      desk        76°（全部 90° 箱体边，240 段）
      mechanical  76°（90° + 齿形，200 段）
      appliance   40°（圆角模型，36 段硬转折；45° 起只剩 8 段）
  - 周围件线不透明度 0.32（全组统一）。

视角与取景：
  - 相机位置 = 世界包围盒中心 + 单位方向 * maxdim * K，K=2.2，目标 = 世界包围盒中心。
  - 世界包围盒中心/尺寸由 calibrate_thresholds.py 读 GLB 节点平移算得（非原点）。
  - front 取 -Z：书桌抽屉、家电按钮都朝 -Z，这样正视图能看见目标件。
  - 三条正交轴 front/side/top 与调参视角（fitCamera 的 +X+Y+Z 斜角）不重叠。

用法：python tools/make_param_table.py
"""
import csv
import os

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJECT, "experiments", "参数表.csv")

# name, 文件, 选中件, low, high, 世界包围盒中心, maxdim
MODELS = [
    ("desk",       "desk_complex.glb",       "Drawer_Front", 25, 76, (0.000, 0.495, -0.010), 1.210),
    ("appliance",  "appliance_complex.glb",  "Knob_01",      25, 40, (0.012, 0.150, -0.002), 0.301),
    ("mechanical", "mechanical_complex.glb", "Gear_Large",   25, 76, (0.055, 0.100, 0.000), 0.411),
]

# 视角名 -> 单位方向向量（相机在包围盒中心外该方向）
VIEWS = [
    ("front", (0.0, 0.0, -1.0)),
    ("side",  (1.0, 0.0, 0.0)),
    ("top",   (0.0, 1.0, 0.0)),
]

MODES = ["outline", "uniform", "emphasis", "compare"]

K = 2.2          # 相机距离 = maxdim * K
W, H = 1600, 1000
LINE_OPACITY = 0.32


def fmt3(v):
    return "[{:.3f},{:.3f},{:.3f}]".format(*v)


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    header = ["imageId", "model", "mode", "selectedPart", "view",
              "cameraPos", "cameraTarget", "lowAngle", "highAngle",
              "lineOpacity", "width", "height"]
    rows = []
    for name, fname, selected, low, high, center, maxdim in MODELS:
        dist = maxdim * K
        for view, direction in VIEWS:
            pos = tuple(center[i] + direction[i] * dist for i in range(3))
            for mode in MODES:
                sel = selected if mode in ("emphasis", "compare") else ""
                image_id = f"{name}_{view}_{mode}_{sel or 'none'}"
                rows.append([image_id, name, mode, sel, view,
                             fmt3(pos), fmt3(center), low, high,
                             LINE_OPACITY, W, H])

    with open(OUT, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(header)
        w.writerows(rows)
    print("WROTE:", OUT, "ROWS:", len(rows))


if __name__ == "__main__":
    main()
