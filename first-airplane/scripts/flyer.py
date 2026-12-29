"""The one canonical Flyer. +X = pilot's right, +Y = forward, +Z = up; z=0 is the bottom of the skids. Every size is from facts.json."""
from lib import *
SPAN_L, SPAN_R, CH, GAP, CAM = 6.093, 6.193, 1.981, 1.89, 1.981 / 20
ZL = .60; ZU = ZL + GAP; YF, YR = -.05, -1.36          # lower wing height; front / rear spar line
PX, PZ, PY, PR = 1.524, 1.555, -2.13, 1.295            # propellers: 10 ft apart, 8 ft 6 in
STR = (.68, 2.25, 3.95, 5.62)
def cham(u): return CAM * (u / .32 * (2 - u / .32) if u < .32 else 1 - ((u - .32) / .68) ** 2)
def thick(u): return .004 + .040 * math.sqrt(max(0, u)) * (1 - u) * 1.9
def droop(x): return -.25 * (abs(x) / 6.1) ** 2
def rear(x):
    """trailing edge: rounded rear corner at each tip"""
    e = (SPAN_R - x) if x > 0 else (SPAN_L + x); return 1. if e > .55 else 1 - .30 * (1 - math.sqrt(max(0, 1 - (1 - e / .55) ** 2)))
def warpf(x, y): return sm((abs(x) - 1.7) / 4.4) * max(0, min(1.05, -y / CH)) * (1 if x > 0 else -1)
WARP = .30                                              # metres of trailing-edge travel at the tip
def wing(zb, x0, x1, name, mat_, parent, sagk=1., nx=None, fr=1.):
    ribs = ribx(); xs = []
    for a, b in zip(ribs, ribs[1:]):
        if b <= x0 + 1e-6 or a >= x1 - 1e-6: continue
        xs += [lerp(a, b, i / 4) for i in range(4)]
    xs.append(min(x1, ribs[-1])); us = [0, .01, .03, .07, .13, .21, .31, .42, .54, .66, .78, .89, 1.]
    rnd = random.Random(3); wr = {}
    R = []
    for x in xs:
        k = min(((x - a) / (b - a) for a, b in zip(ribs, ribs[1:]) if a - 1e-6 <= x <= b + 1e-6), key=lambda q: abs(q - .5), default=0); s = .011 * math.sin(math.pi * k) ** 2 * sagk
        top, bot = [], []
        for u in us:
            un = u * rear(x) * fr; z = zb + droop(x) + cham(un); t = thick(un); g = s * math.sin(math.pi * min(1, un * 1.05)) ** .5 if un < .95 else s * .3
            w = .0025 * sagk * math.sin(x * 23 + u * 9) * math.sin(u * 14 + x * 3)
            top.append(V((x, -CH * un, z + t / 2 - g + w))); bot.append(V((x, -CH * un, z - t / 2 + g * .5 + w)))
        R.append(top + bot[::-1][:-1])
    return obj(name, loft(R), mat_, parent=parent, angle=60)
def ribx():
    n = 34; L = [lerp(-SPAN_L, SPAN_R, i / n) for i in range(n + 1)]; return L
def ribgeo(x, zb, w=.016, h=1.):
    """ash rib: two thin cap strips with spacer blocks, bent to the 1-in-20 camber"""
    r = rear(x); U = [i / 18 for i in range(19)]; f = lambda u, k: V((x, -CH * u * r, zb + droop(x) + cham(u * r) + k * (thick(u * r) / 2 - .006) * h)); P = []
    for k in (1, -1): P.append(tube([f(u, k) for u in U], (w / 2, .0035), 4, V((1, 0, 0)).cross(V((0, 1, 0))), p=6))
    for u in (.1, .22, .36, .5, .62, .74, .86): a, b = f(u, 1), f(u, -1); P.append(box((a + b) / 2, (w * .8, .05, max(.004, abs(a.z - b.z)))))
    return join(*P)
def spars(zb, axis=0):
    L = []
    for y, hh, ww in ((YF + .015, .042, .032), (YR, .040, .040)):
        xs = [lerp(-SPAN_L + .03, SPAN_R - .03, i / 30) for i in range(31)]; L.append(tube([(x, y, zb + droop(x) + cham(-y / CH)) for x in xs], (ww / 2, hh / 2), 4, p=8))
    return join(*L)
def blade(sgn, side):
    """one blade; laminated spruce, airfoil sections, twist from hub to tip"""
    R = []
    for i in range(17):
        q = i / 16; r = lerp(.07, PR, q); c = lerp(.075, .215, sm(q * 1.15)) * (1 if q < .97 else .80); th = lerp(.048, .012, q ** .6); a = math.atan(2.75 / (tau * max(r, .18))) * (1 if r > .2 else lerp(.35, 1, (r - .07) / .13))
        ring = []
        for j in range(14):
            w = j / 14 * tau; x = math.cos(w) * c / 2 + c * .12; y = math.sin(w) * th / 2 * (1.25 if math.sin(w) > 0 else .6) * (1 - .35 * math.cos(w))
            ring.append(V((side * sgn * (x * math.cos(a) - y * math.sin(a)) , (x * math.sin(a) + y * math.cos(a)), sgn * r)))
        R.append(ring)
    return loft(R)
@mat
def proppaint():
    t = N('proppaint'); c = t.coord(); g = t.noise(c, 14, 5); grain = t.noise(t.coord((60, 60, 2)), 3, 5); z = t.n('SeparateXYZ', 2, Vector=c); tip = t.math('GREATER_THAN', t.math('ABSOLUTE', z), PR - .30)
    lam = t.math('SINE', t.math('MULTIPLY', t.n('SeparateXYZ', 1, Vector=c), 190.)); woodc = t.mix(t.ramp(lam, (.4, 0.), (.6, 1.)), (.36, .21, .09), (.24, .13, .055))
    paint = t.mix(tip, (.50, .50, .485), (.60, .585, .54)); worn = t.ramp(t.math('ADD', t.math('MULTIPLY', g, .7), t.math('MULTIPLY', grain, .3)), (.55, 0.), (.62, 1.)); worn = t.math('MULTIPLY', worn, t.math('SUBTRACT', 1., t.math('MULTIPLY', tip, .8)))
    cv = t.math('MULTIPLY', t.math('SINE', t.math('MULTIPLY', z, 1400.)), tip); inv = t.math('SUBTRACT', 1., worn)
    return t.bsdf(Base_Color=t.mix(worn, paint, woodc), Metallic=t.math('MULTIPLY', inv, .55), Roughness=t.math('ADD', .38, t.math('MULTIPLY', g, .3)), Normal=t.bump(t.math('ADD', grain, t.math('MULTIPLY', cv, .25)), .0015, .5))
def propeller(name, x, sgn, parent, hub=True):
    e = empty(name, (x, PY, PZ), parent); o = obj(name + '_blades', join(blade(1, sgn), blade(-1, sgn)), proppaint(), sub=1, parent=e); obj(name + '_hub', join(lathe([(-.06, 0), (-.06, .075), (.06, .075), (.06, 0)], (0, 0, 0), (0, 1, 0)), box((0, 0, 0), (.085, .07, .30))), steel(), parent=e, bevel=.006)
    return e
def sprocket(c, r, teeth, w=.008):
    ring = []; c = V(c)
    for i in range(teeth * 4): a = i / (teeth * 4) * tau; q = r + (.0085 if i % 4 in (1, 2) else -.004); ring.append((math.cos(a) * q, math.sin(a) * q))
    return loft([[c + V((x, y, z)) for x, z in ring] for y in (-w / 2, w / 2)])
def chainpath(a, ra, b, rb, crossed, y, n=14):
    """belt line round two sprockets, open or crossed over; returns points in the X-Z plane"""
    a, b = V((a[0], a[1])), V((b[0], b[1])); d = b - a; L = d.length; ph = math.atan2(d.y, d.x); k = math.acos(((ra + rb) if crossed else (ra - rb)) / L); P = []
    for i in range(n + 1): t = ph + k + (tau - 2 * k) * i / n; P.append((a + V((math.cos(t), math.sin(t))) * ra, 0))
    if crossed: B = [ph + math.pi + k - 0 - (tau - 0) * 0 - (-(tau - 2 * k)) * 0 - i / n * (2 * math.pi - 2 * k) * -1 for i in range(n + 1)]; B = [ph + math.pi - k + tau - i / n * (tau - 2 * k) - 0 for i in range(n + 1)]; B = [ph + math.pi - k - i / n * (tau - 2 * k) for i in range(n + 1)]
    else: B = [ph - k + 2 * k * i / n for i in range(n + 1)]
    P += [(b + V((math.cos(t), math.sin(t))) * rb, 1) for t in B]
    m = len(P); out = []
    for i, (p, s) in enumerate(P):
        q, s2 = P[(i + 1) % m]; out.append(V((p.x, y, p.y)))
        if s != s2:
            for j in range(1, 24): u = j / 24; r = p.lerp(q, u); out.append(V((r.x, y + (.016 * math.sin(math.pi * u) * (1 if s == 0 else -1) if crossed else 0), r.y)))
    return out
def resample(P, step):
    D = [0]; Q = P + [P[0]]
    for a, b in zip(Q, Q[1:]): D.append(D[-1] + (b - a).length)
    n = round(D[-1] / step / 2) * 2; out = []; j = 0
    for i in range(n):
        d = i / n * D[-1]
        while D[j + 1] < d: j += 1
        out.append(Q[j].lerp(Q[j + 1], (d - D[j]) / max(1e-9, D[j + 1] - D[j])))
    return out
def chain(P, pitch=.0254, detail=True):
    """roller chain: link plates and pins"""
    pts = resample(P, pitch); G = []; m = len(pts)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]; t = (b - a).normalized(); up = V((0, 1, 0)); s = t.cross(up); w = .0052 if i % 2 else .0078
        if detail:
            for k in (-1, 1): c = V((0, k * w, 0)); G.append(loft([[a + c - t * .006 + s * q + V((0, e, 0)) for q, e in ((-.0055, -.001), (.0055, -.001), (.0055, .001), (-.0055, .001))], [a.lerp(b, .5) + c + s * q * .72 + V((0, e, 0)) for q, e in ((-.0055, -.001), (.0055, -.001), (.0055, .001), (-.0055, .001))], [b + c + t * .006 + s * q + V((0, e, 0)) for q, e in ((-.0055, -.001), (.0055, -.001), (.0055, .001), (-.0055, .001))]]))
            G.append(cyl(a - up * .0095, a + up * .0095, .0042, 8))
        else: G.append(stick(a, b, (.004, .008), 4))
    return join(*G)
EX, EZ, EY = .42, ZL + .235, -.62                       # engine: right of the centreline, on the lower wing
CR = (EX - .02, EZ)                                     # crankshaft line
RB, RS = .118, .041                                     # 23-to-8 sprockets
def engine(parent=None, detail=True):
    G = {}; c = V((EX, EY, EZ)); e = empty('Engine', (0, 0, 0), parent)
    cc = [oval(c + V((-.02, y, 0)), V((w, 0, 0)), V((0, 0, h)), 20, 4) for y, w, h in ((-.40, .10, .10), (-.39, .125, .135), (-.36, .13, .14), (.36, .13, .14), (.39, .125, .135), (.40, .10, .10))]
    obj('Crankcase', loft(cc), castal(), sub=2 if detail else 0, parent=e, angle=60)
    P, B, K, X = [], [], [], []
    for i in range(4):
        y = -.27 + i * .18; a = c + V((.10, y, .0)); P.append(lathe([(0, .072), (.03, .072), (.032, .064), (.21, .064), (.212, .070), (.235, .070), (.24, .05), (.255, .05), (.257, 0)], a, (1, 0, 0), 24)); K.append(lathe([(.035, .069), (.05, .0735), (.19, .0735), (.205, .069)], a, (1, 0, 0), 24))
        X.append(cyl(a + V((.225, 0, .05)), a + V((.225, 0, .13)), .017)); B.append(tube([a + V((.20, 0, -.06)), a + V((.20, 0, -.10)), a + V((.12, .05, -.115))], .012, 8))
        for dy in (-.05, .05):
            for dz in (-.055, .055): B.append(cyl(a + V((-.002, dy, dz)), a + V((.012, dy, dz)), .008, 6))
    X.append(cyl(c + V((.325, -.36, .135)), c + V((.325, .36, .135)), .024)); X.append(tube([c + V((.325, .36, .135)), c + V((.325, .42, .16)), c + V((.28, .46, .30))], .018, 10))
    obj('Cylinders', join(*P), iron(), parent=e); obj('WaterJacket', join(*K), copper(), parent=e); obj('Manifold', join(*X), iron(), parent=e); obj('Studs', join(*B), steel(), parent=e)
    obj('Feet', join(*[box(c + V((dx, dy, -.165)), (.07, .05, .06)) for dx in (-.13, .09) for dy in (-.28, .28)]), castal(), bevel=.006, parent=e)
    fw = lathe([(-.03, 0), (-.03, .05), (-.012, .06), (-.012, .155), (-.03, .165), (-.03, .195), (.03, .195), (.03, .165), (.012, .155), (.012, .06), (.03, .05), (.03, 0)], (CR[0], EY - .46, EZ), (0, 1, 0), 48); obj('Flywheel', fw, iron(), parent=e)
    obj('CrankShaft', cyl((CR[0], EY - .40, EZ), (CR[0], YR - .30, EZ), .016), steel(), parent=e)
    obj('Magneto', join(cyl((EX - .22, EY - .30, EZ - .05), (EX - .22, EY - .12, EZ - .05), .055), box((EX - .22, EY - .21, EZ - .13), (.10, .2, .05))), iron(), bevel=.004, parent=e)
    return e
def flyer(cover=1., with_engine=True, with_props=True, wires=True, weave=0., tail=True, elev=True, chains=True, chain_detail=False, stitches=False, tone=1., cloth_thick=.42):
    """cover: 1 = fully covered; returns the dict of control empties"""
    root = empty('Flyer'); H = {'root': root}; warped = []; mus = muslin(weave, tone, cloth_thick); sp = spruce(0); spz = spruce(2); spy = spruce(1)
    for zb, n in ((ZL, 'Lower'), (ZU, 'Upper')):
        warped.append(obj(n + 'Spars', spars(zb), sp, parent=root)); warped.append(obj(n + 'Ribs', join(*[ribgeo(x, zb) for x in ribx()]), ash(1), parent=root))
        if cover: warped.append(wing(zb, -SPAN_L, SPAN_R, n + 'Cloth', mus, root))
        else: warped.append(obj(n + 'TE', tube([(x, -CH * rear(x), zb + droop(x) + .003) for x in ribx()], .003, 5), steel(), parent=root))
    S, W, T = [], [], []
    top = lambda x, y: V((x, y, ZU + droop(x) + cham(-y / CH) - .02)); low = lambda x, y: V((x, y, ZL + droop(x) + cham(-y / CH) + .02))
    sx = sorted([s * x for x in STR for s in (1, -1)])
    for x in sx:
        for y in (YF, YR): S.append(tube([low(x, y), low(x, y).lerp(top(x, y), .5), top(x, y)], [(.011, .020), (.014, .027), (.011, .020)], 10, V((0, 1, 0))))
        W += [(low(x, YF), top(x, YR)), (top(x, YF), low(x, YR))]
    for a, b in zip(sx, sx[1:]):
        for y in (YF, YR): W += [(low(a, y), top(b, y)), (top(a, y), low(b, y))]
    warped.append(obj('Struts', join(*S), spz, parent=root))
    # skids and elevator outriggers
    sk = [(-1.75, .02), (0, .02), (.8, .03), (1.35, .10), (1.8, .26), (2.25, .48), (2.62, .74)]; G = []
    for s in (-1, 1):
        x = s * .68; G.append(tube([(x, y, z) for y, z in sk], (.022, .026), 8, V((1, 0, 0)), p=5)); G += [stick(low(x, y) - V((0, 0, .02)), (x, y, .03), (.016, .02), 8) for y in (YF, YR)] + [stick((x, .75, .04), low(x, YF), (.012, .015), 8)]
        G += [stick(top(x, YF), (x * .9, 2.57, 1.52), (.013, .016), 8), stick(low(x, YF), (x * .95, 2.57, .80), (.013, .016), 8), stick((x * .95, 2.57, .72), (x * .9, 2.57, 1.62), (.013, .018), 8), stick((x, 1.8, .26), (x * .93, 1.25, 1.02 + .95 * .45), (.010, .012), 8)]
        W += [(low(x, YF), V((x * .9, 2.57, 1.52))), (top(x, YF), V((x * .95, 2.57, .80)))]
    G.append(stick((-.68, .55, .03), (.68, .55, .03), (.014, .016), 8)); obj('Skids', join(*G), wood((.50, .36, .2), (.32, .2, .1), 1, .55), parent=root)
    e = empty('Elevator', (0, 2.57, 0), root); H['elevator'] = e
    if elev:
        C, F = [], []
        for z in (.80, 1.52):
            rings = []
            for i in range(25):
                x = lerp(-1.47, 1.47, i / 24); k = math.sqrt(max(.03, 1 - max(0, (abs(x) - 1.15) / .33) ** 2)); y0, y1 = .38 * k, -.38 * k; r = []
                for u in (0, .04, .15, .35, .6, .85, 1): r.append(V((x, lerp(y0, y1, u), z + .018 * math.sin(math.pi * u) + .008 * math.sqrt(u) * (1 - u) * 2.5)))
                for u in (.85, .6, .35, .15, .04): r.append(V((x, lerp(y0, y1, u), z + .018 * math.sin(math.pi * u) - .008 * math.sqrt(u) * (1 - u) * 2.5)))
                rings.append(r)
            C.append(loft(rings)); F.append(stick((-1.4, .02, z + .006), (1.4, .02, z + .006), (.014, .012), 6)); F += [tube([(x, .36 - .73 * u, z + .018 * math.sin(math.pi * u)) for u in (0, .25, .5, .75, 1)], (.008, .005), 4, p=6) for x in (-1.05, -.7, -.35, 0, .35, .7, 1.05)]
        obj('ElevatorCloth', join(*C), mus, parent=e, angle=60); obj('ElevatorFrame', join(*F, *[stick((x, .02, .80), (x, .02, 1.52), (.008, .014), 8) for x in (-1.1, 0, 1.1)]), spz, parent=e)
    r = empty('Rudder', (0, -3.12, 0), root); H['rudder'] = r
    if tail:
        C, F, B = [], [], []
        for x in (-.21, .21):
            rings = []
            for i in range(21):
                z = lerp(.50, 2.60, i / 20); k = math.sqrt(max(.05, 1 - max(0, (abs(z - 1.55) - .82) / .23) ** 2)); rings.append([V((x + q * .012, lerp(.10, -.36, u) if k > .99 else lerp(-.13 + .23 * k, -.13 - .23 * k, u), z)) for u, q in ((0, 0), (.1, 1), (.5, 1), (1, 0), (.5, -1), (.1, -1))])
            C.append(loft(rings)); F.append(stick((x, 0, .48), (x, 0, 2.62), (.012, .014), 8)); F.append(stick((x, .0, .8), (x + (.10 if x > 0 else -.10), .0, .8), (.008, .008), 6))
        F += [stick((-.21, 0, z), (.21, 0, z), (.010, .012), 8) for z in (.95, 2.2)]
        obj('RudderCloth', join(*C), mus, parent=r, angle=60); obj('RudderFrame', join(*F), spz, parent=r)
        for s in (-1, 1):
            for za, zb_ in ((ZU + cham(.7) - .02, 2.2), (ZL + cham(.7), .95)): B.append(stick((s * .68, YR, za), (s * .06, -3.10, zb_), (.013, .016), 8))
        B.append(stick((0, -3.10, .90), (0, -3.10, 2.25), (.014, .014), 8)); obj('TailBooms', join(*B), spy, parent=root); W += [(V((s * .68, YR, ZU)), V((s * .06, -3.1, .95))) for s in (-1, 1)] + [(V((s * .68, YR, ZL + .05)), V((s * .06, -3.1, 2.2))) for s in (-1, 1)]
    # controls: hip cradle, warp cables to the trailing edges, rudder lines, elevator lever
    cx = -.42; cr = empty('Cradle', (0, 0, 0), root); H['cradle'] = cr
    obj('CradleWood', join(tube([(cx - .20, -1.12, ZL + .33), (cx - .19, -1.12, ZL + .20), (cx - .10, -1.12, ZL + .145), (cx + .10, -1.12, ZL + .145), (cx + .19, -1.12, ZL + .20), (cx + .20, -1.12, ZL + .33)], (.012, .05), 8, V((0, 1, 0)), p=5)), spruce(0), sub=1, parent=cr)
    obj('CradlePads', join(*[tube([(cx + s * .175, -1.12, ZL + z) for z in (.19, .24, .32)], [(.03, .05), (.035, .06), (.02, .05)], 10, V((0, 1, 0))) for s in (-1, 1)]), plain((.16, .10, .06), .6, .1, .3), parent=cr)
    obj('CradleRail', join(box((cx, -1.12, ZL + .125), (.70, .05, .02)), box((cx, -.35, ZL + .12), (.5, .06, .025))), spruce(0), bevel=.003, parent=root)
    lv = empty('Lever', (cx - .24, -.16, ZL + .10), root); H['lever'] = lv; obj('LeverStick', join(stick((0, 0, 0), (0, .05, .33), .011, 10), ball((0, .05, .34), .020)), ash(2), parent=lv); W2 = [(V((cx - .24, -.14, ZL + .28)), V((-.55, 2.57, .95))), (V((cx - .24, -.14, ZL + .18)), V((-.55, 2.57, .78)))]
    for s in (-1, 1):
        a = V((cx + s * .20, -1.12, ZL + .17)); W2 += [(a, V((s * 1.2, -1.30, ZL + .06))), (V((s * 1.2, -1.30, ZL + .06)), low(s * 3.95, YR)), (low(s * 3.95, YR), top(s * 5.62, YR)), (low(s * 5.62, YR), top(s * 3.95, YR)), (a, V((s * .31, -3.12, .80)))]
        T += [(a.lerp(V((s * 1.2, -1.30, ZL + .06)), .45), (V((s * 1.2, -1.30, ZL + .06)) - a).normalized())]
    if wires:
        warped.append(obj('Wires', join(*[stick(a, b, .0014, 4) for a, b in W]), steel(), parent=root)); warped.append(obj('ControlCables', join(*[stick(a, b, .0020, 5) for a, b in W2]), steel(), parent=root))
        tb = lathe([(-.05, .002), (-.045, .005), (-.03, .008), (.03, .008), (.045, .005), (.05, .002)], (0, 0, 0), (0, 0, 1), 8); TV, TF = [], []
        for p, d in [(a.lerp(b, .09), (b - a).normalized()) for a, b in W] + T:                # turnbuckles: one master, one per wire
            q = d.to_track_quat('Z', 'Y'); o_ = len(TV); TV += [p + q @ v for v in tb[0]]; TF += [tuple(i + o_ for i in f) for f in tb[1]]
        warped.append(obj('Turnbuckles', (TV, TF), metal((.62, .47, .24), .3, 0., 0., .3), parent=root))
        fit = [box(p, (.05, .05, .006)) for x in sx for y in (YF, YR) for p in (low(x, y), top(x, y))]; warped.append(obj('Fittings', join(*fit), steel(), smooth=False, parent=root))
    if with_engine:
        H['engine'] = engine(root); obj('FuelTank', lathe([(-.16, 0), (-.16, .055), (-.15, .062), (.15, .062), (.16, .055), (.16, 0)], (.68, YF - .10, ZU - .32), (0, 0, 1), 24), metal((.55, .53, .48), .35, .1, 0., .4), parent=root)
        obj('FuelLine', tube([(.68, YF - .10, ZU - .48), (.68, YF - .11, ZL + .9), (.66, YF - .2, ZL + .5), (EX + .2, EY + .42, EZ + .16)], .005, 6), copper(), parent=root); obj('Radiator', join(*[box((.60 + i * .035, YF - .005, 1.55), (.012, .05, 1.55)) for i in range(-2, 0)], box((.565, YF, 1.0), (.06, .035, .03)), box((.565, YF, 2.1), (.06, .035, .03))), metal((.42, .40, .36), .4, .2, 0., .5), parent=root)
        obj('WaterPipe', tube([(.56, YF, ZL + .30), (.50, -.12, ZL + .33), (EX + .1, EY + .43, EZ + .10)], .012, 8), plain((.05, .045, .04), .6), parent=root)
    SY = YR - .22
    if chains:
        c1, c2 = chainpath(CR, RS, (PX, PZ), RB, False, SY), chainpath(CR, RS, (-PX, PZ), RB, True, SY - .055); H['chainpaths'] = (c1, c2)
        obj('ChainR', chain(c1, detail=chain_detail), steel(), parent=root); obj('ChainL', chain(c2, detail=chain_detail), steel(), parent=root)
        obj('SprocketsSmall', join(sprocket((CR[0], SY, CR[1]), RS, 8), sprocket((CR[0], SY - .055, CR[1]), RS, 8)), steel(), smooth=False, parent=root)
        for s, y in ((1, SY), (-1, SY - .055)):
            q = empty('Big' + str(s), (s * PX, y, PZ), root); H['big' + ('R' if s > 0 else 'L')] = q; obj('SprocketBig', join(sprocket((0, 0, 0), RB, 23, .007)), steel(), smooth=False, parent=q); obj('SprocketHub', lathe([(-.03, 0), (-.03, .03), (.03, .03), (.03, 0)], (0, 0, 0), (0, 1, 0), 20), iron(), parent=q)
    B = []
    for s in (-1, 1):                                   # propeller shafts and their steel-tube V mounts
        B += [cyl((s * PX, SY - .10 + .16, PZ), (s * PX, PY + .02, PZ), .016), cyl((s * PX, YR - .30, PZ), (s * PX, PY + .10, PZ), .028)]
        for y in (YR, PY + .16):
            ye = max(y, -1.90); B += [cyl((s * PX + dx, ye, ZL + cham(-ye / CH) + droop(PX) + .01), (s * PX, y, PZ), .011, 8) for dx in (-.32, .32)] + [cyl((s * PX + dx, ye, ZU + cham(-ye / CH) + droop(PX) - .01), (s * PX, y, PZ), .011, 8) for dx in (-.32, .32)]
    if with_props or chains: obj('PropMounts', join(*B), metal((.30, .29, .28), .4, .1, 0., .4), parent=root)
    if with_props: H['propR'] = propeller('PropR', PX, 1, root); H['propL'] = propeller('PropL', -PX, -1, root)
    for o in warped:                                    # one displacement field for everything on the wing cell
        o.shape_key_add(name='Basis'); k = o.shape_key_add(name='warp', from_mix=False)
        for i, v in enumerate(o.data.vertices): k.data[i].co = v.co + V((0, 0, WARP * warpf(v.co.x, v.co.y)))
        k.slider_min = -1.5; k.slider_max = 1.5; k.value = 0
    H['warped'] = warped; H['warp'] = lambda a, fr=None: setwarp(H, a, fr); return H
def setwarp(H, a, fr=None):
    """a = cradle position -1..1; cradle, cables, wingtips and rudders move together"""
    H['cradle'].location.x = a * .10; H['rudder'].rotation_quaternion = Quaternion((0, 0, 1), math.radians(-13 * a))
    for o in H['warped']: o.data.shape_keys.key_blocks['warp'].value = a
    if fr is not None:
        H['cradle'].keyframe_insert('location', frame=fr); H['rudder'].keyframe_insert('rotation_quaternion', frame=fr)
        for o in H['warped']: o.data.shape_keys.key_blocks['warp'].keyframe_insert('value', frame=fr)
