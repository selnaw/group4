# -*- coding: utf-8 -*-
"""
D 模块 · 阈值标定与相机取景分析。

不依赖 Blender/浏览器，直接解析 GLB，按查看器 core/edgeClassify.js 同款逻辑
复算共享边与折痕（minDot <= cos(角度)），输出：

1. 每个模型的包围盒中心 / 最大尺寸（用于冻结相机位置）。
2. 每个模型共享边折痕角度的分布，以及在一组阈值下的折痕段数。
3. 每个零件的节点名、三角面数（与 part_naming_table.csv 核对）。

用法：python tools/calibrate_thresholds.py
"""
import json
import os
import struct
import sys
from math import acos, cos, degrees, pi

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(PROJECT, "models")

GLB_MAGIC = 0x46546C67
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942

COMPONENT_SIZES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
TYPE_COUNTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def load_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    assert magic == GLB_MAGIC, f"not a GLB: {path}"
    off = 12
    json_bytes = None
    bin_bytes = None
    while off < len(data):
        chunk_len, chunk_type = struct.unpack_from("<II", data, off)
        off += 8
        body = data[off:off + chunk_len]
        off += chunk_len
        if chunk_type == CHUNK_JSON:
            json_bytes = body
        elif chunk_type == CHUNK_BIN:
            bin_bytes = body
    assert json_bytes is not None, "no JSON chunk"
    return json.loads(json_bytes.decode("utf-8")), bin_bytes


def read_accessor(gltf, blob, idx):
    acc = gltf["accessors"][idx]
    view = gltf["bufferViews"][acc["bufferView"]]
    base = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    comp = acc["componentType"]
    n = TYPE_COUNTS[acc["type"]]
    size = COMPONENT_SIZES[comp]
    stride = view.get("byteStride", size * n)
    count = acc["count"]
    out = []
    for i in range(count):
        start = base + i * stride
        raw = blob[start:start + size * n]
        if comp == 5126:  # FLOAT
            vals = struct.unpack_from("<" + "f" * n, raw, 0)
        elif comp == 5123:  # USHORT
            vals = struct.unpack_from("<" + "H" * n, raw, 0)
        elif comp == 5125:  # UINT
            vals = struct.unpack_from("<" + "I" * n, raw, 0)
        elif comp == 5121:  # UBYTE
            vals = struct.unpack_from("<" + "B" * n, raw, 0)
        elif comp == 5122:  # SHORT
            vals = struct.unpack_from("<" + "h" * n, raw, 0)
        else:
            raise ValueError(f"unsupported componentType {comp}")
        out.append(vals)
    return out


def analyze(gltf, blob, mesh):
    prim = mesh["primitives"][0]
    pos_idx = prim["attributes"]["POSITION"]
    positions = read_accessor(gltf, blob, pos_idx)
    indices = []
    if "indices" in prim:
        indices = [v[0] for v in read_accessor(gltf, blob, prim["indices"])]
    else:
        indices = list(range(len(positions)))

    # 顶点位置键，用于在法线/UV 接缝处合并共点（与 edgeClassify.js 一致）
    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    def cross(a, b):
        return (a[1] * b[2] - a[2] * b[1],
                a[2] * b[0] - a[0] * b[2],
                a[0] * b[1] - a[1] * b[0])

    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    def norm(a):
        return (a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) ** 0.5

    # 包围盒
    xs = [p[0] for p in positions]; ys = [p[1] for p in positions]; zs = [p[2] for p in positions]
    lo = (min(xs), min(ys), min(zs))
    hi = (max(xs), max(ys), max(zs))
    size = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
    maxdim = max(size) or 1.0
    tol = maxdim * 1e-6

    keys = [(round((p[0] - lo[0]) / tol), round((p[1] - lo[1]) / tol),
             round((p[2] - lo[2]) / tol)) for p in positions]

    edges = {}
    for t in range(0, len(indices) - 2, 3):
        a, b, c = indices[t], indices[t + 1], indices[t + 2]
        if keys[a] == keys[b] or keys[a] == keys[c] or keys[b] == keys[c]:
            continue
        u = sub(positions[b], positions[a])
        v = sub(positions[c], positions[a])
        n = cross(u, v)
        ln = norm(n)
        if ln == 0:
            continue
        n = (n[0] / ln, n[1] / ln, n[2] / ln)
        for frm, to in ((a, b), (b, c), (c, a)):
            kf, kt = keys[frm], keys[to]
            key = (kf, kt) if kf < kt else (kt, kf)
            e = edges.setdefault(key, {"normals": [], "minDot": 1.0})
            for adj in e["normals"]:
                d = dot(n, adj)
                if d < e["minDot"]:
                    e["minDot"] = d
            e["normals"].append(n)

    shared = [e for e in edges.values() if len(e["normals"]) > 1]
    boundary = sum(1 for e in edges.values() if len(e["normals"]) == 1)

    # 折痕角（度）分布
    angles = [degrees(acos(max(-1.0, min(1.0, e["minDot"])))) for e in shared]
    return {
        "lo": lo, "hi": hi, "center": ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2),
        "maxdim": maxdim, "shared": len(shared), "boundary": boundary,
        "angles": angles, "triangles": len(indices) // 3,
    }


def crease_count(angles, deg):
    th = cos(deg * pi / 180.0)
    return sum(1 for a in angles if cos(a * pi / 180.0) <= th + 1e-10)


def main():
    THRESHOLDS = [5, 10, 15, 18, 20, 22, 25, 30, 40, 50, 60, 76, 90]
    for fname in ("desk_complex.glb", "appliance_complex.glb", "mechanical_complex.glb"):
        path = os.path.join(MODELS, fname)
        if not os.path.exists(path):
            print("MISSING:", fname)
            continue
        gltf, blob = load_glb(path)
        # 节点名 -> mesh 索引
        node_mesh = {n.get("mesh"): n.get("name") for n in gltf.get("nodes", []) if "mesh" in n}
        node_trans = {n.get("name"): n.get("translation", [0, 0, 0]) for n in gltf.get("nodes", []) if "mesh" in n}
        print("=" * 70)
        print("MODEL:", fname)
        totals = {"triangles": 0, "shared": 0, "boundary": 0, "angles": []}
        per_part = []
        for mi, mesh in enumerate(gltf.get("meshes", [])):
            res = analyze(gltf, blob, mesh)
            name = node_mesh.get(mi, f"mesh_{mi}")
            t = node_trans.get(name, [0, 0, 0])
            res["world_lo"] = tuple(res["lo"][i] + t[i] for i in range(3))
            res["world_hi"] = tuple(res["hi"][i] + t[i] for i in range(3))
            per_part.append((name, res))
            totals["triangles"] += res["triangles"]
            totals["shared"] += res["shared"]
            totals["boundary"] += res["boundary"]
            totals["angles"] += res["angles"]
        # 全模型包围盒（跨零件，含节点平移后的世界坐标）
        all_lo = [min(r["world_lo"][i] for _, r in per_part) for i in range(3)]
        all_hi = [max(r["world_hi"][i] for _, r in per_part) for i in range(3)]
        center = tuple((all_lo[i] + all_hi[i]) / 2 for i in range(3))
        maxdim = max(all_hi[i] - all_lo[i] for i in range(3))
        print(f"  bbox center: ({center[0]:.3f}, {center[1]:.3f}, {center[2]:.3f})  maxdim: {maxdim:.3f}")
        print(f"  triangles: {totals['triangles']}  shared_edges: {totals['shared']}  boundary: {totals['boundary']}")
        print("  crease segments at thresholds (degrees -> count):")
        row = []
        for t in THRESHOLDS:
            row.append(f"{t}deg:{crease_count(totals['angles'], t)}")
        print("   " + "  ".join(row))
        # 角度分布概要：分桶计数
        buckets = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 90), (90, 180)]
        dist = []
        for lo_, hi_ in buckets:
            c = sum(1 for a in totals["angles"] if lo_ <= a < hi_)
            dist.append(f"[{lo_},{hi_}):{c}")
        print("  angle histogram: " + "  ".join(dist))
        print("  per-part (name, triangles, shared, boundary):")
        for name, r in sorted(per_part):
            print(f"     {name}: tris={r['triangles']} shared={r['shared']} boundary={r['boundary']}")


if __name__ == "__main__":
    main()
