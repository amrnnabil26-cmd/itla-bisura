"""Phrase times -> subtitles.srt, with every rule asserted. If a recogniser is given (ASR=folder), word times come from the audio itself."""
import json, re, os, sys, difflib, numpy as np, soundfile as sf
from film import S, R
T = json.load(open(f'{R}/audio/timing.json')); LEAD = .15; norm = lambda w: re.sub(r'[^a-z]', '', w.lower())
if os.environ.get('ASR'):
    import sherpa_onnx as so
    M = os.environ['ASR']; rec = so.OfflineRecognizer.from_nemo_ctc(model=f'{M}/model.int8.onnx', tokens=f'{M}/tokens.txt', num_threads=1); err = 0; tot = 0; D = {}
    for i, a, d, card, n, cap in S:
        x, sr = sf.read(f'{R}/audio/line_{i:02d}.wav', dtype='float32'); s = rec.create_stream(); s.accept_waveform(sr, x); rec.decode_stream(s); tk, ts = s.result.tokens, s.result.timestamps; hw = []
        for k, t in zip(tk, ts):
            if k[:1] in ' ▁' or not hw: hw.append([k.strip(' ▁'), t])
            else: hw[-1][0] += k
        hw = [(norm(w), t) for w, t in hw if norm(w)]; ph = n.split('|'); sw = [(norm(w), j) for j, p in enumerate(ph) for w in p.split() if norm(w)]; m = difflib.SequenceMatcher(None, [w for w, _ in sw], [w for w, _ in hw], False); hit = {b.a + q: b.b + q for b in m.get_matching_blocks() for q in range(b.size)}; tot += len(sw); err += len(sw) - len(hit)
        if len(hit) < len(sw): print(i, 'heard:', ' '.join(w for w, _ in hw))
        P = T[str(i)]['phrases']; f = 0
        for j in range(len(ph)):
            k0 = [k for k, (_, q) in enumerate(sw) if q == j][0]
            h_ = hit.get(k0, hit[k0 - 1] + 1 if k0 - 1 in hit and hit[k0 - 1] + 1 < len(hw) else None)      # misheard first word: take whatever was heard right after the phrase before
            if j and h_ is None: print('  no time for', i, ph[j])
            if j and h_ is not None: t = max(0, hw[h_][1] - .06); D[f'{i}.{j}'] = round(t - P[j][0], 2); P[j][0] = round(t, 3); P[j - 1][1] = round(t, 3)
        T[str(i)]['phrases'] = P
    print(f'recogniser: {tot - err}/{tot} words matched; phrase starts moved by up to {max(map(abs, D.values())):.2f}s, median {np.median(list(map(abs, D.values()))):.2f}s'); json.dump(T, open(f'{R}/audio/timing.json', 'w'), indent=1)
C = []
for i, a, d, card, n, cap in S:
    t = T[str(i)]; ph = cap.split('|'); assert len(ph) == len(t['phrases']), i
    for j, (p, (b, e)) in enumerate(zip(ph, t['phrases'])):
        s0 = t['start'] + b + (LEAD if j == 0 else 0); s1 = t['start'] + e if j < len(ph) - 1 else min(t['start'] + e + .35, a + d - .04); C.append([s0, s1, p, i])
for c, q in zip(C, C[1:]): c[1] = min(c[1], q[0])
fm = lambda t: '%02d:%02d:%02d,%03d' % (t // 3600, t // 60 % 60, t % 60, round(t % 1 * 1000) % 1000)
with open(f'{R}/subtitles.srt', 'w') as f:
    for k, (a, b, p, i) in enumerate(C, 1): f.write(f'{k}\n{fm(a)} --> {fm(b)}\n{p}\n\n')
sh = {s[0]: s for s in S}; assert all(len(c[2]) <= 42 and sh[c[3]][1] <= c[0] < c[1] <= sh[c[3]][1] + sh[c[3]][2] for c in C); json.dump(C, open(f'{R}/audio/cues.json', 'w')); print(len(C), 'cues; words per cue', sorted({len(c[2].split()) for c in C}), 'shortest %.2fs' % min(c[1] - c[0] for c in C), 'fastest %.0f chars/s' % max(len(c[2]) / (c[1] - c[0]) for c in C), [c[2] for c in C if c[1] - c[0] < .7])
