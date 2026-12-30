"""Draw the animated header: a flock of particles that settles into a name.

The flock follows the Vicsek alignment rule. Needs numpy and Pillow, and only
has to run again when the name or the look changes.

  python scripts/header.py "Prakhar Shah" /path/to/bold-font.ttf
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parent.parent / "assets"
W, H = 840, 220
STEP = 4.6
FLOOR = 168      # keep the flock above the subtitle
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,Helvetica,Arial,sans-serif"


def targets(name, font):
    size = 200
    while True:
        f = ImageFont.truetype(font, size)
        x0, y0, x1, y1 = f.getbbox(name)
        if x1 - x0 <= W - 60:
            break
        size -= 1
    im = Image.new("L", (W * 4, H * 4))
    f = ImageFont.truetype(font, size * 4)
    ImageDraw.Draw(im).text((W * 2, H * 2 - 40), name, font=f, fill=255, anchor="mm")
    a = np.asarray(im) / 255
    pts = [(x, y) for j, y in enumerate(np.arange(4, H - 4, STEP * .87))
           for x in np.arange(4 + (j % 2) * STEP / 2, W - 4, STEP)
           if a[int(y * 4) - 5:int(y * 4) + 6, int(x * 4) - 5:int(x * 4) + 6].mean() > .5]
    return np.array(pts)


def flock(n, frames, rng):
    p = rng.uniform((10, 5), (W - 10, FLOOR), (n, 2))
    th = rng.uniform(-np.pi, np.pi, n)
    out = []
    for k in range(frames * 14):
        d = p[:, None] - p[None]
        near = (d ** 2).sum(-1) < 42 ** 2
        th = np.arctan2(near @ np.sin(th), near @ np.cos(th)) + rng.normal(0, .16, n)
        c = p - (W / 2, FLOOR / 2)
        out_of = (np.abs(c[:, 0]) > W / 2 - 30) | (np.abs(c[:, 1]) > FLOOR / 2 - 22)
        th = np.where(out_of, th + .35 * np.sin(np.arctan2(-c[:, 1], -c[:, 0]) - th), th)
        p = p + 4.5 * np.c_[np.cos(th), np.sin(th)]
        jitter = rng.uniform(0, 26, (n, 2))      # soft walls, so nobody lines up on an edge
        p = np.where(p < 6, 6 + jitter, np.where(p > (W - 6, FLOOR), (W - 6, FLOOR) - jitter, p))
        if k % 14 == 13:
            out.append(p.copy())
    return out


def assign(src, dst, rng):
    """Pair particles with targets so that paths stay short."""
    left = np.ones(len(src), bool)
    pick = np.zeros(len(dst), int)
    for i in rng.permutation(len(dst)):
        d = ((src - dst[i]) ** 2).sum(1)
        d[~left] = np.inf
        pick[i] = d.argmin()
        left[pick[i]] = False
    return pick


def main():
    name, font = sys.argv[1], sys.argv[2]
    rng = np.random.default_rng(16)
    home = targets(name, font)
    fr = flock(len(home), 4, rng)
    pick = assign(fr[-1], home, rng)
    fr = [f[pick] - home for f in fr]
    kind = rng.random(len(home))
    for mode, ink, blue, gold in (("light", "#1f2328", "#00629b", "#c69214"), ("dark", "#f0f6fc", "#4b9fd5", "#ffcd00")):
        dots = []
        for i, (x, y) in enumerate(home):
            v = ";".join(f"--{c}:{fr[k][i][0]:.0f}px,{fr[k][i][1]:.0f}px" for k, c in enumerate("abcd"))
            cls = "g" if kind[i] < .13 else "b" if kind[i] < .36 else ""
            dots.append(f'<circle {f"class={chr(34)}{cls}{chr(34)} " if cls else ""}cx="{x:.1f}" cy="{y:.1f}" r="2" style="{v};--t:{x/W*.7:.2f}s"/>')
        (OUT / f"header-{mode}.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{name}">
<style>
circle{{fill:{ink};animation:f 16s calc(var(--t) - 12.6s) infinite}}.b{{fill:{blue}}}.g{{fill:{gold}}}
@keyframes f{{
0%,58%{{transform:none;animation-timing-function:ease-in}}
68%{{transform:translate(var(--a));animation-timing-function:linear}}
75%{{transform:translate(var(--b));animation-timing-function:linear}}
82%{{transform:translate(var(--c));animation-timing-function:linear}}
88%{{transform:translate(var(--d));animation-timing-function:cubic-bezier(.3,0,.1,1)}}
98%,to{{transform:none}}}}
text{{font:500 17px {FONT};fill:{ink};opacity:.72}}
@media (prefers-reduced-motion:reduce){{circle{{animation:none}}}}
</style>
{chr(10).join(dots)}
<text x="{W/2}" y="196" text-anchor="middle">Computer science and biochemistry at UC San Diego</text>
</svg>
''')
    print(len(home), "particles")


if __name__ == "__main__":
    main()
