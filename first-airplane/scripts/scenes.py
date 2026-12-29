"""The 18 setups. Each function builds a scene and returns dict(cams=[...]) ; moving shots also give frames, step, movers."""
from lib import *
from flyer import *
from people import *
from env import *
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FT = .3048
# ------------------------------------------------------------ shop kit
def shop(w=6., d=7., h=3.1, win=(-1, .6), wincol=(.80, .90, 1.), k=1., floor=True):
    wl = wood((.27, .19, .125), (.13, .088, .055), 2, .8, dirt=.6); fl = wood((.33, .235, .15), (.17, .11, .065), 1, .7, dirt=.6)
    if floor: obj('Floor', join(*[box((-w / 2 + .09 + i * .18, 0, -.02), (.176, d, .04)) for i in range(int(w / .18))]), fl, smooth=False, bevel=.003)
    P = [box((-w / 2 + .10 + i * .2, d / 2, h / 2), (.195, .03 + .008 * (i % 2), h)) for i in range(int(w / .2))]; wy, wz, ww, wh = win[1], 1.75, 1.5, 1.45; x = -w / 2
    for i in range(int(d / .2)):
        y = -d / 2 + .1 + i * .2
        if abs(y - wy) < ww / 2: P += [box((x, y, (wz - wh / 2) / 2), (.03, .195, wz - wh / 2)), box((x, y, (h + wz + wh / 2) / 2), (.03, .195, h - wz - wh / 2))]
        else: P.append(box((x, y, h / 2), (.03 + .008 * (i % 2), .195, h)))
        P.append(box((w / 2, y, h / 2), (.03, .195, h)))
    obj('Walls', join(*P), wl, smooth=False); obj('Ceiling', join(box((0, 0, h + .03), (w, d, .05)), *[box((0, -d / 2 + .5 + i * .9, h - .08), (w, .07, .16)) for i in range(int(d / .9) + 1)]), wl, smooth=False)
    M = [box((x, wy + s * ww / 2, wz), (.09, .07, wh + .1)) for s in (-1, 1)] + [box((x, wy, wz + s * wh / 2), (.09, ww + .1, .07)) for s in (-1, 1)] + [box((x, wy + o * ww, wz), (.03, .025, wh)) for o in (-.25, 0, .25)] + [box((x, wy, wz + o * wh), (.03, ww, .025)) for o in (-.17, .17)]; obj('Window', join(*M), plain((.24, .22, .19), .7), smooth=False)
    obj('Outside', box((x - .5, wy, wz), (.02, 3., 2.6)), emit(wincol, 3.2 * k)); light('AREA', (x - .25, wy, wz), (0, wy - .1, .7), 240 * k, 1.5, wincol, 1.4); s = light('SPOT', (x - 3.2, wy + 1.4, 4.3), (.1, wy - .8, .7), 2600 * k, .5, (1., .80, .55)); s.data.shadow_soft_size = .08
    light('AREA', (w / 2 - .5, -d / 2 + .3, 2.4), (0, .3, 1.), 26 * k, .8, (1., .62, .32)); bg((.5, .55, .62), .05)
def bench(x, y, L, D=.75, h=.88, yaw=0.):
    w = wood((.40, .28, .165), (.21, .135, .075), 0, .62, dirt=.7); obj('Bench', join(*[box((x, y - D / 2 + D / 8 * (2 * i + 1), h - .03), (L, D / 4 - .006, .06)) for i in range(4)], *[box((x + sx * (L / 2 - .12), y + sy * (D / 2 - .07), h / 2 - .03), (.09, .09, h - .06)) for sx in (-1, 1) for sy in (-1, 1)], box((x, y - D / 2 + .05, h - .13), (L - .1, .03, .13))), w, smooth=False, bevel=.005)
def wheel(c, ax, r=.33):
    c, ax = V(c), V(ax).normalized(); u = ax.orthogonal().normalized(); w = ax.cross(u); R = [c + (u * math.cos(a) + w * math.sin(a)) * r for a in (i / 40 * tau for i in range(40))]; R2 = [c + (u * math.cos(a) + w * math.sin(a)) * (r - .024) for a in (i / 40 * tau for i in range(40))]
    obj('Tyre', tube(R, .017, 8, ax, True), plain((.05, .045, .042), .75)); obj('Rim', tube(R2, (.013, .008), 6, ax, True), steel()); obj('Spokes', join(cyl(c - ax * .04, c + ax * .04, .02, 12), *[stick(c + ax * (.03 if i % 2 else -.03) + (u * math.cos(i / 28 * tau) + w * math.sin(i / 28 * tau)) * .018, c + (u * math.cos(i / 28 * tau + .25 * (-1) ** (i // 2)) + w * math.sin(i / 28 * tau + .25 * (-1) ** (i // 2))) * (r - .03), .0011, 4) for i in range(28)]), steel())
def bicycle(M, wheels=True, col=(.03, .035, .035)):
    q = lambda x, z: M @ V((x, 0, z)); s = (0., .52); bb, st, hd, hb, rw, fw = q(0, .28), q(-.16, .82), q(.42, .84), q(.45, .70), q(-.45, .34), q(.62, .34); y = M.to_3x3() @ V((0, 1, 0))
    obj('BikeFrame', join(*[stick(a, b, r, 10) for a, b, r in ((bb, st, .014), (st, hd, .013), (hb, bb, .015), (hd + (hd - hb) * .3, hb, .017))], *[stick(a + y * s_ * .05, b + y * s_ * .02, .009, 8) for s_ in (-1, 1) for a, b in ((rw, bb), (rw, st), (fw, hb))], tube([q(.40, .93) + y * .24 + q(-.1, 0) - q(0, 0), q(.42, .95) + y * .2, q(.43, .93), q(.42, .95) - y * .2, q(.40, .93) - y * .24 + q(-.1, 0) - q(0, 0)], .010, 8), stick(hd, q(.43, .93), .011)), plain(col, .25, 0., 0., 60., .6)); obj('Saddle', tube([q(-.30, .93), q(-.22, .95), q(-.02, .94)], [(.07, .02), (.06, .03), (.015, .012)], 10), plain((.10, .055, .03), .5)); obj('Post', stick(st, q(-.17, .93), .011), steel())
    if wheels:
        for c in (rw, fw): wheel(c, y)
def tools(x, y, z, L, seed=1):
    r = random.Random(seed); W, S = [], []
    for i in range(int(L / .11)):
        a = r.uniform(-.7, .7); c = V((x - L / 2 + i * .11, y + r.uniform(-.1, .1), z + .012)); d = V((math.sin(a), math.cos(a), 0)); l = r.uniform(.09, .16)
        if i % 3 == 0: W.append(tube([c - d * l, c - d * .02, c], [.010, .014, .009], 10)); S.append(stick(c, c + d * l, (.004, .003), 8))
        elif i % 3 == 1: S += [stick(c - d * l, c + d * l, (.009, .003), 8), cyl(c + d * l - V((0, 0, .005)), c + d * l + V((0, 0, .005)), .019, 12)]
        else: W.append(stick(c - d * l, c + d * l * .8, (.012, .010), 8)); S.append(box(c + d * l * .9 + V((0, 0, .008)), (.10, .028, .028), Matrix.Rotation(-a, 3, 'Z')))
    obj('ToolWood', join(*W), wood((.48, .32, .17), (.27, .16, .08), 1, .5)); obj('ToolSteel', join(*S), metal((.35, .35, .35), .4, .2, 0., .5))
def walltools(y, x0, n, z=1.75, seed=2):
    r = random.Random(seed); W, S = [box((x0 + n * .07, y - .02, z + .16), (n * .15, .03, .05))], []
    for i in range(n):
        x = x0 + i * .15; l = r.uniform(.14, .30)
        S.append(stick((x, y - .05, z + .13), (x, y - .05, z - l * .6), (.010 + .012 * (i % 3 == 0), .004), 8)); W.append(stick((x, y - .05, z - l * .6), (x, y - .05, z - l * .6 - .11), (.014, .014), 8))
    obj('WallToolWood', join(*W), wood((.42, .28, .15), (.22, .13, .07), 2, .6)); obj('WallToolSteel', join(*S), metal((.30, .30, .30), .45, .2, 0., .5))
def shavings(cx, cy, z, sx, sy, n, seed=3, k=1.):
    r = random.Random(seed); G = []
    for i in range(n):
        c = V((cx + r.gauss(0, sx), cy + r.gauss(0, sy), z)); a0 = r.uniform(0, tau); d = V((math.cos(a0), math.sin(a0), 0)); R = r.uniform(.008, .018) * k; t = r.uniform(3, 9); P_ = [c + d * (R * math.sin(a) + a * .003 * k) + V((0, 0, R * (1 - math.cos(a)))) for a in (j / 12 * t for j in range(13))]; G.append(tube(P_, (.007 * k, .0004), 4, d.cross(V((0, 0, 1)))))
    obj('Shavings', join(*G), wood((.72, .54, .33), (.55, .38, .2), 0, .7), angle=180)
def lines(name, L, r, m): return obj(name, join(*[stick(a, b, r, 4) for a, b in L]), m)
# ------------------------------------------------------------ exterior helpers
def beach(res=1., wet=.35, dents=(), flat=26., sky_=None, far=520.): g = ground(flat, wet, far, dents, res); sky(**(sky_ or {})); return g
def tufts(n, x0, x1, y0, y1, seed=1, h=.55, s=(.7, 1.4), flat=26.):
    r = random.Random(seed); L = []
    for i in range(n): x, y = r.uniform(x0, x1), r.uniform(y0, y1); L.append((x, y, height(x, y, flat), r.uniform(*s)))
    grass(L, seed, h=h)
def place(H, x, y, z, pitch=0., roll=0., yaw=0., fr=None):
    r = H['root']; r.location = (x, y, z); r.rotation_quaternion = Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((0, 1, 0), math.radians(roll)) @ Quaternion((1, 0, 0), math.radians(pitch))
    if fr is not None: r.keyframe_insert('location', frame=fr); r.keyframe_insert('rotation_quaternion', frame=fr)
def spin(H, n, rpm=350, f0=0):
    """props turn opposite ways (one chain is crossed); 1,025 engine rpm x 8/23 = about 350"""
    w = rpm / 60 * tau / 30
    for f in range(f0 - 1, n + 2):
        for k, s in (('propR', 1), ('propL', -1)): H[k].rotation_quaternion = Quaternion((0, 1, 0), s * w * f + (0 if s > 0 else 1.1)); H[k].keyframe_insert('rotation_quaternion', frame=f)
def linear():
    for a in bpy.data.actions:
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
def onlookers(L, folds=0.):
    for i, (x, y, yaw, h, c, hd) in enumerate(L): p = stand(x, y, yaw, h, .0, hands=hd, z=height(x, y)); p['coat'] = .5; person(f'On{i}', c, folds=folds, **p)
def key(fn, n, every=3):
    return sorted({*range(-every, n + every + 1, every)})
# ------------------------------------------------------------ shots
def s01():
    n = 90; beach(1., sky_=dict(sun_az=188, sun_el=9, cloud=.5, sun=3.4)); rail(-14.5); H = flyer(); O = pilot(H, 0.); spin(H, n)
    pos = lambda f: (0, -9.2 + 3.04 * f / 30, .60 + .10 * math.sin(f / 26) + .002 * f, 4.5 + .8 * math.sin(f / 19), .8 * math.sin(f / 23))
    for f in range(-1, n + 2): place(H, *pos(f)[:3], pos(f)[3], pos(f)[4], fr=f)
    linear(); st = lambda f: V((STR[3] + .02, pos(f)[1] + YF - .02, pos(f)[2] + ZL + .62)); K = key(None, n); P = [(f, runpose(f / 30, STR[3] + .52, pos(f)[1] - .10, arm=st(f), grab=1., side=-1)) for f in K]; W = person('Wilbur', 'wool', folds=0., **P[0][1]); animate(W, P)
    tufts(60, -40, -14, -60, 10, 3)
    return dict(cams=[((6.4, 14.2, 1.15), (1.75, -7., 2.15), 37)], n=n, step=1, movers=True, dust=.6)
def s02():
    beach(1.3, .6, sky_=dict(sun_az=150, sun_el=16, cloud=1.05, sun=.0, seed=4), far=300.); H = flyer(); place(H, 2.6, 25., .02, 0, 0, 24); sea(120)
    v, f = [], []; nx, ny = 90, 60
    for j in range(ny):
        for i in range(nx): x = lerp(-9, 9, i / (nx - 1)); y = lerp(-12, 3.2, j / (ny - 1)); v.append(V((x, y, 1.9 * sm((3.2 - y) / 6.5) + .05 * mn.noise(V((x, y, 1))) + .25 * mn.noise(V((x * .3, y * .3, 7))) * sm((3.2 - y) / 5) - .05)))
    f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]; obj('Dune', (v, f), sandmat(.6, 300.), angle=180)
    dz = lambda x, y: 1.9 * sm((3.2 - y) / 6.5) + .05 * mn.noise(V((x, y, 1))) + .25 * mn.noise(V((x * .3, y * .3, 7))) * sm((3.2 - y) / 5) - .05
    for i, (x, y, h, c, yaw, hd) in enumerate(((-.80, -3.3, 1.79, 'wool', -10, 'pockets'), (-.02, -2.9, 1.73, 'brown', -6, 'down'))): p = stand(x, y, yaw, h, hands=hd, z=dz(x, y)); p['coat'] = .75; person(f'M{i}', c, **p)
    r = random.Random(8); G = []
    for i in range(90):
        x = r.choice((-1, 1)) * r.uniform(1., 4.4); y = r.uniform(-6.5, -1); G.append((x, y, dz(x, y), r.uniform(.7, 1.5)))
    grass(G, 5, wind=(.75, .15), h=.6); footprints([[(.2, 3.6), (-.9, 21)], [(.8, 3.8), (.9, 21.5)], [(4, 9), (2, 21)]])
    return dict(cams=[((1.0, -9.8, 3.75), (.12, 6., 1.9), 38)], drift=1)
def s03():
    shop(6., 7.2, 3.1, win=(-1, .3)); bench(0, .9, 3.2, 1.0); obj('Drawing', box((-.05, .84, .884), (1.45, .78, .002)), plain((.62, .57, .46), .85, 0., .2, 20.), smooth=False); ink = plain((.10, .09, .10), .9)
    X = lambda x, y: V((-.05 + x, .84 + y, .8865)); L = [(X(-.62, .12), X(.62, .12)), (X(-.62, .02), X(.62, .02)), (X(-.62, .02), X(-.62, .12)), (X(.62, .02), X(.62, .12))] + [(X(-.62 + i * .062, .02), X(-.62 + i * .062, .12)) for i in range(21)] + [(X(-.62, -.12), X(.62, -.12)), (X(-.62, -.22), X(.62, -.22))] + [(X(x, -.22), X(x, -.12)) for x in (-.62, -.4, -.23, -.07, .07, .23, .4, .62)] + [(X(-.15, -.33), X(.15, -.33)), (X(-.15, .26), X(.15, .26)), (X(-.15, .30), X(.15, .30))]; lines('Ink', L, .0011, ink)
    obj('Weights', join(*[lathe([(0, .034), (.03, .034), (.034, .02), (.05, .02), (.05, 0)], X(x, y), (0, 0, 1), 16) for x in (-.66, .66) for y in (-.33, .33)]), iron()); tools(1.15, 1.05, .88, .7, 4); tools(-1.2, 1.15, .88, .6, 6)
    for i, (x, y) in enumerate(((-1.5, 2.2), (.35, 2.6), (1.7, 1.7))): bicycle(Matrix.Translation((x, y, 1.95 + .05 * i)) @ Matrix.Rotation(.4 * i - .5, 4, 'Z'), wheels=i != 1, col=((.03, .035, .035), (.11, .03, .025), (.03, .05, .04))[i])
    for i in range(6): wheel((2.05 + i * .06, 2.6 - i * .10, .34 + .01 * i), (.95, -.25, .12 + .02 * i))
    for i in range(3): wheel((-2.2 + .7 * i, 3.45, 1.75), (0, 1, 0))
    walltools(3.55, .5, 11); shavings(0, -.1, .002, 1., .8, 90); stoolr = lathe([(0, .16), (.03, .17), (.04, 0)], (1.5, -.3, .55), (0, 0, 1), 20); obj('Stool', join(stoolr, *[stick((1.5 + a * .1, -.3 + b * .1, .55), (1.5 + a * .17, -.3 + b * .17, 0), .014) for a in (-1, 1) for b in (-1, 1)]), ash(2))
    person('Wilbur', 'shirt', cap=False, bald=True, apron=True, h=1.79, hip=(-.62, 1.72, .92), neck=(-.42, 1.40, 1.38), side=(-.93, -.36, 0), handL=(-.02, 1.06, .93), handR=(-.55, 1.06, .93), footL=(-.52, 1.78, .075), footR=(-.80, 1.72, .075), face=(.38, -.62, -.68), palmL=(0, 0, -1), palmR=(0, 0, -1), curl=(.2, .15))
    person('Orville', 'shirt', cap=False, moustache=True, apron=True, h=1.73, hip=(.72, 1.66, .90), neck=(.52, 1.36, 1.33), side=(-.93, .36, 0), handL=(.62, 1.05, .93), handR=(.22, .98, .93), footL=(.86, 1.70, .075), footR=(.60, 1.76, .075), face=(-.45, -.60, -.66), palmL=(0, 0, -1), palmR=(0, 0, -1), curl=(.15, .5))
    return dict(cams=[((.55, -2.35, 1.42), (.02, 1.2, 1.32), 41)], move=(.10, 0), dustmotes=1, fstop=4.)
def engineblock(at, yaw=0., s=1.):
    e = engine(None); M = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation((-EX, -EY, -EZ)); e.matrix_world = M; return e
def s04():
    shop(5., 6., 3., win=(-1, .2), k=1.1); al = metal((.72, .72, .71), .22, .08, .7, .08); gi = metal((.13, .14, .13), .5, .4, 0., .6); w = 0
    obj('LatheBed', join(box((0, .25, .86), (2.2, .10, .12)), box((0, .47, .86), (2.2, .10, .12)), box((-.9, .36, .45), (.24, .4, .8)), box((.9, .36, .45), (.24, .4, .8)), box((-.80, .36, 1.05), (.42, .36, .32))), gi, bevel=.012, smooth=False); obj('Chuck', lathe([(0, .13), (.07, .13), (.075, .12), (.09, .12), (.09, 0)], (-.59, .36, 1.12), (1, 0, 0), 32), steel()); obj('Jaws', join(*[box(V((-.46, .36, 1.12)) + V((0, math.cos(a), math.sin(a))) * .10, (.07, .04, .04), Matrix.Rotation(a, 3, 'X')) for a in (.3, .3 + tau / 3, .3 + 2 * tau / 3)]), steel(), bevel=.004)
    obj('Work', lathe([(0, .088), (.20, .088), (.205, .084), (.205, .052), (.05, .052), (.05, 0)], (-.47, .36, 1.12), (1, 0, 0), 48), al); obj('Rough', lathe([(0, .092), (.10, .092)], (-.468, .36, 1.12), (1, 0, 0), 40), castal())
    obj('Carriage', join(box((-.02, .36, .95), (.24, .42, .06)), box((-.02, .36, 1.0), (.12, .16, .06)), box((-.02, .36, 1.05), (.09, .09, .06))), gi, bevel=.008, smooth=False); obj('BoringBar', join(cyl((.14, .36, 1.115), (-.33, .36, 1.115), .017, 16), box((-.33, .36 - .025, 1.115), (.012, .04, .012))), steel()); obj('Handwheel', join(tube([V((.12, .10, .95)) + V((math.cos(a), 0, math.sin(a))) * .07 for a in (i / 24 * tau for i in range(24))], .008, 8, V((0, 1, 0)), True), cyl((.12, .16, .95), (.12, .08, .95), .014), stick((.05, .10, .95), (.19, .10, .95), .006), stick((.12, .10, .88), (.12, .10, 1.02), .006), cyl((.17, .10, .99), (.17, .04, .99), .009)), steel())
    r = random.Random(2); C = []
    for i in range(42):
        c = V((-.25 + r.gauss(0, .07), .33 + r.gauss(0, .08), .985 if i % 3 else .925)); R = r.uniform(.005, .013); a0 = r.uniform(0, tau); d = V((math.cos(a0), math.sin(a0), r.uniform(-.1, .5))).normalized(); u = d.orthogonal().normalized(); q = d.cross(u); C.append(tube([c + d * a * .0022 + (u * math.cos(a) + q * math.sin(a)) * R for a in (j * .5 for j in range(r.randint(14, 34)))], (.0022, .0004), 4, d))
    c = V((-.262, .315, 1.10)); C.append(tube([c + V((.004 * a, -.012 * a ** .5, -.004 * a)) + V((0, math.cos(a), math.sin(a))) * .011 for a in (j * .45 for j in range(44))], (.0024, .0004), 4)); obj('Chips', join(*C), al, angle=180)
    bench(.35, 2.05, 2.6, .8, .95); engineblock((.05, 1.98, 1.19), math.radians(-80)); obj('Cloth', box((.72, 1.80, .953), (.62, .30, .006)), plain((.42, .36, .27), .95, .2, .8, 50.), smooth=False); obj('Pistons', join(*[lathe([(0, .050), (.012, .0508), (.014, .049), (.018, .049), (.02, .0508), (.03, .0508), (.032, .049), (.036, .049), (.038, .0508), (.10, .0508), (.10, .04)], (.50 + i * .145, 1.78, .957), (0, 0, 1), 28) for i in range(4)]), metal((.33, .33, .32), .38, .25, 0., .35)); walltools(2.95, -.6, 12)
    person('Charlie', 'shirt', cap=False, moustache=True, apron=True, h=1.74, hip=(.18, -.30, .93), neck=(.03, -.02, 1.42), side=(1, .1, 0), handL=(-.19, .24, 1.01), handR=(.17, .055, 1.0), footL=(.02, -.32, .075), footR=(.32, -.38, .075), face=(-.45, .72, -.52), curl=(.7, 1.1), palmL=(0, .3, -1), fwdL=(-.2, .8, -.35), elbow=(0, -.6, -.4))
    cam = ((-1.0, -1.10, 1.60), (-.06, .75, 1.12), 42); return dict(cams=[cam], fstop=1.8, focus=[(-.2, .25, 1.08), (.0, 1.0, 1.1), (.1, 1.85, 1.15)], dustmotes=1)
def s05():
    w, d = 5., 15.; fl = wood((.36, .26, .165), (.19, .125, .07), 1, .7, dirt=.6); obj('Floor', join(*[box((-w / 2 + .09 + i * .18, 3, -.02), (.176, d, .04)) for i in range(27)]), fl, smooth=False, bevel=.003); wl = wood((.27, .19, .125), (.13, .088, .055), 2, .8, dirt=.6)
    obj('Walls', join(*[box((s * w / 2, -4.4 + i * .2, 1.6), (.03 + .008 * (i % 2), .195, 3.2)) for s in (-1, 1) for i in range(75)], *[box((-w / 2 + .1 + i * .2, 10.4, 1.6), (.195, .03, 3.2)) for i in range(25)]), wl, smooth=False); obj('Beams', join(*[box((0, -4 + i * 1.6, 3.2), (w, .09, .20)) for i in range(10)]), wl, smooth=False)
    for i in range(4): light('AREA', (.2, -2.4 + i * 3.6, 3.9), (.1, -2.4 + i * 3.6, 0), 230, 1.3, (.86, .93, 1.), 2.6)
    bg((.5, .56, .64), .10); L = 40.33 * FT; sp = wood((.56, .37, .18), (.36, .21, .09), 1, .5, dirt=.12); pale = plain((.68, .52, .32), .8, 0., .4, 200.); y0 = -2.6
    for i, x in enumerate((-.52, -.52 + 1.31)):
        o = obj(f'Spar{i}', box((0, 0, 0), (.040, L, .046)), sp, smooth=False, bevel=.002); o.location = (x, y0 + L / 2, .52); obj('SawCut', box((x, y0 - .001, .52), (.036, .003, .042)), pale, smooth=False)
        for j in range(5): y = y0 + .7 + j * 2.7; obj('Trestle', join(box((x, y, .47), (.42, .07, .05)), *[stick((x + a * .15, y + b * .02, .46), (x + a * .22, y + b * .2, 0), (.018, .024), 4, p=8) for a in (-1, 1) for b in (-1, 1)]), wood((.42, .31, .20), (.25, .17, .10), 0, .7), smooth=False)
    obj('Plane', join(box((-.52, y0 + .72, .585), (.055, .24, .05)), tube([(-.52, y0 + .64, .60), (-.52, y0 + .625, .66), (-.52, y0 + .65, .69)], (.012, .016), 8)), wood((.42, .25, .12), (.24, .13, .06), 1, .4), bevel=.005); obj('PlaneIron', box((-.52, y0 + .74, .63), (.04, .005, .07), Matrix.Rotation(-.6, 3, 'X')), steel(), smooth=False)
    ch = plain((.62, .62, .60), .95); lines('Chalk', [(V((.13, -2.4 + i * .9, .0015)), V((.13, -2.4 + i * .9 + .62, .0015))) for i in range(12)] + [(V((-.1, -1.5 + i * 2.7, .0015)), V((.36, -1.5 + i * 2.7, .0015))) for i in range(4)], (.007, .0008), ch); shavings(-.3, y0 + .75, .002, .38, .5, 150); shavings(.6, 1.2, .002, .3, .9, 70, 9)
    person('Orville', 'shirt', cap=False, moustache=True, apron=False, h=1.73, hip=(.13, 1.95, .50), neck=(.02, 1.62, .97), side=(-1, .1, 0), handL=(.36, 1.55, .50), handR=(-.50, 1.48, .56), footL=(.27, 2.35, .08), footR=(-.05, 1.75, .075), face=(-.32, -1, -.22), knee=(-.1, -.7, .3), toe=[(0, .15, -1), (0, -1, 0)], curl=(.8, .8), palmR=(0, 0, -1))
    return dict(cams=[((-.86, -3.95, 1.06), (.03, 1.0, .60), 38)], fstop=2.2, focus=[(-.4, .6, .55)], move=(.13, 0))
def freerib(M, m):
    n = 26; f = lambda u, k: V((-CH / 2 + CH * u, 0, cham(u) + k * (thick(u) / 2 - .004))); G = [tube([f(i / n, k) for i in range(n + 1)], (.0095, .0035), 4, V((0, 0, 1)), p=8) for k in (1, -1)]
    for u in (.08, .20, .34, .48, .62, .76, .88): a, b = f(u, 1), f(u, -1); G.append(box((a + b) / 2, (.05, .015, abs(a.z - b.z))))
    v, F = join(*G); return obj('Rib', ([M @ q for q in v], F), m)
def s06():
    shop(5., 6., 3., win=(-1, .0), k=1.15, wincol=(.95, .93, .88)); a = ash(0)
    for i in range(12): freerib(Matrix.Translation((-.52 + i * .075, .75 + i * .17, 1.06)) @ Matrix.Rotation(.10 + .02 * math.sin(i * 3), 4, 'Z') @ Matrix.Rotation(math.radians(-90), 4, 'Y'), a)
    obj('Rack', join(*[tube([(-.62, .60, z), (.42, 2.80, z)], (.03, .022), 4, p=8) for z in (.05, .42)], *[box((-.52 + i * .075 + s_ * .05, .75 + i * .17, .24), (.02, .05, .42)) for i in range(12) for s_ in (-1, 1)]), wood((.36, .26, .165), (.2, .13, .075), 1, .7), smooth=False, bevel=.004); freerib(Matrix.Translation((.10, .12, 1.36)) @ Matrix.Rotation(math.radians(-58), 4, 'Y'), a)
    bench(1.35, 2.1, 1.7, .8, .85); obj('Jig', join(box((1.2, 2.0, .89), (1.5, .4, .05)), *[box((.65 + i * .22, 2.0, .96 + .05 * math.sin(i * .5)), (.05, .12, .12)) for i in range(6)]), wood((.45, .33, .2), (.28, .18, .1), 0, .6), smooth=False, bevel=.004); obj('Clamps', join(*[tube([(.65 + i * .44, 1.86, .86), (.65 + i * .44, 1.80, .90), (.65 + i * .44, 1.80, 1.10), (.65 + i * .44, 1.95, 1.12)], .012, 8) for i in range(3)]), iron()); shavings(.2, 1., .002, .7, .8, 90)
    person('Hands', 'shirt', cap=False, h=1.79, hip=(.62, -.42, .93), neck=(.60, -.36, 1.47), side=(.9, -.3, 0), handL=(.235, .10, 1.525), handR=(.09, .06, 1.13), footL=(.5, -.4, .075), footR=(.8, -.5, .075), curl=(1.25, 1.25), palmL=(-.2, .6, -.7), palmR=(-.1, .6, .7), fwdL=(-.85, .35, .3), fwdR=(-.85, .4, .2), elbow=(.4, -.2, -.8))
    return dict(cams=[((-.42, -1.55, 1.50), (-.02, .9, 1.18), 43)], fstop=2.4, focus=[(.05, .30, 1.40)], move=(0, .10))
def s07():
    bg((.55, .62, .72), .35); a = ash(1); c = muslin(3400., 1., .42, .05); n = 240; rib = 0.; v = []; st = [-.16 + i * .021 for i in range(17)]
    def H_(x, y): p = sum(math.exp(-((y - s) / .0065) ** 2) for s in st if s < .075) * math.exp(-(x / .012) ** 2); w = .0016 * math.sin(y * 300) * math.exp(-(x / .05) ** 2) * (1 if y < .08 else .2); return .0075 * math.exp(-(x / .013) ** 2) - .0042 * p + w + .003 * math.sin(x * 14 + 1) + .0022 * mn.noise(V((x * 30, y * 22, 0)))
    X = lambda i: lerp(-.20, .098, i / n); Y = lambda j: lerp(-.30, .36, j / n); v = [V((X(i) + (.004 * mn.noise(V((Y(j) * 90, 1, 1))) if i == n else 0), Y(j), H_(X(i), Y(j)))) for j in range(n + 1) for i in range(n + 1)]; f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]; obj('Cloth', (v, f), c, angle=180)
    r = random.Random(6); F = []
    for i in range(150): y = r.uniform(-.28, .33); L = r.uniform(.006, .03); a_ = r.uniform(-.8, .8); p0 = V((.0965, y, H_(.098, y))); F.append(tube([p0, p0 + V((L * .5, L * .5 * a_, r.uniform(0, .004))), p0 + V((L, L * a_ * 1.4 + r.uniform(-.004, .004), r.uniform(-.004, .010)))], [.00022, .0002, .00008], 4))
    th = plain((.70, .62, .46), .6, .2); obj('Fray', join(*F), th, angle=180); obj('Frame', join(*[tube([(x, -.5, -.012), (x, .0, -.004), (x, .6, -.010)], (.008, .0045), 6, V((0, 0, 1)), p=6) for x in (0., -.178, .178, .356)]), a); obj('FrameSpar', box((.1, .30, -.03), (1.2, .032, .034)), spruce(0), smooth=False)
    S = [tube([(-.0095, y, H_(-.0095, y) + .0008), (-.004, y + .001, H_(0, y) + .0052), (.004, y + .003, H_(0, y) + .0052), (.0095, y + .005, H_(.0095, y) + .0008)], .00062, 6) for y in st if y < .062]; N0 = V((.014, .083, .016)); S.append(tube([(.009, .066, .006), (.02, .072, .02), (.036, .078, .030), N0 + V((.034, .008, .014))], .0006, 6)); obj('Thread', join(*S), th)
    R = .030; q = [V((.012 + R * math.cos(t), .085, .010 + R * math.sin(t))) for t in [lerp(-.35, 2.5, i / 16) for i in range(17)]]; obj('Needle', tube(q, [.00115] * 13 + [.0009, .0007, .0004, .0001], 8), metal((.72, .72, .72), .12, 0., 0., .02))
    def digits(D): return join(*[tube([V(q) for q in d[0]], [x for x in d[1]], 10) for d in D])
    tip = V((-.003, .088, .036)); H1 = digits([([(.165, .175, .060), (.125, .150, .062), (.085, .128, .062)], [(.030, .020), (.040, .021), (.037, .017)]), ([(.105, .150, .064), (.080, .128, .070), (.052, .110, .070), (.024, .098, .054), tip + V((.010, .006, .003)), tip + V((.003, .004, -.002))], [.012, .0118, .0108, .0098, .0085, .004]), ([(.120, .135, .050), (.085, .098, .046), (.052, .084, .044), (.026, .080, .038), (.012, .082, .032), (.006, .083, .029)], [.016, .0145, .0125, .0112, .009, .004]),
        ([(.100, .160, .058), (.066, .148, .058), (.038, .132, .046), (.022, .118, .026), (.018, .114, .018)], [.0125, .0118, .0106, .009, .004]), ([(.108, .176, .052), (.076, .170, .050), (.050, .156, .036), (.038, .142, .018), (.036, .138, .012)], [.012, .0112, .010, .0086, .004]), ([(.120, .190, .044), (.092, .188, .040), (.070, .176, .026), (.060, .164, .012)], [.0105, .0098, .0088, .004])])
    H2 = digits([([(-.185, .125, .046), (-.145, .098, .044), (-.108, .072, .036)], [(.029, .019), (.038, .019), (.036, .015)]), ([(-.118, .088, .034), (-.090, .062, .032), (-.070, .034, .022), (-.058, .010, .013), (-.055, .003, .011)], [.0122, .0115, .0102, .0088, .004]), ([(-.122, .072, .034), (-.100, .040, .031), (-.086, .006, .021), (-.078, -.022, .012), (-.076, -.028, .010)], [.0125, .0118, .0104, .009, .004]), ([(-.134, .060, .033), (-.120, .026, .029), (-.110, -.006, .019), (-.104, -.030, .011), (-.103, -.036, .010)], [.012, .0112, .0100, .0086, .004]), ([(-.150, .054, .031), (-.142, .024, .026), (-.136, -.002, .017), (-.133, -.020, .011)], [.0105, .0098, .0088, .004]), ([(-.150, .118, .040), (-.112, .118, .034), (-.076, .106, .024), (-.050, .094, .014), (-.044, .091, .012)], [.015, .0138, .0122, .010, .0045])])
    o = obj('Hands', join(H1, H2), skin(), angle=180); flesh(o, .0014, 12); nl = plain((.60, .38, .29), .32, 0., .05, 60., .5); obj('Nails', join(*[ball(c, r_, 14, 8) for c, r_ in (((.012, .0945, .0475), (.0055, .0052, .0028)), ((-.0565, .0075, .0195), (.0048, .0060, .0026)), ((-.077, -.0225, .0195), (.0050, .0062, .0026)), ((-.1035, -.0305, .0185), (.0048, .0060, .0026)), ((-.049, .0945, .0215), (.0062, .0052, .0026)))]), nl)
    w = wool(COAT['brown']); obj('Cuffs', join(tube([(.158, .172, .062), (.23, .22, .072), (.42, .33, .11)], [.037, .045, .055], 16), tube([(-.178, .120, .047), (-.24, .16, .055), (-.40, .27, .10)], [.036, .045, .055], 16)), w, sub=2)
    light('SUN', (-1.5, 1.7, .72), (0, 0, 0), 4.6, .02, (1., .80, .56)); light('AREA', (0, 0, -.8), (0, 0, 0), 13, .8, (1., .80, .55)); light('AREA', (-.6, -.8, 1.), (0, 0, 0), 5, .7, (.72, .84, 1.))
    obj('Back', box((0, 1.5, -.7), (6, .02, 3)), plain((.05, .04, .032), .9), smooth=False); return dict(cams=[((.055, -.34, .36), (.022, .052, .0), 54)], fstop=11., focus=[(.0, .055, .012)], flutter=1)
def s08():
    beach(1., .5, sky_=dict(sun_az=140, sun_el=20, cloud=1.05, sun=.35, seed=7)); H = flyer(with_props=False, chains=False); place(H, 0, 0, .30); H['engine'].location = (.02, .06, .085)
    B = []; [B.append(box((x, y, .15), (.5, .16, .30))) for x in (-.68, .68) for y in (.2, -1.2)]; obj('Blocks', join(*B), wood((.38, .29, .19), (.22, .16, .10), 0, .7), smooth=False, bevel=.006); E_ = V((EX, EY, EZ + .385)); obj('Sling', join(*[tube([E_ + V((dx, dy, -.03)), E_ + V((dx, dy, -.10))], .008, 6) for dx in (-.1, .1) for dy in (-.4, .4)]), plain((.4, .32, .2), .9))
    person('A', 'brown', cap=True, h=1.74, hip=(1.42, -.30, .94), neck=(1.16, -.36, 1.43), side=(-.1, 1, 0), handL=(.73, -.88, 1.13), handR=(.76, -.30, 1.13), footL=(1.52, -.50, .075), footR=(1.40, -.08, .075), face=(-1, -.1, -.45), palmL=(0, 0, 1), palmR=(0, 0, 1), curl=(.9, .9))
    person('B', 'wool', h=1.79, hip=(.50, .78, .92), neck=(.42, .50, 1.40), side=(-1, 0, 0), handL=(.58, -.13, 1.16), handR=(.26, -.13, 1.14), footL=(.62, .90, .075), footR=(.30, .80, .075), face=(0, -1, -.5), palmL=(0, 0, 1), palmR=(0, 0, 1), curl=(.9, .9))
    person('C', 'grey', h=1.72, hip=(-.22, .95, .52), neck=(.02, .62, .95), side=(-.8, -.6, 0), handL=(.40, .02, .80), handR=(.05, .12, .86), footL=(-.25, 1.25, .08), footR=(-.45, .72, .075), face=(.6, -.8, .35), knee=(.5, -.6, .3), toe=[(.2, .5, -.8), (.5, -.8, 0)], palmL=(0, 0, 1)); obj('Spanner', join(stick((.06, .10, .87), (.33, -.05, .93), (.010, .004), 8), cyl((.33, -.05, .925), (.33, -.05, .937), .020, 6)), steel())
    person('D', 'wool', h=1.76, hip=(.62, -2.35, .92), neck=(.55, -2.02, 1.40), side=(1, 0, 0), handL=(.28, -1.16, 1.18), handR=(.62, -1.16, 1.18), footL=(.5, -2.4, .075), footR=(.75, -2.45, .075), face=(-.1, 1, -.35), palmL=(0, 0, 1), palmR=(0, 0, 1))
    return dict(cams=[((2.55, 3.35, .82), (.42, -.45, 1.42), 38)], fstop=5.6, focus=[(.5, .2, 1.1)], push=.06, breath=[(1.10, -.45, 1.55), (.42, .40, 1.50)])
def s09():
    beach(1., .3, sky_=dict(sun_az=250, sun_el=13, cloud=.75, sun=2.4)); H = flyer(chain_detail=True); place(H, 0, 0, .1); H['propR'].rotation_quaternion = Quaternion((0, 1, 0), .75); H['propL'].rotation_quaternion = Quaternion((0, 1, 0), -.5)
    z = .1; person('T', 'brown', h=1.76, hip=(1.02, -2.55, .92), neck=(.86, -2.32, 1.42), side=(.8, .6, 0), handL=(.60, YR - .285, z + EZ + .13), handR=(.90, -2.0, 1.1), footL=(.9, -2.6, .075), footR=(1.2, -2.5, .075), face=(-.6, .8, -.4), curl=(.9, .8), palmL=(-.3, .5, -.7), fwdL=(-.7, .65, .1))
    return dict(cams=[((-.02, -2.86, 1.36), (.33, -1.60, 1.09), 39)], fstop=3.5, focus=[(.33, YR - .24, z + EZ + .06)], move=(.09, 0))
def s10():
    n = 300; beach(1., .3, sky_=dict(sun_az=235, sun_el=14, cloud=.80, sun=2.6, seed=2)); H = flyer(chain_detail=True); place(H, 0, 0, .1)
    S = lambda f: math.radians(-22 + 46 * sm(f / n)); every = 15; K = list(range(-every, n + every + 1, every))
    for f in range(-1, n + 2): H['propR'].rotation_quaternion = Quaternion((0, 1, 0), S(f)); H['propR'].keyframe_insert('rotation_quaternion', frame=f); H['propL'].rotation_quaternion = Quaternion((0, 1, 0), .9 - S(f)); H['propL'].keyframe_insert('rotation_quaternion', frame=f)
    def ps(f):
        a = S(f); t = Quaternion((0, 1, 0), a) @ V((0, 0, -.80)) + V((PX, PY - .03, PZ + .1)); return dict(h=1.79, hip=(2.35, -2.72, .92), neck=(2.24, -2.55, 1.45), side=(.55, .84, 0), handL=t + V((.06, -.035, -.03)), handR=(2.55, -2.35, .95), footL=(2.2, -2.8, .075), footR=(2.5, -2.6, .075), face=(-.8, .55, .25), curl=(.9, .5), palmL=(-.2, .9, .1), fwdL=(-1, .35, .15))
    P = [(f, ps(f)) for f in K]; O = person('Hand', 'wool', folds=0., **P[0][1]); animate(O, P); linear(); c0, c1 = V((.75, -5.75, .85)), V((.70, -5.55, 1.20))
    return dict(cams=[(c0, (1.42, -2.0, 1.95), 40)], campath=lambda f: (c0.lerp(c1, sm(f / n)), V((1.42, -2.0, 1.95)).lerp(V((1.42, -2.0, 1.88)), sm(f / n))), n=n, step=6, full=1, fstop=5.6, focus=[(1.5, -2.1, 1.7)])
def s11():
    n = 360; beach(1., .3, sky_=dict(sun_az=215, sun_el=15, cloud=.7, sun=2.2, seed=5)); H = flyer(); place(H, 0, 0, .24); obj('Blocks', join(*[box((x, y, .12), (.4, .16, .24)) for x in (-.68, .68) for y in (.2, -1.2)]), wood((.38, .29, .19), (.22, .16, .10), 0, .7), smooth=False, bevel=.006); pilot(H, 0.)
    A = lambda f: math.sin(tau * (f - 20) / 150) * sm(f / 40); every = 10; K = list(range(-every, n + every + 1, every))
    for f in range(-6, n + 7, 3): setwarp(H, A(f), f)
    p = H['root'].children
    for o in p:
        if o.name.startswith('Orville'):
            for f in range(-6, n + 7, 3): o.location.x = A(f) * .10 * (.9 if o.name.split('_')[1] in ('coat', 'trousers', 'boots') else .35); o.keyframe_insert('location', frame=f)
    te = lambda f, dx: V((-5.55 + dx, -CH * .97, .24 + ZL + droop(5.6) + WARP * A(f) * warpf(-5.6, -CH * .97)))
    def ps(f): return dict(h=1.74, hip=(-5.45, -2.62, .50), neck=(-5.42, -2.44, .98), side=(1, 0, 0), handL=te(f, -.16) + V((0, -.04, 0)), handR=te(f, .28) + V((0, -.04, 0)), footL=(-5.62, -2.95, .09), footR=(-5.30, -2.36, .075), face=(.2, 1, -.35), knee=(0, .8, .3), toe=[(0, .2, -1), (0, 1, 0)], curl=(1.1, 1.1), palmL=(0, 0, -1), palmR=(0, 0, -1))
    P = [(f, ps(f)) for f in K]; O = person('Warp', 'brown', folds=0., **P[0][1]); animate(O, P); linear()
    C = [(0, (-2.35, 2.55, 1.75), (-.35, -.55, 1.05)), (95, (-3.6, 2.5, 1.75), (-1.3, -.9, 1.0)), (200, (-7.6, -4.6, 1.60), (-4.7, -1.6, 1.0)), (275, (-5.9, -6.4, 1.75), (-2.6, -2.2, 1.25)), (360, (-3.0, -7.3, 1.70), (-.1, -2.9, 1.55))]
    C = [(0, (-1.75, 2.0, 1.95), (-.45, -.75, .98)), (110, (-3.2, 2.7, 1.95), (-1.6, -1., .98)), (112, (-7.7, -4.3, 1.7), (-5.0, -1.8, .95)), (236, (-6.9, -5.0, 1.6), (-4.6, -1.7, 1.0)), (238, (-3.4, -6.3, 1.65), (-.1, -2.8, 1.5)), (360, (-2.6, -6.6, 1.75), (0., -2.9, 1.5))]
    def cp(f):
        for (a, l, t), (b, m, u) in zip(C, C[1:]):
            if a <= f <= b: q = (f - a) / (b - a); return V(l).lerp(V(m), q), V(t).lerp(V(u), q)
    return dict(cams=[(C[0][1], C[0][2], 36)], campath=cp, n=n, step=6, cuts=[112, 238], full=1)
def s12():
    n = 240; beach(1., .75, sky_=dict(sun_az=160, sun_el=18, cloud=1.1, sun=.4, seed=9)); rail(-14.5); dolly(-5.); H = flyer(); place(H, 0, -5., .27); sea(150); every = 15; K = list(range(-every, n + every + 1, every))
    obj('Restraint', join(stick((0, -4.6, .33), (0, -14.3, .16), .0022, 5), box((0, -14.35, .10), (.05, .05, .35))), steel()); yy = lambda f: -5. + .30 * sm(f / n)
    for f in range(-2, n + 3, 2): place(H, .015 * math.sin(f / 17), yy(f), .27, .3 * math.sin(f / 21), .7 * math.sin(f / 25), fr=f)
    for nm, x, y, h, c, s in (('A', 4.1, -.0, 1.76, 'wool', -1), ('B', -4.1, .0, 1.79, 'brown', 1), ('C', 2.55, -1.98, 1.72, 'grey', -1), ('D', -2.55, -1.98, 1.74, 'wool', 1)):
        def ps(f, x=x, y=y, h=h, s=s, back=(nm in 'CD')):
            g = V((x, yy(f) + (YR if back else YF), .27 + ZL + .30 + .012 * s * x * math.sin(f / 25) * .1)); o = V((x - s * .22, yy(f) + (YR - .62 if back else YF - .55 + (1.2 if 0 else 0)), 0)); o0 = V((o.x, o.y - yy(f) + yy(0), 0)); hp = o + V((0, 0, .90 + .01 * math.sin(f / 13))); return dict(h=h, hip=hp, neck=hp + V((.0, .22, .50)), side=(1, 0, 0), handL=g + V((-.02 if s > 0 else -.02, -.03, .05)), handR=g + V((.30, .0, -.42)) if 0 else g + V((.03, -.03, -.18)), footL=o0 + V((-.14, .10, .06)), footR=o0 + V((.14, -.28, .06)), face=(0, 1, -.1), curl=(1.1, 1.1), coat=.35)
        P = [(f, ps(f)) for f in K]; O = person(nm, c, folds=0., **P[0][1]); animate(O, P)
    linear(); footprints([[(-1.2, -14), (-1., -6)], [(1.5, -13), (3, -6)], [(3.5, -12), (4, -5)]]); c = lambda f: (V((lerp(3.0, 2.4, f / n), lerp(-16.2, -14.6, f / n), 1.35)), V((-.15, -3.5, 1.45)))
    return dict(cams=[(*c(0), 28)], campath=c, n=n, step=6, full=1)
def s13():
    beach(1., .8, sky_=dict(sun_az=8, sun_el=4.5, cloud=.95, sun=2.6, seed=11), far=260.); H = flyer(); place(H, .3, 6.2, .1, 0, 0, 160); sea(110)
    p = dict(h=1.79, coat=.7); person('Wilbur', 'wool', folds=1.3, hip=(-.40, .10, .93), neck=(-.37, .08, 1.49), side=(.42, -.90, 0), handL=(.0, -.13, 1.13), handR=(-.55, -.14, .98), footL=(-.42, .24, .075), footR=(-.42, -.06, .075), face=(.92, -.05, -.32), palmL=(0, 0, 1), fwdL=(.8, -.35, .15), curl=(.75, .8), **p); p['h'] = 1.73; person('Orville', 'brown', moustache=True, folds=1.3, hip=(.50, .20, .90), neck=(.47, .19, 1.44), side=(-.35, .93, 0), handL=(.42, .04, .94), handR=(.40, .40, .94), footL=(.54, .06, .075), footR=(.54, .36, .075), face=(-.95, -.12, -.25), **p)
    for o in bpy.data.objects:
        if o.name in ('Wilbur_hands',): o.data.materials[0] = plain((.075, .05, .035), .55, .1, .5, 80.)
    hv = [v.co for v in bpy.data.objects['Wilbur_hands'].data.vertices]; hv = [v for v in hv if v.x > -.15]; tp = max(hv, key=lambda v: v.z + .8 * v.x); obj('Coin', cyl(tp + V((.006, -.010, -.002)), tp + V((.006, -.0124, -.002)),   .0190, 32), metal((.78, .77, .74), .22, .1, 0., .1)); obj('Ice', loft([[V((-.1 + math.cos(a) * r * (1 + .25 * math.sin(3 * a + 1)), -.75 + math.sin(a) * r * .5 * (1 + .2 * math.cos(2 * a)), z)) for a in (i / 40 * tau for i in range(40))] for r, z in ((.95, .012), (.9, .018), (.01, .018))]), plain((.42, .47, .50), .12, 0., .4, 14., .8))
    return dict(cams=[((.12, -2.30, 1.16), (.05, .2, 1.03), 76)], fstop=3.2, focus=[(.1, -.12, 1.2)], push=.10, breath=[(-.18, .02, 1.60), (.27, .14, 1.55)], drift=.6)
def flight(n, H, y0, z, pitch, fr0=0):
    for f in range(-1, n + 2): place(H, .10 * math.sin(f / 40), y0 + 3.04 * f / 30, z(f), pitch(f), 1.6 * math.sin(f / 31) * sm(f / 40), fr=f); H['elevator'].rotation_quaternion = Quaternion((1, 0, 0), math.radians(9 * math.sin(f / 22) - 3)); H['elevator'].keyframe_insert('rotation_quaternion', frame=f)
def s14():
    n = 240; beach(1., .3, sky_=dict(sun_az=262, sun_el=12, cloud=.72, sun=3.6, seed=3)); rail(-14.5); dolly(-1.6); sea(230); H = flyer(); pilot(H, 0.); spin(H, n); y0 = -3.4; z = lambda f: .42 + 1.0 * sm(f / 150) - .45 * sm((f - 130) / 100) + .10 * math.sin(f / 15); flight(n, H, y0, z, lambda f: 4.5 + 2.2 * math.sin(f / 24 + .5)); linear()
    K = key(None, n); g = lambda f: V((STR[3] + .02, y0 + 3.04 * f / 30 + YF, z(f) + ZL + .5)); P = [(f, runpose(f / 30, STR[3] + .62, y0 + 3.04 * f / 30 - .35 - .010 * f, arm=g(f), grab=1 - sm((f - 6) / 14), side=-1)) for f in K]; W = person('Wilbur', 'wool', folds=0., **P[0][1]); animate(W, P)
    onlookers([(-9.5, 13, -115, 1.75, 'wool', 'pockets'), (-10.6, 14.2, -112, 1.70, 'brown', 'down'), (-11.6, 13.2, -108, 1.82, 'grey', 'pockets'), (-12.5, 14.8, -110, 1.66, 'wool', 'down'), (-8.4, 14.8, -120, 1.78, 'brown', 'pockets')]); footprints([[(2, -15), (5.8, -4)], [(1.2, -16), (1., -6)], [(-1.5, -13), (-1., -4)], [(6.2, -4), (6.2, 22)]]); tufts(50, 18, 50, 20, 70, 4)
    return dict(cams=[((8.0, -20.5, 1.65), (.8, 2., 2.2), 35)], n=n, step=1, movers=True, push=.03, dust=1.)
def s15():
    n = 180; beach(1., .3, sky_=dict(sun_az=250, sun_el=15, cloud=.95, sun=1.6, seed=6)); sea(230); H = flyer(); pilot(H, 0.); spin(H, n); hz = lambda f: 3.9 + .15 * math.sin(f / 13)
    for f in range(-1, n + 2):
        if f < 60: y, z, p, e = -4 + 3.04 * f / 30, hz(f), 3 + 1.5 * math.sin(f / 14), -4
        elif f < 120: q = (f - 60) / 60; y, z, p, e = -1 + 6 * (q - .38 * q * q), .02 + 1.1 * max(0, 1 - q / .5) ** 1.6, 3 * max(0, 1 - q / .55) + .6 * math.sin(q * 25) * (q > .5) * (1 - q), 4
        else: q = (f - 120) / 60; y, z, p, e = -9 + 3.04 * 2 * q, 1.5 + .7 * sm(q) - .1 * math.sin(q * 9), 2 + 4.5 * math.sin(q * 7), 13 * math.sin(q * 8 + 1)
        place(H, 0, y, z, p, 1.2 * math.sin(f / 17), fr=f); H['elevator'].rotation_quaternion = Quaternion((1, 0, 0), math.radians(e)); H['elevator'].keyframe_insert('rotation_quaternion', frame=f)
    linear(); K = [f for f in key(None, 60) if f < 64]; P = [(f, runpose(f / 30, 3.6, -5.6 + 3.04 * f / 30)) for f in K]; W = person('Orv2', 'wool', folds=0., **P[0][1]); animate(W, P)
    for o in W.values():
        for f, h in ((59, False), (60, True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
    return dict(cams=[((21., 8., 1.6), (0., -2.2, 3.0), 31), ((5.2, -12.5, 2.0), (.4, 1.6, 1.25), 34), ((1.9, 7.6, .75), (.15, -5.5, 2.0), 34)], cuts=[60, 120], n=n, step=1, movers=True, dust=.8)
def s16():
    n = 180; beach(1., .45, sky_=dict(sun_az=170, sun_el=28, cloud=1.15, sun=.9, seed=12)); camp(-9.5, 13.5, -14); H = flyer(with_props=True); every = 1
    def T(f):
        a = sm((f - 18) / 40); b = sm((f - 42) / 88); c = sm((f - 128) / 30); r = 7 * math.sin(f / 7) * (1 - b) * a - 180 * b + 9 * math.sin((f - 128) / 7) * math.exp(-max(0, f - 128) / 14) * (f > 128); return dict(roll=r, x=-5.6 * b - 1.0 * c, y=2.2 * b + .8 * a, pitch=9 * a * (1 - b) + 7 * math.sin(math.pi * b), yaw=16 * b)
    low = lambda R: min((R @ V(p)).z for x in (-SPAN_L, SPAN_R, 0) for p in ((x, 0, ZL + (droop(x))), (x, -CH, ZL + droop(x)), (x, 0, ZU + droop(x)), (x, -CH, ZU + droop(x)), (.68, 1.0, 0), (-.68, 1., 0), (.68, -1.7, 0), (-.68, -1.7, 0)))
    for f in range(-1, n + 2):
        t = T(f); R = Quaternion((0, 0, 1), math.radians(t['yaw'])) @ Quaternion((0, 1, 0), math.radians(t['roll'])) @ Quaternion((1, 0, 0), math.radians(t['pitch'])); hop = .55 * math.sin(math.pi * sm((f - 18) / 60)); place(H, t['x'], t['y'], -low(R) + hop - .06, t['pitch'], t['roll'], t['yaw'], fr=f)
        crush = sm((f - 70) / 50)
        for o in H['warped']: k = o.data.shape_keys.key_blocks['warp']; k.value = max(-1.4, min(1.4, .5 * math.sin(f / 5) * a_(f) - 1.2 * crush)); k.keyframe_insert('value', frame=f)
    linear(); K = key(None, n)
    def A(f):                                           # lunges for the spar, misses, stumbles
        q = sm((f - 22) / 26); d = sm((f - 50) / 25); y = lerp(-4.6, -2.5, q); x = lerp(2.2, 1.6, q); r = runpose(f / 30, x, y); r['neck'] = r['neck'] + V((-.12, .22 * q, -.14 * q - .22 * d)); r['hip'] = r['hip'] - V((0, .1 * d, .18 * d)); s = r['neck']; r['handL'] = r['handL'].lerp(s + V((-.35, .50, .02 - .4 * d)), q); r['handR'] = r['handR'].lerp(s + V((.12, .52, .08 - .5 * d)), q)
        if f > 60: g = runpose(2.0, x, y); r['footL'], r['footR'], r['toe'] = V((x - .14, y + .35, .075)), V((x + .16, y - .35, .10)), [(0, 1, 0), (0, 1, -.4)]
        elif f > 48: u = sm((f - 48) / 12); r['footL'] = r['footL'].lerp(V((x - .14, y + .35, .075)), u); r['footR'] = r['footR'].lerp(V((x + .16, y - .35, .10)), u)
        r['face'] = (-.5, 1, .1); return r
    def B(f):                                           # holds a strut, is knocked down and rolls clear with the machine
        q = sm((f - 40) / 24); w = sm((f - 60) / 75); a = -w * tau * 1.5; o = V((lerp(-3.6, -7.4, w), lerp(-1.7, -2.6, w), lerp(.90, .17, q))); up = V((0, 0, 1)).lerp(V((.1, -1, 0)), q).normalized(); rt = V((1, 0, 0)); rt = Quaternion(up, a) @ rt; rt = (rt - up * rt.dot(up)).normalized(); fw = up.cross(rt); nk = o + up * .54; c = lambda x, y, z: o + rt * x + fw * y + up * z
        z0 = lambda v: V((v.x, v.y, max(v.z, .06))); return dict(h=1.74, hip=o, neck=nk, side=rt, handL=z0(c(-.30, .30, .45 + .2 * q)), handR=z0(c(.30, .30, .62)), footL=z0(c(-.12, .05 + .25 * q, -.82 + .15 * q)), footR=z0(c(.12, .0, -.82)), face=fw, knee=fw, toe=[fw - up * .2 * q, fw - up * .4 * q])
    for nm, fn, c in (('Lunge', A, 'wool'), ('Rolled', B, 'brown')): P = [(f, fn(f)) for f in K]; O = person(nm, c, folds=0., **P[0][1]); animate(O, P)
    return dict(cams=[((3.4, -15.5, 1.55), (-2.0, 1.5, 1.95), 29)], n=n, step=1, movers=True, shake=1, dust=2.2)
def a_(f): return sm((f - 10) / 25)
def s17():
    bg((.5, .56, .66), .06); w = wood((.33, .19, .10), (.17, .09, .045), 0, .34, dirt=.4); obj('Counter', join(*[box((0, -.3 + i * .16, -.02), (2., .158, .04)) for i in range(7)]), w, smooth=False, bevel=.003); br = metal((.70, .50, .22), .24, .08, 0., .2)
    obj('KeyBase', box((-.05, .20, .008), (.085, .155, .016)), wood((.20, .10, .05), (.10, .05, .025), 1, .3), bevel=.004, smooth=False); obj('Key', join(box((-.05, .20, .019), (.058, .125, .006)), stick((-.05, .285, .036), (-.05, .135, .036), (.0045, .003), 8), cyl((-.075, .215, .036), (-.025, .215, .036), .0032, 12), *[cyl((x, .215, .02), (x, .215, .044), .0055, 14) for x in (-.076, -.024)], *[cyl((-.05, y, .02), (-.05, y, .050), .0035, 12) for y in (.275, .165)], *[lathe([(0, .008), (.004, .008)], (-.05, y, .046), (0, 0, 1), 18) for y in (.275, .165)], *[cyl((x, y, .02), (x, y, .032), .005, 14) for x in (-.073, -.027) for y in (.262, .245)]), br); obj('Knob', lathe([(0, .004), (.004, .011), (.008, .0125), (.011, .011), (.012, 0)], (-.05, .137, .038), (0, 0, 1), 24), plain((.015, .013, .012), .16, 0., 0., 60., .7))
    pp = plain((.66, .58, .42), .85, 0., .5, 45.); nx, ny = 40, 30; pz = lambda x, y: .0012 + .005 * max(0, (x - .02) / .1) ** 2 + .0035 * max(0, (-y - .02) / .06) ** 2 + .0007 * math.sin(x * 60 + y * 30); a = math.radians(-9); R = lambda x, y, dz=0.: V((.012 + x * math.cos(a) - y * math.sin(a), .035 + x * math.sin(a) + y * math.cos(a), pz(x, y) + dz)); v = [R(lerp(-.105, .105, i / nx), lerp(-.062, .062, j / ny)) for j in range(ny + 1) for i in range(nx + 1)]; obj('Slip', (v, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]), pp, angle=180)
    # pencil capitals: the parts of the real wording that the fact sheet supports, incl. its 57-second slip
    T_ = ["SUCCESS  FOUR FLIGHTS  THURSDAY MORNING", "LONGEST  57 SECONDS"]; pc = plain((.10, .095, .10), .7); r = random.Random(3)
    for k, l in enumerate(T_):
        c = bpy.data.curves.new('t', 'FONT'); c.body = l; c.size = .0098; c.space_character = 1.12; c.offset = .00006; fo = ROOT + '/fonts/pencil.ttf'
        if os.path.exists(fo): c.font = bpy.data.fonts.load(fo)
        o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); W = [R(-.094 + q.co.x + .0002 * math.sin(q.co.y * 900), .012 - .021 * k + q.co.y + .0004 * math.sin(q.co.x * 160), .00025) for q in me.vertices]; obj('Pencil', (W, [tuple(p.vertices) for p in me.polygons]), pc, smooth=False)
    lines('Rules', [(R(-.098, y, .0002), R(.098, y, .0002)) for y in (.034, .0095, -.0115, -.0325)] + [(R(x, .042, .0002), R(x + .012, .042, .0002)) for x in (-.02, -.005, .01)], .00014, plain((.22, .16, .12), .8))
    h = hand(V((.185, -.012, .052)), V((-.80, .42, -.20)), V((-.12, 0, -1)), .30, .08, 1); obj('Hand', h, skin(), sub=2, angle=180); obj('Ink', join(ball((.082, .077, .034), (.005, .005, .004), 10, 8)), plain((.02, .02, .035), .5)); obj('Cuff', tube([(.198, -.017, .054), (.27, -.05, .062), (.46, -.14, .10)], [.036, .044, .055], 16), plain(COAT['shirt'], .85, .25, .8, 90.), sub=2); obj('Pencil2', join(stick((-.115, -.055, .005), (.02, -.093, .005), .0036, 6)), plain((.33, .12, .05), .4)); obj('PencilTip', tube([(.02, -.093, .005), (.034, -.097, .005)], [.0036, .0004], 6), wood((.6, .44, .26), (.45, .3, .16), 0, .7))
    light('AREA', (-.55, .42, .50), (0, .08, 0), 7.5, .14, (1., .62, .28)); light('AREA', (.8, .9, .75), (0, .05, 0), 8, .6, (.62, .78, 1.)); obj('Lamp', ball((-.42, .75, .23), .06, 20, 14), emit((1., .6, .25), 14)); obj('Pane', join(*[box((.35 + i * .22, 1.6, .48), (.20, .01, .5)) for i in range(3)]), emit((.62, .78, 1.), 1.6), smooth=False); obj('Wall', box((0, 1.65, .4), (5, .02, 3)), plain((.12, .085, .06), .9), smooth=False)
    return dict(cams=[((-.015, -.235, .235), (.0, .072, .008), 60)], fstop=3.2, focus=[(-.05, .17, .036), (-.02, .10, .015), (.0, .035, .002)])
def s18():
    H = flyer(tone=.80); bg((.3, .36, .5), .05); place(H, 0, 0, 4.2, 2.5, -3., 0); H['propR'].rotation_quaternion = Quaternion((0, 1, 0), .35); H['propL'].rotation_quaternion = Quaternion((0, 1, 0), -.6); obj('Floor', box((0, 0, -.05), (60, 60, .1)), plain((.035, .035, .038), .22, 0., .02, 3.), smooth=False); obj('Hall', join(box((0, -12, 6), (60, .1, 14)), box((-13, 0, 6), (.1, 50, 14)), box((13, 0, 6), (.1, 50, 14)), box((0, 0, 11.5), (60, 60, .1)), *[box((0, y, 11), (40, .3, .7)) for y in (-9, -5, -1, 3, 7)]), plain((.045, .048, .055), .9), smooth=False)
    obj('Hangers', join(*[stick((x, y, 4.2 + ZU + droop(x)), (x * .8, y, 11.4), .004, 6) for x in (-3.95, 3.95) for y in (YF, YR)]), steel())
    for x in (-4.6, 0, 4.6): s = light('SPOT', (x, 6.5, .2), (x * .7, -.4, 5.6), 2300, .85, (1., .84, .62)); s.data.shadow_soft_size = .12; s.data.spot_blend = .8; obj('Can', cyl((x, 6.8, .0), (x, 6.6, .25), .13, 20), plain((.02, .02, .02), .4))
    for x in (-3, 3): s = light('SPOT', (x, -7, .3), (x * .6, -1.5, 6.), 1500, .9, (.66, .78, 1.)); s.data.shadow_soft_size = .2
    return dict(cams=[((3.4, 14.2, 2.2), (.05, -.3, 5.35), 37)], push=.07)
