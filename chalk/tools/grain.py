"""Chalk grain mask (white RGBA, alpha = coverage): fine paper-tooth holes so strokes read as chalk on slate."""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
rng = np.random.default_rng(4); W, H = 1080, 1920
n = gaussian_filter(rng.random((H, W)), 0.7) * 0.6 + zoom(gaussian_filter(rng.random((H // 3, W // 3)), 1.0), 3, order=1)[:H, :W] * 0.4
n = (n - n.mean()) / n.std()
a = np.clip(0.78 + 0.42 * n, 0, 1)          # mostly solid, with speckled gaps
a = np.where(rng.random((H, W)) < 0.06, a * 0.25, a)
img = np.zeros((H, W, 4), np.uint8); img[..., :3] = 255; img[..., 3] = (a * 255).astype(np.uint8)
Image.fromarray(img).save(sys.argv[1])
