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
    b += bars(rows, t, 116, 84, 30, 210)
    return svg(w, h, t, "Code files by language: " + ", ".join(f"{a} {n}" for a, n in rows), "\n".join(b))


def bars(rows, t, x, y, step, longest):
    out = []
    for i, (name, n) in enumerate(rows):
        yy, L = y + i * step, max(4, longest * n / rows[0][1])
        out.append(text(24, yy + 5, name, "s"))
        out.append(f'<path d="M{x} {yy-6}h{L-3:.1f}q3 0 3 3v6q0 3 -3 3h-{L-3:.1f}z" fill="{t["blue"]}" '
                   f'style="transform-origin:{x}px 0;animation:grow .9s {i*.08:.2f}s cubic-bezier(.2,.7,.2,1) backwards"/>')
        out.append(text(x + L + 8, yy + 5, n, extra='font-size="13"'))
    return out


def hour_name(k):
    return f"{k % 12 or 12} {'am' if k < 12 else 'pm'}"


def punchcard(st, t):
    grid, h = st["week_grid"], st["hours"]
    top = max(map(max, grid))
    busy = " and ".join(hour_name(k) for k in range(24) if h[k] == max(h))
    b = [text(24, 34, "When I commit", "h"), text(24, 54, f"By weekday and hour. Busiest at {busy}.", "s")]
    for d, row in enumerate(grid):
        y = 76 + d * 21
        b.append(text(24, y + 13, "Mon Tue Wed Thu Fri Sat Sun".split()[d], "s"))
        for k, n in enumerate(row):
            fill = f'fill="{t["blue"]}" opacity="{.25 + .75 * n / top:.2f}"' if n else f'fill="{t["line"]}" opacity=".35"'
            b.append(f'<g class="c" style="animation-delay:{(d + k) * .025:.2f}s"><rect x="{58 + k * 13.7:.1f}" y="{y}" width="11.7" height="18" rx="2.5" {fill}/></g>')
    b += [text(58 + k * 13.7, 243, hour_name(k), "s") for k in (0, 6, 12, 18)]
    return svg(410, 270, t, f"Commits by weekday and hour, busiest at {busy}", "\n".join(b), ".c{animation:show .5s backwards}")


def timeline(st, t):
    rows = st["projects"][:9]
    first = min(c[0][0] for _, c in rows)[:7]
    last = max(c[-1][0] for _, c in rows)[:7]
    months = [m for m, _ in st["months"] if first <= m <= last]
    x0, x1, y0, step = 190, 740, 84, 27
    w = (x1 - x0) / len(months)
    h = y0 + step * len(rows) + 34
    b = [text(28, 34, "Where the commits went", "h"),
         text(28, 54, "One dot per day, sized by how many commits I made that day", "s")]
    foot = y0 + step * len(rows) - 6
    for i, m in enumerate(months):
        b.append(f'<path d="M{x0+i*w:.1f} {y0-14}V{foot}" stroke="{t["line"]}" opacity=".6"/>')
        b.append(text(x0 + (i + .5) * w, foot + 20, MONTHS[int(m[5:]) - 1], "s", "middle"))
    peak = max(n for _, c in rows for _, n in c)
    for r, (name, days) in enumerate(rows):
        y = y0 + r * step
        X = lambda d: x0 + w * (months.index(d[:7]) + (int(d[8:]) - .5) / 31)
        b.append(text(28, y + 4, name, extra='font-size="13"'))
        b.append(f'<path d="M{X(days[0][0]):.1f} {y}H{X(days[-1][0]):.1f}" stroke="{t["blue"]}" stroke-width="2" opacity=".35"/>')
        for d, n in days:
            b.append(f'<circle class="d" cx="{X(d):.1f}" cy="{y}" r="{3 + 7 * math.sqrt(n / peak):.1f}" fill="{t["blue"]}" fill-opacity=".8" '
                     f'stroke="{t["card"]}" style="animation-delay:{(X(d) - x0) / (x1 - x0) * 1.6:.2f}s"/>')
        b.append(text(796, y + 4, sum(n for _, n in days), "", "end", 'font-size="13" font-weight="600"'))
    label = "Commits per project: " + ", ".join(f"{n} {sum(k for _, k in c)}" for n, c in rows)
    return svg(824, h, t, label, "\n".join(b), ".d{animation:show .5s backwards}")


def vocabulary(st, t):
    rows = st["words"][:5]
    b = [text(24, 34, "What my commits say", "h"), text(24, 54, "Most common first word of a commit message", "s")]
    return svg(410, 236, t, "Most common first words: " + ", ".join(f"{a} {n}" for a, n in rows),
               "\n".join(b + bars(rows, t, 90, 86, 30, 236)))


def records(st, t):
    day, n = st["busiest_day"]
    night = sum(st["hours"][k] for k in (22, 23, 0, 1, 2, 3)) / st["commits"]
    facts = [(f"{st['longest_streak']} days", "longest streak"),
             (f"{n} commits", f"on {MONTHS[int(day[5:7]) - 1]} {int(day[8:])}, my busiest day"),
             (f"{night:.0%}", "made from 10 pm to 4 am"),
             (len(st["languages"]), "languages in public code")]
    b = [text(24, 34, "Records", "h")]
    for i, (big, small_) in enumerate(facts):
        x, y = 24 + (i % 2) * 180, 92 + (i // 2) * 84
        b.append(text(x, y, big, extra='font-size="28" font-weight="700" letter-spacing="-.5"'))
        b.append(text(x, y + 22, small_, "s"))
    return svg(410, 236, t, "; ".join(f"{a} {c}" for a, c in facts), "\n".join(b))


ICONS = {
    "resume": ("Resume", 106, '<path d="M15 10h8l5 5v13H15z" fill="none" stroke="{blue}" stroke-width="1.8" stroke-linejoin="round"/><path d="M18.500 19h6M18.500 23h6" stroke="{gold}" stroke-width="1.8" stroke-linecap="round"/>'),
    "vus": ("Try the variant classifier", 214, '<path d="M16 11q0 4 5 8t5 8M26 11q0 4-5 8t-5 8" fill="none" stroke="{blue}" stroke-width="1.8" stroke-linecap="round"/><path d="M17.500 14h7M17.500 24h7" stroke="{gold}" stroke-width="1.8"/>'),
    "linkedin": ("LinkedIn", 112, '<rect x="13" y="11" width="16" height="16" rx="3" fill="{blue}"/><path d="M17 18v6M17 15v.5M21 24v-6M21 21q0-3 2.5-3t2.500 3v3" stroke="{card}" stroke-width="1.8" fill="none"/>'),
    "email": ("Email", 94, '<rect x="13" y="13" width="17" height="12.500" rx="2.500" fill="none" stroke="{blue}" stroke-width="1.8"/><path d="M14 15l7.500 5.500L29 15" fill="none" stroke="{blue}" stroke-width="1.8"/>'),
    "medlabel": ("Try MedLabel", 140, '<g transform="rotate(-45 21 19)"><rect x="12" y="14.500" width="18" height="9" rx="4.500" fill="none" stroke="{blue}" stroke-width="1.8"/><path d="M21 14.500h4.500a4.500 4.500 0 0 1 0 9H21z" fill="{blue}"/></g>'),
    "scouter": ("Try Setter Scouter", 176, '<circle cx="21" cy="19" r="8" fill="none" stroke="{blue}" stroke-width="1.8"/><path d="M21 11q-4 7 0 16M13.500 17q8-2 15 3.500M27 13.500q-5 1-8 6" fill="none" stroke="{blue}" stroke-width="1.5"/>'),
    "swarm": ("Try the particle swarm", 202, '<g fill="{blue}"><circle cx="16" cy="23" r="2.500"/><circle cx="21" cy="16" r="2.500"/><circle cx="27" cy="21" r="2.500"/></g><circle cx="28" cy="13" r="2.500" fill="{gold}"/>'),
}


def button(name, t):
    word, w, icon = ICONS[name]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="38" viewBox="0 0 {w} 38" role="img" aria-label="{word}">'
            f'<rect x=".75" y=".75" width="{w-1.5}" height="36.500" rx="18.250" fill="{t["card"]}" stroke="{t["line"]}" stroke-width="1.5"/>'
            f'{icon.format(**t)}<text x="38" y="24" font-family="{FONT}" font-size="14" font-weight="600" fill="{t["ink"]}">{word}</text></svg>\n')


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


def art_portal(t):
    dots = ""
    for i, (y0, y1) in enumerate(((52, 96), (66, 58), (80, 112), (94, 74), (108, 90))):
        dots += (f'<path d="M306 {y0}C338 {y0} 346 {y1} 378 {y1}" fill="none" stroke="{t["blue"]}" stroke-width="1.5" opacity=".35"/>'
                 f'<circle class="mv" r="5" fill="{t["gold"] if i == 1 else t["blue"]}" '
                 f'style="offset-path:path(\'M306 {y0}C338 {y0} 346 {y1} 378 {y1}\');animation-delay:{i*.35:.2f}s"/>')
    ends = "".join(f'<rect x="{x}" y="38" width="8" height="86" rx="4" fill="{t["soft"]}" stroke="{t["blue"]}" stroke-width="1.5"/>' for x in (294, 382))
    return ends + dots, ("@keyframes mv{0%,10%{offset-distance:0}60%,to{offset-distance:100%}}"
                         ".mv{offset-distance:100%;animation:mv 5s ease-in-out infinite backwards}")


def art_rocket(t):
    stars = "".join(f'<circle cx="{x}" cy="{y}" r="1.5" fill="{t["sub"]}"/>' for x, y in ((300, 48), (322, 84), (384, 60), (376, 104), (306, 116), (390, 30)))
    return (stars + '<path d="M292 128Q330 122 372 34" fill="none" stroke="%s" stroke-width="1.5" stroke-dasharray="3 5" opacity=".6"/>' % t["sub"]
            + f'<g class="rk"><g transform="translate(346 84) rotate(26)"><path class="fl" d="M-5 24Q0 46 5 24z" fill="{t["gold"]}"/>'
            f'<path d="M-8 24V-10Q-8 -26 0 -36Q8 -26 8 -10V24z" fill="{t["soft"]}" stroke="{t["blue"]}" stroke-width="2"/>'
            f'<path d="M-8 10L-16 26H-8zM8 10L16 26H8z" fill="{t["blue"]}"/><circle cy="-8" r="3.5" fill="{t["blue"]}"/></g></g>',
            "@keyframes rk{50%{transform:translate(4px,-8px)}}.rk{animation:rk 3s ease-in-out infinite}"
            "@keyframes fl{50%{transform:scaleY(.6)}}.fl{transform-origin:0 24px;animation:fl .35s ease-in-out infinite}")


def art_resumes(t):
    o, css = "", ""
    # Rows start in the wrong order, then the best match climbs to the top.
    for i, (w, move) in enumerate(((84, 56), (66, -28), (48, -28))):
        y = 44 + i * 28
        o += (f'<g class="q{i}"><rect x="294" y="{y}" width="98" height="20" rx="5" fill="{t["soft"]}"/>'
              f'<rect x="294" y="{y}" width="{w}" height="20" rx="5" fill="{t["gold"] if i == 0 else t["blue"]}" opacity="{1 if i == 0 else .75}"/></g>')
        css += f"@keyframes q{i}{{0%,25%{{transform:translateY({move}px)}}50%,to{{transform:none}}}}.q{i}{{animation:q{i} 5s ease-in-out infinite}}"
    return o, css


CARDS = [
    ("medlabel", "MedLabel", ["Photograph a medicine label and", "get plain-English answers, each", "one cited to FDA label data."],
     "RAG, YOLOv11, ChromaDB", art_medlabel),
    ("threshold", "Threshold", ["Reads ocean data and counts down", "to the point where a climate", "crisis gets hard to undo."],
     "2nd of 110 in AI/ML at DataHacks 2026", art_threshold),
    ("soma", "SOMA", ["A reinforcement learning agent", "that defends a simulated network", "and bluffs with honeypots."],
     "PPO, game theory, React, D3", art_soma),
    ("vus", "VUS reclassification", ["Forecasts which uncertain gene", "variants will get a real answer.", "Scored all 2.33M in ClinVar."],
     "CatBoost, FastAPI, React", art_dna),
    ("volleyball", "Volleyball scouting", ["Predicts where UCSD's next attack", "goes, and maps every set to the", "clip it came from."],
     "Neural nets, React, Canvas", art_court),
    ("portal", "Transfer portal", ["A dashboard for finding and", "comparing volleyball players in", "the NCAA transfer portal."],
     "Python, web dashboard", art_portal),
    ("daedalus", "Daedalus", ["Avionics and firmware for a", "student rocket. It launched in", "the California desert."],
     "ESP32, GPS, C and C++", art_rocket),
    ("talentlens", "TalentLens", ["Searches a pile of resumes, then", "reranks them so the best match", "for a job comes out on top."],
     "Hybrid RAG, cross-encoder", art_resumes),
]

SMALL = [
    ("transport", "Reliable transport", ["A sliding window protocol in C that delivers", "messages intact over a lossy network."]),
    ("router", "Internet router", ["Forwards IP packets in C, with ARP,", "ICMP and longest-prefix matching."]),
    ("idx", "IDX real estate NLP", ["Turns a plain-English home search into SQL,", "and flags listings that break fair housing rules."]),
    ("swarm", "Active matter", ["300 simulated light-powered particles that", "find each other and move as a flock."]),
    ("nachos", "Nachos VM", ["Virtual memory for a teaching OS, with lazy", "page allocation and swapping."]),
    ("malloc", "malloc allocator", ["Best-fit malloc and free in C, merging free", "blocks in both directions."]),
    ("pish", "pish shell", ["A small UNIX shell built on fork, execvp", "and wait."]),
    ("watchtower", "WatchTower", ["A dashboard that tracks errors, slowdowns", "and unhappy users."]),
]


def label(title, lines):
    return f"{title}: {' '.join(lines)}".replace("'", "&#39;")


def card(title, lines, stack, art, t):
    a, css = art(t)
    b = [text(22, 38, title, extra='font-size="17" font-weight="650"')]
    b += [text(22, 62 + i * 19, l, "s") for i, l in enumerate(lines)]
    b.append(text(22, 132, stack, extra=f'font-size="12" style="fill:{t["blue"]}" font-weight="600"'))
    return svg(410, 154, t, label(title, lines), "\n".join(b) + a, css)


def small(title, lines, t):
    b = [f'<rect x="20" y="20" width="3" height="54" rx="1.5" fill="{t["blue"]}"/>',
         text(36, 33, title, "h")] + [text(36, 53 + i * 18, l, "s") for i, l in enumerate(lines)]
    return svg(410, 94, t, label(title, lines), "\n".join(b))


def hero(t):
    """IndicatorLab: attention bars, with the week that spikes, above a price line."""
    lines = ["When a stock suddenly gets attention, does it mean anything?", "It tracks Reddit and Wikipedia next to prices in the US, India",
             "and Hong Kong, then tests the signal against trading costs", "and random timing."]
    b = [text(28, 44, "IndicatorLab", extra='font-size="22" font-weight="700"'),
         f'<rect x="172" y="27" width="96" height="22" rx="11" fill="{t["soft"]}"/>',
         text(220, 42, "Open source", extra=f'font-size="12" style="fill:{t["blue"]}" font-weight="600"', anchor="middle")]
    b += [text(28, 74 + i * 20, l, "s", extra='style="font-size:14px"') for i, l in enumerate(lines)]
    b.append(text(28, 164, "FinBERT, FastAPI, AWS. Benchmark merged into Vibe-Trading.",
                  extra=f'font-size="12" style="fill:{t["blue"]}" font-weight="600"'))
    v = [14, 18, 12, 16, 20, 15, 17, 13, 19, 72, 38, 22, 17, 15]
    for i, n in enumerate(v):
        x = 500 + i * 21
        b.append(f'<rect x="{x}" y="{156-n}" width="15" height="{n}" rx="3" fill="{t["gold"] if n == 72 else t["blue"]}" '
                 f'opacity="{1 if n == 72 else .45}" style="transform-origin:0 156px;animation:pulse 6s {i*.06:.2f}s ease-out infinite backwards"/>')
    b.append(f'<path class="px" pathLength="1" d="M507 74L528 70L549 76L570 69L591 72L612 66L633 71L654 67L675 68L696 38L717 44L738 40L759 46L780 42" '
             f'fill="none" stroke="{t["ink"]}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
    css = ("@keyframes pulse{0%{transform:scaleY(0)}14%,to{transform:none}}"
           "@keyframes px{0%{stroke-dashoffset:1}35%,to{stroke-dashoffset:0}}.px{stroke-dasharray:1;animation:px 6s ease-out infinite}")
    return svg(824, 186, t, label("IndicatorLab", lines), "\n".join(b), css)


def main():
    st = json.loads((OUT / "stats.json").read_text())
    for mode, t in THEMES.items():
        for name, fn in (("activity", activity), ("languages", languages), ("punchcard", punchcard),
                         ("timeline", timeline), ("vocabulary", vocabulary), ("records", records)):
            (OUT / f"{name}-{mode}.svg").write_text(fn(st, t))
        for name in ICONS:
            (OUT / f"button-{name}-{mode}.svg").write_text(button(name, t))
        for slug, *rest in CARDS:
            (OUT / f"card-{slug}-{mode}.svg").write_text(card(*rest, t))
        for slug, *rest in SMALL:
            (OUT / f"card-{slug}-{mode}.svg").write_text(small(*rest, t))
        (OUT / f"card-indicatorlab-{mode}.svg").write_text(hero(t))


if __name__ == "__main__":
    main()
