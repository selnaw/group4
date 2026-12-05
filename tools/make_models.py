# -*- coding: utf-8 -*-
"""
生成两个可用于 CG Final Project 的 OBJ 模型（Y 轴向上，Three.js / Blender 均可导入）。
- furniture.obj  尖角家具：桌面 + 四条腿 + 两根横撑 + 一个标签牌，共 8 个独立零件
- appliance.obj  圆角家电：椭球机身 + 顶部盖钮 + 侧面旋钮 + 底座，共 4 个独立零件

每个零件以 `o <名称>` 开头，名称只使用英文和下划线，方便在 Three.js 中按 name 匹配。
用法：python tools/make_models.py
"""
import math
import os

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


class ObjBuilder:
    def __init__(self, axis="Y"):
        self.chunks = []
        self.vcount = 0
        # axis="Y" 输出 Y 轴向上，给 Three.js 等 Web 渲染使用
        # axis="Z" 输出 Z 轴向上，给 Blender 直接导入使用，导入后不需要手动转旋转
        self.axis = axis

    def add_part(self, name, verts, faces):
        """verts: [(x,y,z), ...]  faces: [[i,j,k(,l), ...] 局部 0 基索引]"""
        lines = ["o %s" % name]
        for v in verts:
            x, y, z = v
            if self.axis == "Z":
                x, y, z = x, -z, y
            lines.append("v %.6f %.6f %.6f" % (x, y, z))
        for f in faces:
            idx = [str(i + 1 + self.vcount) for i in f]
            lines.append("f " + " ".join(idx))
        self.chunks.append("\n".join(lines))
        self.vcount += len(verts)

    def add_box(self, name, center, size):
        cx, cy, cz = center
        hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
        v = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz + hz), (cx - hx, cy - hy, cz + hz),
            (cx - hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        f = [
            [0, 3, 2, 1], [4, 5, 6, 7],
            [3, 2, 6, 7], [0, 1, 5, 4],
            [0, 3, 7, 4], [1, 2, 6, 5],
        ]
        self.add_part(name, v, f)

    def add_cylinder(self, name, center, radius, height, segments=32, axis="Y", top_r=None):
        top_r = radius if top_r is None else top_r
        cx, cy, cz = center
        v, f = [], []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            c, s = math.cos(a), math.sin(a)
            if axis == "Y":
                v.append((cx + radius * c, cy, cz + radius * s))
                v.append((cx + top_r * c, cy + height, cz + top_r * s))
            else:  # X 轴朝外
                v.append((cx, cy + radius * c, cz + radius * s))
                v.append((cx + height, cy + top_r * c, cz + top_r * s))
        base_c = len(v)
        if axis == "Y":
            v.append((cx, cy, cz))
            v.append((cx, cy + height, cz))
        else:
            v.append((cx, cy, cz))
            v.append((cx + height, cy, cz))

        for k in range(segments):
            k2 = (k + 1) % segments
            f.append([2 * k, 2 * k2, 2 * k2 + 1, 2 * k + 1])
            f.append([base_c, 2 * k2, 2 * k])
            f.append([base_c + 1, 2 * k + 1, 2 * k2 + 1])
        self.add_part(name, v, f)

    def add_sphere(self, name, center, radii, segments=32, rings=20, groove=None):
        """groove=(起始角度, 结束角度, 内凹比例)，用于在家电表面制造一圈分模线凹槽。"""
        cx, cy, cz = center
        rx, ry, rz = radii
        v, f = [], []
        # 从北极到南极，rings 段
        for r in range(rings + 1):
            phi = math.pi * r / rings
            k = 1.0
            if groove is not None:
                g0, g1, depth = groove
                if g0 <= math.degrees(phi) <= g1:
                    k = 1.0 - depth
            for s in range(segments):
                theta = 2.0 * math.pi * s / segments
                x = cx + k * rx * math.sin(phi) * math.cos(theta)
                y = cy + k * ry * math.cos(phi)
                z = cz + k * rz * math.sin(phi) * math.sin(theta)
                v.append((x, y, z))
        for r in range(rings):
            for s in range(segments):
                s2 = (s + 1) % segments
                a = r * segments + s
                b = r * segments + s2
                c = (r + 1) * segments + s2
                d = (r + 1) * segments + s
                if r == 0:
                    f.append([a, c, d])
                elif r == rings - 1:
                    f.append([a, b, c])
                else:
                    f.append([a, b, c, d])
        self.add_part(name, v, f)

    def write(self, path):
        header = "# EX1-Team4 CG Final Project generated model\n"
        text = header + "\n".join(self.chunks) + "\n"
        with open(path, "w", encoding="utf-8") as fp:
            fp.write(text)


def build_furniture(suffix="", axis="Y"):
    b = ObjBuilder(axis=axis)
    # 桌面
    b.add_box("TableTop", (0.0, 0.72, 0.0), (0.90, 0.05, 0.55))
    # 四条腿
    b.add_box("Leg_FR", (0.40, 0.36, 0.22), (0.06, 0.72, 0.06))
    b.add_box("Leg_FL", (-0.40, 0.36, 0.22), (0.06, 0.72, 0.06))
    b.add_box("Leg_BR", (0.40, 0.36, -0.22), (0.06, 0.72, 0.06))
    b.add_box("Leg_BL", (-0.40, 0.36, -0.22), (0.06, 0.72, 0.06))
    # 后侧与内侧横撑
    b.add_box("Bracket_01", (0.0, 0.25, -0.22), (0.80, 0.04, 0.04))
    b.add_box("Bracket_02", (0.0, 0.25, 0.22), (0.80, 0.04, 0.04))
    # 桌面上的标签牌
    b.add_box("Label_01", (0.30, 0.755, 0.24), (0.12, 0.02, 0.08))
    b.write(os.path.join(OUT_DIR, "furniture%s.obj" % suffix))


def build_appliance(suffix="", axis="Y"):
    b = ObjBuilder(axis=axis)
    # 椭球机身，带一圈分模线凹槽（约 62 到 76 度之间内凹）
    b.add_sphere("Body", (0.0, 0.22, 0.0), (0.30, 0.22, 0.30), segments=48, rings=32,
                 groove=(62.0, 76.0, 0.045))
    # 顶部盖钮
    b.add_sphere("Lid_01", (0.0, 0.445, 0.0), (0.10, 0.07, 0.10), segments=24, rings=14)
    # 侧面旋钮，沿 X 轴朝外
    b.add_cylinder("Knob_01", (0.295, 0.22, 0.0), 0.07, 0.06, segments=24, axis="X", top_r=0.055)
    # 底座
    b.add_cylinder("Base_01", (0.0, 0.0, 0.0), 0.26, 0.04, segments=32, axis="Y")
    b.write(os.path.join(OUT_DIR, "appliance%s.obj" % suffix))


def build_mtl():
    path = os.path.join(OUT_DIR, "geometry.mtl")
    with open(path, "w", encoding="utf-8") as fp:
        fp.write("")


if __name__ == "__main__":
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    # Web 版本，Y 轴向上
    build_furniture("", "Y")
    build_appliance("", "Y")
    # Blender 版本，Z 轴向上，导入后不会出现零件被旋转 90 度的问题
    build_furniture("_zup", "Z")
    build_appliance("_zup", "Z")
    for name in ("furniture.obj", "appliance.obj"):
        p = os.path.join(OUT_DIR, name)
        size = os.path.getsize(p)
        print("%s  %.1f KB" % (name, size / 1024.0))
