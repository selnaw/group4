# -*- coding: utf-8 -*-
"""生成测试图：一张带镂空的椅子简笔画，用来验证分割、孔洞与挤出厚度。"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_tmp_record", "test_chair2.png")

W, H = 600, 700
img = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(img)

# 靠背外框（中间镂空）
d.rounded_rectangle((195, 55, 425, 300), radius=14, fill=(198, 176, 220))
d.rounded_rectangle((245, 105, 375, 250), radius=10, fill=(255, 255, 255))

# 坐垫
d.rounded_rectangle((145, 300, 475, 372), radius=10, fill=(168, 200, 232))
# 坐垫前沿一条深色包边，增加层次
d.rounded_rectangle((145, 348, 475, 372), radius=8, fill=(120, 158, 200))

# 前腿
d.rounded_rectangle((162, 372, 208, 660), radius=6, fill=(198, 176, 220))
# 后腿（略窄，制造前后关系）
d.rounded_rectangle((418, 372, 456, 640), radius=6, fill=(176, 154, 200))

# 横梁
d.rounded_rectangle((208, 545, 418, 580), radius=6, fill=(160, 206, 176))

img.save(OUT)
print(OUT, img.size)