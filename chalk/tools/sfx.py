"""Synthesize the chalk sounds: a dry scratch for each stroke/word, a felt swoosh for each eraser wipe."""
import json, sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
SR = 48000; dur = float(sys.argv[2]); cues = json.load(open(sys.argv[1]))
out = np.zeros(int(SR * dur) + SR, np.float32); rng = np.random.default_rng(3)
bp = butter(4, [1800, 7500], "bandpass", fs=SR, output="sos"); lp = butter(2, 1400, "lowpass", fs=SR, output="sos")
for kind, t, d in cues:
    n = int(SR * d); i0 = int(SR * t)
    if kind == "chalk":
        x = sosfilt(bp, rng.normal(0, 1, n))
        # irregular stroke rhythm: chalk catches and releases several times a second
        rate = rng.uniform(7, 12); ph = np.cumsum(np.full(n, rate / SR)) + rng.random()
        am = 0.35 + 0.65 * np.abs(np.sin(np.pi * ph)) ** 3 * (0.7 + 0.3 * rng.random(n))
        env = np.minimum(1, np.minimum(np.arange(n) / (0.02 * SR), (n - np.arange(n)) / (0.04 * SR)))
        seg = x * am * env * 0.035
    else:
        x = sosfilt(lp, rng.normal(0, 1, n)); env = np.sin(np.pi * np.arange(n) / n) ** 1.5
        seg = x * env * 0.22
    out[i0:i0 + n] += seg.astype(np.float32)
sf.write(sys.argv[3], np.stack([out, out], 1)[: int(SR * dur)], SR)
