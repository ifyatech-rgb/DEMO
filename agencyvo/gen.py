"""Agency voiceover ad (AI voice, stock b-roll, captions, a few clean text cards).
9:16 canvas with everything important kept inside y 285-1635, so the 4:5 version is a straight centre crop.
One idea on screen at a time: b-roll + one caption line, or a full card (captions step aside)."""
import difflib, html, json, os, re, shutil, subprocess
ROOT = os.path.dirname(os.path.abspath(__file__)); os.chdir(ROOT)
W, H, FPS = 1080, 1920, 30
LINES = json.load(open("work/lines.json"))
VO_END = LINES[-1]["end"]
DUR = round(VO_END + 0.9, 2)
L = lambda k: LINES[k]["start"]          # line start
E = lambda k: LINES[k]["end"]            # line end

# ---------------- word timings: script words, timed from whisper ----------------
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
        for i in range(a1 - a0): times[a0 + i] = (wh[b0 + i]["start"], wh[b0 + i]["end"])
    elif b1 > b0:                         # e.g. "they're" vs "they are": spread the whisper span over the script words
        s, e = wh[b0]["start"], wh[b1 - 1]["end"]
        for i in range(a1 - a0): times[a0 + i] = (s + (e - s) * i / (a1 - a0), s + (e - s) * (i + 1) / (a1 - a0))
for i, t in enumerate(times):
    if t is None: times[i] = times[i - 1]
# whisper runs a little early on line openings: never start a word before its line starts
words = [{"text": script[i], "start": max(times[i][0], L(line_of[i])), "end": max(times[i][1], L(line_of[i]) + 0.1), "line": line_of[i]} for i in range(len(script))]
def at(phrase, after=0.0):
    toks = [norm(x) for x in phrase.split()]
    for i in range(len(words)):
        if words[i]["start"] >= after - 1e-6 and [norm(w["text"]) for w in words[i:i + len(toks)]] == toks: return words[i]["start"]
    raise SystemExit(f"not found: {phrase}")

el, js, sfx, quiet = [], [], [], []
def fx(n, t, v): sfx.append((n, round(max(0, t), 3), v))
def clip(gid, a, b, inner, track, cls="", style="", tag="div", attrs=""):
    el.append(f'<{tag} class="clip {cls}" id="{gid}" data-start="{a:.3f}" data-duration="{b - a:.3f}" data-track-index="{track}" style="{style}" {attrs}>{inner}</{tag}>')

# ---------------- b-roll (cropped to 9:16 once with ffmpeg, then a slow push-in + handheld drift) ----------------
# (scene start, mixkit id, in-point s, crop x position 0..1)
BROLL = [
    (0.0,            2738, 1.5, 0.50),   # roof
    (at("remodeler"), 44864, 4.0, 0.45), # hammering
    (at("any type"),  1436, 3.0, 0.40),  # contractor in hard hat
    (L(1),            1442, 2.0, 0.78),  # on the phone, going nowhere
    (L(2),            4919, 3.0, 0.38),  # scrolling leads on a phone
    (L(3),           22752, 13.0, 0.50),  # waiting on the calendar
    (L(5),           30005, 3.0, 0.35),  # handshake, face to face
    (at("who can"),  34015, 4.0, 0.55),  # the homeowner's house
    (L(9),           48394, 5.0, 0.50),  # aerial suburb: exclusive leads in your area
    (L(10),          22987, 3.0, 0.45),  # our team on the phone
    (L(13),            241, 3.0, 0.55),  # signing: face to face
    (L(14),          39787, 1.0, 0.45),  # map on a tablet: is your area available
]
CARD_SPANS = [(L(4), L(5)), (E(5) + 0.15, L(9)), (L(11), L(13))]   # full cards cover the b-roll here
os.makedirs("comp/assets", exist_ok=True)
for n, (a, mid, inp, cx) in enumerate(BROLL):
    b = BROLL[n + 1][0] if n + 1 < len(BROLL) else DUR
    out = f"comp/assets/b{n:02d}_{mid}.mp4"
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{inp}", "-i", f"broll/{mid}.mp4", "-t", f"{b - a + 0.5:.3f}", "-an",
                        "-vf", f"scale=-2:{H},crop={W}:{H}:(iw-{W})*{cx}:0,fps={FPS},eq=saturation=1.05:contrast=1.04,format=yuv420p",
                        "-c:v", "libx264", "-crf", "17", "-preset", "medium", out], check=True)
    clip(f"b{n}", a, b, "", 1 + (n % 2), "bv", tag="video", attrs=f'src="assets/b{n:02d}_{mid}.mp4" muted playsinline')
    js.append(f'tl.fromTo("#b{n}", {{scale: 1.06}}, {{scale: 1.14, duration: {b - a:.3f}, ease: "none"}}, {a:.3f});')
    if n and not any(x <= a < y for x, y in CARD_SPANS): fx("whoosh", a - 0.06, 0.07)

# handheld feel: a slow, irregular drift on the whole picture (never still, never shaky)
import math
drift = []
t = 0.0
k = 0
while t < DUR:
    d = round(1.1 + 0.35 * math.sin(k * 1.7), 2)
    drift.append(f'tl.to("#cam", {{x: {6 * math.sin(k * 2.3):.1f}, y: {5 * math.cos(k * 1.9):.1f}, rotation: {0.25 * math.sin(k * 1.3):.2f}, duration: {d:.2f}, ease: "sine.inOut"}}, {t:.2f});')
    t = round(t + d, 2); k += 1
js += drift

# ---------------- full cards ----------------
def card(gid, a, b, inner, theme="dark", sound="pop"):
    clip(gid, a, b, f'<div class="cin" id="{gid}i">{inner}</div>', 30, f"card {theme}")
    js.append(f'tl.fromTo("#{gid}i", {{scale: 0.9, opacity: 0}}, {{scale: 1, opacity: 1, duration: 0.2, ease: "back.out(1.8)"}}, {a:.3f});')
    js.append(f'tl.fromTo("#{gid}i", {{y: 0}}, {{y: -14, duration: {b - a:.3f}, ease: "none", immediateRender: false}}, {a + 0.2:.3f});')
    if sound: fx(sound, a, 0.12)
    quiet.append((a, b))

card("c-hear", L(4) - 0.05, L(5) - 0.05, '<div class="t1">THEN HEAR</div><div class="t1 o">ME OUT.</div>', "light", "thud")

R0 = E(5) + 0.15
card("c-ret", R0, L(8), '<div class="t2 dim">NO MONTHLY</div><div class="t2 dim" id="rt">RETAINERS<span class="strike" id="sk"></span></div>'
                        '<div class="boxo" id="ppe">ONLY PAY PER<br>ESTIMATE</div>', "light", "pop")
js.append(f'tl.fromTo("#sk", {{scaleX: 0}}, {{scaleX: 1, duration: 0.25, ease: "power2.out"}}, {at("retainers") + 0.35:.3f});')
js.append(f'tl.fromTo("#ppe", {{scale: 0.6, opacity: 0}}, {{scale: 1, opacity: 1, duration: 0.2, ease: "back.out(2)"}}, {L(7) - 0.03:.3f});')
fx("swish", at("retainers") + 0.35, 0.1); fx("ding", L(7), 0.12)

card("c-how", L(8) - 0.03, L(9) - 0.03, '<div class="t2">HERE\'S HOW</div><div class="t1 o">IT WORKS</div>', "dark", "whoosh")

# step pills (top of the safe area) for the three steps
STEPS = [(L(9), L(10), "1", "EXCLUSIVE LEADS"), (L(10), L(11), "2", "WE CALL &amp; QUALIFY"), (L(11), L(13), "3", "BOOKED ON YOUR CALENDAR")]
for n, (a, b, num, lab) in enumerate(STEPS):
    clip(f"st{n}", a, b - 0.03, f'<div class="pill" id="st{n}i"><span class="num">{num}</span>{lab}</div>', 40, "stepw")
    js.append(f'tl.fromTo("#st{n}i", {{x: -60, opacity: 0}}, {{x: 0, opacity: 1, duration: 0.22, ease: "power3.out"}}, {a:.3f});')
    fx("tick", a, 0.15)

# step 3: a calendar that fills in (drawn, no stock)
C0 = L(11)
cells = "".join(f'<div class="cell hit" id="slot">{i + 1}</div>' if i == 17 else f'<div class="cell">{i + 1}</div>' for i in range(28))
card("c-cal", C0 + 0.0, L(13) - 0.03,
     f'<div class="cal"><div class="calh">YOUR CALENDAR</div><div class="grid">{cells}</div></div>'
     f'<div class="appt" id="appt"><div class="ah">ESTIMATE BOOKED</div><div class="as">Homeowner · ready to buy</div></div>', "dark", None)
quiet.pop()                       # keep captions under the calendar
js.append(f'tl.fromTo("#slot", {{backgroundColor: "#22304A", scale: 1}}, {{backgroundColor: "#FF7A1A", scale: 1.15, duration: 0.25, ease: "back.out(2)"}}, {at("book") + 0.1:.3f});')
js.append(f'tl.fromTo("#appt", {{y: 40, opacity: 0}}, {{y: 0, opacity: 1, duration: 0.3, ease: "power3.out"}}, {at("book") + 0.35:.3f});')
fx("pop", at("book") + 0.1, 0.13); fx("ding", at("ready to") , 0.1)

# CTA: from "click the button below" to the end
A0 = L(14) - 0.05
clip("cta", A0, DUR, '<div class="ctab"><div class="t2"><span class="ar" id="ar1">👇</span> TAP THE BUTTON <span class="ar" id="ar2">👇</span></div>'
                     '<div class="boxo big">SEE IF YOUR AREA<br>IS AVAILABLE</div>'
                     '<div class="small" id="one">Only <b>1 contractor</b> per trade, per area</div></div>', 60, "ctaw")
js.append(f'tl.fromTo("#cta .ctab", {{scale: 0.9, opacity: 0}}, {{scale: 1, opacity: 1, duration: 0.22, ease: "back.out(2)"}}, {A0:.3f});')
js.append(f'tl.fromTo("#ar1, #ar2", {{y: -8}}, {{y: 12, duration: 0.32, yoyo: true, repeat: {int((DUR - A0) / 0.32)}, ease: "sine.inOut"}}, {A0 + 0.2:.3f});')
js.append(f'tl.fromTo("#one", {{opacity: 0, y: 20}}, {{opacity: 1, y: 0, duration: 0.25}}, {L(15) - 0.05:.3f});')
js.append(f'tl.fromTo("#ctadim", {{opacity: 0}}, {{opacity: 1, duration: 0.3}}, {A0:.3f});')
fx("ding", A0, 0.14); fx("pop", L(15), 0.1); quiet.append((A0, DUR))

# ---------------- captions: 1-4 words, one static line, key words in orange ----------------
KEY = {"roofer", "remodeler", "contractor", "deadend", "nowhere", "referrals", "facetoface", "highintent", "afford", "exclusive",
       "ourselves", "motivated", "financially", "qualified", "calendar", "ready", "buy", "nothing", "anything", "estimates"}
groups, cur = [], []
for k, w in enumerate(words):
    if cur and (len(cur) >= 3 or len(" ".join(words[i]["text"] for i in cur + [k])) > 17 or re.search(r"[.,?!:]$", words[cur[-1]]["text"])
                or w["line"] != words[cur[-1]]["line"]): groups.append(cur); cur = []
    cur.append(k)
groups.append(cur)
cap = []
for gi, g in enumerate(groups):
    a = words[g[0]]["start"] - 0.04
    b = words[groups[gi + 1][0]]["start"] - 0.04 if gi + 1 < len(groups) else DUR
    b = min(b, words[g[-1]]["end"] + 0.45)
    segs = [(a, b)]
    for qa, qb in quiet: segs = [s for x, y in segs for s in ((x, min(y, qa)), (max(x, qb), y)) if s[1] - s[0] > 0.12]
    if not segs: continue
    txt = " ".join(f'<span class="k">{html.escape(t)}</span>' if norm(t) in KEY else html.escape(t)
                   for t in (re.sub(r"[,.?!:]+$", "", words[k]["text"]) for k in g))
    cap.append(f'<div class="sc" id="cg{gi}"><span class="ln">{txt.upper()}</span></div>'.replace('CLASS="K"', 'class="k"').replace("<SPAN", "<span").replace("</SPAN>", "</span>"))
    for x, y in segs:
        js.append(f'tl.set("#cg{gi}", {{opacity: 1}}, {x:.3f}); tl.set("#cg{gi}", {{opacity: 0}}, {y:.3f});')
        js.append(f'tl.fromTo("#cg{gi}", {{scale: 0.92}}, {{scale: 1, duration: 0.12, ease: "back.out(2)", immediateRender: false}}, {x:.3f});')

doc = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <title>Pay Per Estimate Ad</title>
    <script src="vendor/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "Montserrat"; font-weight: 800; src: url("vendor/montserrat-latin-800-normal.woff2") format("woff2"); }}
      @font-face {{ font-family: "Montserrat"; font-weight: 900; src: url("vendor/montserrat-latin-900-normal.woff2") format("woff2"); }}
      @font-face {{ font-family: "Noto Color Emoji"; src: url("vendor/NotoColorEmoji.ttf") format("truetype"); }}
      body {{ margin: 0; background: #000; }}
      #root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; background: #0B1424; font-family: "Montserrat", "Noto Color Emoji", sans-serif; font-weight: 900; color: #fff; }}
      #cam {{ position: absolute; inset: -20px; }}
      .bv {{ position: absolute; left: 20px; top: 20px; width: {W}px; height: {H}px; object-fit: cover; }}
      #shade {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,.35) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 48%, rgba(0,0,0,.55) 72%, rgba(0,0,0,.35) 100%); }}
      #ctadim {{ position: absolute; inset: 0; background: rgba(8,14,26,.62); opacity: 0; }}
      .card {{ position: absolute; inset: 0; overflow: hidden; }}
      .card.dark {{ background: radial-gradient(120% 70% at 50% 45%, #16264A 0%, #0B1424 70%); }}
      .card.light {{ background: radial-gradient(120% 70% at 50% 45%, #FFFFFF 0%, #EEF1F6 80%); color: #0B1424; }}
      .cin {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14px; }}
      .t1 {{ font-size: 132px; line-height: 1; letter-spacing: -2px; }}
      .t2 {{ font-size: 92px; line-height: 1.05; letter-spacing: -1px; position: relative; }}
      .o {{ color: #FF7A1A; }}
      .dim {{ color: #8792A6; }}
      .strike {{ position: absolute; left: -12px; right: -12px; top: 50%; height: 14px; margin-top: -7px; background: #E5242B; border-radius: 7px; transform-origin: 0 50%; }}
      .boxo {{ margin-top: 30px; background: #FF7A1A; color: #fff; font-size: 96px; line-height: 1.04; padding: 26px 40px 20px; border-radius: 22px; text-align: center; box-shadow: 0 18px 50px rgba(255,122,26,.35); }}
      .boxo.big {{ font-size: 86px; }}
      .stepw {{ position: absolute; left: 0; right: 0; top: 330px; display: flex; justify-content: center; z-index: 5; }}
      .pill {{ display: flex; align-items: center; gap: 22px; background: rgba(11,20,36,.86); border: 3px solid rgba(255,255,255,.16); padding: 16px 34px 16px 16px; border-radius: 80px; font-size: 46px; letter-spacing: .5px; }}
      .num {{ width: 70px; height: 70px; border-radius: 50%; background: #FF7A1A; display: flex; align-items: center; justify-content: center; font-size: 44px; }}
      .cal {{ width: 780px; background: #fff; border-radius: 30px; overflow: hidden; color: #0B1424; margin-top: -170px; box-shadow: 0 30px 80px rgba(0,0,0,.45); }}
      .calh {{ background: #FF7A1A; color: #fff; font-size: 44px; padding: 22px 0 18px; text-align: center; letter-spacing: 2px; }}
      .grid {{ display: grid; grid-template-columns: repeat(7, 1fr); gap: 12px; padding: 26px; }}
      .cell {{ height: 74px; border-radius: 14px; background: #EEF1F6; display: flex; align-items: center; justify-content: center; font-size: 30px; font-weight: 800; color: #8792A6; }}
      .cell.hit {{ background: #22304A; color: #fff; }}
      .appt {{ margin-top: 24px; background: #fff; color: #0B1424; border-left: 16px solid #FF7A1A; border-radius: 20px; padding: 22px 36px; box-shadow: 0 20px 60px rgba(0,0,0,.4); }}
      .ah {{ font-size: 50px; }}
      .as {{ font-size: 36px; font-weight: 800; color: #56607A; margin-top: 6px; }}
      .ctaw {{ position: absolute; left: 0; right: 0; top: 560px; z-index: 6; }}
      .ctab {{ display: flex; flex-direction: column; align-items: center; gap: 10px; }}
      .ctab .t2 {{ font-size: 76px; text-shadow: 0 6px 24px rgba(0,0,0,.5); }}
      .ar {{ font-family: "Noto Color Emoji", sans-serif; display: inline-block; font-size: 80px; }}
      .small {{ margin-top: 34px; font-size: 48px; font-weight: 800; background: rgba(255,255,255,.95); color: #0B1424; padding: 18px 34px; border-radius: 60px; }}
      .small b {{ color: #FF7A1A; font-weight: 900; }}
      #caps {{ position: absolute; left: 50px; right: 50px; top: 1300px; height: 150px; z-index: 8; }}
      .sc {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; font-size: 76px; line-height: 1; white-space: nowrap;
             -webkit-text-stroke: 10px #000; paint-order: stroke fill; text-shadow: 0 8px 26px rgba(0,0,0,.55); opacity: 0; }}
      .sc .k {{ color: #FF8A2A; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-width="{W}" data-height="{H}" data-duration="{DUR}">
      <div id="cam">
      {chr(10).join("      " + e for e in el if 'class="clip bv' in e).lstrip()}
      </div>
      <div id="shade"></div>
      <div id="ctadim"></div>
      {chr(10).join("      " + e for e in el if 'class="clip bv' not in e).lstrip()}
      <div id="caps" class="clip" data-start="0" data-duration="{DUR}" data-track-index="70">
        {chr(10).join("        " + c for c in cap).lstrip()}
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
json.dump({"id": "agency-vo-ad"}, open("comp/meta.json", "w"))
open("comp/index.html", "w").write(doc)
json.dump(sfx, open("work/sfx.json", "w"))
print(f"{DUR}s, {len(BROLL)} b-roll, {len(cap)} captions, {len(sfx)} sfx")
