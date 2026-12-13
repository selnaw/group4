# -*- coding: utf-8 -*-
"""用 edge-tts 的神经网络语音重新生成 6 段旁白（比 Windows SAPI 自然）。"""
import asyncio
import os
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_tmp_record", "voice_e")
VOICE = "zh-CN-XiaoxiaoNeural"
RATE = "-4%"


def load_lines():
    p = os.path.join(ROOT, "tools", "tts_lines.txt")
    with open(p, encoding="utf-8") as f:
        return [x.strip() for x in f if x.strip()]


async def one(idx, text):
    path = os.path.join(OUT, "v%d.mp3" % idx)
    last = None
    for attempt in range(3):
        try:
            c = edge_tts.Communicate(text, VOICE, rate=RATE)
            await c.save(path)
            if os.path.getsize(path) > 2000:
                print("v%d ok %d bytes" % (idx, os.path.getsize(path)))
                return True
        except Exception as e:  # noqa: BLE001
            last = e
            await asyncio.sleep(2)
    print("v%d FAILED %s" % (idx, last))
    return False


async def main():
    os.makedirs(OUT, exist_ok=True)
    lines = load_lines()
    ok = True
    for i, line in enumerate(lines, start=1):
        ok = await one(i, line) and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    asyncio.run(main())