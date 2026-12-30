"""Draw the charts and project cards in assets/ from assets/stats.json."""
import json
import math
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,Helvetica,Arial,sans-serif"
THEMES = {
    "light": dict(ink="#1f2328", sub="#59636e", line="#d1d9e0", card="#ffffff",
                  blue="#00629b", gold="#b07d00", soft="#dbe9f3"),
    "dark": dict(ink="#f0f6fc", sub="#9198a1", line="#3d444d", card="#0d1117",
                 blue="#4b9fd5", gold="#ffcd00", soft="#17303f"),
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def svg(w, h, t, title, body, css=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">
<style>
text{{font-family:{FONT};fill:{t['ink']}}}
.s{{fill:{t['sub']};font-size:13px}}.h{{font-size:15px;font-weight:600}}
@keyframes grow{{from{{transform:scaleX(0)}}}}
@keyframes rise{{from{{transform:scaleY(0)}}}}
@keyframes show{{from{{opacity:0}}}}
@keyframes draw{{from{{stroke-dashoffset:1}}}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="{t['card']}" stroke="{t['line']}"/>
{body}
</svg>
'''


def text(x, y, s, cls="", anchor="", extra=""):
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x:g}" y="{y:g}" class="{cls}"{a} {extra}>{s}</text>'


def activity(st, t):
    w, h = 840, 300
    b = []
    for i, (n, label) in enumerate([(st["commits"], "commits"), (st["repos"], "repositories"),
                                    (st["active_days"], "days with a commit")]):
        b.append(text(28, 66 + i * 82, n, extra='font-size="40" font-weight="700" letter-spacing="-1"'))
        b.append(text(28, 87 + i * 82, label, "s"))
    x0, x1, y0, y1 = 250, 786, 246, 58
    run, tot = [], 0
    for _, n in st["months"]:
        tot += n
        run.append(tot)
    step = next(s for s in (10, 25, 50, 100, 200, 250, 500, 1000, 2500, 5000) if tot / s <= 4.5)
    top = max(tot, step) * 1.04
    X = lambda i: x0 + (x1 - x0) * i / max(1, len(run) - 1)
    Y = lambda v: y0 - (y0 - y1) * v / top
    b.append(text(x0, 32, "Public commits, running total", "h"))
    for v in range(0, int(top) + 1, step):
        b.append(f'<path d="M{x0} {Y(v):.1f}H{x1}" stroke="{t["line"]}" stroke-width="1"/>')
        b.append(text(x0 - 10, Y(v) + 4, v, "s", "end"))
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(run))
    b.append(f'<polygon class="area" points="{x0},{y0} {pts} {x1},{y0}" fill="{t["blue"]}" opacity=".14"/>')
    b.append(f'<polyline class="ln" pathLength="1" points="{pts}" fill="none" stroke="{t["blue"]}" '
             'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
    b.append(f'<circle class="end" cx="{x1}" cy="{Y(tot):.1f}" r="5" fill="{t["gold"]}" stroke="{t["card"]}" stroke-width="2"/>')
    every = max(1, math.ceil(len(run) / 7))
    for i, (ym, _) in enumerate(st["months"]):
        if i % every == 0:
            yy, mm = ym.split("-")
            b.append(text(X(i), y0 + 24, f"{MONTHS[int(mm)-1]} '{yy[2:]}", "s", "middle"))
    css = (".ln{stroke-dasharray:1;animation:draw 2.2s ease-out}.area{animation:show 1s 1.6s backwards}"
           ".end{animation:show .4s 2.1s backwards}")
    return svg(w, h, t, f"{tot} public commits in {st['repos']} repositories on {st['active_days']} days", "\n".join(b), css)


def languages(st, t):
    w, h = 410, 270
    rows = st["languages"][:6]
    b = [text(24, 34, "What I write", "h"), text(24, 54, "Code files I have committed, by language", "s")]
    for i, (name, n) in enumerate(rows):
        y = 84 + i * 30
        L = max(3, 210 * n / rows[0][1])
        b.append(text(24, y + 5, name, "s"))
        b.append(f'<path d="M116 {y-6}h{L-3:.1f}q3 0 3 3v6q0 3 -3 3h-{L-3:.1f}z" fill="{t["blue"]}" '
                 f'style="transform-origin:116px 0;animation:grow .9s {i*.08:.2f}s cubic-bezier(.2,.7,.2,1) backwards"/>')
        b.append(text(116 + L + 8, y + 5, n, extra='font-size="13"'))
    return svg(w, h, t, "Code files by language: " + ", ".join(f"{a} {n}" for a, n in rows), "\n".join(b))


def hours(st, t):
    w, h = 410, 270
    v = st["hours"]
    pks = [k for k, n in enumerate(v) if n == max(v)][:2]
    name = lambda k: f"{k % 12 or 12} {'am' if k < 12 else 'pm'}"
    busy = " and ".join(map(name, pks))
    b = [text(24, 34, "When I commit", "h"),
         text(24, 54, f"Commits by hour of day. Busiest at {busy}.", "s")]
    y0, bw = 222, 15
    for k, n in enumerate(v):
        x = 25 + k * bw
        H = 132 * n / max(v)
        if n:
            r = min(3, H)
            b.append(f'<path d="M{x} {y0}v-{H-r:.1f}q0 -{r:.1f} {r:.1f} -{r:.1f}h{bw-2-2*r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{H-r:.1f}z" '
                     f'fill="{t["gold"] if k in pks else t["blue"]}" '
                     f'style="transform-origin:0 {y0}px;animation:rise .8s {k*.03:.2f}s cubic-bezier(.2,.7,.2,1) backwards"/>')
        if k in pks:
            b.append(text(x + 6.5, y0 - H - 7, n, "", "middle", 'font-size="13"'))
    b.append(f'<path d="M24 {y0+.5}H386" stroke="{t["line"]}"/>')
    for k in (0, 6, 12, 18):
        b.append(text(25 + k * bw, y0 + 21, name(k), "s"))
    return svg(w, h, t, f"Commits by hour of day, busiest at {busy}", "\n".join(b))


# --- project cards. Each drawing shows what the project does. -----------------

def art_medlabel(t):
    lines = "".join(f'<rect x="{318}" y="{y}" width="{l}" height="4" rx="2" fill="{t["sub"]}" opacity=".55"/>'
                    for y, l in ((66, 40), (76, 52), (86, 34), (96, 46)))
    return (f'<rect x="312" y="30" width="64" height="14" rx="4" fill="{t["gold"]}"/>'
            f'<rect x="306" y="48" width="76" height="72" rx="9" fill="{t["soft"]}" stroke="{t["blue"]}" stroke-width="2"/>{lines}'
            f'<path class="scan" d="M298 56H390" stroke="{t["gold"]}" stroke-width="2.5" stroke-linecap="round"/>',
            "@keyframes scan{50%{transform:translateY(56px)}}.scan{animation:scan 3.6s ease-in-out infinite}")


def art_soma(t):
    P = [(344, 74), (304, 44), (386, 48), (300, 104), (350, 124), (392, 104)]
    e = "".join(f'<path d="M344 74L{x} {y}" stroke="{t["blue"]}" stroke-width="1.5" opacity=".6"/>' for x, y in P[1:])
    n = "".join(f'<circle cx="{x}" cy="{y}" r="6" fill="{t["blue"]}"/>' for x, y in P[1:5])
    return (e + n + f'<circle class="ring" cx="344" cy="74" r="12" fill="none" stroke="{t["blue"]}" stroke-width="2"/>'
            f'<circle cx="344" cy="74" r="10" fill="{t["blue"]}"/>'
            f'<circle cx="392" cy="104" r="7" fill="{t["card"]}" stroke="{t["gold"]}" stroke-width="2.5" stroke-dasharray="3 2.5"/>'
            f'<circle class="pk" r="3.5" cx="344" cy="74" fill="{t["gold"]}"/>',
            "@keyframes ring{to{transform:scale(3);opacity:0}}.ring{transform-origin:344px 74px;animation:ring 2.8s ease-out infinite}"
            "@keyframes pk{70%,to{transform:translate(48px,30px)}}.pk{animation:pk 2.8s ease-in-out infinite}")


def art_court(t):
    rnd = random.Random(4)
    dots = "".join(f'<circle cx="{rnd.gauss(362,9):.0f}" cy="{rnd.gauss(66,11):.0f}" r="3" fill="{t["gold"]}" opacity=".75"/>' for _ in range(13))
    dots += "".join(f'<circle cx="{rnd.gauss(356,14):.0f}" cy="{rnd.gauss(104,7):.0f}" r="3" fill="{t["blue"]}" opacity=".7"/>' for _ in range(7))
    return (f'<rect x="292" y="38" width="100" height="84" fill="{t["soft"]}" stroke="{t["blue"]}" stroke-width="2"/>'
            f'<path d="M342 32V128" stroke="{t["ink"]}" stroke-width="2"/><path d="M325 38V122M359 38V122" stroke="{t["blue"]}" opacity=".5"/>{dots}'
            f'<path id="p" d="M306 108Q330 26 362 66" fill="none" stroke="{t["ink"]}" stroke-width="1.5" stroke-dasharray="3 4" opacity=".6"/>'
            f'<circle class="ball" r="5" fill="{t["ink"]}" style="offset-path:path(\'M306 108Q330 26 362 66\')"/>',
            "@keyframes ball{from{offset-distance:0}70%,to{offset-distance:100%}}.ball{animation:ball 2.6s ease-in-out infinite;offset-distance:100%}")


def art_threshold(t):
    return (f'<path d="M290 62H394" stroke="{t["gold"]}" stroke-width="2" stroke-dasharray="5 4"/>'
            f'<path class="warm" pathLength="1" d="M290 116C304 108 308 118 320 106S338 104 346 88S364 70 394 36" fill="none" '
            f'stroke="{t["blue"]}" stroke-width="3" stroke-linecap="round"/>'
            f'<circle class="hit" cx="371" cy="62" r="6" fill="{t["gold"]}"/>',
            "@keyframes warm{from{stroke-dashoffset:1}30%,to{stroke-dashoffset:0}}.warm{stroke-dasharray:1;animation:warm 6s ease-in-out infinite}"
            "@keyframes hit{0%,25%{transform:scale(0)}30%{transform:scale(1.6)}36%,to{transform:scale(1)}}.hit{transform-origin:371px 62px;animation:hit 6s infinite}")


def art_dna(t):
    o, css = [], "@keyframes dna{50%{transform:scaleY(-1)}}.r{animation:dna 5s ease-in-out infinite}"
    for i in range(12):
        x, a = 290 + i * 9.4, 34 * math.cos(i * .62)
        col = t["gold"] if i == 7 else t["blue"]
        o.append(f'<g class="r" style="transform-origin:0 78px;animation-delay:{-i*.21:.2f}s">'
                 f'<path d="M{x:.1f} {78-a:.1f}V{78+a:.1f}" stroke="{col}" stroke-width="1.5" opacity=".55"/>'
                 f'<circle cx="{x:.1f}" cy="{78-a:.1f}" r="4" fill="{col}"/><circle cx="{x:.1f}" cy="{78+a:.1f}" r="4" fill="{col}" opacity=".6"/></g>')
    return "".join(o), css


def art_janus(t):
    rnd = random.Random(11)
    o = []
    for i in range(13):
        x, y = 296 + (i % 5) * 21 + rnd.uniform(-5, 5), 44 + (i // 5) * 30 + rnd.uniform(-6, 6)
        ang = -28 + rnd.uniform(-16, 16)
        o.append(f'<g class="j" style="animation-delay:{-rnd.uniform(0,4):.2f}s"><g transform="translate({x:.0f} {y:.0f}) rotate({ang:.0f})">'
                 f'<path d="M0 -7A7 7 0 0 0 0 7z" fill="{t["gold"]}"/><path d="M0 -7A7 7 0 0 1 0 7z" fill="{t["blue"]}"/></g></g>')
    return "".join(o), "@keyframes j{50%{transform:translate(9px,-6px)}}.j{animation:j 4s ease-in-out infinite}"


CARDS = [
    ("medlabel", "MedLabel", ["Photograph a medicine label and", "get plain-English answers, each", "one cited to FDA label data."],
     "RAG, YOLOv11, ChromaDB", art_medlabel),
    ("soma", "SOMA", ["A reinforcement learning agent", "that defends a simulated network", "and bluffs with honeypots."],
     "PPO, game theory, React, D3", art_soma),
    ("vus", "VUS reclassification", ["Sorts a patient's gene variants,", "then forecasts which uncertain", "ones will get a real answer."],
     "CatBoost, FastAPI, React", art_dna),
    ("threshold", "Threshold", ["Reads ocean data and counts down", "to the point where a climate", "crisis gets hard to undo."],
     "PyTorch, Snowflake, Next.js", art_threshold),
    ("volleyball", "Setter Scouter", ["Every set by UCSD's setter on one", "court map. Click a dot and watch", "the clip."],
     "React, Canvas", art_court),
    ("swarm", "Active matter", ["300 light-powered particles that", "find each other and start moving", "as a flock."],
     "Python, physics simulation", art_janus),
]


def card(title, lines, stack, art, t):
    a, css = art(t)
    b = [text(22, 38, title, extra='font-size="17" font-weight="650"')]
    b += [text(22, 62 + i * 19, l, "s") for i, l in enumerate(lines)]
    b.append(text(22, 132, stack, extra=f'font-size="12" style="fill:{t["blue"]}" font-weight="600"'))
    return svg(410, 154, t, f"{title}: {' '.join(lines)}".replace("'", "&#39;"), "\n".join(b) + a, css)


def main():
    st = json.loads((OUT / "stats.json").read_text())
    for mode, t in THEMES.items():
        for name, fn in (("activity", activity), ("languages", languages), ("hours", hours)):
            (OUT / f"{name}-{mode}.svg").write_text(fn(st, t))
        for slug, *rest in CARDS:
            (OUT / f"card-{slug}-{mode}.svg").write_text(card(*rest, t))


if __name__ == "__main__":
    main()
