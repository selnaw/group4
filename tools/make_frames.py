import os, re, glob
from PIL import Image, ImageDraw, ImageFont, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1600, 900
BG      = (251, 250, 247)
INK     = (31, 36, 33)
MUTED   = (112, 120, 116)
FAINT   = (168, 174, 170)
LINE    = (223, 220, 214)
ACCENT  = (74, 158, 142)
WARN    = (176, 96, 84)

CN   = "C:/Windows/Fonts/msyh.ttc"
CNB  = "C:/Windows/Fonts/msyhbd.ttc"
EN   = "C:/Windows/Fonts/segoeui.ttf"
MONO = "C:/Windows/Fonts/consola.ttf"

def cn(s):  return ImageFont.truetype(CN, s, index=0)
def cnb(s): return ImageFont.truetype(CNB, s, index=0)
def en(s):  return ImageFont.truetype(EN, s, index=0)
def mono(s): return ImageFont.truetype(MONO, s, index=0)

OUT = os.path.join(ROOT, "slides", "frames")
os.makedirs(OUT, exist_ok=True)
TOTAL = 8

_cache = {}

def fig(path, tol=12):
    if path in _cache:
        return _cache[path]
    im = Image.open(path).convert("RGB")
    bg = im.getpixel((1, 1))
    diff = ImageChops.difference(im, Image.new("RGB", im.size, bg)).convert("L")
    mask = diff.point(lambda v: 255 if v > tol else 0)
    bbox = mask.getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        pad = int(max(x1 - x0, y1 - y0) * 0.05)
        x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
        x1, y1 = min(im.size[0], x1 + pad), min(im.size[1], y1 + pad)
        im = im.crop((x0, y0, x1, y1))
        # 把接近原底色的像素刷成页面底色，贴上去无缝
        bg2 = im.getpixel((1, 1))
        diff2 = ImageChops.difference(im, Image.new("RGB", im.size, bg2)).convert("L")
        m2 = diff2.point(lambda v: 0 if v <= tol else 255)
        im = Image.composite(im, Image.new("RGB", im.size, BG), m2)
    _cache[path] = im
    return im

def page():
    img = Image.new("RGB", (W, H), BG)
    return img, ImageDraw.Draw(img)

def header(d):
    d.text((W - 96, 52), "EX1-Team 4  ·  CG Final Project", font=en(17), fill=FAINT, anchor="ra")
    d.line([(96, 92), (W - 96, 92)], fill=LINE, width=1)

def title(d, text, sub=None):
    d.text((96, 118), text, font=cnb(44), fill=INK)
    if sub:
        d.text((96, 184), sub, font=en(19), fill=MUTED)

def footer(d, idx, sub_cn, sub_en):
    d.line([(96, 752), (W - 96, 752)], fill=LINE, width=1)
    d.text((96, 772), sub_cn, font=cn(23), fill=INK)
    d.text((96, 812), sub_en, font=en(18), fill=MUTED)
    d.text((W - 96, 812), "%02d / %02d" % (idx, TOTAL), font=en(18), fill=FAINT, anchor="ra")

def paste(img, pil, bx, by, bw, bh):
    sw, sh = pil.size
    k = min(bw / sw, bh / sh)
    nw, nh = int(sw * k), int(sh * k)
    img.paste(pil.resize((nw, nh), Image.LANCZOS), (bx + (bw - nw) // 2, by + (bh - nh) // 2))

def figure(img, d, path, bx, by, bw, bh, cap_cn="", cap_en="", cap_size=21):
    paste(img, fig(path), bx, by, bw, bh)
    if cap_cn:
        d.text((bx, by + bh + 12), cap_cn, font=cnb(cap_size), fill=INK)
    if cap_en:
        d.text((bx, by + bh + 12 + cap_size + 8), cap_en, font=en(16), fill=MUTED)

def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for ch in text:
        t = cur + ch
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            if ch == " " or cur.endswith(" "):
                lines.append(cur.rstrip())
                cur = ch.lstrip()
            else:
                lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    return lines

def para(d, x, y, text, font, fill, maxw, lh):
    for ln in wrap(d, text, font, maxw):
        d.text((x, y), ln, font=font, fill=fill)
        y += lh
    return y

FIG = os.path.join(ROOT, "experiments", "figures")
f = lambda n: os.path.join(FIG, n)

# ---------------- P1 封面 ----------------
img, d = page()
header(d)
d.text((96, 172), "澳门科技大学  创新工程学院  ·  计算机图形学 Final Project", font=cn(20), fill=MUTED)
d.text((96, 262), "交互式卡通线稿查看器", font=cnb(66), fill=INK)
d.text((96, 356), "Interactive Cartoon Line-Art Viewer", font=en(30), fill=ACCENT)
d.line([(96, 418), (216, 418)], fill=ACCENT, width=3)
para(d, 96, 456, "选中一个零件，这个零件用细线完整画出来，其余零件只留强边并变淡，整机结构始终留在画面里。",
     cn(25), INK, 660, 42)
d.text((96, 572), "Highlight one part in full detail, dim the rest,", font=en(18), fill=MUTED)
d.text((96, 600), "and keep the assembly in view.", font=en(18), fill=MUTED)
d.text((96, 672), "EX1-Team 4  ·  五人小组  ·  2026 秋", font=cn(20), fill=MUTED)
paste(img, fig(f("desk_complex_front_compare_Drawer_Front.png")), 800, 200, 704, 452)
d.text((800, 676), "并排对照  ·  左统一阈值，右强调选中件", font=cn(18), fill=MUTED)
footer(d, 1, "一点即突出，其余淡化，上下文仍在", "Highlight one part, dim the rest, keep the context")
img.save(os.path.join(OUT, "p1.png"))

# ---------------- P2 问题 ----------------
img, d = page()
header(d)
title(d, "为什么需要它", "Two failed extremes in part-by-part explanation")
figure(img, d, f("desk_complex_front_uniform_Drawer_Front.png"), 96, 226, 596, 366,
       "统一阈值：每个零件都画满，没有主次", "All parts drawn equally, no focus")
figure(img, d, f("desk_complex_front_outline_Drawer_Front.png"), 872, 226, 596, 366,
       "只留外轮廓：结构干净但信息不足", "Silhouette only, assembly lost")
d.line([(768, 300), (768, 500)], fill=LINE, width=2)
d.polygon([(758, 382), (778, 382), (768, 404)], fill=ACCENT)
para(d, 96, 662, "讲装配和拆解时，线挤在一起就分不清哪根线属于哪个零件；只画一个零件，又看不见它装在哪、和谁接触。",
     cn(24), INK, 1408, 38)
footer(d, 2, "满线稿主次不分，单件图丢掉装配关系", "Full line art loses focus, single-part art loses assembly context")
img.save(os.path.join(OUT, "p2.png"))

# ---------------- P3 方案 ----------------
img, d = page()
header(d)
title(d, "做法：一个零件低阈值，其余高阈值", "One rule: threshold and opacity driven by the selection")
paste(img, fig(f("desk_complex_front_emphasis_Drawer_Front.png")), 400, 222, 800, 372)
cols = [
    ("选中零件", "低阈值 25°，细边完整画出，保留原色", "25° low threshold, original colour"),
    ("其余零件", "高阈值 76°，只留强边，不透明度 0.32", "76° high threshold, opacity 0.32"),
    ("整机上下文", "装配关系仍在画面里，没有丢位置", "Assembly stays visible, position kept"),
]
for i, (h1, c1, c2) in enumerate(cols):
    x = 96 + i * 484
    d.text((x, 620), h1, font=cnb(23), fill=ACCENT)
    para(d, x, 658, c1, cn(20), INK, 440, 32)
    d.text((x, 712), c2, font=en(15), fill=MUTED)
footer(d, 3, "选中件低阈值保留原色，其余件高阈值降低透明度", "Low threshold for the selected part, high threshold and lower opacity for the rest")
img.save(os.path.join(OUT, "p3.png"))

# ---------------- P4 三模型 ----------------
img, d = page()
header(d)
title(d, "三个模型，难度递进", "Three models: sharp edges, rounded edges, occluded mechanism")
models = [
    (f("desk_complex_side_emphasis_Leg_FR.png"), "书桌 · 20 零件 · 240 面", "Desk, sharp edges"),
    (f("appliance_complex_front_emphasis_Button_01.png"), "家电 · 7 零件 · 2132 面", "Appliance, all rounded"),
    (f("mechanical_complex_front_emphasis_Gear_Large.png"), "齿轮箱 · 9 零件 · 324 面", "Gearbox, shaft occluded"),
]
for i, (p, c1, c2) in enumerate(models):
    figure(img, d, p, 96 + i * 478, 222, 440, 286, c1, c2, cap_size=20)
para(d, 96, 614, "零件命名统一到 models/part_naming_table.csv，共 36 行，名称直接对应查看器左侧列表与参数表。",
     cn(22), INK, 1408, 36)
d.text((96, 668), "A single naming table drives the part list, the parameter table and the exported file names.", font=en(17), fill=MUTED)
footer(d, 4, "书桌 20 件，家电 7 件，齿轮箱 9 件", "20 parts for the desk, 7 for the appliance, 9 for the gearbox")
img.save(os.path.join(OUT, "p4.png"))

# ---------------- P5 四模式 ----------------
img, d = page()
header(d)
title(d, "同一个零件的四种看法", "Four display modes, one camera per comparison")
modes = [
    (f("desk_complex_front_outline_Drawer_Front.png"), "纯轮廓", "Outline only"),
    (f("desk_complex_front_uniform_Drawer_Front.png"), "统一特征边缘", "Uniform edges"),
    (f("desk_complex_front_emphasis_Drawer_Front.png"), "强调选中零件", "Selected part emphasised"),
    (f("desk_complex_front_compare_Drawer_Front.png"), "并排对照", "Left uniform, right emphasis"),
]
xs = [96, 426, 756, 1086]
ws = [290, 290, 290, 420]
for i, (p, c1, c2) in enumerate(modes):
    figure(img, d, p, xs[i], 244, ws[i], 234, c1, c2, cap_size=19)
para(d, 96, 582, "并排对照在一张画面里分左右两栏，共用同一台相机与同一取景，只切换阈值与材质，所以两边可以直接逐像素比较。",
     cn(22), INK, 1408, 36)
d.text((96, 662), "The compare mode splits the frame into two scissor regions driven by one camera, so the two sides are pixel-comparable.", font=en(16), fill=MUTED)
footer(d, 5, "轮廓、统一、强调、并排，四种看法同一台相机", "Outline, uniform, emphasis, compare: four views sharing one camera")
img.save(os.path.join(OUT, "p5.png"))

# ---------------- P6 交互与技术 ----------------
img, d = page()
header(d)
title(d, "交互与实现", "Interaction and rendering decisions")
crops = [("ui_top.png", (0, 94, 284, 470)), ("ui_bottom.png", (0, 420, 284, 882))]
for i, (name, bx) in enumerate(crops):
    src = Image.open(os.path.join(ROOT, "slides", name)).convert("RGB").crop(bx)
    k = min(310 / src.size[0], 500 / src.size[1])
    nw, nh = int(src.size[0] * k), int(src.size[1] * k)
    img.paste(src.resize((nw, nh), Image.LANCZOS), (96 + i * 334, 228))
d.line([(776, 228), (776, 730)], fill=LINE, width=1)
points = [
    ("列表与拾取双向联动", "点列表高亮模型，点模型高亮列表，射线命中即切换"),
    ("阈值滑块即时重建", "拖动后边线当场重算，不重载模型，不改材质缓存"),
    ("三类边独立开关", "外轮廓、折痕、边界各一套线宽与不透明度"),
    ("遮挡与按需重绘", "实体写深度线条参与测深；静止 2 秒重绘 330 次降到 0，约 165 FPS"),
]
y = 216
for h1, c1 in points:
    d.text((806, y), h1, font=cnb(23), fill=ACCENT)
    y = para(d, 806, y + 40, c1, cn(20), INK, 690, 32) + 26
footer(d, 6, "列表与点选联动，阈值即时重建，按需重绘约 165 FPS", "Linked list and picking, live edge rebuild, about 165 FPS with on-demand redraw")
img.save(os.path.join(OUT, "p6.png"))

# ---------------- P7 批量导出 ----------------
img, d = page()
header(d)
title(d, "批量导出：36 张图与一份参数表", "Batch export: 36 images plus a machine-readable parameter table")
order_m = {"desk_complex": 0, "appliance_complex": 1, "mechanical_complex": 2}
order_v = {"front": 0, "side": 1, "top": 2}
order_o = {"outline": 0, "uniform": 1, "emphasis": 2, "compare": 3}
pat = re.compile(r"(desk_complex|appliance_complex|mechanical_complex)_(front|side|top)_(outline|uniform|emphasis|compare)")
files = [p for p in glob.glob(os.path.join(FIG, "*.png")) if pat.search(os.path.basename(p))]
files.sort(key=lambda p: tuple([order_m[pat.search(os.path.basename(p)).group(1)],
                                order_v[pat.search(os.path.basename(p)).group(2)],
                                order_o[pat.search(os.path.basename(p)).group(3)]]))
cw, ch, gap = 96, 56, 6
for i, p in enumerate(files[:36]):
    r, c = divmod(i, 6)
    paste(img, fig(p), 96 + c * (cw + gap), 226 + r * (ch + gap), cw, ch)
d.text((96, 620), "3 模型 × 3 视角 × 4 模式 = 36 张", font=cnb(23), fill=INK)
d.text((96, 658), "每张 1600 × 1000，一键出图约 40 秒", font=cn(18), fill=MUTED)
tx = 800
d.text((tx, 200), "params.csv 每行一张图", font=cnb(22), fill=ACCENT)
for i, ln in enumerate(["imageId, model, view, mode, selectedPart,",
                        "cameraPos, cameraTarget, lowAngle,",
                        "highAngle, lineOpacity, width, height"]):
    d.text((tx, 242 + i * 25), ln, font=mono(15), fill=MUTED)
para(d, tx, 330, "相机位置、目标点、两档阈值、线不透明度与画幅全部写进表里，别人拿这张表可以精确重算出任何一张图。",
     cn(20), INK, 700, 32)
para(d, tx, 428, "imageId 与指标表的键是同一个字符串，两边直接按它连表。", cn(20), INK, 700, 32)
d.text((tx, 500), "命名格式 模型_视角_模式_选中件", font=cn(20), fill=INK)
d.text((tx, 540), "desk_complex_front_outline_Drawer_Front.png", font=mono(15), fill=MUTED)
d.text((tx, 600), "Reproducible by construction, not by re-deriving settings.", font=en(16), fill=MUTED)
footer(d, 7, "3 模型 × 3 视角 × 4 模式，36 张图附参数表", "3 models, 3 views, 4 modes: 36 images with a parameter table")
img.save(os.path.join(OUT, "p7.png"))

# ---------------- P8 定位与边界 ----------------
img, d = page()
header(d)
title(d, "定位与边界", "Scope statement, verified items and what is still missing")
d.text((96, 230), "评分档位", font=cnb(22), fill=ACCENT)
para(d, 96, 268, "2.5 星档：把已有的边缘检测、阈值调节、透明度控制组合起来，解决分步零件讲解这一个具体场景。",
     cn(21), INK, 640, 34)
d.text((96, 362), "唯一新增的规则", font=cnb(22), fill=ACCENT)
para(d, 96, 400, "按选中零件调阈值与透明度。不宣称提出新算法，不宣称改进 NPR。",
     cn(21), INK, 640, 34)
d.text((96, 486), "已验证", font=cnb(22), fill=ACCENT)
for i, t in enumerate(["三模型加载与 36 零件列表", "四模式切换与并排对齐",
                       "内部线遮挡与性能验收", "36 张批量导出与参数表"]):
    d.text((96 + (i % 2) * 330, 526 + (i // 2) * 36), "· " + t, font=cn(19), fill=INK)
d.text((96, 618), "待完成", font=cnb(22), fill=WARN)
d.text((96, 656), "指标表、被试实验、报告与 slides", font=cn(20), fill=INK)
figure(img, d, f("mechanical_complex_top_emphasis_Shaft_Main.png"), 800, 206, 700, 414, "斜俯视下选中主轴件", "Shaft emphasised from a tilted top view", cap_size=20)
footer(d, 8, "2.5 星档，组合已有技术，不宣称新算法", "2.5-star scope: combining existing techniques, no new-algorithm claim")
img.save(os.path.join(OUT, "p8.png"))

print("frames done")
for p in sorted(glob.glob(os.path.join(OUT, "*.png"))):
    print(os.path.basename(p), Image.open(p).size, len(files), "figs")