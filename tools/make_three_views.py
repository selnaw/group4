# -*- coding: utf-8 -*-
"""按标准三视图约定，生成同一把椅子的正视 / 侧视 / 俯视三张图。

约定（跟查看器里的采样一致）：
  正视：画面右 = +x，画面上 = +z
  侧视：从 +x 方向看，画面右 = +y（后方），画面上 = +z
  俯视：从 +z 往下看，画面右 = +x，画面下 = -y（前方）

椅子实际尺寸：宽 1.0（x）、深 0.8（y）、高 1.0（z）
"""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_images", "3view")
os.makedirs(OUT, exist_ok=True)

BG = (255, 255, 255)
GRAY = (108, 108, 120)
BLUE = (150, 195, 235)   # 坐面
PURPLE = (180, 150, 220) # 靠背 + 腿

M = 40          # 四周留白，避免四角采背景时采到物体
W_PX = 500      # 宽度方向 1.0 -> 500 像素
H_PX = 500      # 高度方向 1.0 -> 500 像素
D_PX = 400      # 纵深 0.8 -> 400 像素

# 几何（世界单位）
SEAT_Z = (0.44, 0.50)
BACK_Z = (0.50, 1.00)
LEG_X = [(0.00, 0.07), (0.93, 1.00)]
LEG_Y = [(0.00, 0.07), (0.73, 0.80)]
LEG_Z = (0.00, 0.44)
DEPTH = 0.80


def front():
    im = Image.new("RGB", (W_PX + 2 * M, H_PX + 2 * M), BG)
    d = ImageDraw.Draw(im)
    fx = lambda x: M + x * W_PX
    fz = lambda z: M + (1 - z) * H_PX

    # 靠背
    d.rectangle([fx(0), fz(BACK_Z[1]), fx(1), fz(BACK_Z[0])], fill=PURPLE)
    # 坐面
    d.rectangle([fx(0), fz(SEAT_Z[1]), fx(1), fz(SEAT_Z[0])], fill=BLUE)
    # 腿
    for x0, x1 in LEG_X:
        d.rectangle([fx(x0), fz(LEG_Z[1]), fx(x1), fz(LEG_Z[0])], fill=PURPLE)
    im.save(os.path.join(OUT, "front.png"))
    print("front.png", im.size)


def side():
    im = Image.new("RGB", (D_PX + 2 * M, H_PX + 2 * M), BG)
    d = ImageDraw.Draw(im)
    sx = lambda y: M + (y / DEPTH) * D_PX
    sz = lambda z: M + (1 - z) * H_PX

    d.rectangle([sx(0.74), sz(BACK_Z[1]), sx(0.80), sz(BACK_Z[0])], fill=GRAY)   # 靠背
    d.rectangle([sx(0.00), sz(SEAT_Z[1]), sx(0.80), sz(SEAT_Z[0])], fill=GRAY)   # 坐面
    for y0, y1 in LEG_Y:                                                          # 前后腿
        d.rectangle([sx(y0), sz(LEG_Z[1]), sx(y1), sz(LEG_Z[0])], fill=GRAY)
    im.save(os.path.join(OUT, "side.png"))
    print("side.png", im.size)


def top():
    im = Image.new("RGB", (W_PX + 2 * M, D_PX + 2 * M), BG)
    d = ImageDraw.Draw(im)
    tx = lambda x: M + x * W_PX
    ty = lambda y: M + (1 - y / DEPTH) * D_PX

    d.rectangle([tx(0), ty(DEPTH), tx(1), ty(0)], fill=GRAY)   # 俯视看到的就是坐面
    im.save(os.path.join(OUT, "top.png"))
    print("top.png", im.size)


if __name__ == "__main__":
    front()
    side()
    top()