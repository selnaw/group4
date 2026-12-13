# -*- coding: utf-8 -*-
"""Generate the English layout background and six caption cards for the demo video.

Output:
  _tmp_record/en/bg.png        full layout, left area left empty for the recording
  _tmp_record/en/card1..6.png  transparent caption cards (724x320)
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_tmp_record", "en")
os.makedirs(OUT, exist_ok=True)

W, H = 1600, 900
PAPER = (0xF7, 0xF4, 0xEE)
INK = (0x2B, 0x2B, 0x2B)
GREY = (0x8A, 0x86, 0x7E)
ACCENT = (0x7C, 0x6F, 0xD6)
LINE = (0xDE, 0xD8, 0xCC)

F_BOLD = "C:/Windows/Fonts/segoeuib.ttf"
F_REG = "C:/Windows/Fonts/segoeui.ttf"
F_LIGHT = "C:/Windows/Fonts/segoeuil.ttf"


def f(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, font, max_w):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) > max_w and cur:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def base():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 812, H], fill=(0xEF, 0xEB, 0xE3))
    d.line([812, 0, 812, H], fill=LINE, width=2)

    d.text((844, 60), "Cartoon Line Viewer", font=f(F_BOLD, 40), fill=INK)
    d.text((846, 118), "EX1-Team 4   Computer Graphics, Final Project", font=f(F_REG, 20), fill=GREY)
    d.text((846, 154), "All footage recorded live in the browser", font=f(F_LIGHT, 18), fill=GREY)

    d.line([844, 690, 1564, 690], fill=LINE, width=2)
    d.text((844, 706), "What is inside", font=f(F_BOLD, 24), fill=INK)
    items = [
        ("Models", "3 assemblies, 36 parts, all boxes"),
        ("Modes", "outline, uniform, emphasis, split compare"),
        ("Interaction", "select, pull, focus, explode, auto spin"),
        ("Rebuild", "front + side + top views to 3D"),
    ]
    y = 750
    for k, v in items:
        d.text((844, y), k, font=f(F_BOLD, 20), fill=(0x4A, 0x46, 0x40))
        d.text((964, y), v, font=f(F_REG, 20), fill=(0x5A, 0x56, 0x50))
        y += 36
    img.save(os.path.join(OUT, "bg.png"))


CARD_W, CARD_H = 724, 320

CARDS = [
    ("01", "Model and parts", [
        "A desk assembled from 20 separate boxes.",
        "The list on the left is the assembly tree.",
    ], "Click any part in the list or on the model."),
    ("02", "Four ways to draw", [
        "Outline keeps only the outer silhouette.",
        "Uniform edges draw every feature edge.",
        "Emphasis lowers the threshold on the selected part.",
    ], "Split compare shows two of them side by side."),
    ("03", "Select and pull", [
        "Click a part to select it, then drag it out.",
        "It always leaves along the direction it was assembled.",
    ], "Pull direction runs from the model centre through the part."),
    ("04", "Explode view", [
        "Parts fly out one after another, outside in.",
        "The camera pulls back 30% so nothing leaves the frame.",
    ], "About 2 seconds for the 20 part desk."),
    ("05", "Split compare", [
        "Two cameras share one canvas and stay in sync.",
        "Left is uniform edges, right emphasises the selection.",
    ], "Rotate once, read two line styles at the same angle."),
    ("06", "Rebuild from three views", [
        "Front, side and top silhouettes intersect voxel by voxel.",
        "Voxels are grouped into parts by colour, flat faces merged.",
    ], "This chair came out as 6 parts and 36 faces in 0.3 s."),
]


def cards():
    for i, (idx, title, body, note) in enumerate(CARDS, start=1):
        img = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, CARD_W - 1, CARD_H - 1], radius=18,
                            fill=(255, 255, 255, 236), outline=LINE, width=2)
        d.rounded_rectangle([30, 28, 98, 74], radius=10, fill=ACCENT)
        d.text((44, 34), idx, font=f(F_BOLD, 24), fill=(255, 255, 255))
        d.text((118, 30), title, font=f(F_BOLD, 28), fill=INK)
        y = 112
        for line in body:
            for l in wrap(d, line, f(F_REG, 21), CARD_W - 68):
                d.text((34, y), l, font=f(F_REG, 21), fill=(0x3A, 0x36, 0x30))
                y += 36
            y += 8
        d.line([34, CARD_H - 58, CARD_W - 34, CARD_H - 58], fill=(0xE8, 0xE3, 0xD8), width=2)
        d.text((34, CARD_H - 46), note, font=f(F_LIGHT, 19), fill=GREY)
        img.save(os.path.join(OUT, "card%d.png" % i))


if __name__ == "__main__":
    base()
    cards()
    print("ok", OUT)