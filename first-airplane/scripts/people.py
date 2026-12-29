"""Figures as constant-topology lofts: a pose is a set of targets, limbs are solved by two-bone IK, so hands and feet stay locked
to world-space contact points and a moving figure can be baked to shape keys (real motion blur)."""
from lib import *
def ik(a, t, l1, l2, pole):
    d = t - a; L = min(d.length, (l1 + l2) * .999); d = d.normalized() if d.length > 1e-6 else V((0, 0, -1)); t = a + d * L; c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); h = math.sqrt(max(0, 1 - c * c)) * l1; p = (pole - d * pole.dot(d)); p = p.normalized() if p.length > 1e-6 else d.orthogonal().normalized(); return a + d * c * l1 + p * h, t
def bend(a, k, b, n=5):
    """smooth limb centreline a-k-b"""
    P = [a.lerp(k, i / n) for i in range(n)] + [k.lerp(b, i / n) for i in range(n + 1)]
    for _ in range(2): P = [P[0]] + [(P[i - 1] + P[i] * 2 + P[i + 1]) / 4 for i in range(1, len(P) - 1)] + [P[-1]]
    return P
def hand(w, fwd, palm, curl=.5, spread=.0, side=1, k=1.):
    """w wrist, fwd finger direction, palm = palm normal; 4 fingers + thumb"""
    f = fwd.normalized(); p = (palm - f * palm.dot(f)).normalized(); s = f.cross(p) * side; G = [tube([w - f * .03, w + f * .02, w + f * .055, w + f * .092], [(.026, .021), (.034, .018), (.041, .016), (.039, .012)], 12, p)]
    for i in range(4):
        o = w + f * .088 + s * (.031 - .0205 * i); L = (.040, .044, .041, .033)[i]; q = [o]; a = 0; r = [.0098] * 5
        for j, m in enumerate((1, .72, .55)): a += curl * (.75, 1.0, .7)[j]; q.append(q[-1] + (f * math.cos(a) + p * math.sin(a) + s * spread * (1.5 - i)).normalized() * L * m)
        q.append(q[-1] + (q[-1] - q[-2]) * .12); G.append(tube(q, [.0098, .0098, .0088, .0078, .003], 8, p))
    b = w + f * .035 + s * .030; a = curl * .8; G.append(tube([b - f * .02, b + s * .022 + f * .022 + p * .008, b + s * (.034 - .02 * curl) + f * .052 + p * .03 * curl * 1.4, b + s * (.034 - .035 * curl) + f * .076 + p * .05 * curl * 1.4, b + s * (.034 - .036 * curl) + f * .08 + p * .052 * curl * 1.4], [.014, .0135, .0115, .0095, .003], 8, p))
    v, F = join(*G); return [w + (q - w) * k for q in v], F
def body(hip, neck, side, handL, handR, footL, footR, face=None, h=1.78, coat=.0, elbow=None, knee=None, toe=None, palmL=None, palmR=None, curl=(.6, .6), wide=1., look=None, fwdL=None, fwdR=None, apron=False):
    """world-space pose -> {part: geometry}. side = the figure's right"""
    k = h / 1.78; hip, neck = V(hip), V(neck); up = (neck - hip).normalized(); rt = V(side); rt = (rt - up * rt.dot(up)).normalized(); fw = up.cross(rt); D = {}
    face = V(face).normalized() if face else fw; knee = V(knee) if knee else fw; elbow = V(elbow) if elbow else (-fw * .8 - up * .5)
    L = (neck - hip).length; c = lambda t, o=0.: hip + up * (L * t) + fw * o
    prof = [(-.34 - coat * .5, .205 + coat * .06, .155 + coat * .05, .0), (-.20 - coat * .3, .200, .150, .0), (-.04, .186, .134, .0), (.20, .172, .124, .005), (.45, .188, .134, .012), (.68, .208, .138, .012), (.84, .205, .122, .002), (.93, .150, .098, -.008), (1.0, .080, .080, -.004), (1.05, .066, .070, .0)]
    D['coat'] = loft([oval(c(t, o * k), rt * a * k * wide, fw * b * k, 24, 2.35) for t, a, b, o in prof])
    shp = [c(.86) + rt * s * .185 * k * wide for s in (-1, 1)]; sl, hd = [], []
    for i, (s, t, pm, fd) in enumerate(((-1, handL, palmL, fwdL), (1, handR, palmR, fwdR))):
        a = shp[i]; e, w = ik(a, V(t), .285 * k, .265 * k, elbow + rt * s * .35); P = bend(a, e, w); n = len(P); sl.append(tube([a - (e - a).normalized() * .045 * k] + P, [.040 * k] + [lerp(.068, .046, j / (n - 1)) * k * (1.06 if j % 2 else 1.) for j in range(n)], 14)); f = V(fd).normalized() if fd else (w - e).normalized(); hd.append(hand(w - f * .008, f, V(pm) if pm else (-rt * s), curl[i], .03, -s, k))
    D['sleeves'] = join(*sl); D['hands'] = join(*hd); lg, bt = [], []
    for s, t in ((-1, footL), (1, footR)):
        a = hip + rt * s * .092 * k - up * .02; e, w = ik(a, V(t), .445 * k, .435 * k, knee + rt * s * .08); P = bend(a, e, w, 6); n = len(P); lg.append(tube(P, [lerp(.105, .066, (j / (n - 1)) ** .8) * k * (1.05 if j % 2 else 1.) for j in range(n)], 14))
        f = V(toe[0 if s < 0 else 1]) if toe else V((knee.x, knee.y, 0)); f = f.normalized() if f.length > 1e-3 else V((0, 1, 0)); u = f.cross(rt); u = u if u.z > 0 else -u; u = V((0, 0, 1)) - f * f.z if abs(f.z) < .8 else u; u = u.normalized(); ss = f.cross(u)
        bt.append(tube([w + u * .10, w + u * .02], [.054 * k, .05 * k], 12)); bt.append(loft([oval(w + f * y * k - u * (.075 - z / 2) * k, ss * a_ * k, u * z / 2 * k, 14, 2.8) for y, a_, z in ((-.085, .022, .05), (-.075, .036, .095), (-.02, .040, .115), (.05, .041, .100), (.12, .046, .070), (.175, .042, .050), (.198, .024, .030))]))
    D['trousers'] = join(*lg); D['boots'] = join(*bt)
    # head: face frame from the look direction
    hf = face; hu = (up * .5 + V((0, 0, 1)) * .5); hu = (hu - hf * hu.dot(hf)).normalized(); hr = hf.cross(hu); C = neck + up * .045 * k + (hu * .125 + hf * .022) * k; H = lambda x, y, z: C + (hr * x + hf * y + hu * z) * k
    R = []
    for z, a, yb, yf in ((-.175, .050, -.055, .035), (-.12, .054, -.070, .062), (-.108, .056, -.075, .082), (-.085, .062, -.084, .092), (-.05, .070, -.092, .091), (-.015, .0745, -.097, .090), (.02, .077, -.100, .088), (.05, .078, -.100, .092), (.08, .074, -.094, .084), (.108, .058, -.074, .062), (.125, .030, -.04, .03)): R.append(oval(H(0, (yb + yf) / 2, z), hr * a * k, hf * (yf - yb) / 2 * k, 22, 2.2))
    nose = tube([H(0, .088, .035), H(0, .100, .008), H(0, .113, -.018), H(0, .098, -.030)], [(.007 * k, .006 * k), (.0095 * k, .009 * k), (.0135 * k, .011 * k), (.010 * k, .005 * k)], 10, hr)
    ears = [ball(H(s * .079, -.008, -.005), (.012 * k, .020 * k, .030 * k), 10, 8) for s in (-1, 1)]; brow = [tube([H(s * .015, .0925, .043), H(s * .035, .0905, .047), H(s * .056, .076, .040)], [.0028 * k, .0045 * k, .002 * k], 8) for s in (-1, 1)]
    lips = [tube([H(-.024, .084, -.066), H(0, .0945, -.063), H(.024, .084, -.066)], [.002 * k, .0052 * k, .002 * k], 6)]; D['head'] = join(loft(R), nose, *ears, *lips); D['brows'] = join(*brow)
    D['eyes'] = join(*[ball(H(s * .032, .0755, .014), .0125 * k, 12, 8) for s in (-1, 1)]); D['pupils'] = join(*[ball(H(s * .032, .0850, .0135), .0052 * k, 10, 6) for s in (-1, 1)]); D['lids'] = join(*[tube([H(s * .018, .084, .022), H(s * .032, .0895, .0245), H(s * .047, .080, .021)], [.003 * k, .0052 * k, .003 * k], 6) for s in (-1, 1)])
    D['moustache'] = tube([H(-.036, .084, -.052), H(-.018, .097, -.043), H(0, .100, -.041), H(.018, .097, -.043), H(.036, .084, -.052)], [(.002 * k, .003 * k), (.006 * k, .008 * k), (.006 * k, .009 * k), (.006 * k, .008 * k), (.002 * k, .003 * k)], 8, hu)
    HR = []
    for z, a, yb, yf in ((-.075, .066, -.092, -.045), (-.04, .0755, -.103, -.02), (.0, .0815, -.108, -.008), (.03, .0835, -.108, .01), (.07, .081, -.104, .085), (.10, .070, -.088, .078), (.130, .035, -.045, .04)): HR.append(oval(H(0, (yb + yf) / 2, z), hr * a * k, hf * (yf - yb) / 2 * k, 20, 2.3))
    D['hair'] = loft(HR); D['hairline'] = loft([oval(H(0, (yb + yf) / 2, z), hr * a * k, hf * (yf - yb) / 2 * k, 20, 2.3) for z, a, yb, yf in ((-.085, .050, -.088, -.05), (-.05, .0705, -.099, -.028), (-.01, .0765, -.104, .012), (.03, .0815, -.106, .030), (.066, .0835, -.103, .05))])
    if apron:
        Q = [(-.62, .24, .175), (-.34, .215, .165), (-.04, .192, .142), (.20, .180, .134), (.45, .15, .142), (.70, .11, .147)]; D['apron'] = loft([[c(t, 0) + rt * math.cos(q) * a * k * m + fw * (math.sin(q) * b * m) * k for m, qs in ((1.02, range(13)), (.99, range(12, -1, -1))) for q in [math.radians(18 + 12 * j) for j in qs]] for t, a, b in Q])
    t = -.10; cp = lambda y, z: H(0, y, z); tilt = lambda y: t * y
    D['cap'] = join(loft([oval(H(0, y0, z + tilt(y0)), hr * a * k, (hf + hu * t).normalized() * b * k, 24, 2.1) for y0, z, a, b in ((-.006, .048, .0855, .104), (-.006, .078, .0865, .105), (-.004, .083, .112, .130), (.0, .100, .124, .140), (.002, .118, .115, .130), (.0, .132, .07, .08), (0, .136, .004, .004))]), loft([[H(math.sin(q) * a, .055 + math.cos(q) * b, z + dz) for q, dz in [(j / 11 * 2.9 - 1.45, 0.) for j in range(12)] + [(1.45 - j / 11 * 2.9, .006) for j in range(12)]] for a, b, z in ((.075, .035, .050), (.082, .070, .044), (.080, .095, .034))]))
    D['collar'] = tube([c(1.03) + rt * math.cos(q) * .064 * k + fw * (math.sin(q) * .070 + .004) * k + up * (.030 if math.sin(q) < .8 else .012) for q in [j / 16 * tau for j in range(16)]], (.007 * k, .018 * k), 6, up, True)
    return D
COAT = dict(wool=(.022, .023, .028), brown=(.052, .036, .024), grey=(.075, .072, .068), shirt=(.36, .34, .30), apron=(.12, .085, .055))
def mats(col, who='man', cap=True, trous=(.030, .029, .031)):
    w = wool(COAT[col]) if col != 'shirt' else plain(COAT[col], .85, .25, .8, 90.)
    return dict(coat=w, sleeves=w, trousers=wool(trous), boots=plain((.028, .02, .014), .45, 0., .4, 40.), hands=skin(), head=skin(), brows=plain((.05, .032, .02), .9), eyes=plain((.62, .60, .57), .15), pupils=plain((.02, .015, .01), .1), lids=plain((.32, .17, .11), .6), moustache=plain((.045, .027, .016), .95, .3, 1., 300.), hair=plain((.045, .028, .017), .9, .3, 1., 260.), cap=wool(COAT['brown'] if col == 'grey' else (.032, .031, .033)), collar=plain((.55, .53, .49), .7))
def flesh(o, vox=.0021, it=9):
    """fuse palm, fingers and thumb into one skin"""
    for m in list(o.modifiers): o.modifiers.remove(m)
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = 1; m = o.modifiers.new('fuse', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = vox; m.use_smooth_shade = True; m = o.modifiers.new('soft', 'SMOOTH'); m.factor = .5; m.iterations = it
def person(name, col='wool', moustache=False, cap=True, bald=False, folds=1., parent=None, **pose):
    D = body(**pose); M = mats(col); M['apron'] = plain((.21, .165, .115), .9, .2, .6, 120.); O = {}
    for n, g in D.items():
        if (n == 'moustache' and not moustache) or (n == 'cap' and not cap) or (n == 'hair' and (cap or bald)) or (n == 'hairline' and not (cap or bald)): continue
        o = O[n] = obj(f'{name}_{n}', g, M['hair' if n == 'hairline' else n], sub=1, angle=180)
        if folds and n == 'hands': flesh(o)
        if folds and n in ('coat', 'sleeves', 'trousers', 'apron'):
            o.modifiers['sub'].levels = o.modifiers['sub'].render_levels = 3
            for sc, a in ((.16, .020), (.055, .012)): x = bpy.data.textures.new('fold', 'CLOUDS'); x.noise_scale = sc; x.noise_depth = 2; m = o.modifiers.new('fold', 'DISPLACE'); m.texture = x; m.strength = a * folds; m.mid_level = .5; m.texture_coords = 'GLOBAL'
    if parent:
        for o in O.values(): o.parent = parent
    return O
def animate(O, poses):
    """poses: [(frame, pose dict)] -> one relative key per pose, linear blend, so the shutter sees true vertex motion"""
    for f, ps in poses:
        D = body(**ps)
        for n, o in O.items():
            if not o.data.shape_keys: o.shape_key_add(name='Basis')
            k = o.shape_key_add(name=f'f{f}', from_mix=False); co = [c for v in D[n][0] for c in v]; k.points.foreach_set('co', co) if hasattr(k, 'points') and len(k.points) * 3 == len(co) else k.data.foreach_set('co', co)
    fr = [f for f, _ in poses]
    for o in O.values():
        kb = o.data.shape_keys.key_blocks
        for i, f in enumerate(fr):
            k = kb[f'f{f}']; k.slider_max = 1
            for g, v in ((fr[i - 1] if i else f - 1, 0. if i else 1.), (f, 1.), (fr[i + 1] if i < len(fr) - 1 else f + 1, 0. if i < len(fr) - 1 else 1.)): k.value = v; k.keyframe_insert('value', frame=g)
        ad = o.data.shape_keys.animation_data.action
        for l in ad.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
def stand(x, y, yaw, h=1.78, lean=0., hands='down', gap=.13, look=None, z=0., **k):
    """standing pose; yaw 0 faces +Y"""
    a = math.radians(yaw); fw = V((-math.sin(a), math.cos(a), 0)); rt = V((math.cos(a), math.sin(a), 0)); o = V((x, y, z)); q = h / 1.78; hip = o + V((0, 0, .93 * q)); neck = hip + V((0, 0, .56 * q)) + fw * lean
    if hands == 'down': hl, hr = [hip + rt * s * .27 * q + fw * .05 - V((0, 0, .03)) for s in (-1, 1)]
    elif hands == 'pockets': hl, hr = [hip + rt * s * .20 * q + fw * .10 + V((0, 0, .06)) for s in (-1, 1)]
    else: hl, hr = V(hands[0]), V(hands[1])
    d = dict(hip=hip, neck=neck, side=rt, handL=hl, handR=hr, footL=o - rt * gap + V((0, 0, .075 * q)) + fw * .04, footR=o + rt * gap + V((0, 0, .075 * q)) - fw * .03, knee=fw, h=h, face=(V(look) - (neck + V((0, 0, .15)))) if look else fw); d.update(k); return d

def runpose(t, x, y, h=1.79, arm=None, speed=3.04, grab=0., side=1):
    """jog along +Y; t in seconds, stance foot fixed on the sand while it carries weight"""
    f = 1.42; ph = (t * f) % 1; k = h / 1.78; bob = .035 * math.sin(4 * math.pi * ph + .6); hip = V((x, y, .90 * k + bob)); feet, toes = [], []
    for s, o in ((-1, 0.), (1, .5)):
        q = (ph + o) % 1; d = .40
        if q < d: u = q / d; yy = (.5 - u) * speed * d / f; z = .075 + .10 * max(0, u - .7) / .3; tp = -.9 * max(0, u - .65)
        else: u = (q - d) / (1 - d); yy = lerp(-.5, .5, sm(u)) * speed * d / f; z = .075 + .10 * (1 - u) + .34 * math.sin(math.pi * u) * (1 - .45 * u); tp = lerp(-.9, .3, sm(u))
        feet.append(V((x + s * .10, y + yy + .04, z))); toes.append(V((0, 1, tp)))
    sw = math.sin(tau * ph + 1.2); sh = hip + V((0, .10, .50)); hl = sh + V((-.30, .16 * sw + .14, -.32 + .10 * sw)); hr = sh + V((.30, -.16 * sw + .14, -.32 - .10 * sw))
    if grab and arm is not None:
        g = V(arm)
        if side < 0: hl = hl.lerp(g, grab)
        else: hr = hr.lerp(g, grab)
    return dict(hip=hip, neck=hip + V((0, .16, .54 * k)), side=(1, -.10 * sw, 0), handL=hl, handR=hr, footL=feet[0], footR=feet[1], toe=toes, knee=(0, 1, 0), face=(-.35, 1, .05), h=h)
def pilot(H, folds=1.):
    from flyer import ZL
    return person('Orville', 'wool', moustache=True, folds=folds, parent=H['root'], h=1.73, hip=(-.42, -1.12, ZL + .30), neck=(-.42, -.58, ZL + .42), side=(1, 0, 0), handL=(-.655, -.17, ZL + .38), handR=(-.08, -.08, ZL + .16), footL=(-.54, -1.98, ZL + .17), footR=(-.31, -1.98, ZL + .17), face=(0, 1, .10), knee=(0, 0, -1), toe=[(0, -.75, -.6)] * 2, elbow=(0, -.3, -.5), curl=(1.1, .9))
