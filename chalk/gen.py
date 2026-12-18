"""VoxFlow Media chalkboard explainer (style of ref2/ref.mp4): chalk line drawings and words draw themselves on a
green board in time with the voiceover; an eraser wipes the board between ideas.
9:16 canvas; all drawing sits inside y 300-1620 so the 4:5 version is a centre crop (y 285-1635)."""
import difflib, html, json, math, os, re, shutil
ROOT = os.path.dirname(os.path.abspath(__file__)); os.chdir(ROOT)
W, H = 1080, 1920
LINES = json.load(open("work/lines.json"))
DUR = round(LINES[-1]["end"] + 1.6, 2)
L = lambda k: LINES[k]["start"]
WHITE, YEL = "#F3F1E7", "#F5D35A"

# ---------------- word timings (script words timed by whisper) ----------------
script = [w for l in LINES for w in l["text"].split()]
line_of = [k for k, l in enumerate(LINES) for _ in l["text"].split()]
wh = []
for w in json.load(open("work/words.json")):
    if w["text"].startswith("-") and wh: wh[-1]["text"] += w["text"]; wh[-1]["end"] = w["end"]
    else: wh.append(dict(w))
norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
sm = difflib.SequenceMatcher(a=[norm(x) for x in script], b=[norm(x["text"]) for x in wh], autojunk=False)
times = [None] * len(script)
for tag, a0, a1, b0, b1 in sm.get_opcodes():
    if tag == "equal":
        for i in range(a1 - a0): times[a0 + i] = wh[b0 + i]["start"]
    elif b1 > b0:
        s, e = wh[b0]["start"], wh[b1 - 1]["end"]
        for i in range(a1 - a0): times[a0 + i] = s + (e - s) * i / (a1 - a0)
for i in range(len(times)):
    if times[i] is None: times[i] = times[i - 1]
words = [(script[i], max(times[i], L(line_of[i]))) for i in range(len(script))]
def at(phrase, after=0.0):
    toks = [norm(x) for x in phrase.split()]
    for i in range(len(words)):
        if words[i][1] >= after - 1e-6 and [norm(w) for w, _ in words[i:i + len(toks)]] == toks: return words[i][1]
    raise SystemExit(f"not found: {phrase}")

# ---------------- drawing DSL ----------------
svg, js, sfx = [], [], []
uid = [0]
def nid(p="e"): uid[0] += 1; return f"{p}{uid[0]}"
cur_scene = [None]
def put(s): svg.append(s)

def draw(paths, t, dur, col=WHITE, w=7, fill="none"):
    """Chalk strokes drawn one after another over `dur` seconds, starting at t."""
    if isinstance(paths, str): paths = [paths]
    seg = dur / len(paths)
    for k, d in enumerate(paths):
        i = nid("p")
        put(f'<path id="{i}" d="{d}" pathLength="1" stroke="{col}" stroke-width="{w}" fill="{fill}" stroke-linecap="round" stroke-linejoin="round" style="stroke-dasharray:1 1;stroke-dashoffset:1"/>')
        js.append(f'tl.to("#{i}", {{strokeDashoffset: 0, duration: {seg:.3f}, ease: "power1.inOut"}}, {t + k * seg:.3f});')
    sfx.append(("chalk", round(t, 3), round(dur, 3)))
    return t + dur

def write(text, x, y, size, t, col=WHITE, anchor="middle", font="nun", weight=800, speed=None):
    """Words written on left to right (clip reveal). Returns end time."""
    i = nid("t"); c = nid("c")
    est = size * (0.52 if font == "cav" else 0.62) * len(text) + size * 0.5
    x0 = x - est / 2 if anchor == "middle" else (x - est if anchor == "end" else x - size * 0.1)
    dur = speed or min(1.1, max(0.35, len(text) * 0.045))
    fam = "Caveat" if font == "cav" else "Nunito"
    put(f'<clipPath id="{c}"><rect id="{c}r" x="{x0:.1f}" y="{y - size * 1.1:.1f}" width="0" height="{size * 1.5:.1f}"/></clipPath>'
        f'<text x="{x}" y="{y}" font-family="{fam}" font-weight="{weight}" font-size="{size}" fill="{col}" text-anchor="{anchor}" clip-path="url(#{c})">{html.escape(text)}</text>')
    js.append(f'tl.to("#{c}r", {{attr: {{width: {est:.1f}}}, duration: {dur:.3f}, ease: "none"}}, {t:.3f});')
    sfx.append(("chalk", round(t, 3), round(dur, 3)))
    return t + dur

# ---------------- icon paths ----------------
def rrect(x, y, w, h, r):
    return f"M{x + r} {y} H{x + w - r} Q{x + w} {y} {x + w} {y + r} V{y + h - r} Q{x + w} {y + h} {x + w - r} {y + h} H{x + r} Q{x} {y + h} {x} {y + h - r} V{y + r} Q{x} {y} {x + r} {y} Z"
def circle(cx, cy, r):
    return f"M{cx - r} {cy} A{r} {r} 0 1 0 {cx + r} {cy} A{r} {r} 0 1 0 {cx - r} {cy}"
def house(cx, cy, s=1.0):
    w, h = 150 * s, 100 * s; x, y = cx - w / 2, cy - h / 2 + 20 * s
    roof = f"M{x - 20 * s} {y + 4 * s} L{cx} {y - 80 * s} L{x + w + 20 * s} {y + 4 * s}"
    shingles = " ".join(f"M{cx - (80 - 18 * k) * s} {y - (8 + 16 * k) * s} L{cx + (80 - 18 * k) * s} {y - (8 + 16 * k) * s}" for k in range(1, 4))
    body = f"M{x} {y} V{y + h} H{x + w} V{y}"
    door = f"M{cx - 16 * s} {y + h} V{y + h - 50 * s} H{cx + 16 * s} V{y + h}"
    win = rrect(x + 16 * s, y + 20 * s, 34 * s, 30 * s, 3) + " " + rrect(x + w - 50 * s, y + 20 * s, 34 * s, 30 * s, 3)
    return [roof, shingles, body, door, win]
def hammer(cx, cy, s=1.0):
    return [f"M{cx - 60 * s} {cy + 70 * s} L{cx + 30 * s} {cy - 20 * s} L{cx + 42 * s} {cy - 8 * s} L{cx - 48 * s} {cy + 82 * s} Z",
            f"M{cx + 6 * s} {cy - 66 * s} L{cx + 76 * s} {cy + 4 * s} L{cx + 92 * s} {cy - 12 * s} L{cx + 66 * s} {cy - 38 * s} Q{cx + 60 * s} {cy - 76 * s} {cx + 22 * s} {cy - 82 * s} Z"]
def toolbox(cx, cy, s=1.0):
    return [rrect(cx - 90 * s, cy - 30 * s, 180 * s, 100 * s, 8), f"M{cx - 40 * s} {cy - 30 * s} V{cy - 62 * s} H{cx + 40 * s} V{cy - 30 * s}",
            f"M{cx - 90 * s} {cy + 6 * s} H{cx + 90 * s}", rrect(cx - 14 * s, cy - 4 * s, 28 * s, 20 * s, 3)]
def phone(cx, cy, s=1.0):
    return [rrect(cx - 42 * s, cy - 75 * s, 84 * s, 150 * s, 14), f"M{cx - 14 * s} {cy - 60 * s} H{cx + 14 * s}", circle(cx, cy + 58 * s, 7 * s)]
def xmark(cx, cy, r):
    return [f"M{cx - r} {cy - r} L{cx + r} {cy + r}", f"M{cx + r} {cy - r} L{cx - r} {cy + r}"]
def check(cx, cy, s=1.0):
    return f"M{cx - 30 * s} {cy} L{cx - 8 * s} {cy + 24 * s} L{cx + 36 * s} {cy - 30 * s}"
def hourglass(cx, cy, s=1.0):
    return [f"M{cx - 45 * s} {cy - 70 * s} H{cx + 45 * s} M{cx - 45 * s} {cy + 70 * s} H{cx + 45 * s}",
            f"M{cx - 36 * s} {cy - 70 * s} Q{cx - 36 * s} {cy - 10 * s} {cx} {cy} Q{cx + 36 * s} {cy - 10 * s} {cx + 36 * s} {cy - 70 * s}",
            f"M{cx - 36 * s} {cy + 70 * s} Q{cx - 36 * s} {cy + 10 * s} {cx} {cy} Q{cx + 36 * s} {cy + 10 * s} {cx + 36 * s} {cy + 70 * s}",
            f"M{cx - 20 * s} {cy + 62 * s} Q{cx} {cy + 40 * s} {cx + 20 * s} {cy + 62 * s}"]
def person(cx, cy, s=1.0, hat=False, face=1):
    p = [circle(cx, cy - 92 * s, 24 * s), f"M{cx} {cy - 68 * s} V{cy + 10 * s}",
         f"M{cx} {cy + 10 * s} L{cx - 26 * s} {cy + 80 * s} M{cx} {cy + 10 * s} L{cx + 26 * s} {cy + 80 * s}",
         f"M{cx} {cy - 50 * s} L{cx - 34 * s * face} {cy - 6 * s} M{cx} {cy - 50 * s} L{cx + 44 * s * face} {cy - 30 * s}"]
    if hat: p.append(f"M{cx - 34 * s} {cy - 100 * s} Q{cx} {cy - 152 * s} {cx + 34 * s} {cy - 100 * s} Z M{cx - 40 * s} {cy - 100 * s} H{cx + 40 * s}")
    return p
def calendar(cx, cy, s=1.0, cols=5, rows=3):
    w, h = 300 * s, 220 * s; x, y = cx - w / 2, cy - h / 2
    p = [rrect(x, y, w, h, 10), f"M{x} {y + 50 * s} H{x + w}", f"M{x + 70 * s} {y - 18 * s} V{y + 16 * s} M{x + w - 70 * s} {y - 18 * s} V{y + 16 * s}"]
    p.append(" ".join(f"M{x + w * k / cols} {y + 50 * s} V{y + h}" for k in range(1, cols)) + " " + " ".join(f"M{x} {y + 50 * s + (h - 50 * s) * k / rows} H{x + w}" for k in range(1, rows)))
    return p
def arrow(x1, y1, x2, y2, head=22):
    a = math.atan2(y2 - y1, x2 - x1)
    hx1, hy1 = x2 - head * math.cos(a - 0.5), y2 - head * math.sin(a - 0.5)
    hx2, hy2 = x2 - head * math.cos(a + 0.5), y2 - head * math.sin(a + 0.5)
    return [f"M{x1} {y1} L{x2} {y2}", f"M{hx1:.1f} {hy1:.1f} L{x2} {y2} L{hx2:.1f} {hy2:.1f}"]
def cycle(cx, cy, r):
    return [f"M{cx + r} {cy} A{r} {r} 0 0 1 {cx - r * 0.5:.1f} {cy + r * 0.866:.1f}", f"M{cx - r * 0.5 - 4:.1f} {cy + r * 0.866 - 24:.1f} L{cx - r * 0.5:.1f} {cy + r * 0.866:.1f} L{cx - r * 0.5 + 24:.1f} {cy + r * 0.866 + 2:.1f}",
            f"M{cx - r} {cy} A{r} {r} 0 0 1 {cx + r * 0.5:.1f} {cy - r * 0.866:.1f}", f"M{cx + r * 0.5 + 4:.1f} {cy - r * 0.866 + 24:.1f} L{cx + r * 0.5:.1f} {cy - r * 0.866:.1f} L{cx + r * 0.5 - 24:.1f} {cy - r * 0.866 - 2:.1f}"]
def pin(cx, cy, s=1.0):
    return [f"M{cx} {cy + 70 * s} C{cx - 30 * s} {cy + 20 * s} {cx - 52 * s} {cy - 10 * s} {cx - 52 * s} {cy - 40 * s} A{52 * s} {52 * s} 0 1 1 {cx + 52 * s} {cy - 40 * s} C{cx + 52 * s} {cy - 10 * s} {cx + 30 * s} {cy + 20 * s} {cx} {cy + 70 * s} Z", circle(cx, cy - 40 * s, 18 * s)]
def underline(x1, x2, y, wav=6):
    n = 6; pts = " ".join(f"L{x1 + (x2 - x1) * k / n:.1f} {y + (wav if k % 2 else -wav * 0.4):.1f}" for k in range(1, n + 1))
    return f"M{x1} {y} {pts}"
def ring(cx, cy, rx, ry):
    return f"M{cx - rx} {cy + 6} C{cx - rx} {cy - ry * 1.2} {cx + rx} {cy - ry * 1.2} {cx + rx} {cy} C{cx + rx} {cy + ry * 1.2} {cx - rx * 1.1} {cy + ry * 1.1} {cx - rx * 0.9} {cy - 10}"
def numdot(cx, cy, n, t):
    draw(circle(cx, cy, 34), t, 0.3, YEL, 6); write(n, cx, cy + 17, 48, t + 0.15, YEL, speed=0.2)

# ---------------- scenes ----------------
SCENES = []   # (group id, start, end)
def scene(start):
    gid = f"s{len(SCENES)}"
    if SCENES: SCENES[-1][2] = start
    SCENES.append([gid, start, DUR]); put(f'<g id="{gid}">')
def end_scene(): put("</g>")

# 1. who it's for + the three "tired of"s
scene(0.0)
write("$500K+", 540, 440, 128, 0.05, YEL, speed=0.5)
write("home service companies", 540, 530, 62, 0.45, speed=0.75)
t = at("roofer"); draw(house(230, 720, 0.85), t, 0.65); write("Roofers", 230, 860, 44, t + 0.4, speed=0.35)
t = at("remodeler"); draw(hammer(540, 720, 0.9), t, 0.55); write("Remodelers", 540, 860, 44, t + 0.35, speed=0.4)
t = at("any home"); draw(toolbox(850, 730, 0.85), t, 0.6); write("Home services", 850, 860, 44, t + 0.4, speed=0.45)
t = at("half a million"); draw(ring(540, 400, 270, 92), t, 0.7, YEL, 6)
ROWS = [(1010, "chasing", "dead-end", phone, "Dead-end leads"), (1200, "buying", "nowhere", None, "Leads that go nowhere"), (1390, "waiting", "referrals", hourglass, "Waiting on referrals")]
for y, w0, w1, icon, lab in ROWS:
    t = at(w0)
    if icon: draw(icon(190, y, 0.62), t, 0.45)
    else: write("$", 190, y + 36, 110, t, speed=0.3); draw(circle(190, y, 62), t + 0.1, 0.35)
    write(lab, 290, y + 18, 54, t + 0.2, anchor="start", speed=0.6)
    draw(xmark(190, y, 66), at(w1) + 0.35, 0.3, YEL, 9)
t = at("then hear"); scene(t)
write("Hear me out.", 540, 960, 120, t + 0.45, speed=0.6); draw(underline(250, 830, 1010, 8), t + 1.0, 0.4, YEL, 8)
end_scene()

# 2. face to face with homeowners who can afford it
t = at("don't pay"); scene(t)
write("You pay $0 until", 540, 470, 76, t + 0.45, speed=0.55)
write("you're face-to-face", 540, 570, 76, at("unless") + 0.1, YEL, speed=0.7)
t = at("face-to-face meetings"); draw(person(380, 900, 1.25, hat=True), t, 0.7); draw(person(700, 900, 1.25, face=-1), t + 0.35, 0.7)
draw(house(860, 890, 0.6), t + 0.6, 0.6)
write("You", 380, 1080, 44, t + 0.6, speed=0.2); write("Homeowner", 700, 1080, 44, t + 0.9, speed=0.4)
t = at("high-intent"); draw(check(250, 1222, 1.1), t, 0.3, YEL, 9); write("High-intent", 310, 1240, 62, t + 0.15, anchor="start", speed=0.45)
t = at("afford"); draw(check(250, 1372, 1.1), t, 0.3, YEL, 9); write("Can afford the work", 310, 1390, 62, t + 0.15, anchor="start", speed=0.6)
end_scene()

# 3. no retainer -> $150 per estimate
t = at("no monthly"); scene(t)
draw(cycle(540, 640, 170), t + 0.4, 0.55, YEL, 7); draw(calendar(540, 650, 0.5, 4, 2), t + 0.5, 0.5); write("$", 540, 706, 90, t + 0.75, speed=0.2)
write("Monthly retainer", 540, 900, 62, t + 0.7, speed=0.5)
draw(xmark(540, 660, 150), at("retainers") + 0.45, 0.35, YEL, 11)
t = at("only pay"); write("Pay per estimate", 470, 1100, 70, t, speed=0.55); draw(check(860, 1080, 1.4), t + 0.55, 0.3, YEL, 10)
write("$150", 540, 1320, 170, at("estimate", t) + 0.1, YEL, weight=900, speed=0.45)
write("per estimate", 540, 1420, 60, at("estimate", t) + 0.45, speed=0.4)
end_scene()

# 4. how it works: 3 steps under one header
t = at("here's how"); scene(t)
write("Here's how it works", 540, 410, 76, t + 0.4, YEL, speed=0.6); draw(underline(230, 850, 440, 5), t + 0.9, 0.3, YEL, 5)
t = at("my team"); numdot(120, 600, "1", t)
for k, x in enumerate((300, 520, 740)): draw(house(x, 600, 0.6), t + 0.2 + k * 0.25, 0.5, YEL if k == 1 else WHITE, 6)
write("Exclusive homeowner leads", 540, 760, 54, at("exclusive"), speed=0.7)
draw(ring(520, 590, 120, 95), at("exclusive") + 0.6, 0.45, YEL, 5)
t = at("call them"); numdot(120, 930, "2", t)
draw(phone(270, 940, 0.75), t + 0.2, 0.45); draw(arrow(330, 940, 420, 940), t + 0.55, 0.2)
draw(person(480, 960, 0.75), t + 0.7, 0.5); draw(f"M{452} {888} Q{480} {840} {508} {888} M{508} {888} Q{520} {905} {502} {912}", t + 1.1, 0.25, YEL, 5)
write("We call & qualify", 565, 900, 48, t + 0.9, anchor="start", speed=0.5)
t = at("motivated"); draw(check(590, 965, 0.65), t, 0.25, YEL, 7); write("Motivated", 628, 980, 40, t + 0.1, anchor="start", speed=0.35)
t = at("financially"); draw(check(590, 1035, 0.65), t, 0.25, YEL, 7); write("Financially qualified", 628, 1050, 40, t + 0.1, anchor="start", speed=0.55)
t = at("and book"); numdot(120, 1270, "3", t)
draw(person(260, 1300, 0.8), t + 0.15, 0.45); draw(house(380, 1290, 0.45), t + 0.3, 0.4)
draw(arrow(470, 1280, 580, 1280), t + 0.6, 0.25)
draw(calendar(790, 1290, 0.75), t + 0.75, 0.6); draw(check(820, 1330, 0.6), at("calendar") + 0.25, 0.25, YEL, 7)
write("Booked", 790, 1440, 54, at("calendar") + 0.35, YEL, speed=0.35)
write("Ready to buy", 300, 1450, 48, at("ready to"), speed=0.45)
end_scene()

# 5. recap: pay when you're face to face
t = at("if you want"); scene(t)
write("Only pay when you're", 540, 520, 70, at("only pay", t), speed=0.6)
write("face-to-face", 540, 620, 96, at("face-to-face", t) - 0.1, YEL, weight=900, speed=0.5)
t2 = at("high-intent", t); draw(person(400, 980, 1.2, hat=True), t2, 0.6); draw(person(680, 980, 1.2, face=-1), t2 + 0.3, 0.6)
write("$150 per estimate", 540, 1300, 72, at("estimates", t) + 0.2, speed=0.6); draw(underline(260, 820, 1340, 6), at("estimates", t) + 0.8, 0.3, YEL, 6)
end_scene()

# 6. CTA: is your area available + one per trade + VoxFlow Media
t = at("click the"); scene(t)
write("Is your area available?", 540, 470, 72, t + 0.4, YEL, speed=0.7); draw(underline(160, 920, 505, 6), t + 1.1, 0.35, YEL, 6)
draw([rrect(300, 590, 480, 330, 18), "M300 700 Q450 680 540 760 T780 790", "M440 590 Q470 760 420 920", "M620 590 L660 920"], t + 0.5, 0.9, WHITE, 5)
draw(pin(560, 720, 0.9), at("area's") , 0.45, YEL, 7)
t = at("one contractor"); write("1 contractor per trade", 540, 1070, 62, t - 0.1, speed=0.55); write("per area", 540, 1150, 62, at("each area") - 0.1, speed=0.35)
draw(arrow(540, 1200, 540, 1300, 30), at("button below") , 0.3, YEL, 8)
write("Tap the button below", 540, 1360, 50, at("button below") + 0.2, speed=0.5)
t = at("each area") + 0.6; write("VoxFlow Media", 540, 1545, 104, t, font="cav", weight=700, speed=0.8); draw(underline(300, 780, 1570, 5), t + 0.8, 0.35, YEL, 6)
end_scene()

# close earlier groups: scene() opens a group; the first scene's "Hear me out" was opened inside scene(); fix nesting
src = "\n".join(svg)
# every scene() call opened a <g>; make sure each is closed before the next opens
out, depth = [], 0
for line in svg:
    if line.startswith('<g id="s'):
        if depth: out.append("</g>")
        depth = 1
    if line == "</g>":
        if depth: out.append(line); depth = 0
        continue
    out.append(line)
if depth: out.append("</g>")
svg = out

# ---------------- eraser wipes between scenes (board plate revealed over the old chalk) ----------------
for n in range(1, len(SCENES)):
    gid, a, _ = SCENES[n]; prev = SCENES[n - 1][0]; wd = 0.42
    js.append(f'tl.fromTo("#wipe", {{clipPath: "inset(0px 1080px 0px 0px)", visibility: "visible"}}, {{clipPath: "inset(0px 0px 0px 0px)", duration: {wd}, ease: "power1.inOut", immediateRender: false}}, {a:.3f});')
    js.append(f'tl.set("#{prev}", {{opacity: 0.018}}, {a + wd:.3f}); tl.set("#wipe", {{visibility: "hidden"}}, {a + wd:.3f});')
    if n >= 2: js.append(f'tl.set("#{SCENES[n - 2][0]}", {{opacity: 0}}, {a + wd:.3f});')
    js.append(f'tl.fromTo("#eraser", {{x: -260, y: 520, visibility: "visible"}}, {{x: 1100, duration: {wd}, ease: "power1.inOut", immediateRender: false}}, {a:.3f});')
    js.append(f'tl.to("#eraser", {{y: 1300, duration: {wd / 4:.3f}, yoyo: true, repeat: 3, ease: "sine.inOut"}}, {a:.3f});')
    js.append(f'tl.set("#eraser", {{visibility: "hidden"}}, {a + wd:.3f});')
    sfx.append(("erase", round(a, 3), wd))
for gid, a, b in SCENES[1:]: js.insert(0, f'tl.set("#{gid}", {{opacity: 1}}, 0);')

# slow, steady push-in on the board (a filmed board, not a frozen frame)
js.append(f'tl.fromTo("#cam", {{scale: 1.0}}, {{scale: 1.035, duration: {DUR}, ease: "none"}}, 0);')
k, t = 0, 0.0
while t < DUR:
    d = round(1.6 + 0.4 * math.sin(k * 1.7), 2)
    js.append(f'tl.to("#cam", {{x: {3 * math.sin(k * 2.3):.1f}, y: {2.5 * math.cos(k * 1.9):.1f}, duration: {d}, ease: "sine.inOut"}}, {t:.2f});')
    t = round(t + d, 2); k += 1

doc = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <title>VoxFlow Chalkboard Ad</title>
    <script src="vendor/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "Nunito"; font-weight: 700; src: url("vendor/nunito-latin-700-normal.woff2") format("woff2"); }}
      @font-face {{ font-family: "Nunito"; font-weight: 800; src: url("vendor/nunito-latin-800-normal.woff2") format("woff2"); }}
      @font-face {{ font-family: "Nunito"; font-weight: 900; src: url("vendor/nunito-latin-900-normal.woff2") format("woff2"); }}
      @font-face {{ font-family: "Caveat"; font-weight: 700; src: url("vendor/caveat-latin-700-normal.woff2") format("woff2"); }}
      body {{ margin: 0; background: #000; }}
      #root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; background: #2C5442; }}
      #cam {{ position: absolute; inset: 0; transform-origin: 50% 50%; }}
      .plate {{ position: absolute; inset: 0; width: {W}px; height: {H}px; }}
      #art {{ position: absolute; inset: 0; -webkit-mask-image: url("assets/grain.png"); mask-image: url("assets/grain.png"); -webkit-mask-size: {W}px {H}px; mask-size: {W}px {H}px; }}
      #wipe {{ position: absolute; inset: 0; visibility: hidden; }}
      #wipe img {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; }}
      #eraser {{ position: absolute; left: 0; top: 0; width: 210px; height: 84px; visibility: hidden; filter: drop-shadow(0 14px 18px rgba(0,0,0,.45)); }}
      #eraser .felt {{ position: absolute; left: 0; right: 0; bottom: 0; height: 26px; background: #CFC9BC; border-radius: 0 0 10px 10px; }}
      #eraser .wood {{ position: absolute; left: 0; right: 0; top: 0; height: 62px; background: linear-gradient(180deg, #A9773F, #7B5128); border-radius: 12px 12px 4px 4px; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-width="{W}" data-height="{H}" data-duration="{DUR}">
      <div id="cam">
        <img class="plate" src="assets/board.jpg" alt="" />
        <svg id="art" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
          <defs>

          </defs>
          <g opacity="0.93">
            {chr(10).join("            " + s for s in svg).lstrip()}
          </g>
        </svg>
        <div id="wipe"><img src="assets/board.jpg" alt="" /></div>
        <div id="eraser"><div class="wood"></div><div class="felt"></div></div>
      </div>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      {chr(10).join("      " + j for j in js).lstrip()}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
for f in ("package.json", "hyperframes.json"): shutil.copy(f"../edit_v2/remotion/f45/{f}", f"comp/{f}")
json.dump({"id": "voxflow-chalk"}, open("comp/meta.json", "w"))
open("comp/index.html", "w").write(doc)
json.dump(sfx, open("work/sfx.json", "w"))
print(f"{DUR}s, {len(SCENES)} scenes, {len(sfx)} sfx")
