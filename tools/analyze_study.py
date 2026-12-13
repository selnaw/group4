"""校验每人 9 条首点数据，按参加者配对比较三种模式。"""
import argparse
import csv
import itertools
import math
import re
from functools import lru_cache
from pathlib import Path
from statistics import mean, median

from PIL import Image

FIGURES = Path(__file__).resolve().parents[1] / "experiments/figures"
MODES = ("outline", "uniform", "emphasis")
MODELS = ("desk_complex", "appliance_complex", "mechanical_complex")
VIEWS = ("front", "side", "top")
FIELDS = "participant trial imageId mode x y clickAccuracy clickTimeMs".split()


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


@lru_cache(maxsize=9)
def mask(model, view, part):
    with Image.open(FIGURES / "masks" / f"{model}_{view}_full_{part}.png") as image:
        return image.convert("1")


def validate(rows, params):
    if len(rows) != 9 or any(list(row) != FIELDS for row in rows):
        raise ValueError("每份文件必须包含完整的 9 题和原始表头")
    pid = rows[0]["participant"]
    if not re.fullmatch(r"P[0-9]{3}", pid) or pid == "P000":
        raise ValueError("编号须为 P001 至 P999")
    seen = set()
    for i, row in enumerate(rows, 1):
        if row["participant"] != pid or row["trial"] != str(i):
            raise ValueError("编号不统一或题号不连续")
        info = params.get(row["imageId"])
        if not info:
            raise ValueError(f"第 {i} 题图片未归档")
        model, view = info["model"], info["view"]
        group = MODELS.index(model) + VIEWS.index(view) + int(pid[1:]) - 1
        if (model, view) in seen or info["mode"] != MODES[group % 3] or row["mode"] != info["mode"]:
            raise ValueError(f"第 {i} 题重复或模式不符合分配规则")
        seen.add((model, view))
        x, y, ms = (int(row[k]) for k in ("x", "y", "clickTimeMs"))
        if not (0 <= x < 1600 and 0 <= y < 1000 and ms > 0):
            raise ValueError(f"第 {i} 题坐标或耗时异常")
        hit = int(bool(mask(model, view, info["selectedPart"]).getpixel((x, y))))
        if row["clickAccuracy"] != str(hit):
            raise ValueError(f"第 {i} 题坐标与遮罩判分不一致")
    return pid


def sign_test(diffs):
    # 双侧精确符号检验，剔除平局。零假设下非平局的两个方向等概率。
    plus = sum(x > 0 for x in diffs)
    minus = sum(x < 0 for x in diffs)
    n = plus + minus
    tail = sum(math.comb(n, k) for k in range(min(plus, minus) + 1))
    return n, min(1.0, 2 * tail / (2 ** n))


def summarize(people):
    per_person, summary, tests = [], [], []
    for mode in MODES:
        by_mode = []
        for pid, rows in people.items():
            trials = [r for r in rows if r["mode"] == mode]
            result = dict(participant=pid, mode=mode,
                          accuracy=mean(int(r["clickAccuracy"]) for r in trials),
                          medianMs=median(int(r["clickTimeMs"]) for r in trials))
            per_person.append(result)
            by_mode.append(result)
        summary.append(dict(mode=mode, participants=len(people), trials=len(by_mode) * 3,
                            accuracy=round(mean(r["accuracy"] for r in by_mode), 6),
                            medianMs=median(r["medianMs"] for r in by_mode)))
    for field, (a, b) in itertools.product(("accuracy", "medianMs"), itertools.combinations(MODES, 2)):
        values = {(r["participant"], r["mode"]): r[field] for r in per_person}
        diffs = [values[pid, b] - values[pid, a] for pid in people]
        count, p = sign_test(diffs)
        tests.append(dict(metric=field, first=a, second=b, pairedN=len(people), nonTies=count,
                          medianSecondMinusFirst=round(median(diffs), 6), p=p))
    adjusted = 0
    for i, row in enumerate(sorted(tests, key=lambda r: r["p"])):
        adjusted = max(adjusted, min(1.0, (len(tests) - i) * row["p"]))
        row["pHolm"] = adjusted
        row["significant05"] = int(adjusted <= 0.05) if len(people) >= 12 and row["nonTies"] else None
    return per_person, summary, tests


def analyze(folder, out):
    params = {r["imageId"]: r for r in read(FIGURES / "params.csv")}
    people = {}
    for path in sorted(folder.glob("*.csv")):
        try:
            rows = read(path)
            pid = validate(rows, params)
            if pid in people:
                raise ValueError("重复的匿名编号 " + pid)
            people[pid] = rows
        except (ValueError, TypeError, KeyError) as error:
            raise ValueError(f"{path.name} — {error}") from error
    if not people:
        raise ValueError("未找到 CSV，请指定仅包含原始记录的目录")
    if folder.resolve() == out.resolve():
        raise ValueError("统计结果与原始记录须放在不同目录")
    per_person, summary, tests = summarize(people)
    out.mkdir(exist_ok=True, parents=True)
    write(out / "trials.csv", [r for rows in people.values() for r in rows])
    write(out / "participants.csv", per_person)
    write(out / "summary.csv", summary)
    write(out / "paired.csv", tests)
    groups = [sum((int(pid[1:]) - 1) % 3 == k for pid in people) for k in range(3)]
    print(f"已核对 {len(people)} 人、{9 * len(people)} 题，三组人数 {groups}")
    if len(people) < 12:
        print("不足 12 人，仅作试运行，不判定显著性。")
    if len(set(groups)) != 1:
        print("组间人数不平衡，请检查编号和缺失数据。")
    for row in summary:
        print(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, default=Path("experiments/private/results"))
    args = parser.parse_args()
    try:
        analyze(args.folder, args.out)
    except (ValueError, OSError) as error:
        parser.error(str(error))
