# -*- coding: utf-8 -*-
"""Generate the English narration for the demo video, female voice.

Written as speech, not as a script. Short sentences, contractions where a
person would use them, no list connectives, numbers only where they matter.
"""
import asyncio
import os
import edge_tts

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_tmp_record", "enf", "voice")
os.makedirs(OUT, exist_ok=True)

# Ava 是对话式的女声，比 Aria 少一点播音腔
VOICE = "en-US-AvaNeural"

LINES = [
    "This is our final project for computer graphics. A viewer that draws a 3D model like a cartoon.",
    "The idea is simple. A normal render shows everything at once, and that's too much if you're trying to explain how something is built. So we drop the shading and keep only the lines.",
    "Four ways to draw it. Outline keeps just the silhouette. Uniform edges draws every feature edge. Emphasis lowers the threshold on whatever you picked. And the split view puts two of them side by side, same angle.",
    "Here's the one rule we added. Select a part, and its threshold drops, so you see more of its edges. Everything else fades back. That's it. That's the whole idea.",
    "You can pull a part out, too. It leaves along the direction it was assembled on, not straight up. So it comes apart the way it actually went together.",
    "Explode does all of them at once, outside in, about two seconds. The camera pulls back so nothing leaves the frame.",
    "One more thing, and we added this late. Give it three views. Front, side, and top. It lines them up and intersects them voxel by voxel, so you get the real shape instead of a flat cutout.",
    "Then it sorts the voxels into parts by colour, and merges the flat faces. This chair came out as six parts, thirty six faces, in about a third of a second.",
]


async def main():
    for i, text in enumerate(LINES, 1):
        path = os.path.join(OUT, "v%d.mp3" % i)
        c = edge_tts.Communicate(text, VOICE, rate="-5%", pitch="-1Hz")
        await c.save(path)
        print("v%d" % i, os.path.getsize(path))


if __name__ == "__main__":
    asyncio.run(main())