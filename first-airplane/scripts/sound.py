"""Voice chain, wind/room/engine beds synthesised from noise and firing pulses, one sustained low bed under the last 30 s. -14 LUFS, -1 dBTP."""
import numpy as np, soundfile as sf, subprocess, re, sys
from scipy.signal import butter, sosfilt, fftconvolve
from film import S, R
SR = 48000; N = 143 * SR; rng = np.random.default_rng(3); t = np.arange(N) / SR
f = lambda x, k, a: sosfilt(butter(2, a, k, fs=SR, output='sos'), x)
v = sf.read(f'{R}/audio/voice_dry.wav')[0][:N]; v = f(v, 'high', 75); v = v + .22 * f(v, 'band', [140, 300]) + .12 * f(v, 'high', 5000)
e = np.sqrt(np.convolve(v * v, np.ones(960) / 960, 'same')) + 1e-6; g = np.minimum(1, (.11 / e) ** .45); g = np.convolve(g, np.ones(2400) / 2400, 'same'); v = v * g; v /= np.abs(v).max(); ir = np.zeros(int(.16 * SR)); k = np.arange(len(ir)) / SR; ir = rng.normal(size=len(ir)) * np.exp(-k / .035); ir[:300] = 0; ir /= np.sqrt((ir ** 2).sum()); v = v + .035 * fftconvolve(v, ir)[:N]
sf.write(f'{R}/narration.wav', v / np.abs(v).max() * .84, SR, subtype='PCM_24'); L = np.zeros((N, 2)); W = np.zeros((N, 2)); slow = lambda s: np.interp(t, np.arange(0, 144, s), rng.uniform(0, 1, len(np.arange(0, 144, s))))
for c in (0, 1): n = rng.normal(size=N); W[:, c] = f(n, 'band', [90, 420]) * (.35 + .65 * slow(1.7)) * 1.2 + f(n, 'band', [500, 1400]) * slow(.9) ** 2 * .55
RM = np.stack([f(rng.normal(size=N), 'band', [60, 240]) for _ in (0, 1)], 1); out = {1: 1., 2: .8, 8: .5, 9: .4, 10: .5, 11: .5, 12: .8, 13: .9, 14: 1., 15: 1., 16: 1.9}
def env(a, d, r=.05): x = np.zeros(N); i, j = int(a * SR), int((a + d) * SR); x[i:j] = 1; q = int(r * SR); return np.convolve(x, np.ones(q) / q, 'same')
for i, a, d, *_ in S:
    m = env(a, d)[:, None]; L += W * m * .050 * out[i] if i in out else RM * m * (.030 if i != 18 else .045)
ph = np.cumsum(1025 / 60 * 2 * (1 + .012 * (slow(.4) - .5))) / SR; fire = np.exp(-((ph % 1) * 9)) * (1 + .5 * (np.floor(ph) % 4 == 0)) ; nz = rng.normal(size=N); eng = f(fire * (1 + .5 * nz), 'band', [55, 900]) + .25 * f(nz, 'band', [250, 900]) * (.5 + .5 * np.sin(2 * np.pi * 350 / 60 * 2 * t)) ; chain = f(nz * (np.sin(2 * np.pi * 137 * t) > .8), 'band', [1800, 4200]) * .10; eng = eng + chain; eng /= np.abs(eng).max()
def add(x, a, d, g, pan=(0, 0)): s = env(a, d, .06) * np.interp(t, [a, a + d], g); p = np.interp(t, [a, a + d], pan); L[:, 0] += x * s * np.sqrt((1 - p) / 2); L[:, 1] += x * s * np.sqrt((1 + p) / 2)
add(eng, 0, 3, (.14, .30), (.1, .3)); add(eng, 114, 8, (.26, .06), (-.1, .1)); add(eng, 122, 2, (.09, .10), (-.4, .2)); add(eng, 124, 1.2, (.2, .12)); add(eng, 126, 2, (.10, .30))
def thud(a, g, lo=60, hi=420, dec=.12): i = int(a * SR); n = int(.8 * SR); k = np.arange(n) / SR; x = f(rng.normal(size=n), 'band', [lo, hi]) * np.exp(-k / dec) * g; L[i:i + n] += x[:, None]
thud(124.95, .5, 40, 300); L[int(125 * SR):int(126 * SR)] += (f(rng.normal(size=SR), 'band', [700, 3000]) * np.exp(-np.arange(SR) / SR / .35) * .05)[:, None]
for a, g, lo, hi, de in ((129.9, .5, 60, 500, .12), (130.8, .7, 90, 1600, .06), (131.3, .5, 200, 2400, .05), (131.9, .8, 50, 700, .16), (132.35, .5, 300, 2600, .05), (132.8, .35, 80, 900, .1)): thud(a, g, lo, hi, de)
bed = np.zeros((N, 2))
for fr, g in ((55, .5), (82.41, .35), (110, .3), (164.81, .12), (220, .05)):
    for c in (0, 1): bed[:, c] += g * np.sin(2 * np.pi * fr * (1 + (.0012 if c else -.0012)) * t + c) * (.8 + .2 * np.sin(2 * np.pi * t / (7 + fr / 40)))
L += bed * (np.interp(t, [113, 121, 139, 142, 143], [0, 1, 1, .7, 0]) * .040)[:, None]
b = f(L[:, 0] * 0 + v, 'low', 12); du = np.sqrt(np.convolve(v * v, np.ones(9600) / 9600, 'same')); du = 1 - .45 * np.clip(du / .08, 0, 1); mix = v[:, None] / np.sqrt((v ** 2)[np.abs(v) > .02].mean()) * .14 + L * du[:, None] * .75; fd = np.interp(t, [0, .02, 142.6, 143], [0, 1, 1, 0]); mix *= fd[:, None]
sf.write(f'{R}/audio/mix_raw.wav', mix / max(1, np.abs(mix).max() / .95), SR, subtype='PCM_24'); I = f'{R}/audio/mix_raw.wav'; F = 'acompressor=threshold=-16dB:ratio=2.2:attack=8:release=160'
def meas(inp, pre=''):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-i', inp, '-af', pre + 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary')[-1]; return float(re.search(r'I:\s+(-?[\d.]+)', o)[1]), float(re.search(r'Peak:\s+(-?[\d.]+)', o)[1])
gain = -14 - meas(I, F + ',')[0]
for _ in range(4):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', I, '-af', f'{F},volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.84:level=false:attack=3:release=60,aresample=48000', '-c:a', 'pcm_s24le', f'{R}/audio/mix.wav'], check=True); m = meas(f'{R}/audio/mix.wav'); gain += -14 - m[0]
    if abs(m[0] + 14) < .15: break
print('mix LUFS %.1f, true peak %.1f dB' % m)
