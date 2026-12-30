"""edit.py SHOT -> lossless-ish shot file; edit.py join -> film. One ACES 1.3 grade, one grain, cards and captions."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import sys, json, subprocess, math, numpy as np, cv2, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from film import S, R
TEXT = os.environ.get('TEXT', '1') == '1'  # cards and captions burned in; TEXT=0 leaves the picture clean
RD = os.environ['OUT']; W, H = 1080, 1920; cv2.setNumThreads(1); EV = .6
def rd3(p): return rd(p)[..., :3]
def rd(p):
    import OpenEXR; c = OpenEXR.File(p).parts[0].channels; k = [q for q in c if q.endswith(('RGBA', 'RGB', 'Combined'))]
    x = c[k[0]].pixels if k else np.stack([c[q].pixels for q in 'RGBA' if q in c], -1)
    return np.nan_to_num(np.array(x, np.float32), posinf=60, neginf=0)
# ---- grade: scene-linear -> ACEScct (contrast, saturation) -> ACES 1.3 SDR, baked once and used for every frame of the film
def lut():
    p = f'{RD}/grade.npy'
    if os.path.exists(p): return np.load(p)
    import PyOpenColorIO as o; c = o.Config.CreateFromFile(os.environ['OCIO_CONFIG']); lin = [n for n in c.getColorSpaceNames() if n in ('Linear Rec.709', 'Linear')][0]; n = 65; g = np.linspace(0, 1, n, dtype=np.float32); b, gg, r = np.meshgrid(g, g, g, indexing='ij'); L = np.stack([r, gg, b], -1).reshape(-1, 3).copy()
    M = np.array([[.6131, .3395, .0474], [.0702, .9164, .0134], [.0206, .1096, .8698]]); L = L * 1.4; y = (L @ np.array([.2722, .6741, .0537]))[:, None]; L = y + (L - y) * .80; L = .4135 + (L - .4135) * 1.06      # one look: calmer colour, slightly firmer curve
    lin1 = np.where(L > .155251141552511, 2 ** (L * 17.52 - 9.72), (L - .0729055341958355) / 10.5402377416545); lin7 = (lin1 @ np.linalg.inv(M).T).astype(np.float32).copy(); t = o.DisplayViewTransform(src=lin, display='sRGB', view='ACES 1.3'); c.getProcessor(t).getDefaultCPUProcessor().applyRGB(lin7); out = lin7.reshape(n, n, n, 3); tmp = f'{p}.{os.getpid()}.npy'; np.save(tmp, out); os.replace(tmp, p); return out
LUT = lut(); MM = np.array([[.6131, .3395, .0474], [.0702, .9164, .0134], [.0206, .1096, .8698]], np.float32)
def grade(x):
    a = np.maximum((x * 2 ** EV) @ MM.T, 0); a = np.where(a > .0078125, (np.log2(np.maximum(a, 1e-6)) + 9.72) / 17.52, 10.5402377416545 * a + .0729055341958355) / 1.4; q = np.clip(a, 0, 1) * 64; i = np.minimum(q.astype(np.int32), 63); f = q - i; r, g, b = i[..., 0], i[..., 1], i[..., 2]; F = LUT.reshape(-1, 3); k = b * 4225 + g * 65 + r; o = 0
    for db in (0, 1):
        for dg in (0, 1):
            wz = (f[..., 2] if db else 1 - f[..., 2]) * (f[..., 1] if dg else 1 - f[..., 1]); kk = k + db * 4225 + dg * 65; o = o + F[kk] * (wz * (1 - f[..., 0]))[..., None] + F[kk + 1] * (wz * f[..., 0])[..., None]
    return o
rng = np.random.default_rng(35); GR = [cv2.GaussianBlur(rng.normal(size=(H // 1 + 64, W + 64)).astype(np.float32), (0, 0), .75) for _ in range(6)]; GR = [g / g.std() for g in GR]
def grain(x, f): r = np.random.default_rng(f); a, b = r.integers(0, 64, 2); g = GR[f % 6][a:a + H, b:b + W] * (1 if f % 2 else -1); y = x.mean(2); return x + (g * (.008 + .010 * np.clip(1 - np.abs(y - .42) * 1.7, 0, 1)))[..., None]
def sm(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def wob(t, s, a): return a * (.6 * math.sin(t * 1.9 + s) + .3 * math.sin(t * 4.3 + 2 * s) + .1 * math.sin(t * 9.1 + s * 3))
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
def warp(img, z=1., dx=0., dy=0., rot=0., px=None, py=None):
    h, w = img.shape[:2]; k = w / W; c, s = math.cos(rot), math.sin(rot); x = (XX - W / 2) / z; y = (YY - H / 2) / z; u = (x * c - y * s + dx) * k + w / 2 - .5 * (k - 1); v = (x * s + y * c + dy) * k + h / 2 - .5 * (k - 1)
    if px is not None: u = u + px * k; v = v + py * k
    return cv2.remap(img, u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC if abs(k - 1) > .3 else cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
NZ = []
def dust(x, t, amt, y0, col=(.62, .60, .56), v=1., hz=0., mask=None):
    """low ribbons of sand and mist carried across frame: participating haze laid in linear light"""
    if not NZ:
        r = np.random.default_rng(9)
        for sx, sy in ((190, 5), (90, 3), (300, 60)): n = r.normal(size=(H // 2, W * 2)).astype(np.float32); n = cv2.GaussianBlur(np.concatenate([n[:, -500:], n, n[:, :500]], 1), (0, 0), sigmaX=sx / 2, sigmaY=sy / 2)[:, 500:-500]; NZ.append(n / n.std())
    out = 0
    for n, sp, g in ((NZ[0], 520, .5), (NZ[1], 900, .3), (NZ[2], 210, .6)): s = int(t * sp * v) % n.shape[1]; q = np.concatenate([n, n], 1)[:, s:s + W // 1][:, ::1]; out = out + g * cv2.resize(q[:, :W], (W, H), interpolation=cv2.INTER_LINEAR)
    d = (YY / H - y0); band = np.exp(-(np.maximum(d, 0) / .16)) * np.clip((d + .035) / .05, 0, 1) + .25 * np.clip(d / .3, 0, 1); a = np.clip(.10 + .16 * out, 0, .8) * band * amt + hz * np.clip(1 + .25 * out, 0, 2); a = np.clip(a, 0, .85) * (1 if mask is None else mask); a = a[..., None]; return x * (1 - a) + np.array(col, np.float32) * a
def disc(x, cx, cy, r, a, col):
    r2 = r * 1.3; x0, x1, y0, y1 = [int(q) for q in (max(0, cx - r2), min(W, cx + r2), max(0, cy - r2), min(H, cy + r2))]
    if x1 > x0 and y1 > y0: d = np.hypot(XX[y0:y1, x0:x1] - cx, YY[y0:y1, x0:x1] - cy); x[y0:y1, x0:x1] += (np.clip((r - d) / (r * .3) + .5, 0, 1) * a)[..., None] * np.array(col, np.float32)
def motes(x, t):
    r = np.random.default_rng(4)
    for i in range(46): q = r.uniform(0, 1, 6); disc(x, (q[0] * 1.2 - .1 + .012 * math.sin(t * .5 + q[2] * 9) + t * .006 * (q[3] - .3)) % 1.1 * W, ((q[1] + t * .008 * (.4 - q[4])) % 1) * H * .8, 2 + 7 * q[2] ** 3, .030 * (.4 + .6 * math.sin(t * .9 + q[5] * 7) ** 2), (1., .86, .66))
def breath(x, t, B):
    for i, b in enumerate(B):
        for k in range(-1, 4):
            q = t - k * 2.9 - i * 1.25
            if 0 < q < 2.2:
                for j in range(9): u = q - j * .035; rr = np.random.default_rng(j + 20 * i); (u > 0) and disc(x, b[0] * W + (70 + 190 * u) * u * .8 + rr.normal() * 14 * u, (1 - b[1]) * H - 14 * u + rr.normal() * 16 * u, 14 + 62 * u ** .8, .020 * math.exp(-u * 1.5) * min(1, u * 8), (.8, .84, .9))
F1, F2 = '/usr/share/fonts/opentype/inter/Inter-Medium.otf', '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
def text(lines, size, y_bottom=None, y_top=None, x=None, font=F1, gap=1.26):
    f = ImageFont.truetype(font, size); im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); lh = int(size * gap); y = y_top if y_top else y_bottom - lh * (len(lines) - 1) - f.getbbox('Ag')[3]; box = []
    for l in lines: w = d.textlength(l, font=f); X = x if x is not None else (W - w) / 2; assert 50 <= X and X + w <= W - 50, l; d.text((X, y), l, 255, font=f); box.append((y + f.getbbox(l)[1], y + f.getbbox(l)[3])); y += lh
    m = np.asarray(im, np.float32) / 255; s = np.clip(cv2.GaussianBlur(np.roll(m, 3, 0), (0, 0), 7) * 2.7, 0, 1); return m, s, box
def wrap(t, n):
    L = ['']
    for w in t.split(): L = L + [w] if len(L[-1]) + len(w) + 1 > n and L[-1] else L[:-1] + [(L[-1] + ' ' + w).strip()]
    if len(L) == 2:                                        # even two-line breaks
        w = t.split(); L = min(([' '.join(w[:i]), ' '.join(w[i:])] for i in range(1, len(w))), key=lambda q: max(map(len, q)))
    return L
def put(x, T, a): m, s, _ = T; x *= (1 - .40 * s * a)[..., None]; x[:] = x * (1 - m * a)[..., None] + (m * a * .975)[..., None]
def cards(card):
    L = []
    for q in card.split('. '): L += wrap(q if q.endswith('.') else q + '.', 30)
    if len(' '.join(L)) <= 26: L = [' '.join(L)]
    return L
def halo(v, z):
    """soft edges belong to the nearer surface: give the pixels around it its depth and motion, so blur travels with the thing that is blurred"""
    r = int(os.environ.get('HALO', 0));
    if not r: return v, z
    h, w = z.shape; Z, U = z.copy(), v.copy(); a, b = np.pad(z, r, mode='edge'), np.pad(v, ((r, r), (r, r), (0, 0)), mode='edge')
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy > r * r + 1: continue
            q = a[r + dy:r + dy + h, r + dx:r + dx + w]; m = q < Z * .97; Z[m] = q[m]; U[m] = b[r + dy:r + dy + h, r + dx:r + dx + w][m]
    return U, Z
def vec(p):
    """renderer's motion (pixels per frame, to previous / next) and depth"""
    import OpenEXR; c = {k: v for q in OpenEXR.File(p, separate_channels=True).parts for k, v in q.channels.items()}; g = lambda e: np.nan_to_num(np.array(c['ViewLayer.' + e].pixels, np.float32)); return halo(np.stack([g('Vector.' + q) for q in 'XYZW'], -1), g('Depth.Z'))
def reproject(x, y, z, w, h, C, D):
    """pixel (x, y) at depth z seen by camera C -> position and depth in camera D; pixel centres, y down"""
    M, Q, N, R = (np.array(k) for k in (C['M'], C['P'], np.linalg.inv(D['M']), D['P'])); T = (N @ M).astype(np.float32); a = ((x + .5) / w * 2 - 1 + Q[0, 2]) / Q[0, 0] * z; b = (1 - (y + .5) / h * 2 + Q[1, 2]) / Q[1, 1] * z
    p = [T[i, 0] * a + T[i, 1] * b - T[i, 2] * z + T[i, 3] for i in range(3)]; d = np.maximum(-p[2], 1e-3); return ((((R[0, 0] * p[0] + R[0, 2] * p[2]) / d + 1) / 2 * w - .5).astype(np.float32), ((1 - (R[1, 1] * p[1] + R[1, 2] * p[2]) / d) / 2 * h - .5).astype(np.float32), d.astype(np.float32))
def splat(c, q, n):
    """in-between by view synthesis: push both neighbours' depth to the new camera, then look every output pixel up in both renders, keeping only samples whose depth agrees (near surface first, then what is behind it)"""
    h, w = c['A'].shape[:2]; K = 2; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); hh, ww = h * K, w * K; big = np.float32(1e4); near, far = np.full(hh * ww, np.inf, np.float32), np.zeros(hh * ww, np.float32); un = np.zeros((hh * ww, 2), np.float32); src = []
    for (v, z), cam, t, ch in ((c['va'], c['ca'], q * n, 2), (c['vb'], c['cb'], (q - 1) * n, 0)):
        z = np.minimum(z, big); u = np.stack([-v[..., ch], v[..., ch + 1]], -1); x, y, d = reproject(xx, yy, z, w, h, cam, c['ct']); x = ((x + u[..., 0] * t + .5) * K - .5).ravel(); y = ((y + u[..., 1] * t + .5) * K - .5).ravel(); d = d.ravel(); o = np.argsort(-d); u = u.reshape(-1, 2)
        x0, y0 = np.floor(x[o]).astype(np.int32), np.floor(y[o]).astype(np.int32); src.append((z, cam, t))
        for dx in (0, 1):
            for dy in (0, 1):
                X, Y = x0 + dx, y0 + dy; ok = (X >= 0) & (X < ww) & (Y >= 0) & (Y < hh); i = Y[ok] * ww + X[ok]; s_ = o[ok]; B = np.full(hh * ww, np.inf, np.float32); B[i] = d[s_]; J = np.zeros(hh * ww, np.int32); J[i] = s_; m = B < near; near[m] = B[m]; un[m] = u[J[m]]; B = np.zeros(hh * ww, np.float32); B[i[::-1]] = d[s_[::-1]]; far = np.maximum(far, B)
    near, far = near.reshape(hh, ww), far.reshape(hh, ww); un = un.reshape(hh, ww, 2); far = cv2.dilate(far, np.ones((5, 5)))
    for _ in range(40):
        if far.min() > 0: break
        far = np.where(far > 0, far, cv2.dilate(far, np.ones((5, 5))))
    far[far <= 0] = big; near = np.where(np.isfinite(near), near, far); Yt, Xt = np.mgrid[0:hh, 0:ww].astype(np.float32); Xt, Yt = (Xt + .5) / K - .5, (Yt + .5) / K - .5; num = np.zeros((hh, ww, 3), np.float32); den = np.zeros((hh, ww, 1), np.float32)
    for D, u, pr in ((near, un, 1.), (far, None, .001)):
        for I, (z, cam, t), g in ((c['A'], src[0], 1 - q), (c['B'], src[1], q)):
            x, y, e = reproject(Xt, Yt, D, w, h, c['ct'], cam)
            if u is not None: x = x - u[..., 0] * t; y = y - u[..., 1] * t
            S = cv2.remap(I, x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); zs = cv2.remap(z, x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); lo = cv2.remap(cv2.erode(z, np.ones((3, 3))), x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
            k = np.exp(-(np.abs(zs - e) / (.03 * e)) ** 2) * np.where(lo < .93 * e, .06, 1.) * ((x > -.6) & (x < w - .4) & (y > -.6) & (y < h - .4)); k = (pr * k * g)[..., None].astype(np.float32); num += np.maximum(S, 0) * k; den += k
    # seen by neither neighbour: grow it in from what is visible around it
    bad = den[..., 0] < 2e-5; o = num / np.maximum(den, 1e-9); o[bad] = 0; ok = (~bad).astype(np.float32); m = bad.copy()
    for sg in (1.5, 4, 12, 40):
        if not m.any(): break
        wt = cv2.GaussianBlur(ok, (0, 0), sg); fl = cv2.GaussianBlur(o * ok[..., None], (0, 0), sg) / np.maximum(wt, 1e-6)[..., None]; g_ = m & (wt > .08); o[g_] = fl[g_]; m &= ~g_
    nb = cv2.dilate((bad | (den[..., 0] < .02)).astype(np.uint8), np.ones((5, 5))) > 0; md = cv2.medianBlur(o.astype(np.float32), 5); sp = nb & (np.abs(np.log2(np.maximum(o, 0) + .03) - np.log2(np.maximum(md, 0) + .03)).max(2) > .35); o[sp] = md[sp]
    return cv2.resize(o, (W, H), interpolation=cv2.INTER_AREA)
def rigid(c, q):
    """in-between for the flight shots: still / machine moving as one body / free flow, whichever the two neighbours agree on"""
    A, B = c['A'], c['B']; h, w = A.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); lg = lambda v: np.log2(np.maximum(v, 0) + .03).astype(np.float32)
    if 'H' not in c:
        la, lb = lg(A).mean(2), lg(B).mean(2); hp = lambda v: np.clip((v - cv2.GaussianBlur(v, (0, 0), 14)) * 60 + 128, 0, 255).astype(np.uint8); ga, gb = hp(la), hp(lb); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); c['f'], c['r'] = dis.calc(ga, gb, None), dis.calc(gb, ga, None)
        ch = (np.abs(la - lb) > .10).astype(np.uint8); pt = cv2.goodFeaturesToTrack(ga, 1400, .01, 4, mask=cv2.dilate(ch, np.ones((9, 9)))); H_ = np.eye(3)
        if pt is not None and len(pt) > 30:
            p2, st, _ = cv2.calcOpticalFlowPyrLK(ga, gb, pt, None, winSize=(25, 25), maxLevel=3); st = st.ravel() > 0; mv_ = np.linalg.norm((p2 - pt)[:, 0], axis=1) > .35; k = st & mv_
            if k.sum() > 20: M, inl = cv2.findHomography(pt[k], p2[k], cv2.RANSAC, 1.0); H_ = M if M is not None and inl.sum() > 15 else H_
        c['H'] = H_
    r = lambda I, mx, my: cv2.remap(I, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); H_ = c['H']; hx = lambda M: ((M[0, 0] * xx + M[0, 1] * yy + M[0, 2]) / (M[2, 0] * xx + M[2, 1] * yy + M[2, 2]), (M[1, 0] * xx + M[1, 1] * yy + M[1, 2]) / (M[2, 0] * xx + M[2, 1] * yy + M[2, 2])); f1, f2 = hx(H_), hx(np.linalg.inv(H_)); C = [(A, B)]
    C.append((r(A, xx + (f2[0] - xx) * q, yy + (f2[1] - yy) * q), r(B, xx + (f1[0] - xx) * (1 - q), yy + (f1[1] - yy) * (1 - q)))); C.append((r(A, xx - c['f'][..., 0] * q, yy - c['f'][..., 1] * q), r(B, xx - c['r'][..., 0] * (1 - q), yy - c['r'][..., 1] * (1 - q))))
    E = np.stack([cv2.GaussianBlur((np.abs(lg(a) - lg(b)) ** 1).max(2), (0, 0), 2.2) + p_ for (a, b), p_ in zip(C, (0, .004, .012))], -1); w_ = np.exp(-E / .018 + (E.min(-1) / .018)[..., None]); w_ /= w_.sum(-1, keepdims=True); return sum((a * (1 - q) + b * q) * w_[..., i:i + 1] for i, (a, b) in enumerate(C)).astype(np.float32)
def shot(sid):
    if sid == 10: os.environ.setdefault('HALO', '1')      # the one moving shot with shallow focus
    i, a0, dur, card, nar, cap = [s for s in S if s[0] == sid][0]; n = dur * 30; d = f'{RD}/s{sid:02d}'; mv = MOVES.get(sid, {}); still = os.path.exists(f'{d}/still_0.exr'); C = [c for c in json.load(open(f'{R}/audio/cues.json')) if c[3] == sid]
    tc = text(cards(card), 46, y_top=int(H * .135), x=78, font=F2, gap=1.24); ts = [text(wrap(c[2], 24), 62, y_bottom=int(H * .812)) for c in C]; assert all(t[2][-1][1] <= H * .82 for t in ts) and tc[2][0][0] >= H * .12
    if still:
        I = [rd3(p) for p in sorted(glob.glob(f'{d}/still_*.exr'))]; Z = rd(f'{d}/depth.exr')[..., 0]; Z = cv2.resize(Z, (W, H), interpolation=cv2.INTER_LINEAR); meta = json.load(open(f'{d}/meta.json')); D = 1 / np.clip(Z, .05, 60); NEAR = (1 - np.exp(-(np.clip(Z, 0, 200) / 9) ** 2)).astype(np.float32); D = cv2.GaussianBlur(cv2.dilate(D, np.ones((15, 15))), (0, 0), 30); D = D - np.percentile(D, mv.get('pivot', 60)); D = np.clip(D / max(1e-6, np.percentile(np.abs(D), 96)), -1.15, 1.15) * .72
    else:
        fr = {int(os.path.basename(p)[1:5]): p for p in glob.glob(f'{d}/f*.exr')}; cuts = [0] + mv.get('cuts', []) + [n]; pl = [rd3(p) for p in sorted(glob.glob(f'{d}/plate_*.exr'))]; ks = sorted(fr); cache = {}; cams = None if pl else json.load(open(f'{RD}/s{sid:02d}/cams.json'))
        lo = [cv2.resize(p, (648, 1152), interpolation=cv2.INTER_AREA) for p in pl]
        def get(k):
            if not pl: return rd3(fr[k])
            m = rd(fr[k]); q = lo[sum(k >= c for c in cuts[1:-1])]; a = cv2.GaussianBlur(cv2.erode(np.clip(m[..., 3], 0, 1), np.ones((9, 9)), borderType=cv2.BORDER_REPLICATE), (0, 0), 2.5)[..., None]; return q * (1 - a) + m[..., :3] * a
        def full(f):
            if f in fr: return get(f)
            a = max(k for k in ks if k <= f); b = min(k for k in ks if k > f); q = (f - a) / (b - a)
            if cache.get('k') != (a, b): cache.clear(); cache.update(k=(a, b), A=get(a), B=get(b)); (None if pl else cache.update(va=vec(fr[a]), vb=vec(fr[b]), ca=cams[str(a)], cb=cams[str(b)]))
            cache['ct'] = cams and cams[str(f)]      # every in-between has its own camera
            return rigid(cache, q) if pl else splat(cache, q, b - a)
    os.makedirs(f'{RD}/cut', exist_ok=True); out = f'{RD}/cut/s{sid:02d}.mkv'; sel = [int(q) for q in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
    p = None if sel else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-qp', '6', '-g', '30', '-threads', '1', out + '.tmp.mkv'], stdin=subprocess.PIPE)
    for f in sel or range(n):
        t = f / 30; u = f / (n - 1); e = .5 * u + .5 * sm(u); z = (1.05 if still else 1.012 if mv.get('drift') else 1.) * (1 + mv.get('push', 0) * e); z *= mv.get('zoom', 1); hx, hy = wob(t, 1, 4) * mv.get('drift', 0) + mv.get('off', (0, 0))[0], wob(t, 5, 4) * mv.get('drift', 0) + mv.get('off', (0, 0))[1]; ro = wob(t, 3, .0016) * mv.get('drift', 0)
        if mv.get('shake'): g = .5 + 1. * sm((t - .7) / 1.5); z *= 1.045; hx += g * (wob(t * 2.6, 2, 9) + wob(t * 6, 4, 3)); hy += g * (wob(t * 2.9, 7, 9) + wob(t * 6.7, 1, 3)); ro += .012 * sm(t / 3) + wob(t * 2.2, 6, .004) * g
        if still:
            k = 2 * e - 1; mx, my = mv.get('move', (0, 0)); base = I[0]
            if len(I) > 1:
                sc = mv['rack']; q = float(np.interp(t, [s_[0] for s_ in sc], [s_[1] for s_ in sc])); j = min(int(q), len(I) - 2); w_ = sm(q - j); base = I[j] * (1 - w_) + I[j + 1] * w_
            px, py = D * mx * k, D * my * k
            if mv.get('flutter'): am = np.clip((XX / W - .55) / .4, 0, 1) * np.clip((YY / H - .45) / .3, 0, 1); px = px + am * 4.5 * np.sin(YY / 95 - t * 9) * (.6 + .4 * math.sin(t * 2.3)); py = py + am * 2.5 * np.sin(YY / 70 + XX / 120 - t * 11)
            x = warp(base, z, hx + mv.get('pan', (0, 0))[0] * k, hy + mv.get('pan', (0, 0))[1] * k, ro, px.astype(np.float32), py.astype(np.float32))
        elif pl:
            j = sum(f >= c for c in cuts[1:-1]); c_ = full(f); lg = lambda v: np.log2(np.maximum(v, 0) + .03); df = np.abs(cv2.GaussianBlur(lg(c_) - lg(lo[j]), (0, 0), 1.2)).max(2); w_ = cv2.GaussianBlur(cv2.dilate(np.clip((df - .07) / .10, 0, 1), np.ones((5, 5))), (0, 0), 1.6)
            w_ = np.clip(cv2.resize(w_, (W, H), interpolation=cv2.INTER_LINEAR), 0, 1)[..., None]; up = cv2.resize(c_, (W, H), interpolation=cv2.INTER_CUBIC); up = up + .15 * (up - cv2.GaussianBlur(up, (0, 0), 1.3)); x = pl[j] * (1 - w_) + np.maximum(up, 0) * w_
        else:
            x = full(f)                       # rendered frames to full size first, so they sit on the same pixel grid as the in-betweens
            if x.shape[0] != H: x = cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC)
        if mv.get('dust'): x = dust(x if x.shape[0] == H else cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC), t, mv['dust'] * (1 if not mv.get('shake') else .5 + sm((t - .5) / 2)), mv.get('hor', .5), v=mv.get('wind', 1.), hz=mv.get('haze', 0.) * (1 if not mv.get('shake') else sm((t - .5) / 2.5)), mask=NEAR if still else None)
        if not still: x = warp(x, z, hx, hy, ro)
        x = np.maximum(x, 0).astype(np.float32)
        if mv.get('motes'): motes(x, t)
        if still and meta['breath']: breath(x, t, meta['breath'])
        y = grade(x).astype(np.float32)
        if x.shape[0] and not still and not pl: b = cv2.GaussianBlur(y, (0, 0), 1.4); y = y + .35 * (y - b)
        y = grain(y, a0 * 30 + f); T = a0 + t; ca = sm((t - .05) / .25) * (1 if dur <= 5 else 1 - sm((t - min(dur - .4, 4.6)) / .4))
        if sid == 1: ca = 1.
        if sid == 16: ca = sm((T - C[-1][0]) / .15)       # card lands as the line is spoken, so the caption need not repeat it
        if TEXT and ca > 0: put(y, tc, ca)
        for c, tt in zip(C, ts):
            if TEXT and c[0] <= T < c[1] and sid != 1 and not (sid == 16 and c is C[-1]): put(y, tt, 1.)
        o = (np.clip(y, 0, 1) * 255 + .5).astype(np.uint8)
        if sel: Image.fromarray(o).save(f'{RD}/cut/s{sid:02d}_{f:03d}.png')
        else: p.stdin.write(o.tobytes())
    if p: p.stdin.close(); assert p.wait() == 0; os.replace(out + '.tmp.mkv', out)
MOVES = {1: dict(push=.04, dust=.55, hor=.545), 2: dict(drift=1.4, move=(7, 0), push=.01, dust=.45, hor=.40, haze=.03, wind=.6), 3: dict(move=(13, 0), motes=1), 4: dict(move=(5, 0), push=.02, motes=1, rack=[(0, 0), (3.4, 0), (6.6, 2), (10, 2)]), 5: dict(move=(8, 0), pan=(14, 0), motes=1), 6: dict(pan=(0, 34), motes=1), 7: dict(flutter=1), 8: dict(push=.055), 9: dict(pan=(21, 0), push=.03), 10: {}, 11: dict(cuts=[112, 238]), 12: dict(dust=.5, hor=.5), 13: dict(zoom=1.13, off=(-62, 44), push=.05, drift=1., dust=.35, hor=.60), 14: dict(push=.03, dust=.8, hor=.545), 15: dict(cuts=[60, 120], dust=.6, hor=.57), 16: dict(shake=1, dust=.8, hor=.52, haze=.05, wind=1.9), 17: dict(move=(6, 0), rack=[(0, 0), (.8, 0), (2.4, 2), (5, 2)]), 18: dict(push=.09)}
if __name__ == '__main__':
    if sys.argv[1] == 'join':
        open(f'{RD}/cut/l.txt', 'w').write(''.join(f"file '{RD}/cut/s{s[0]:02d}.mkv'\n" for s in S)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{RD}/cut/l.txt', '-i', f'{R}/audio/mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-b:v', '17M', '-maxrate', '20M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-t', '143', '-movflags', '+faststart', f'{R}/first-airplane.mp4'], check=True)
    else: shot(int(sys.argv[1]))
