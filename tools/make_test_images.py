# -*- coding: utf-8 -*-
"""生成一组图像建模测试图。

经验法则：
1. 背景必须纯色（这里统一白 255,255,255），不要渐变、不要阴影
2. 部件之间颜色要拉开，同一通道差到 32 以上就会被切成不同零件
3. 不要描边，描边会被判成一整块前景把内部颜色盖住
4. 想要镂空就把那块涂成背景色
"""
import math
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_images")
os.makedirs(OUT, exist_ok=True)

BG = (255, 255, 255)


def save(im, name):
    p = os.path.join(OUT, name)
    im.save(p)
    print("saved", p, im.size)


def chair():
    """椅子：靠背带方孔，6 个色块"""
    im = Image.new("RGB", (600, 700), BG)
    d = ImageDraw.Draw(im)
    # 靠背外框
    d.rectangle([170, 60, 470, 300], fill=(180, 150, 220))
    # 靠背镂空
    d.rectangle([245, 130, 395, 235], fill=BG)
    # 坐垫
    d.rectangle([145, 300, 475, 345], fill=(150, 195, 235))
    # 前腿
    d.rectangle([162, 345, 208, 640], fill=(180, 150, 220))
    # 后腿
    d.rectangle([418, 345, 456, 600], fill=(180, 150, 220))
    # 横梁
    d.rectangle([208, 520, 418, 545], fill=(160, 205, 165))
    save(im, "01_椅子.png")


def table():
    """书桌：桌面 + 抽屉柜 + 两块抽屉面板 + 一条腿"""
    im = Image.new("RGB", (700, 520), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([80, 120, 620, 160], fill=(198, 138, 78))       # 桌面
    d.rectangle([350, 160, 620, 460], fill=(226, 182, 132))     # 柜体
    d.rectangle([372, 180, 598, 258], fill=(148, 98, 52))       # 上抽屉
    d.rectangle([372, 288, 598, 366], fill=(148, 98, 52))       # 下抽屉
    d.rectangle([100, 160, 140, 470], fill=(140, 92, 48))       # 左腿
    save(im, "02_书桌.png")


def house():
    """房子：屋顶、墙、门，两扇窗是镂空"""
    im = Image.new("RGB", (620, 620), BG)
    d = ImageDraw.Draw(im)
    d.polygon([(310, 70), (70, 275), (550, 275)], fill=(206, 74, 58))   # 屋顶
    d.rectangle([120, 275, 500, 540], fill=(240, 214, 168))             # 墙
    d.rectangle([248, 360, 372, 540], fill=(112, 72, 42))               # 门
    d.rectangle([158, 315, 226, 383], fill=BG)                          # 左窗洞
    d.rectangle([394, 315, 462, 383], fill=BG)                          # 右窗洞
    save(im, "03_房子.png")


def gear():
    """齿轮：12 齿外圈，中心一个圆孔"""
    im = Image.new("RGB", (600, 600), BG)
    d = ImageDraw.Draw(im)
    cx = cy = 300
    teeth, r_out, r_in = 12, 240, 192
    pts = []
    for i in range(teeth * 4):
        a = math.pi * 2 * i / (teeth * 4)
        r = r_out if i % 4 in (1, 2) else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=(92, 112, 146))
    d.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], fill=BG)            # 中心孔
    save(im, "04_齿轮.png")


def lamp():
    """台灯：梯形灯罩、灯柱、底座，三块不同色"""
    im = Image.new("RGB", (520, 660), BG)
    d = ImageDraw.Draw(im)
    d.polygon([(185, 90), (335, 90), (400, 290), (120, 290)], fill=(242, 198, 74))  # 灯罩
    d.rectangle([248, 290, 272, 530], fill=(88, 88, 96))                            # 灯柱
    d.ellipse([150, 522, 370, 588], fill=(126, 126, 140))                           # 底座
    save(im, "05_台灯.png")


def will_fail():
    """反例：渐变背景 + 浅色主体，会报“整张图都被判成主体”"""
    im = Image.new("RGB", (600, 600))
    d = ImageDraw.Draw(im)
    for y in range(600):
        v = int(255 - 26 * y / 600)
        d.line([(0, y), (600, y)], fill=(v, v - 4, v - 10))
    d.rectangle([150, 180, 450, 470], fill=(238, 236, 232), outline=(200, 198, 194), width=3)
    save(im, "06_反例_渐变背景会失败.png")


if __name__ == "__main__":
    chair()
    table()
    house()
    gear()
    lamp()
    will_fail()