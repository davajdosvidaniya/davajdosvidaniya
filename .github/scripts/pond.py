"""Draw a pixel-art pond (water, sand, swaying seaweed) under git-koi's transparent GIF.

Usage: python3 pond.py koi/koi.gif [out.gif] [width]
  out.gif  default: overwrite input
  width    pond width in native pixels (for example 768): a wide banner at
           native scale with the koi in the middle. Default: same square as the koi.
"""
import math
import random
import sys

from PIL import Image, ImageSequence

SRC = sys.argv[1]
DST = sys.argv[2] if len(sys.argv) > 2 else SRC
WIDE = int(sys.argv[3]) if len(sys.argv) > 3 else None

src = Image.open(SRC)
W, H = src.size
frames, durations = [], []
for f in ImageSequence.Iterator(src):
    frames.append(f.convert("RGBA"))
    durations.append(f.info.get("duration", src.info.get("duration", 100)))
N = len(frames)

# Work in native pixels, scale up with nearest so it stays pixel-art.
SCALE = 2 if W >= 512 else 1
w, h = W // SCALE, H // SCALE
OUT = SCALE
if WIDE:
    # Banner: drop the export scale so the file stays light; the README stretches it.
    frames = [f.resize((w, h), Image.NEAREST) for f in frames]
    w, OUT = max(WIDE, w), 1
rng = random.Random(7)  # fixed seed: same pond every night


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


TOP, BOTTOM = (34, 92, 110), (14, 44, 60)
SAND, SAND_DARK = (120, 104, 72), (92, 80, 56)
WEED = [(40, 120, 70), (30, 96, 56), (56, 140, 84)]

# Static layer: banded water gradient, light specks, sand, pebbles.
base = Image.new("RGB", (w, h))
px = base.load()
sand_top = [h - 14 - int(3 * math.sin(x / 17) + 2 * math.sin(x / 7)) for x in range(w)]
for y in range(h):
    for x in range(w):
        px[x, y] = lerp(TOP, BOTTOM, (y // 16) * 16 / h)
        if y >= sand_top[x]:
            px[x, y] = SAND
for _ in range(40):  # light specks near the surface
    x, y = rng.randrange(w), rng.randrange(int(h * 0.45))
    px[x, y] = lerp(px[x, y], (120, 190, 200), 0.5)
for _ in range(14):  # pebbles
    x = rng.randrange(2, w - 2)
    y = sand_top[x] + rng.randrange(3, 10)
    c = rng.choice([(70, 70, 76), (96, 92, 88), (58, 64, 70)])
    for dx, dy in [(0, 0), (1, 0), (0, 1), (1, 1)]:
        if y + dy < h:
            px[x + dx, y + dy] = c

# Seaweed clusters near the edges, keep the middle clear for the koi.
strands = []
for cx in ([10, 22, 34, w - 36, w - 22, w - 12, int(w * 0.30), int(w * 0.72)]
           if not WIDE else range(8, w - 4, 24)):
    for _ in range(rng.randint(1, 3)):
        x = cx + rng.randint(-5, 5)
        strands.append(dict(
            x=x, y=sand_top[max(0, min(w - 1, x))] + 2,
            height=rng.randint(int(h * 0.22), int(h * 0.48)),
            phase=rng.random() * 2 * math.pi,
            color=rng.choice(WEED),
        ))


def pond(i):
    img = base.copy()
    p = img.load()
    t = 2 * math.pi * i / N  # one full sway per GIF loop, so it loops cleanly
    for s in strands:
        for k in range(s["height"]):
            u = k / s["height"]
            sway = 4 * u * u * math.sin(t + s["phase"] + u * 2.5)
            x, y = int(s["x"] + sway), s["y"] - k
            for dx in (0, 1) if u < 0.8 else (0,):
                if 0 <= x + dx < w and 0 <= y < h:
                    p[x + dx, y] = s["color"] if (k // 6) % 2 else lerp(s["color"], (0, 0, 0), 0.2)
    return img.resize((w * OUT, h * OUT), Image.NEAREST).convert("RGBA")


out = []
for i, f in enumerate(frames):
    bg = pond(i)
    bg.alpha_composite(f, dest=((w * OUT - f.width) // 2, 0))
    out.append(bg.convert("RGB"))

pal = out[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in out]
out[0].save(DST, save_all=True, append_images=out[1:], duration=durations,
            loop=0, optimize=True, disposal=1)
print(f"{DST}: {w * OUT}x{h * OUT}, {N} frames")
