# -*- coding: utf-8 -*-
"""English demo layout for the current build: background + eight caption cards.

Output: _tmp_record/enf/bg.png, card1..8.png
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_tmp_record", "enf")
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

    d.text((844, 56), "Cartoon Line Viewer", font=f(F_BOLD, 40), fill=INK)
    d.text((846, 114), "EX1-Team 4   Computer Graphics, Final Project", font=f(F_REG, 20), fill=GREY)
    d.text((846, 150), "Recorded live in the browser", font=f(F_LIGHT, 18), fill=GREY)

    d.line([844, 690, 1564, 690], fill=LINE, width=2)
    d.text((844, 704), "What is inside", font=f(F_BOLD, 24), fill=INK)
    items = [
        ("Models", "3 assemblies, 36 parts"),
        ("Modes", "outline, uniform, emphasis, split"),
        ("Interaction", "select, pull, focus, explode"),
        ("Rebuild", "front + side + top to 3D"),
    ]
    y = 748
    for k, v in items:
        d.text((844, y), k, font=f(F_BOLD, 19), fill=(0x4A, 0x46, 0x40))
        d.text((972, y), v, font=f(F_REG, 19), fill=(0x5A, 0x56, 0x50))
        y += 34
    img.save(os.path.join(OUT, "bg.png"))


CARD_W, CARD_H = 724, 320

CARDS = [
    ("01", "Where it starts", [
        "A desk assembled from twenty separate boxes.",
        "The list on the left is the assembly tree.",
    ], "Twenty parts, two hundred forty triangles."),
    ("02", "Lines, not shading", [
        "Shading is dropped. Only the edges survive.",
        "Not every edge though. Just the ones you can read.",
    ], "Silhouette, feature edges, occlusion boundaries."),
    ("03", "Four ways to draw", [
        "Outline keeps the silhouette. Uniform draws every feature edge.",
        "Emphasis drops the threshold on your selection.",
    ], "Split view puts two of them side by side."),
    ("04", "The one rule we added", [
        "Select a part and its threshold drops, so more of its edges survive.",
        "Everything else fades back and goes faint.",
    ], "No new algorithm. A threshold per part."),
    ("05", "Pull along the axis", [
        "A part leaves in the direction it was assembled on.",
        "Not straight up, so it comes apart the way it went together.",
    ], "Drag it, or use the button."),
    ("06", "Explode", [
        "Every part moves outward at once, outside in.",
        "About two seconds for the whole desk.",
    ], "Camera pulls back so nothing leaves the frame."),
    ("07", "Three views to 3D", [
        "Front, side and top silhouettes, intersected voxel by voxel.",
        "You get the real shape instead of a flat cutout.",
    ], "Visual hull. It cannot produce concave shapes."),
    ("08", "Voxels to parts", [
        "Sorted into parts by colour, split where they do not touch.",
        "Flat faces merged, so the mesh stays small.",
    ], "Chair: six parts, thirty six faces, 0.31 s."),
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