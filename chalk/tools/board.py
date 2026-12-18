"""Paint the chalkboard plate (1080x1920): wall, wood frame, worn green slate with old eraser smudges, chalk tray.
Writes comp/assets/board.jpg (full plate) - the eraser wipes reuse the same plate so wiped areas match exactly."""
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter
W, H = 1080, 1920
rng = np.random.default_rng(7)
TOP, BOT = 150, 1730          # slate area (frame rails above/below)
img = np.zeros((H, W, 3), np.float32)

# wall
img[:] = np.array([226, 218, 200], np.float32)
img += gaussian_filter(rng.normal(0, 6, (H, W)), 30)[..., None]

# slate: deep green, low-frequency mottling + old erased chalk haze + fine grain
g = np.array([44, 84, 66], np.float32)
slate = np.ones((BOT - TOP, W, 3), np.float32) * g
mott = gaussian_filter(rng.normal(0, 1, (BOT - TOP, W)), 60); mott /= np.abs(mott).max()
slate += mott[..., None] * np.array([7, 9, 8])
haze = np.zeros((BOT - TOP, W), np.float32)
im = Image.new("L", (W, BOT - TOP), 0); d = ImageDraw.Draw(im)
for _ in range(70):                       # old eraser swirls
    cx, cy = rng.uniform(0, W), rng.uniform(0, BOT - TOP); r = rng.uniform(60, 260)
    a0 = rng.uniform(0, 360); d.arc([cx - r, cy - r * 0.6, cx + r, cy + r * 0.6], a0, a0 + rng.uniform(60, 200), fill=int(rng.uniform(20, 55)), width=int(rng.uniform(20, 70)))
for _ in range(25):                       # long horizontal wipe streaks
    y = rng.uniform(0, BOT - TOP); x0 = rng.uniform(-200, W); d.line([x0, y, x0 + rng.uniform(300, 900), y + rng.uniform(-30, 30)], fill=int(rng.uniform(15, 40)), width=int(rng.uniform(40, 110)))
haze = gaussian_filter(np.asarray(im, np.float32) / 255, 14)
haze *= 0.6 + 0.4 * gaussian_filter(rng.random((BOT - TOP, W)), 2)
slate += haze[..., None] * np.array([80, 92, 86])
slate += rng.normal(0, 3.2, (BOT - TOP, W, 1))
# soft vignette on the slate
yy, xx = np.mgrid[0:BOT - TOP, 0:W]
v = 1 - 0.22 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - (BOT - TOP) / 2) / ((BOT - TOP) / 2)) ** 2)
slate *= v[..., None]
img[TOP:BOT] = slate

def wood(y0, y1, shade=1.0):
    h = y1 - y0
    base = np.array([150, 96, 52], np.float32) * shade
    grain = gaussian_filter(rng.normal(0, 1, (h, W)), (0.8, 40)); grain /= np.abs(grain).max()
    w = np.ones((h, W, 3)) * base + grain[..., None] * np.array([26, 18, 10])
    w += np.linspace(14, -22, h)[:, None, None]          # top highlight -> bottom shadow
    img[y0:y1] = w
wood(TOP - 38, TOP)                                       # top rail
img[TOP:TOP + 10] *= np.linspace(0.6, 1, 10)[:, None, None]
wood(BOT, BOT + 26, 0.95)                                 # bottom rail
wood(BOT + 26, BOT + 80, 1.05)                            # tray lip
img[BOT + 26:BOT + 34] *= 0.7
img[BOT + 80:BOT + 110] *= np.linspace(0.55, 1, 30)[:, None, None]   # tray shadow on wall

out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(out)
# chalk dust along the tray and a few chalk sticks + an eraser
dust = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(dust)
for _ in range(900):
    x = rng.uniform(40, W - 40); y = rng.uniform(BOT + 34, BOT + 62); r = rng.uniform(1, 4)
    dd.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(60, 160)))
dust = dust.filter(ImageFilter.GaussianBlur(1.6))
out = Image.composite(Image.new("RGB", (W, H), (235, 232, 222)), out, dust)
d = ImageDraw.Draw(out)
def stick(x, y, L, col):
    d.rounded_rectangle([x, y, x + L, y + 14], 6, fill=col); d.rounded_rectangle([x + 2, y + 1, x + L - 2, y + 5], 3, fill=tuple(min(255, c + 18) for c in col))
stick(560, BOT + 40, 120, (240, 238, 230)); stick(700, BOT + 44, 70, (236, 230, 216)); stick(800, BOT + 41, 96, (240, 214, 90))
d.rounded_rectangle([250, BOT + 22, 470, BOT + 62], 10, fill=(38, 38, 40)); d.rounded_rectangle([250, BOT + 50, 470, BOT + 64], 6, fill=(200, 196, 186))
out.save(sys.argv[1], quality=94)
print("ok")
