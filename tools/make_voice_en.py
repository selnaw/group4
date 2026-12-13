# -*- coding: utf-8 -*-
"""Generate the English narration for the demo video.

Written as speech, not as a script: short sentences, no list connectives,
numbers only where they carry meaning.
"""
import asyncio
import os
import edge_tts

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_tmp_record", "en", "voice")
os.makedirs(OUT, exist_ok=True)

VOICE = "en-US-AndrewNeural"

LINES = [
    "This is our final project for computer graphics. A viewer that draws a 3D model like a cartoon.",
    "Four ways to draw it. Outline, uniform edges, emphasis, and a split compare.",
    "Pick any part and the rule kicks in. Its threshold drops, the rest fade back.",
    "The camera moves in on that part. Then you can pull it straight out, along the axis it was assembled on.",
    "Explode pushes every part outward, outside in, about two seconds.",
    "Two cameras, one canvas. Same angle, two line styles, so you can compare them directly.",
    "Last piece. Give it three views. Front, side, top. It intersects them voxel by voxel to get the shape.",
    "Then it groups the voxels into parts by colour, and merges flat faces. Six parts, thirty six faces, under a third of a second.",
]


async def main():
    for i, text in enumerate(LINES, 1):
        path = os.path.join(OUT, "v%d.mp3" % i)
        c = edge_tts.Communicate(text, VOICE, rate="-4%", pitch="-2Hz")
        await c.save(path)
        print("v%d" % i, os.path.getsize(path))


if __name__ == "__main__":
    asyncio.run(main())