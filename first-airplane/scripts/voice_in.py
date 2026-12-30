"""Recorded lines (voice/line_NN.m4a) -> trimmed, level-matched, placed on the film's clock. Run captions.py with ASR= next."""
import re, json, subprocess, tempfile, os, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from film import S, R
SR = 48000; T = {}; full = np.zeros(143 * SR); X = {}
def lufs(p): return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'apad=pad_dur=1,ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr)[-1])
for i, a, d, card, n, cap in S:
    p = tempfile.mktemp('.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/voice/line_{i:02d}.m4a', '-ac', '1', '-ar', '48000', '-c:a', 'pcm_f32le', p], check=True)
    x = sf.read(p)[0]; e = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, 'same')); k = np.where(e > e.max() * .008)[0]; x = x[max(0, k[0] - 480):k[-1] + 1440].copy(); x[:240] *= np.linspace(0, 1, 240); x[-960:] *= np.linspace(1, 0, 960)
    clip = np.abs(x) > .985; run = max((len(r) for r in ''.join('1' if c else '0' for c in clip).split('0')), default=0); sf.write(p, x, SR, subtype='FLOAT'); g = -23 - lufs(p); x *= 10 ** (g / 20); os.remove(p)
    lead = .12 if i > 1 else .05; L = len(x) / SR
    if L > d - lead - .02: lead = max(.0, d - .02 - L)
    assert L + lead <= d, (i, L, d); ph = n.split('|'); W = len(n.replace('|', ' ').split()); e = np.convolve(np.abs(x), np.ones(960) / 960, 'same'); v = np.cumsum(e > e.max() * .05); c = np.cumsum([len(re.sub('[^a-z]', '', q.lower())) for q in ph]); c = c / c[-1]; ends = []
    for q in c[:-1]: k = int(np.searchsorted(v, q * v[-1])); lo, hi = max(0, k - 13440), min(len(x), k + 13440); ends.append((lo + int(np.argmin(e[lo:hi]))) / SR)
    ends.append(L); T[str(i)] = dict(start=round(a + lead, 3), dur=round(L, 3), shot=d, wpm=round(W / L * 60), phrases=[[round(s, 3), round(t, 3)] for s, t in zip([0] + ends[:-1], ends)])
    sf.write(f'{R}/audio/line_{i:02d}.wav', x, SR, subtype='PCM_24'); s = int((a + lead) * SR); full[s:s + len(x)] += x; print(f'{i:2d} length {L:5.2f} of {d:2d}  spare {d - lead - L:4.2f}  wpm {T[str(i)]["wpm"]}  gain {g:+.1f} dB  longest clipped run {run}')
sf.write(f'{R}/audio/voice_dry.wav', full, SR, subtype='PCM_24'); json.dump(T, open(f'{R}/audio/timing.json', 'w'), indent=1)
