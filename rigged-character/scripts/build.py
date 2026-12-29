"""Builds mesh, armature, weights, corrective keys and animation; saves .blend and .glb
   python build.py            (needs: pip install bpy numpy)"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from geo import *
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
SKIN, HAIR, HI, IRIS, IRIS2, TOP = 'D79A66', '1D1719', '3B3034', 'E8861E', '8A3508', '1F7F85'
DENIM = '46568A'
lerp = lambda a, b, t: a + (b - a) * t
def interp(T, x):
    if x <= T[0][0]: return T[0][1:]
    for a, b in zip(T, T[1:]):
        if x <= b[0]:
            u = (x - a[0]) / (b[0] - a[0]); return tuple(lerp(p, q, u) for p, q in zip(a[1:], b[1:]))
    return T[-1][1:]
def bez(a, b, c, d, t): return tuple((1-t)**3*p + 3*t*(1-t)**2*q + 3*t*t*(1-t)*r + t**3*s for p, q, r, s in zip(a, b, c, d))
XA, DA, YA = Vector((S, 0, 0)), Vector((0, S, 0)), Vector((0, 0, S))   # unit axes: right, away, up
RIGID, BODY = {}, []     # rigid object -> bone ; objects that get automatic weights

# ================================================================ HEAD
# silhouette is the reference face_path()
prof = [bez((0, -118), (60, -118), (99, -90), (101, -30), i / 14) for i in range(15)] \
     + [bez((101, -30), (106, 38), (86, 74), (34, 100), i / 14) for i in range(1, 15)] + [bez((34, 100), (24, 106), (12, 108), (0, 108), i / 6) for i in range(1, 7)]
rings = []
for x, y in prof[1:-1]:
    fwd = x * .93; back = x * .98; c = (back - fwd) / 2 + max(0, y - 40) * -.12
    rings.append(oval(P(0, y, c), XA * x, DA * (fwd + back) / 2, 64, 2.15))
head = obj('Head', loft(rings), [mat('Skin', SKIN, attr=True)]); RIGID[head] = 'head'
hb = BVHTree.FromPolygons([v.co for v in head.data.vertices], [p.vertices[:] for p in head.data.polygons])
def on(x, y, lift=0.):
    """point on the front of the face"""
    h, n, _, _ = hb.ray_cast(P(x, y, -400), Vector((0, 1, 0))); return h + n * lift * S, n
a = head.data.color_attributes.new('Blush', 'FLOAT_COLOR', 'POINT')
for v in head.data.vertices:
    k = 0
    if v.co.y < 0:
        for s in (-1, 1): k = max(k, .42 * max(0, 1 - ((v.co.x / S - s * 60) ** 2 + ((GROUND - v.co.z / S) - 49) ** 2) ** .5 / 30))
    a.data[v.index].color = (k, k, k, 1)
for s in (-1, 1):
    e = obj('Ear' + '.RL'[s] if 0 else 'Ear.' + ('L' if s > 0 else 'R'), ball(P(s * 105, 14, 6), XA * 18, DA * 10, YA * 27), [mat('SkinPlain', SKIN)]); RIGID[e] = 'head'
    q = [P(s * (107 + 9 * math.cos(t)), 14 - 13 * math.sin(t), -5.5) for t in [(-.9 + i * .26) for i in range(12)]]
    o = obj('EarLine.' + ('L' if s > 0 else 'R'), tube(q, [(1.3 * S,) * 2] * 12, 6), [mat('EarInk', '8A5636', '8A5636')], line=0); RIGID[o] = 'head'
def line_on_face(name, pts, w, m):
    q = [on(x, y, .3)[0] for x, y in pts]; n = len(q)
    r = [(w * S * (1 if 0 < i < n - 1 else .5),) * 2 for i in range(n)]
    o = obj(name, tube(q, r, 8), [m], line=0); RIGID[o] = 'head'; return o
line_on_face('Mouth', [(-24 + i * 3, 76 + math.sin(i * .75) * .7 + abs(i - 8) * .45) for i in range(17)], 1.9, ink())
line_on_face('Nose', [bez((-6, 50), (-3, 55), (3, 55), (6, 50), i / 8) for i in range(9)], 1.6, mat('NoseInk', '65401F', '65401F'))

# ---- eyes: a real eyeball in a socket, lids are shells that turn on their own bone
R = 43.; EY = {}; LID = {}
for s in (-1, 1):
    tag = '.L' if s > 0 else '.R'
    p, n = on(s * 45, 8); n = Vector((n.x * .55, n.y, 0)).normalized()
    fx = n; ax = Vector((0, 0, 1)).cross(fx).normalized()          # local forward, hinge axis
    if ax.x < 0: ax = -ax
    up = Vector((0, 0, 1))
    def rim(C, wx, ph):                        # where the eyeball surface meets the face, as an angle from the forward axis
        lo, hi_ = .05, 1.45
        for _ in range(24):
            t = (lo + hi_) / 2; q = C + (fx * math.cos(t) + (ax * wx * math.cos(ph) + up * math.sin(ph)) * math.sin(t)) * R * S
            h = hb.ray_cast(q - fx * -200 * S, -fx)[0]; out_ = h is None or (h - q).dot(fx) < 0
            lo, hi_ = (t, hi_) if out_ else (lo, t)
        return lo, q
    lo_, hi2 = 5., 30.
    for _ in range(24):                        # sink the eyeball until the opening is as tall as drawn
        dp = (lo_ + hi2) / 2; C = p - fx * (R - dp) * S; hh = (rim(C, 1, math.pi / 2)[1] - rim(C, 1, -math.pi / 2)[1]).length / S / 2
        lo_, hi2 = (dp, hi2) if hh < 32.5 else (lo_, dp)
    lo_, hi2 = .5, 1.1
    for _ in range(24):                        # and as wide
        WX = (lo_ + hi2) / 2; ww = (rim(C, WX, 0)[1] - rim(C, WX, math.pi)[1]).length / S / 2; lo_, hi2 = (WX, hi2) if ww < 30.5 else (lo_, WX)
    RIM = [rim(C, WX, i / 48 * math.tau) for i in range(48)]; TOPA, BOTA = RIM[12][0], RIM[36][0]
    def band(u, v, k):                         # ink rim hugging the eyeball, thin enough for the lids to slide over
        a = v * math.tau; w = 3.6 + 1.6 * max(0, math.sin(a)); t0 = RIM[int(round(v * 48)) % 48][0]; t = t0 + math.radians(lerp(-w * 1.15, 7, u)); r = R + .35 + .45 * k
        return C + (fx * math.cos(t) + (ax * WX * math.cos(a) + up * math.sin(a)) * math.sin(t)) * r * S
    v_, f_ = [], []
    for k in (0, 1):
        for u in range(5): v_ += [band(u / 4, i / 48, k) for i in range(48)]
    order = [0, 1, 2, 3, 4, 9, 8, 7, 6, 5]     # closed ring: outer skin, then back along the inner skin
    for a_, b_ in zip(order, order[1:] + order[:1]):
        for i in range(48): f_.append([a_ * 48 + i, a_ * 48 + (i + 1) % 48, b_ * 48 + (i + 1) % 48, b_ * 48 + i])
    o = obj('EyeRing' + tag, (v_, f_), [ink()], line=0); RIGID[o] = 'head'
    EY[s] = (C, fx.copy())
    def eb(th, ph, r=R, D=Vector((0, -1, 0))):                      # polar about the gaze axis
        X = Vector((1, 0, 0)); q = (D * math.cos(th) + (X * math.cos(ph) + up * math.sin(ph)) * math.sin(th)) * r * S; return C + q + ax * q.dot(ax) * (WX - 1)
    TH = [0.10, .155, .16, .24, .33, .425, .43, .485, .49, .6, .75, .9, 1.1, 1.4, 1.8, 2.3, 2.8]
    g = loft([[eb(t, j / 40 * math.tau) for j in range(40)] for t in TH])
    ms = [mat('Pupil', '0F080A', '0F080A'), mat('IrisLight', 'F79A2B', 'F79A2B'), mat('Iris', 'E07A18', 'E07A18'), mat('IrisRim', '6B2A08', '6B2A08'), mat('Sclera', 'FFFBF8', 'D9CDD6')]
    def ef(i, p):
        k = i // 40; return 0 if k < 2 or i >= 16 * 40 and p.center.y < C.y - R * .9 * S else 1 if k < 4 and p.center.z < C.z + 2 * S else 2 if k < 5 else 3 if k < 7 else 4
    o = obj('Eye' + tag, g, ms, ef, line=2.6); RIGID[o] = 'eye' + tag
    hl = []
    for ang, th, r in ((2.25, .26, 6.5), (-.75, .27, 2.9)):
        c = eb(th, ang, R + .15); nn = (c - C).normalized(); u = nn.cross(up).normalized(); hl.append(ball(c, u * r * S, nn * .5 * S, u.cross(nn) * r * 1.12 * S, 18, 6))
    o = obj('EyeShine' + tag, join(*hl), [mat('Shine', 'FFFFFF', 'FFFFFF')], line=0); RIGID[o] = 'eye' + tag
    def lp(al, be, r): return C + (ax * WX * math.cos(be) + (fx * math.cos(al) + up * math.sin(al)) * math.sin(be)) * r * S
    rd = math.radians; e0 = TOPA - rd(5); l0 = -BOTA - rd(3); LID[s] = (math.degrees(e0) + 13, math.degrees(-l0) - 9)
    B = lambda v: rd(lerp(12, 168, v))
    lid = shell(lambda u, v, k: lp(e0 + u * rd(78), B(v), R + 1.1 + 1.0 * k), 10, 26)
    o = obj('LidUp' + tag, lid, [mat('SkinPlain', SKIN)], line=0); RIGID[o] = 'lid_up' + tag
    lash = shell(lambda u, v, k: lp(e0 - rd(3) + u * rd(4 + 9 * math.sin(math.pi * v) ** .6), B(v), R + .8 + 2.6 * k), 3, 26)
    o = obj('Lash' + tag, lash, [ink()], line=0); RIGID[o] = 'lid_up' + tag
    lid = shell(lambda u, v, k: lp(l0 - u * rd(60), B(v), R + .9 + .8 * k), 8, 26)
    o = obj('LidLow' + tag, lid, [mat('SkinPlain', SKIN)], line=0); RIGID[o] = 'lid_low' + tag
    wg = [P(0, 0)] * 0 + [RIM[k][1] + fx * 1.2 * S for k in ((9, 7, 5) if s > 0 else (15, 17, 19))]; tipw = wg[2] + (ax * s * 9 + up * 7 + fx * -2) * S
    o = obj('LashWing' + tag, tube([wg[0], wg[1], wg[2].lerp(tipw, .35), tipw], [(2.2 * S,) * 2, (3 * S,) * 2, (2.6 * S,) * 2, (.4 * S,) * 2], 8), [ink()], line=0); RIGID[o] = 'lid_up' + tag
    # brow: tapered, follows the forehead
    q = []; rr_ = []
    for i in range(11):
        u = i / 10; x = lerp(-25, 30, u); y = 8 - 35 - 12 + bez((0, 7), (0, -7), (0, -9), (0, 3), u)[1]
        q.append(on(s * (45 + x), y, 1.2)[0]); w = 1.2 + 4.6 * math.sin(math.pi * min(1, u * .9 + .12)) ; rr_.append((w * S, 1.6 * S))
    o = obj('Brow' + tag, tube(q, rr_, 8), [mat('Hair', HAIR)], line=0); RIGID[o] = 'head'

# ---- hair: cap + tufts, same tuft generator and seed as the drawing
def ellipsoid_cap():
    v, f = ball(P(0, -40, 8), XA * 113, DA * 110, YA * 112, 40, 24); me = bpy.data.meshes.new('c'); me.from_pydata(v, [], f); b = bmesh.new(); b.from_mesh(me)
    nrm = Vector((0, .60, -.80)).normalized()                       # cut from the hairline down to the nape
    r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=P(0, -58, -88), plane_no=nrm, clear_outer=True)
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary]); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.verts.index_update(); return [x.co.copy() for x in b.verts], [[x.index for x in q.verts] for q in b.faces]
def spike(b, m, t, w, d, out, n=8, k=9):
    """curved horn b->t pulled through m; w,d half width/thickness"""
    pts, rad = [], []
    for i in range(k):
        u = i / (k - 1); pts.append(b * (1-u)**2 + m * 2*u*(1-u) + t * u*u); q = (1 - u ** 1.25) * .98 + .02; rad.append((w * q * S, d * q * S))
    return tube(pts, rad, n, out)
parts = [ellipsoid_cap()]
def tufts(cx, cy, rx, ry, a0, a1, n, ln, skew, seed, dep, k=1.):
    r = random.Random(seed)
    for i in range(n):
        a = lerp(a0, a1, i / n); b = lerp(a0, a1, (i + 1) / n); m = (a + b) / 2; side = math.cos(m); K = ln * r.uniform(.7, 1.3) * k; s = skew * (1 if side > 0 else -1) * r.uniform(.6, 1.3)
        Q = lambda q, f: P(cx + rx * f * math.cos(q), cy + ry * f * math.sin(q), dep)
        w = (Q(a, 1) - Q(b, 1)).length / S * .62
        tip = Q(m + s, 1 + K); tip.y += dep * .25 * S
        parts.append(spike(Q(m, .80), Q(m - s * .3, 1 + K * .55), tip, w, w * .8, Vector((0, -1, 0))))
tufts(0, -42, 120, 110, math.pi * .95, math.pi * 2.05, 11, .36, .17, 4, 0)
tufts(0, -42, 104, 104, math.pi * .98, math.pi * 2.02, 9, .34, .15, 7, -45, .75)
tufts(0, -38, 114, 106, math.pi * .90, math.pi * 2.10, 11, .34, .17, 11, 42)
tufts(0, -34, 88, 92, math.pi * .80, math.pi * 2.20, 12, .30, .15, 5, 80)
rnd = random.Random(8)
for i in range(16):                                               # back of the head, layered downward
    row = i // 4; x = (-60, -20, 20, 60)[i % 4] + (row % 2) * 14 + rnd.uniform(-5, 5); y = -92 + row * 38
    dd = 118 * math.sqrt(max(.05, 1 - (x / 118) ** 2 - ((y + 40) / 125) ** 2))
    parts.append(spike(P(x * .8, y - 20, dd * .72), P(x, y - 6, dd + 16), P(x * 1.2, y + 50, dd + 24 - row * 4), 24, 14, Vector((0, 1, 0))))
hair = obj('Hair', join(*parts), [mat('Hair', HAIR, '120D0F')], line=2.6); RIGID[hair] = 'head'
# fringe: reference valley/tip points, laid on the forehead
FR = [(-112, -8), (-104, 34), (-94, -52), (-74, -30), (-60, -66), (-38, -34), (-26, -70), (-4, -14), (10, -68), (26, -38), (42, -68), (66, -32), (80, -58), (102, 32), (113, -8)]
def front(x, y, lift):
    """front of the hair volume / forehead"""
    e = 1 - (x / 116) ** 2 - ((y + 40) / 114) ** 2; d = -108 * math.sqrt(max(0, e)) + 8; h = hb.ray_cast(P(x, y, -400), Vector((0, 1, 0)))[0]
    if h: d = min(d, h.y / S) if y < -50 else h.y / S
    return P(x, y, d - lift)
def clump(tip, l, r, top, w, lift, d=6):
    mx = (l[0] + r[0]) / 2; q, rad = [], []
    for i in range(12):
        u = i / 11; x = bez((top[0], 0), (lerp(top[0], mx, .7), 0), (mx, 0), (tip[0], 0), u)[0]; y = lerp(top[1], tip[1], u)
        x = max(-108, min(108, x)); q.append(front(x, y, lerp(1, lift, min(1, u * 3)))); k = min(1, .45 + u * 1.6) * (1 - max(0, (u - .45) / .55) ** 1.5 * .96); rad.append((w * k * S, d * (.35 + .65 * k) * S))
    return tube(q, rad, 8)
fr = []
for i in range(1, len(FR), 2):
    l, t, r = FR[i - 1], FR[i], FR[i + 1]
    if i in (1, 13):                                               # sideburns hug the temple in front of the ear
        s = -1 if i == 1 else 1; q = [P(s * 99, -62, -18), P(s * 106, -34, -24), P(s * 106, -8, -26), P(s * 102, 14, -28), P(s * 97, 36, -32)]
        fr.append(tube(q, [(17 * S, 11 * S), (17 * S, 10 * S), (13 * S, 8 * S), (8 * S, 6 * S), (.7 * S, .7 * S)], 8)); continue
    fr.append(clump(t, l, r, (t[0] * .55, -128), (r[0] - l[0]) * .60, 6))
for s in (-1, 1): fr.append(clump((s * 84, -44), (s * 74, -70), (s * 98, -70), (s * 50, -124), 13, 5))
o = obj('Fringe', join(*fr), [mat('Hair', HAIR, '120D0F')], line=2.2); RIGID[o] = 'head'
st = [clump((-40, -33), (-50, -70), (-22, -70), (-4, -142), 14, 10, 5), clump((-6, -23), (-24, -62), (4, -76), (10, -142), 14, 10, 5)]
o = obj('RedStreak', join(*st), [mat('Streak', 'B3202A')], line=1.6); RIGID[o] = 'head'
o = obj('StreakShine', clump((-31, -66), (-38, -92), (-24, -92), (-7, -134), 5, 15.2, 1.2), [mat('StreakHi', 'E04848', 'E04848')], line=0); RIGID[o] = 'head'
hi = [clump((x1, -80), (x1 - 3, -90), (x1 + 3, -90), (x0, -126), 4, 12, 1.) for x0, x1 in ((-54, -72), (50, 74))]
o = obj('HairShine', join(*hi), [mat('HairHi', HI, HI)], line=0); RIGID[o] = 'head'

# ================================================================ TORSO, HOOD
TP = [(124, 56, 44, 3), (130, 82, 50, 2), (139, 103, 54, 0), (150, 113, 58, 0), (168, 116, 62, 0), (190, 112, 65, 0), (215, 105, 67, 0), (245, 102, 68, 0), (280, 103, 68, 0), (308, 104, 68, 0), (315, 104, 68, 0), (317, 100, 65, 0), (326, 101, 66, 0), (335, 99, 64, 0), (337, 92, 58, 0)]
ys = [124, 127, 131, 136, 142, 150] + list(range(160, 312, 9)) + [315, 317, 326, 335, 337]
torso = obj('Hoodie', loft([oval(P(0, y, interp(TP, y)[2]), XA * interp(TP, y)[0], DA * interp(TP, y)[1], 48, 2.5) for y in ys]), [mat('Teal', TOP), mat('TealDark', mul(TOP, .84))],
            lambda i, p: 1 if p.center.z < P(0, 316).z else 0); BODY.append(torso)
tb = BVHTree.FromPolygons([v.co for v in torso.data.vertices], [p.vertices[:] for p in torso.data.polygons])
def chest(x, y, lift): h, n, _, _ = tb.ray_cast(P(x, y, -400), Vector((0, 1, 0))); return h + n * lift * S
FOLLOW = []     # copies its weights from the nearest torso vertices
o = obj('Neck', loft([oval(P(0, y, 6), XA * 25, DA * 25, 24) for y in (72, 90, 104, 118, 134)]), [mat('NeckSkin', shade(SKIN), shade(SKIN))]); NECK = o; BODY.append(o)
hp = [(0, 174, -60, 10), (20, 160, -62, 16), (48, 138, -56, 21), (72, 116, -34, 23), (78, 104, -2, 24), (66, 99, 34, 25), (38, 98, 56, 26), (0, 98, 64, 26)]
def cr(L, t):
    n = len(L); i = int(t) % n; u = t - int(t); a, b, c, d = (L[(i + k) % n] for k in (-1, 0, 1, 2))
    return [.5 * (2*q + (r-p)*u + (2*p - 5*q + 4*r - s)*u*u + (3*q - p - 3*r + s)*u**3) for p, q, r, s in zip(a, b, c, d)]
loop = hp + [(-x, y, d, r) for x, y, d, r in hp[-2:0:-1]]; Q = [cr(loop, i / 48 * len(loop)) for i in range(48)]
roll = tube([P(*q[:3]) for q in Q], [(q[3] * S, q[3] * .82 * S) for q in Q], 14, Vector((0, 0, 1)), True)
bag = ball(P(0, 158, 74), XA * 66, DA * 27, YA * 50, 28, 14)
o = obj('Hood', join(roll, bag), [mat('Teal', TOP)]); FOLLOW.append(o)
c = []; tips = []
for s in (-1, 1):
    q = [chest(s * x, y, l) for x, y, l in ((22, 166, 3), (25, 184, 3), (26, 200, 2.6), (25, 216, 2.6), (25, 230, 2.6))]; c.append(tube(q, [(2.6 * S,) * 2] * 5, 8))
    q = [chest(s * 25, y, 2.8) for y in (227, 232, 243, 247)]; tips.append(tube(q, [(3 * S,) * 2, (4.4 * S,) * 2, (4.4 * S,) * 2, (3 * S,) * 2], 8))
o = obj('Drawstrings', join(*c, *tips), [mat('TealLight', mul(TOP, 1.22))], line=1.7); FOLLOW.append(o)
pk = [(-40, 252), (40, 252), (58, 300), (-58, 300)]; seg = []
for a, b in zip(pk, pk[1:] + pk[:1]): seg += [chest(lerp(a[0], b[0], i / 10), lerp(a[1], b[1], i / 10), .4) for i in range(10)]
o = obj('Pocket', tube(seg, [(1.5 * S,) * 2] * len(seg), 6, close=True), [ink()], line=0); FOLLOW.append(o)

# ================================================================ ARMS (separate closed tubes) + MITTENS
SH, ELB, WR = (118, 178), 78., 150.; T = 42.
ARM = {}
A0 = math.radians(40)
def armframe(s):
    Y = Vector((s * math.sin(A0), 0, -math.cos(A0))); Z = Vector((0, -1, 0)); return P(s * SH[0], SH[1]), Y.cross(Z), Y, Z
RAD = [(0, 32), (30, 30), (60, 28), (78, 27.5), (110, 26.5), (131, 25.5)]
srings = [(-32 * math.cos(i / 6 * math.pi / 2), 32.3 * math.sin(i / 6 * math.pi / 2)) for i in range(1, 6)] + [(x, interp(RAD, x)[0]) for x in [0, 8, 16, 24, 30] + list(range(36, 121, 4)) + [126, 131]] \
       + [(132, 25), (133.5, 27.5), (140, 28), (147, 27), (150, 24.5), (149, 21.5), (142, 20.5)]
for s in (-1, 1):
    tag = '.L' if s > 0 else '.R'; O, X, Y, Z = armframe(s); ARM[s] = (O, X, Y, Z)
    ncuff = [i for i, (a, _) in enumerate(srings) if a == 133.5][0]
    o = obj('Arm' + tag, loft([oval(O + Y * a * S, X * r * S, Z * r * S, 24) for a, r in srings]), [mat('Teal', TOP), mat('TealDark', mul(TOP, .84))], lambda i, p: 1 if (p.center - O).dot(Y) / S > 132.5 else 0); BODY.append(o)
    # mitten: low-poly cage, thumb extruded from the side, subdivided once
    W = O + Y * WR * S; b = bmesh.new(); G = {}
    secs = [(-14, 13, 12), (-7, 14, 12), (0, 15, 12), (7, 17, 12.5), (12, 21, 13.5), (31, 29, 15), (41, 28.5, 14.5), (50, 24, 12.5), (58, 14, 8)]
    for i, (y, hw, ht) in enumerate(secs):
        for j in range(4):
            for k in (0, 1):
                z = (-1, -.42, .42, 1)[j]; th = ht * (.62 if j in (0, 3) else 1.); cup = -s * 0 + 3.2 * max(0, y / 58) ** 2 * (s)
                g_ = 1 + .14 * max(0, min(1, y / 16)); G[i, j, k] = b.verts.new(W + (Y * y * g_ + Z * z * hw * g_ + X * ((k * 2 - 1) * th * g_ + cup)) * S)
    F = lambda *q: b.faces.new([G[a] for a in q])
    for i in range(len(secs) - 1):
        for j in range(3):
            for k in (0, 1): F((i, j, k), (i, j + 1, k), (i + 1, j + 1, k), (i + 1, j, k))
        for j in (0, 3):
            f = F((i, j, 0), (i, j, 1), (i + 1, j, 1), (i + 1, j, 0))
            if i == 4 and j == 3: tf = f
    for i in (0, len(secs) - 1):
        for j in range(3): F((i, j, 0), (i, j, 1), (i, j + 1, 1), (i, j + 1, 0))
    for step, sc, dz, dy, dx in ((0, 1.0, 6, 1, 1), (1, 1.0, 9, 6, 1.5), (2, .85, 9, 8, 1)):
        r = bmesh.ops.extrude_discrete_faces(b, faces=[tf]); tf = r['faces'][0]; c0 = tf.calc_center_median()
        for v in tf.verts: v.co = c0 + (v.co - c0) * sc + (Z * dz + Y * dy + X * s * dx) * S
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(b, faces=b.faces); b.verts.index_update()
    g = [v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces]; b.free()
    o = obj('Hand' + tag, g, [mat('SkinPlain', SKIN)]); m = o.modifiers.new('sub', 'SUBSURF'); m.levels = 2
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; BODY.append(o)

# ================================================================ LEGS, SHOES
HIP, KNEE, ANK = 306., 394., 482.
for s in (-1, 1):
    tag = '.L' if s > 0 else '.R'
    L = [(296, 22), (298, 34), (303, 40), (320, 40), (345, 38)] + [(y, lerp(37, 32, (y - 352) / 80)) for y in range(352, 433, 6)] + [(450, 31), (468, 32), (474, 33.5), (484, 33.5), (487, 31), (487.5, 20)]
    o = obj('Leg' + tag, loft([oval(P(s * 48, y, -3 * max(0, 1 - abs(y - KNEE) / 88)), XA * r, DA * r, 24) for y, r in L]), [mat('Denim', DENIM), mat('DenimCuff', mul(DENIM, 1.25))], lambda i, p: 1 if p.center.z < P(0, 473).z else 0); BODY.append(o)
    foot = [(511.5, 32, 50, 1), (510, 36, 54, 1), (502, 36.5, 54.5, 1), (500, 35, 53, 0), (492, 34, 50, 0), (484, 31, 43, 0), (476, 26, 32, 0), (470, 18, 20, 0)]
    o = obj('Shoe' + tag, loft([oval(P(s * 49, y, 32 - b), XA * a, DA * b, 28, 2.3) for y, a, b, _ in foot]), [mat('ShoeRed', 'B3202A'), mat('Sole', 'F4F0EA')], lambda i, p: 1 if p.center.z < P(0, 500.5).z else 0); BODY.append(o)

# ================================================================ ARMATURE
arm = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig')); scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); E = arm.data.edit_bones
def bone(n, h, t, par=None, z=Vector((0, -1, 0)), deform=True):
    b = E.new(n); b.head, b.tail = h, t; b.align_roll(z); b.use_deform = deform
    if par: b.parent = E[par]
bone('root', P(0, GROUND, 0), P(0, GROUND, 60), z=Vector((0, 0, 1)), deform=False)
bone('hips', P(0, 306), P(0, 272), 'root'); bone('spine', P(0, 272), P(0, 224), 'hips'); bone('chest', P(0, 224), P(0, 134), 'spine')
bone('neck', P(0, 134, 6), P(0, 96, 6), 'chest'); bone('head', P(0, 96, 6), P(0, -118, 6), 'neck')
for s in (-1, 1):
    g = '.L' if s > 0 else '.R'; O, X, Y, Z = ARM[s]
    bone('shoulder' + g, P(s * 22, 150), O, 'chest')
    bone('upper_arm' + g, O, O + Y * ELB * S, 'shoulder' + g, Z); bone('forearm' + g, O + Y * ELB * S, O + Y * WR * S, 'upper_arm' + g, Z); bone('hand' + g, O + Y * WR * S, O + Y * 205 * S, 'forearm' + g, Z)
    bone('thigh' + g, P(s * 48, HIP), P(s * 48, KNEE, -3), 'hips'); bone('shin' + g, P(s * 48, KNEE, -3), P(s * 48, ANK), 'thigh' + g); bone('foot' + g, P(s * 48, ANK), P(s * 48, 502, -62), 'shin' + g, Vector((0, 0, 1)))
    bone('foot_ik' + g, P(s * 48, ANK), P(s * 48, 502, -62), 'root', Vector((0, 0, 1)), False)
    C, n = EY[s]
    bone('eye' + g, C, C + Vector((0, -1, 0)) * 60 * S, 'head', Vector((0, 0, 1)))
    for k in ('lid_up', 'lid_low'): bone(k + g, C, C + n * 60 * S, 'head', Vector((0, 0, 1)))
bpy.ops.object.mode_set(mode='OBJECT')
for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'
for g in '.L', '.R':
    b = arm.pose.bones['forearm' + g]; b.rotation_mode = 'XYZ'
    lm = b.constraints.new('LIMIT_ROTATION'); lm.owner_space = 'LOCAL'; lm.use_limit_x = lm.use_limit_y = lm.use_limit_z = True; lm.max_x = math.radians(125)
    for k in ('lid_up', 'lid_low'): arm.pose.bones[k + g].rotation_mode = 'XYZ'

# ================================================================ WEIGHTS: automatic first, then the hand fixes
face = [b for b in arm.data.bones if b.name[:3] in ('eye', 'lid')]
for b in face: b.use_deform = False
bpy.ops.object.select_all(action='DESELECT')
for o in BODY: o.select_set(True)
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
for b in face: b.use_deform = True
def getw(o): N = {g.index: g.name for g in o.vertex_groups}; return [{N[g.group]: g.weight for g in v.groups if g.weight > 1e-4} for v in o.data.vertices]
def setw(o, W):
    o.vertex_groups.clear()
    for i, w in enumerate(W):
        w = dict(sorted(w.items(), key=lambda q: -q[1])[:4]); t = sum(w.values())   # 4 influences max, the glTF limit
        for n, x in w.items():
            if x / t > 1e-4: (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([i], x / t, 'REPLACE')
AUTO = {o.name: getw(o) for o in BODY}; REP = {}
def bleed(W, ok): 
    b = [sum(x for n, x in w.items() if n not in ok) / max(1e-9, sum(w.values())) for w in W]; return dict(verts=len(W), wrong_verts=sum(x > .01 for x in b), worst=round(max(b), 3), unweighted=sum(not w for w in W))
sm = lambda x: max(0, min(1, x))
for s in (-1, 1):
    g = '.L' if s > 0 else '.R'; O, X, Y, Z = ARM[s]; ua, fa, ha = 'upper_arm' + g, 'forearm' + g, 'hand' + g
    o = bpy.data.objects['Arm' + g]; REP[o.name] = bleed(AUTO[o.name], (ua, fa)); W = []
    for v in o.data.vertices: u = sm(((v.co - O).dot(Y) / S - ELB + T) / (2 * T)); W.append({ua: 1 - u, fa: u})
    setw(o, W)                                    # even elbow ramp, nothing from chest/shoulder/hand
    o = bpy.data.objects['Hand' + g]; REP[o.name] = bleed(AUTO[o.name], (fa, ha)); W = []
    for v in o.data.vertices: u = sm(((v.co - O).dot(Y) / S - WR + 11) / 13); W.append({fa: 1 - u, ha: u})
    setw(o, W)                                    # the blend sits inside the cuff
    th, sn, ft = 'thigh' + g, 'shin' + g, 'foot' + g
    o = bpy.data.objects['Leg' + g]; REP[o.name] = bleed(AUTO[o.name], (th, sn)); W = []
    for v in o.data.vertices: u = sm(((GROUND - v.co.z / S) - KNEE + 30) / 60); W.append({th: 1 - u, sn: u})
    setw(o, W)
    o = bpy.data.objects['Shoe' + g]; REP[o.name] = bleed(AUTO[o.name], (ft,)); setw(o, [{ft: 1} for _ in o.data.vertices])
ok = ('hips', 'spine', 'chest', 'shoulder.L', 'shoulder.R'); REP['Hoodie'] = bleed(AUTO['Hoodie'], ok); W = []
for v, w in zip(torso.data.vertices, AUTO['Hoodie']):
    k = {n: x for n, x in w.items() if n in ok}; y = GROUND - v.co.z / S
    if not k: k = {'chest': 1} if y < 224 else {'hips': 1}
    W.append(k)
adj = [[] for _ in W]                              # stripped weights leave steps: relax them
for e in torso.data.edges: a, b = e.vertices; adj[a].append(b); adj[b].append(a)
for w in W:
    t = sum(w.values())
    for n in w: w[n] /= t
for _ in range(6):
    N = []
    for i, w in enumerate(W):
        q = {n: x * .5 for n, x in w.items()}
        for j in adj[i]:
            for n, x in W[j].items(): q[n] = q.get(n, 0) + x * .5 / len(adj[i])
        N.append(q)
    W = N
setw(torso, W); TW = getw(torso)
REP['Neck'] = bleed(AUTO['Neck'], ('neck', 'head', 'chest')); setw(NECK, [{'head': 1 - sm(((GROUND - v.co.z / S) - 84) / 26), 'chest': sm(((GROUND - v.co.z / S) - 84) / 26)} for v in NECK.data.vertices])
kd = KDTree(len(torso.data.vertices)); [kd.insert(v.co, v.index) for v in torso.data.vertices]; kd.balance()
def bind(o):
    m = o.modifiers.new('Armature', 'ARMATURE'); m.object = arm; o.parent = arm
for o in FOLLOW:
    W = []
    for v in o.data.vertices:
        q = {}
        for c, i, d in kd.find_n(v.co, 6):
            for n, x in TW[i].items(): q[n] = q.get(n, 0) + x / (d + S)
        W.append(q)
    if o.name == 'Hood': W = [{'chest': 1} for _ in W]            # hood is one stiff roll, no shoulder pull
    setw(o, W); bind(o)
for o, b in RIGID.items(): setw(o, [{b: 1} for _ in o.data.vertices]); bind(o)
json.dump(REP, open(os.path.join(OUT, 'checks', 'weight_fixes.json'), 'w'), indent=1)

# ================================================================ CORRECTIVE SHAPE KEYS
def drive(kb, bone, pts, mode, ch):
    """key value = piecewise-linear function of the bone angle (degrees)"""
    d = kb.driver_add('value').driver; d.type = 'SCRIPTED'; v = d.variables.new(); v.name = 'a'; v.type = 'TRANSFORMS'; t = v.targets[0]
    t.id = arm; t.bone_target = bone; t.transform_type = ch; t.transform_space = 'LOCAL_SPACE'; t.rotation_mode = mode
    a0, a1, a2 = (math.radians(x) if x is not None else None for x in pts)
    d.expression = f'min(max((a-{a0:.4f})/{a1 - a0:.4f},0),1)' if a2 is None else f'max(0,min((a-{a0:.4f})/{a1 - a0:.4f},({a2:.4f}-a)/{a2 - a1:.4f}))'
def tvol(v, f): return sum(v[q[0]].dot(v[q[i]].cross(v[q[i + 1]])) for q in f for i in range(1, len(q) - 1)) / 6
for s in (-1, 1):
    g = '.L' if s > 0 else '.R'; o = bpy.data.objects['Arm' + g]; O, X, Y, Z = ARM[s]; o.shape_key_add(name='Basis'); F = [list(p.vertices) for p in o.data.polygons]
    loc = [((v.co - O).dot(X) / S, (v.co - O).dot(Y) / S, (v.co - O).dot(Z) / S) for v in o.data.vertices]
    V0 = abs(tvol([Vector(q) for q in loc], F))
    for deg, pts in ((45, (0, 45, 90)), (90, (45, 90, 120)), (120, (90, 120, None))):
        th = math.radians(deg); Rr = T / math.tan(th / 2); a, b_ = ELB - T, ELB + T
        def target(k):
            out = []
            # 'lim' stops the inner side short of the fold line
            for x, y, z in loc:                    # tangent-arc bend, section kept round, outside of the elbow swelled to keep volume
                u = sm((y - a) / (b_ - a)); ph = u * th; w = math.sin(math.pi * u) ** 2 if 0 < u < 1 else 0
                lim = .90 * (Rr + max(0, a - y, y - b_) / math.tan(th / 2)); zz = z * (1 + (k - 1) * w) if z < 0 else min(z, lim); xx = x * (1 + (k - 1) * .45 * w)
                if u <= 0: c = Vector((0, y, 0)); 
                elif u < 1: c = Vector((0, a + Rr * math.sin(ph), Rr * (1 - math.cos(ph))))
                else: c = Vector((0, a + Rr * math.sin(th), Rr * (1 - math.cos(th)))) + Vector((0, math.cos(th), math.sin(th))) * (y - b_)
                out.append(c + Vector((xx, 0, 0)) + Vector((0, -math.sin(ph), math.cos(ph))) * zz)
            return out
        lo, hi_ = .9, 2.
        for _ in range(24):
            k = (lo + hi_) / 2; lo, hi_ = (k, hi_) if abs(tvol(target(k), F)) < V0 else (lo, k)
        kb = o.shape_key_add(name=f'elbow_{deg:03d}'); Rm = Matrix.Rotation(th, 3, 'X'); piv = Vector((0, ELB, 0))
        for i, q in enumerate(target(k)):          # pull the wanted shape back through the skinning
            u = sm((loc[i][1] - ELB + T) / (2 * T)); M = Matrix.Identity(3) * (1 - u) + Rm * u; r = M.inverted() @ (q - (piv - Rm @ piv) * u)
            kb.data[i].co = O + (X * r.x + Y * r.y + Z * r.z) * S
        drive(kb, 'forearm' + g, pts, 'XYZ', 'ROT_X')
torso.shape_key_add(name='Basis')
for s in (-1, 1):                                  # shoulder: when the arm lifts, the hoodie's yoke rises with it and the armpit fills
    g = '.L' if s > 0 else '.R'; kb = torso.shape_key_add(name='shoulder_lift' + g); c = P(s * 98, 146); ap = P(s * 104, 212)
    for v in torso.data.vertices:
        k = max(0, 1 - ((v.co - c).length / S / 52) ** 2) ** 2; k2 = max(0, 1 - ((v.co - ap).length / S / 48) ** 2) ** 2
        kb.data[v.index].co = v.co + (Vector((s * .35, 0, .95)) * 13 * k + Vector((s, 0, .3)) * 8 * k2) * S
    drive(kb, 'upper_arm' + g, (28, 50, None), 'SWING_TWIST_Y', 'ROT_W')

# ================================================================ LEG IK, OUTLINES
for g in '.L', '.R':
    c = arm.pose.bones['shin' + g].constraints.new('IK'); c.target = arm; c.subtarget = 'foot_ik' + g; c.chain_count = 2; c.iterations = 200
    c = arm.pose.bones['foot' + g].constraints.new('COPY_ROTATION'); c.target = arm; c.subtarget = 'foot_ik' + g
meshes = [o for o in scene.objects if o.type == 'MESH']
for o in meshes: outline(o)

# ================================================================ ANIMATION, 24 fps, 120 frames, bones only
import motion
scene.render.fps = 24; scene.frame_start, scene.frame_end = 1, 120
motion.animate(arm, ARM, S, LID)

# ================================================================ CAMERA, RENDER SETTINGS
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); scene.collection.objects.link(cam); scene.camera = cam
cam.data.lens = 85; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36; cam.location = P(14, 200, -2050); cam.rotation_euler = (math.radians(90), 0, 0); cam.location.z += .06
cam.rotation_euler = (P(14, 168) - cam.location).to_track_quat('-Z', 'Y').to_euler()
r = scene.render; r.engine = 'BLENDER_EEVEE'; r.dither_intensity = 0; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100; r.film_transparent = True
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.compression = 60; r.filepath = '//frames/alpha/f_'
scene.view_settings.view_transform = 'Standard'; scene.eevee.taa_render_samples = 16; scene.eevee.use_shadows = False
for o in meshes: assert o.scale == Vector((1, 1, 1)) and o.location.length == 0
bpy.context.preferences.filepaths.save_version = 0; scene.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'character.blend'))

# ================================================================ GLB (standard materials; outline baked as a skinned hull)
# glTF has no drivers: sample the corrective keys and key them, in the rig's own action
KB = {}
for f in range(1, 121):
    scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        if o.data.shape_keys: KB.setdefault(o.name, []).append([k.value for k in o.evaluated_get(dg).data.shape_keys.key_blocks])
for n, rows in KB.items():
    K = bpy.data.objects[n].data.shape_keys
    for k in K.key_blocks[1:]: k.driver_remove('value')
    K.animation_data_create(); K.animation_data.action = arm.animation_data.action
    for f, row in enumerate(rows, 1):
        for k, x in zip(K.key_blocks[1:], row[1:]): k.value = x; k.keyframe_insert('value', frame=f)
hulls = []
for o in list(meshes):
    for m in [m for m in o.modifiers if m.type == 'SOLIDIFY']: o.modifiers.remove(m)
    if o['line']:
        h = o.copy(); h.data = o.data.copy()
        if h.data.shape_keys: h.data.shape_keys.animation_data_create(); h.data.shape_keys.animation_data.action = arm.animation_data.action; h.data.shape_keys.animation_data.action_slot = o.data.shape_keys.animation_data.action_slot
        h.name = o.name + '_outline'; scene.collection.objects.link(h); N = [v.normal.copy() for v in h.data.vertices]
        K = h.data.shape_keys
        for kb in (K.key_blocks if K else [None]):
            for i, n in enumerate(N): (kb.data if kb else h.data.vertices)[i].co += n * o['line'] * S
        if K:
            for i, n in enumerate(N): h.data.vertices[i].co += n * o['line'] * S
        h.data.flip_normals(); h.data.materials.clear(); h.data.materials.append(ink_hull()); hulls.append(h)
        for p in h.data.polygons: p.material_index = 0
        o.data.materials.pop(index=len(o.data.materials) - 1)
for m in bpy.data.materials:
    N = m.node_tree.nodes; N.clear(); out = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*rgb(m['base']), 1); b.inputs['Roughness'].default_value = 1
    if m['base'] == '130E13': b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0
    if m.name == 'Skin':                       # blush: skin colour already mixed into a vertex colour
        at = head.data.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); c0, c1 = rgb(SKIN), rgb('ED6A4E')
        for i, q in enumerate(head.data.color_attributes['Blush'].data): k = q.color[0]; at.data[i].color = (*[lerp(x, y, k) for x, y in zip(c0, c1)], 1)
        head.data.color_attributes.remove(head.data.color_attributes['Blush'])
        vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'; m.node_tree.links.new(vc.outputs[0], b.inputs['Base Color'])
    m.node_tree.links.new(b.outputs[0], out.inputs[0]); m.use_backface_culling = m.name == 'InkOutline'
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'character.glb'), export_format='GLB', export_animations=True, export_force_sampling=True, export_morph=True, export_morph_animation=True, export_def_bones=False, export_cameras=False, export_yup=True)
print('VERTS', sum(len(o.data.vertices) for o in meshes), 'TRIS', sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)); print(json.dumps(REP, indent=0))
