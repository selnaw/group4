# -*- coding: utf-8 -*-
"""生成演示视频的版式底图与右侧说明卡片（1600x900）。

输出：
  _tmp_record/bg.png      全版式底图（左侧留空给录屏画面）
  _tmp_record/card1..6.png 透明说明卡片（724x360）
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_tmp_record")
os.makedirs(OUT, exist_ok=True)

W, H = 1600, 900
PAPER = (0xF7, 0xF4, 0xEE)
INK = (0x2B, 0x2B, 0x2B)
GREY = (0x8A, 0x86, 0x7E)
ACCENT = (0x7C, 0x6F, 0xD6)
LINE = (0xDE, 0xD8, 0xCC)

F_T1 = "C:/Windows/Fonts/msyhbd.ttc"
F_T2 = "C:/Windows/Fonts/msyh.ttc"
F_T3 = "C:/Windows/Fonts/msyhl.ttc"


def f(path, size):
    return ImageFont.truetype(path, size, index=0)


def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if draw.textlength(cur + ch, font=font) > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def base():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    # 左侧画面区背景（略深一点，让竖屏画面有边界感）
    d.rectangle([0, 0, 812, H], fill=(0xEF, 0xEB, 0xE3))
    d.line([812, 0, 812, H], fill=LINE, width=2)

    d.text((844, 62), "交互式卡通线稿查看器", font=f(F_T1, 38), fill=INK)
    d.text((846, 116), "EX1-Team 4  /  计算机图形学 Final Project", font=f(F_T2, 20), fill=GREY)
    d.text((846, 152), "下列画面为页面内真实录屏，非后期合成", font=f(F_T3, 18), fill=GREY)

    # 底部功能清单
    d.line([844, 690, 1564, 690], fill=LINE, width=2)
    d.text((844, 708), "功能清单", font=f(F_T1, 24), fill=INK)
    items = [
        "建模    3 个插接式模型，共 36 个零件，全部由 Box 拼接",
        "渲染    轮廓 / 纯色 / 强调 / 并排对照 四种模式，可实时切换",
        "交互    零件树选中、取放、相机聚焦、拆解演示、自动旋转",
        "导出    36 张对比图  (3 模型 × 3 视角 × 4 模式)",
    ]
    y = 752
    for it in items:
        d.text((844, y), it, font=f(F_T2, 21), fill=(0x4A, 0x46, 0x40))
        y += 36
    img.save(os.path.join(OUT, "bg.png"))


CARD_W, CARD_H = 724, 320

CARDS = [
    ("00", "项目与界面", [
        "书桌模型 20 个零件，全部由 Box 拼接，没有曲面。",
        "右侧零件树按装配层级列出，点击任意零件即可选中。",
    ], "技术点：Cheng 算法做轮廓检测 + 反向外壳补线"),
    ("01", "选中高亮 + 相机聚焦", [
        "选中零件后，它的深度阈值与透明度按规则调整，",
        "其余零件退为背景，不必整体重渲染。",
        "相机按零件包围盒推近，再点一次回到全景。",
    ], "技术点：按选中件调阈值，是本项目唯一新增的规则"),
    ("02", "零件取放", [
        "按住选中零件可以直接拖出来，松手停住。",
        "也可以点按钮，让它沿朝外方向自动弹出，再点收回。",
    ], "技术点：弹出方向 = 零件包围盒中心 减 整机中心"),
    ("03", "拆解演示", [
        "按零件到整机中心的距离从外到内依次弹出，",
        "每件间隔 70ms，相机同时后退到 1.3 倍距离。",
        "20 件书桌约 1.9 秒完成一次完整拆解。",
    ], "技术点：复用弹出动画 + 递增延迟，最后一并收回"),
    ("04", "并排对照", [
        "同一模型两栏渲染：左栏统一特征边缘，右栏强调选中零件。",
        "两栏相机完全同步，旋转与拆解都跟手，方便对照两种画法。",
    ], "技术点：双相机 + scissor 分栏，一次走完整条管线"),
    ("05", "自动旋转", [
        "绕竖直轴匀速旋转，可以边走边看整体外形。",
        "转完再拆解一遍，装配关系一目了然。",
    ], "技术点：每帧 0.008 弧度，lookAt 锁定目标点防漂移"),
]


def cards():
    for i, (idx, title, body, note) in enumerate(CARDS, start=1):
        img = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, CARD_W - 1, CARD_H - 1], radius=18,
                            fill=(255, 255, 255, 235), outline=LINE, width=2)
        # 序号徽章
        d.rounded_rectangle([30, 28, 102, 76], radius=10, fill=ACCENT)
        d.text((44, 36), idx, font=f(F_T1, 26), fill=(255, 255, 255))
        d.text((122, 34), title, font=f(F_T1, 30), fill=INK)
        y = 118
        for line in body:
            for l in wrap(d, line, f(F_T2, 23), CARD_W - 70):
                d.text((34, y), l, font=f(F_T2, 23), fill=(0x3A, 0x36, 0x30))
                y += 42
            y += 6
        d.line([34, CARD_H - 62, CARD_W - 34, CARD_H - 62], fill=(0xE8, 0xE3, 0xD8), width=2)
        d.text((34, CARD_H - 48), note, font=f(F_T3, 20), fill=GREY)
        img.save(os.path.join(OUT, "card%d.png" % i))


if __name__ == "__main__":
    base()
    cards()
    print("ok", OUT)