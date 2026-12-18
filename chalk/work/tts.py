# Render the agency script with Kokoro, one line at a time, with set pauses between lines.
import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro('/root/.cache/hyperframes/tts/models/kokoro-v1.0.onnx', '/root/.cache/hyperframes/tts/voices/voices-v1.0.bin')
V, SP = 'am_michael', 1.08
lines = [
 ("If you're a roofer, remodeler, or any home service company doing over half a million a year,", 0.15),
 ("who's tired of chasing dead-end leads,", 0.12),
 ("tired of buying leads that go nowhere,", 0.12),
 ("tired of waiting on referrals just to keep your pipeline alive,", 0.18),
 ("then hear me out.", 0.45),
 ("Don't pay me anything unless you get face-to-face meetings with high-intent homeowners who can actually afford the work.", 0.3),
 ("No monthly retainers.", 0.15),
 ("Only pay per estimate.", 0.45),
 ("Here's how it works:", 0.3),
 ("My team and I generate exclusive homeowner leads for your company,", 0.2),
 ("call them ourselves to make sure they're motivated buyers and financially qualified to move forward with their project,", 0.2),
 ("and book them directly into your calendar,", 0.1),
 ("so you only talk to homeowners who are ready to buy.", 0.45),
 ("If you want us to get you high-intent homeowner estimates, and only pay us when you're face-to-face with them,", 0.2),
 ("click the button below to see if your area's available,", 0.15),
 ("as we only work with one contractor per trade in each area.", 0.6),
]
out, t, segs, sr = [], 0.25, [], 24000
out.append(np.zeros(int(0.25*sr), np.float32))
for txt, gap in lines:
    s, sr = k.create(txt, voice=V, speed=SP, lang='en-us')
    s = s.astype(np.float32)
    # trim silence at edges
    nz = np.where(np.abs(s) > 0.01)[0]
    s = s[max(0, nz[0]-240): nz[-1]+480]
    segs.append({"text": txt, "start": round(t, 3), "end": round(t + len(s)/sr, 3)})
    out += [s, np.zeros(int(gap*sr), np.float32)]
    t += len(s)/sr + gap
sf.write('vo_raw.wav', np.concatenate(out), sr)
json.dump(segs, open('lines.json', 'w'), indent=1)
print(round(t, 2))
