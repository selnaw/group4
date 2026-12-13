# -*- coding: utf-8 -*-
"""生成一张简笔画测试图，用来验证图像建模的分割与挤出。"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_tmp_record", "test_chair.png")

W, H = 600, 700
img = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(img)

parts = [
    ((200, 60, 420, 290), (201, 166, 214)),   # 靠背
    ((150, 290, 470, 360), (168, 200, 232)),  # 坐垫
    ((165, 360, 210, 650), (201, 166, 214)),  # 左前腿
    ((415, 360, 460, 650), (201, 166, 214)),  # 右前腿
    ((210, 540, 415, 575), (168, 214, 184)),  # 横梁
    ((240, 100, 380, 240), (255, 236, 180)),  # 靠背中间的软垫
]
for box, color in parts:
    d.rounded_rectangle(box, radius=8, fill=color)

img.save(OUT)
print(OUT, img.size)