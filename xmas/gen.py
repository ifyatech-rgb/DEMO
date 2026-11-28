"""Christmas-lights ad in the style of the client's reference (assets/ref.mp4): full take, no cuts.
- "this home" x3 and "the display": split screen, client's home photo on top, speaker below, caption on the seam
- "all have in common?" and the area: white text cards
- key lines as big boxed captions (yellow; "spending" red), everything else small white captions on the chest
- untangling / ladders / hardware store: animated scenes (no stock footage reachable)
- punch-ins on key lines; CTA "TAP THE BUTTON BELOW" with arrows to the end."""
import html, json, os, re, shutil, subprocess
ROOT = os.path.dirname(os.path.abspath(__file__)); os.chdir(ROOT)
W, H = 1080, 1920
DUR = round(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "assets/source.mp4"], capture_output=True, text=True).stdout) - 0.04, 3)
words = json.load(open("work/transcript.json"))
def clean(t): return re.sub(r"[^a-z0-9']", "", t.lower())
def at(p, after=0.0):
    toks = [clean(x) for x in p.split()]
    for i in range(len(words)):
        if words[i]["start"] >= after - 1e-6 and [clean(w["text"]) for w in words[i:i + len(toks)]] == toks: return words[i]["start"]
    raise SystemExit(f"not found: {p}")
def end(p, after=0.0):
    i = [k for k in range(len(words)) if words[k]["start"] >= at(p, after) - 1e-6][0] + len(p.split()) - 1
    return words[i]["end"]
el, js, sfx, quiet = [], [], [], []      # quiet: windows where the small captions step aside
def fx(n, t, v): sfx.append((n, round(max(0, t), 3), v))
def clip(gid, a, b, inner, track, cls="", style=""):
    el.append(f'<div class="clip {cls}" id="{gid}" data-start="{a:.3f}" data-duration="{b - a:.3f}" data-track-index="{track}" style="{style}">{inner}</div>')

# ---------------- split screens: home photo on top, speaker below ----------------
H1, H2, H3 = at("this home"), at("this home", 1.9), at("and this home")
SPLITS = [("home1", H1, H2, "THIS HOME"), ("home2", H2, H3, "THIS HOME"), ("home3", H3, at("all have") - 0.02, "AND THIS HOME")]
D0 = at("the display") - 0.02
SPLITS.append(("home2", D0, at("tap the button") - 0.1, "THE DISPLAY"))
POS = {"home1": "50% 60%", "home2": "50% 55%", "home3": "50% 62%"}
for n, (img, a, b, cap) in enumerate(SPLITS):
    clip(f"sp{n}", a, b, f'<div class="top"><img id="spi{n}" src="assets/{img}.jpg" style="object-position:{POS[img]}"/></div>'
                         f'<div class="seam">{cap}</div>', 20 + n, "split")
    js.append(f'tl.fromTo("#spi{n}", {{scale: 1.04}}, {{scale: 1.12, duration: {b - a:.3f}, ease: "none"}}, {a:.3f});')
    js.append(f'tl.fromTo("#sp{n} .seam", {{scale: 0.7, opacity: 0}}, {{scale: 1, opacity: 1, duration: 0.15, ease: "back.out(2)"}}, {a:.3f});')
    js.append(f'tl.set("#split-speaker", {{opacity: 1}}, {a:.3f}); tl.set("#split-speaker", {{opacity: 0}}, {b:.3f});')
    fx("whoosh", a - 0.05, 0.1); quiet.append((a, b))

# ---------------- white text cards ----------------
def card(gid, a, b, inner):
    ghost, body = inner.split('</div>', 1)[0] + '</div>', inner.split('</div>', 1)[1]
    clip(gid, a, b, f'{ghost}<div class="cin" id="{gid}i">{body}</div>', 30, "wcard")
    js.append(f'tl.fromTo("#{gid}i", {{scale: 0.85, opacity: 0}}, {{scale: 1, opacity: 1, duration: 0.18, ease: "back.out(2)"}}, {a:.3f});')
    js.append(f'tl.fromTo("#{gid} .ghost", {{x: -30}}, {{x: 30, duration: {b - a:.3f}, ease: "none"}}, {a:.3f});')
    fx("pop", a, 0.12); quiet.append((a, b))
GHOST = '<div class="ghost">' + "<br>".join(["HAPPY HOLIDAYS LIGHTS"] * 9) + "</div>"
card("c-common", at("all have") - 0.02, at("none of") - 0.05, GHOST + '<div class="bt">ALL HAVE</div><div class="bt yb">IN COMMON?</div>')
card("c-area", at("fraser") - 0.08, at("we will") - 0.05, GHOST + '<div class="pin">📍</div><div class="bt">FRASER</div><div class="bt yb">VALLEY</div>')

# ---------------- animated cutaways ----------------
U0, L0, R0, R1 = at("untangling") - 0.05, at("freezing") - 0.05, at("and running") - 0.05, at("and you instead") - 0.05
def bulbs(path_pts, cols):
    return "".join(f'<g class="bulb"><circle cx="{x}" cy="{y}" r="22" fill="{cols[k % len(cols)]}"/><circle cx="{x}" cy="{y}" r="34" fill="{cols[k % len(cols)]}" opacity="0.25"/></g>' for k, (x, y) in enumerate(path_pts))
import math, random
rr = random.Random(4); pts = []
for k in range(46):
    ang = k * 0.9 + rr.uniform(-0.4, 0.4); rad = 120 + 300 * abs(math.sin(k * 0.37)) + rr.uniform(-40, 40)
    pts.append((round(540 + rad * math.cos(ang)), round(820 + rad * 1.1 * math.sin(ang))))
tangle_path = "M" + " ".join(f"{px} {py}" for px, py in pts)
SCN = {
 "untangle": (U0, L0, f'<svg viewBox="0 0 1080 1920" class="full"><defs><radialGradient id="ug"><stop offset="0" stop-color="#3A2A1C"/><stop offset="1" stop-color="#120C08"/></radialGradient></defs>'
              f'<rect width="1080" height="1920" fill="url(#ug)"/><g id="tg"><path id="tp" d="{tangle_path}" fill="none" stroke="#2E6B35" stroke-width="12" stroke-linejoin="round"/>'
              + bulbs(pts[::2], ["#FFE9A8", "#FF4D4D", "#4CD964", "#FFE9A8"]) + '</g></svg>', "untangling"),
 "ladder": (L0, R0, '<svg viewBox="0 0 1080 1920" class="full"><defs><linearGradient id="lg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9FB3C8"/><stop offset="1" stop-color="#E8EEF4"/></linearGradient></defs>'
              '<rect width="1080" height="1920" fill="url(#lg)"/><path d="M0 520 L1080 380 L1080 470 L0 610 Z" fill="#3B4656"/><path d="M0 500 L1080 360 L1080 392 L0 532 Z" fill="#fff"/>'
              '<g id="lad"><path d="M330 1920 L560 470 M560 1920 L760 450" stroke="#B9C2CC" stroke-width="30" stroke-linecap="round"/>'
              + "".join(f'<path d="M{330 + 230 * k / 8 + 0} {1920 - 1450 * k / 8} L{560 + 200 * k / 8} {1920 - 1470 * k / 8}" stroke="#B9C2CC" stroke-width="22"/><path d="M{330 + 230 * k / 8} {1904 - 1450 * k / 8} L{560 + 200 * k / 8} {1904 - 1470 * k / 8}" stroke="#fff" stroke-width="10" stroke-linecap="round"/>' for k in range(1, 8))
              + '</g>' + "".join(f'<circle class="flake" cx="{rr.randint(0, 1080)}" cy="{rr.randint(-200, 1900)}" r="{rr.randint(5, 13)}" fill="#fff" opacity="0.9"/>' for _ in range(70)) + '</svg>', "freezing on ladders"),
 "store": (R0, R1, '<svg viewBox="0 0 1080 1920" class="full"><rect width="1080" height="1920" fill="#1B2638"/><rect x="90" y="380" width="900" height="760" rx="20" fill="#2B3A55"/>'
              '<rect x="140" y="420" width="800" height="150" rx="16" fill="#E5484D"/><text x="540" y="522" text-anchor="middle" class="sg">HARDWARE</text>'
              '<rect x="160" y="640" width="320" height="460" fill="#8FB3D9" opacity="0.6"/><rect x="600" y="640" width="320" height="460" fill="#8FB3D9" opacity="0.6"/><rect x="0" y="1140" width="1080" height="780" fill="#3A4556"/>'
              '<g id="cart"><path d="M300 1300 H360 L410 1520 H700 L750 1360 H390" fill="none" stroke="#fff" stroke-width="20" stroke-linejoin="round" stroke-linecap="round"/>'
              '<circle cx="440" cy="1590" r="34" fill="#fff"/><circle cx="660" cy="1590" r="34" fill="#fff"/>'
              + "".join(f'<path d="M{150 - k * 40} {1380 + k * 60} H{280 - k * 40}" stroke="#FFD400" stroke-width="12" stroke-linecap="round"/>' for k in range(3)) + '</g></svg>', "running to the hardware store"),
}
for n, (k, (a, b, svg, lab)) in enumerate(SCN.items()):
    clip(f"sc{n}", a, b, f'{svg}<div class="slab">{lab}</div>', 40 + n, "scene")
    js.append(f'tl.fromTo("#sc{n}", {{opacity: 0}}, {{opacity: 1, duration: 0.1}}, {a:.3f});')
    js.append(f'tl.fromTo("#sc{n} .full", {{scale: 1.0}}, {{scale: 1.08, duration: {b - a:.3f}, ease: "none"}}, {a:.3f});')
    fx("whoosh", a - 0.05, 0.1); quiet.append((a, b))
js.append(f'tl.fromTo("#tg", {{rotation: -6, svgOrigin: "540 960"}}, {{rotation: 6, svgOrigin: "540 960", duration: 0.25, yoyo: true, repeat: {int((L0 - U0) / 0.25)}, ease: "sine.inOut"}}, {U0:.3f});')
js.append(f'tl.fromTo("#sc0 .bulb", {{opacity: 1}}, {{opacity: 0.35, duration: 0.12, yoyo: true, repeat: 9, stagger: {{each: 0.04, from: "random"}}, ease: "none"}}, {U0:.3f});')
js.append(f'tl.fromTo("#sc1 .flake", {{y: -80}}, {{y: 260, x: 40, duration: {R0 - L0:.3f}, ease: "none"}}, {L0:.3f});')
js.append(f'tl.fromTo("#lad", {{x: -6}}, {{x: 6, duration: 0.06, yoyo: true, repeat: {int((R0 - L0) / 0.06)}, ease: "none", svgOrigin: "540 1900"}}, {L0:.3f});')
js.append(f'tl.fromTo("#cart", {{x: -700}}, {{x: 160, duration: {R1 - R0 - 0.2:.3f}, ease: "power2.out"}}, {R0:.3f});')

# ---------------- big boxed captions on key lines ----------------
def big(gid, a, b, inner, sound="pop"):
    clip(gid, a, b, f'<div class="bigc" id="{gid}i">{inner}</div>', 50, "bigw")
    js.append(f'tl.fromTo("#{gid}i", {{scale: 1.6, opacity: 0}}, {{scale: 1, opacity: 1, duration: 0.14, ease: "back.out(2.2)"}}, {a:.3f});')
    if sound: fx(sound, a, 0.12)
    quiet.append((a, b))
big("b-did", at("we did") - 0.03, end("for them") + 0.3, '<div class="bt">WE DID IT</div><div class="bt yb">FOR THEM</div>')
big("b-same", at("we will") - 0.03, end("for you", at("we will")) + 0.25, '<div class="bt">WE WILL DO</div><div class="bt yb">THE SAME</div>')
big("b-tired", at("tired") - 0.03, at("hours") - 0.02, '<div class="bt">TIRED OF</div><div class="bt rb">SPENDING</div>')
big("b-hours", at("hours"), end("hours") + 0.25, '<div class="bt huge">HOURS</div>', sound=None)
big("b-credit", at("full credit") - 0.03, end("full credit") + 0.3, '<div class="bt yb">FULL CREDIT</div>')
C0 = at("tap the button") - 0.05
clip("cta", C0, DUR, '<div class="ctaw"><div class="bt"><span class="ar" id="ar1">👇</span> TAP <span class="ar" id="ar2">👇</span></div>'
                     '<div class="bt yb">THE BUTTON</div><div class="bt yb">BELOW</div><div class="ctas" id="ctas">to get a free quote</div></div>', 60, "bigw")
js.append(f'tl.fromTo("#cta .ctaw", {{scale: 1.5, opacity: 0}}, {{scale: 1, opacity: 1, duration: 0.16, ease: "back.out(2)"}}, {C0:.3f});')
js.append(f'tl.fromTo("#ar1, #ar2", {{y: -10}}, {{y: 14, duration: 0.3, yoyo: true, repeat: {int((DUR - C0) / 0.3)}, ease: "sine.inOut"}}, {C0 + 0.2:.3f});')
js.append(f'tl.fromTo("#ctas", {{opacity: 0}}, {{opacity: 1, duration: 0.15}}, {at("to get", C0):.3f});')
fx("ding", C0, 0.14); quiet.append((C0, DUR))

# ---------------- punch-ins on the speaker (snap, like the reference) ----------------
PUNCH = [(0.0, 1.0), (at("none of"), 1.16), (at("we did") - 0.03, 1.0), (at("we will") - 0.03, 1.14), (at("so if"), 1.0),
         (at("tired") - 0.03, 1.12), (at("and you instead") - 0.05, 1.0), (at("full credit") - 0.03, 1.12), (D0, 1.0), (C0, 1.06)]
for t, s in PUNCH: js.append(f'tl.set("#sv", {{scale: {s}}}, {t:.3f});')
js.append(f'tl.fromTo("#sv", {{scale: 1.0}}, {{scale: 1.05, duration: {H1:.3f}, ease: "none", immediateRender: false}}, 0);')

# ---------------- small captions (2-3 words, white, black outline) ----------------
groups, cur = [], []
for k, w in enumerate(words):
    if cur and (len(cur) >= 3 or re.search(r"[.,?!]$", words[cur[-1]]["text"]) or w["start"] - words[cur[-1]]["end"] > 0.3): groups.append(cur); cur = []
    cur.append(k)
groups.append(cur)
cap = []
for gi, g in enumerate(groups):
    a = words[g[0]]["start"] - 0.03; b = words[groups[gi + 1][0]]["start"] - 0.03 if gi + 1 < len(groups) else DUR
    b = min(b, words[g[-1]]["end"] + 0.35)
    segs = [(a, b)]
    for qa, qb in quiet: segs = [s for x, y in segs for s in ((x, min(y, qa)), (max(x, qb), y)) if s[1] - s[0] > 0.12]
    if not segs: continue
    txt = " ".join(re.sub(r"[,.?!]+$", "", words[k]["text"]) for k in g)
    cap.append(f'<div class="sc" id="cg{gi}">{html.escape(txt)}</div>')
    for x, y in segs: js.append(f'tl.set("#cg{gi}", {{opacity: 1}}, {x:.3f}); tl.set("#cg{gi}", {{opacity: 0}}, {y:.3f});')

doc = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <title>Christmas Lights Ad</title>
    <script src="vendor/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "Montserrat"; font-weight: 800; src: url("vendor/montserrat-latin-800-normal.woff2") format("woff2"); }}
      @font-face {{ font-family: "Montserrat"; font-weight: 900; src: url("vendor/montserrat-latin-900-normal.woff2") format("woff2"); }}
      @font-face {{ font-family: "Noto Color Emoji"; src: url("vendor/NotoColorEmoji.ttf") format("truetype"); }}
      body {{ margin: 0; background: #000; }}
      #root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; background: #000; font-family: "Montserrat", "Noto Color Emoji", sans-serif; font-weight: 900; color: #fff; }}
      #sv {{ position: absolute; inset: 0; width: {W}px; height: {H}px; object-fit: cover; transform-origin: 50% 37%; }}
      #split-speaker {{ position: absolute; left: 0; top: 960px; width: {W}px; height: 960px; overflow: hidden; opacity: 0; }}
      #sv2 {{ position: absolute; left: 0; top: -400px; width: {W}px; height: {H}px; }}
      .split {{ position: absolute; left: 0; top: 0; width: {W}px; height: 960px; }}
      .top {{ position: absolute; inset: 0; overflow: hidden; }}
      .top img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
      .seam {{ position: absolute; left: 0; right: 0; top: 920px; text-align: center; font-size: 66px; -webkit-text-stroke: 9px #000; paint-order: stroke fill; z-index: 3; }}
      .wcard {{ position: absolute; inset: 0; background: #fff; overflow: hidden; }}
      .ghost {{ position: absolute; left: -100px; right: -100px; top: 120px; color: #F4F4F4; z-index: 0; font-size: 120px; line-height: 1.6; white-space: nowrap; text-align: center; }}
      .cin {{ position: absolute; left: 0; right: 0; top: 0; bottom: 0; justify-content: center; display: flex; flex-direction: column; align-items: center; gap: 10px; }}
      .pin {{ font-family: "Noto Color Emoji", sans-serif; font-size: 120px; }}
      .bt {{ font-size: 110px; line-height: 1.02; color: #fff; -webkit-text-stroke: 12px #000; paint-order: stroke fill; white-space: nowrap; text-align: center; }}
      .bt.yb {{ background: #FFE600; color: #fff; padding: 4px 22px 0; border-radius: 8px; }}
      .bt.rb {{ background: #E5242B; color: #fff; padding: 4px 22px 0; border-radius: 8px; }}
      .bt.huge {{ font-size: 170px; color: #fff; }}
      .bigw {{ position: absolute; left: 0; right: 0; top: 1150px; }}
      .bigc, .ctaw {{ display: flex; flex-direction: column; align-items: center; gap: 8px; }}
      .ar {{ font-family: "Noto Color Emoji", sans-serif; display: inline-block; font-size: 90px; -webkit-text-stroke: 0; }}
      .ctas {{ font-size: 56px; font-weight: 800; -webkit-text-stroke: 7px #000; paint-order: stroke fill; opacity: 0; }}
      .scene {{ position: absolute; inset: 0; overflow: hidden; }}
      .full {{ position: absolute; inset: 0; width: {W}px; height: {H}px; }}
      .sg {{ font: 900 96px Montserrat; fill: #fff; letter-spacing: 6px; }}
      .slab {{ position: absolute; left: 0; right: 0; top: 1240px; text-align: center; font-size: 60px; font-weight: 900; -webkit-text-stroke: 8px #000; paint-order: stroke fill; }}
      #caps {{ position: absolute; left: 60px; right: 60px; top: 1210px; height: 120px; }}
      .sc {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-size: 62px; white-space: nowrap; -webkit-text-stroke: 8px #000; paint-order: stroke fill; opacity: 0; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-width="{W}" data-height="{H}" data-duration="{DUR}">
      <video id="sv" class="clip" src="assets/source.mp4" muted playsinline data-start="0" data-duration="{DUR}" data-track-index="0"></video>
      <div id="split-speaker"><video id="sv2" class="clip" src="assets/source.mp4" muted playsinline data-start="0" data-duration="{DUR}" data-track-index="1"></video></div>
      {chr(10).join("      " + e for e in el).lstrip()}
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
os.makedirs("comp/assets", exist_ok=True)
if not os.path.exists("comp/vendor"): shutil.copytree("../edit_v2/remotion/f45/vendor", "comp/vendor")
for f in ("package.json", "hyperframes.json"): shutil.copy(f"../edit_v2/remotion/f45/{f}", f"comp/{f}")
json.dump({"id": "xmas-ad"}, open("comp/meta.json", "w"))
for f in ("source.mp4", "home1.jpg", "home2.jpg", "home3.jpg"): shutil.copy(f"assets/{f}", f"comp/assets/{f}")
open("comp/index.html", "w").write(doc)
json.dump(sfx, open("work/sfx.json", "w"))
print(f"{DUR}s, {len(SPLITS)} splits, {len(SCN)} scenes, {len(cap)} captions, {len(sfx)} sfx")
