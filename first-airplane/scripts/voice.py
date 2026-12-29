"""Kokoro-82M, offline. Each caption phrase is timed by the pauses/length model of its own line."""
import sys, os, re, json, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from kokoro_onnx import Kokoro
from film import S, R
K = Kokoro(os.environ['KOKORO'] + '/kokoro-v1.0.onnx', os.environ['KOKORO'] + '/voices-v1.0.bin'); SR = 48000; only = {int(q) for q in sys.argv[1:]}; TJ = f'{R}/audio/timing.json'; T = json.load(open(TJ)) if only else {}; full = np.zeros(143 * SR); VOICE, SPEED = 'am_michael', .96
def say(t, sp):
    x, sr = K.create(t, voice=VOICE, speed=sp, lang='en-us'); x = resample_poly(x, SR // 1000, sr // 1000); e = np.abs(x) > .012; a, b = np.argmax(e), len(e) - np.argmax(e[::-1]); return x[max(0, a - 480):b + 2400]
for i, a, d, card, n, cap in S:
    if only and i not in only: x = sf.read(f'{R}/audio/line_{i:02d}.wav')[0]; s = int(T[str(i)]['start'] * SR); full[s:s + len(x)] += x[:len(full) - s]; continue
    ph = n.split('|'); t = ' '.join(ph); W = len(t.split()); sp = .96; lead = .12 if i > 1 else .05
    sents = re.split(r'(?<=\.) ', t); room = d - lead - .15
    for _ in range(12):                       # slow down (never stretch) until the read is under 158 wpm
        X = [say(q, sp) for q in sents]; gap = .30 if len(X) > 1 else 0
        L = sum(map(len, X)) / SR + gap * (len(X) - 1); w = W / L * 60
        if w <= 157 or sp < .74 or L / .97 > room: break
        sp -= .02
    if L > room: gap = max(.12, gap - (L - room) / max(1, len(X) - 1))
    x = np.concatenate([np.concatenate([q, np.zeros(int(gap * SR))]) if k < len(X) - 1 else q for k, q in enumerate(X)]); L = len(x) / SR
    # phrase ends: share of voiced time by letters, then snapped to the quietest point nearby
    e = np.convolve(np.abs(x), np.ones(960) / 960, 'same'); v = np.cumsum(e > .012); tot = v[-1]; ch = [len(re.sub(r'[^a-z]', '', p.lower())) for p in ph]; c = np.cumsum(ch) / sum(ch); ends = []
    for q in c[:-1]:
        k = int(np.searchsorted(v, q * tot)); lo, hi = max(0, k - int(.28 * SR)), min(len(x), k + int(.28 * SR)); ends.append((lo + int(np.argmin(e[lo:hi]))) / SR)
    ends.append(L); st = [0] + ends[:-1]
    sf.write(f'{R}/audio/line_{i:02d}.wav', x, SR, subtype='PCM_16'); T[str(i)] = dict(start=round(a + lead, 3), dur=round(L, 3), shot=d, wpm=round(W / L * 60), speed=round(sp, 2), phrases=[[round(p, 3), round(q, 3)] for p, q in zip(st, ends)])
    print(i, 'shot', d, 'line %.2f' % L, 'slack %.2f' % (d - lead - L), 'wpm', T[str(i)]['wpm'], 'speed %.2f' % sp, [round(q, 2) for q in ends])
    s = int((a + lead) * SR); full[s:s + len(x)] += x[:len(full) - s]
sf.write(f'{R}/audio/voice_dry.wav', full, SR, subtype='PCM_16'); json.dump(T, open(f'{R}/audio/timing.json', 'w'), indent=1)
