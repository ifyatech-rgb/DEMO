"""Voice (cleaned, -14 LUFS) + light festive music bed ducked ~-24 dB under the voice + soft SFX."""
import json, re, subprocess
run = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
lufs = lambda f: float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-i", f, "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
DUR = 27.68
run("-i", "assets/source.mp4", "-vn", "-af", f"highpass=f=80,afftdn=nr=8:nf=-35,equalizer=f=300:t=q:w=1.2:g=-2,equalizer=f=3500:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=100:makeup=2,atrim=0:{DUR}", "-ar", "48000", "-ac", "2", "work/vo_raw.wav")
run("-i", "work/vo_raw.wav", "-af", f"volume={-14 - lufs('work/vo_raw.wav'):.2f}dB,alimiter=limit=0.85:level=false", "work/vo.wav")
cues = json.load(open("work/sfx.json")); ins, fc = [], []
for k, (n, t, v) in enumerate(cues):
    ins += ["-i", f"../edit/assets/sfx/{n}.wav"]; ms = int(t * 1000)
    fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v * 0.8:.3f},adelay={ms}|{ms}[s{k}]")
fc.append("".join(f"[s{k}]" for k in range(len(cues))) + f"amix=inputs={len(cues)}:normalize=0,apad=whole_dur={DUR},atrim=0:{DUR}[o]")
run(*ins, "-filter_complex", ";".join(fc), "-map", "[o]", "work/sfx.wav")
run("-t", f"{DUR}", "-i", "assets/music.mp3", "-i", "work/vo.wav", "-filter_complex",
    f"[0:a]aresample=48000,aformat=channel_layouts=stereo,lowpass=f=6000,afade=t=in:d=0.5,afade=t=out:st={DUR - 1}:d=1[m];[1:a]aformat=channel_layouts=stereo[sc];"
    "[m][sc]sidechaincompress=threshold=0.05:ratio=4:attack=15:release=300[bed]", "-map", "[bed]", "work/music_raw.wav")
run("-i", "work/music_raw.wav", "-af", f"volume={-38 - lufs('work/music_raw.wav'):.2f}dB", "work/music.wav")
run("-i", "work/vo.wav", "-i", "work/music.wav", "-i", "work/sfx.wav", "-filter_complex", "[0:a][1:a][2:a]amix=inputs=3:normalize=0[m]", "-map", "[m]", "work/mix_raw.wav")
run("-i", "work/mix_raw.wav", "-af", f"volume={-14 - lufs('work/mix_raw.wav'):.2f}dB,alimiter=limit=0.85:level=false", "work/final.wav")
print("final", lufs("work/final.wav"), "LUFS")
