"""Kill Devil Hills: sand, dunes, sea, grass and a scattering sky"""
from lib import *
from mathutils import noise as mn
HAZE = (.62, .67, .72)
def height(x, y, flat=26.):
    r = math.hypot(x, y); k = sm((r - flat) / 90); z = .035 * mn.noise(V((x * .35, y * .35, 0))) + .012 * mn.noise(V((x * 1.6, y * 1.6, 3)))
    d = max(0, mn.fractal(V((x * .011 + 5.2, y * .011 + 1.7, 0)), 1., 2., 3) + .10) * 9 + 1.2 * abs(mn.noise(V((x * .05, y * .05, 9)))); return z + k * d
@mat
def sandmat(wet=.35, far=900.):
    t = N('sand'); c = t.coord(); big = t.noise(c, .22, 3); g = t.noise(c, 900, 0); m = t.noise(c, 26, 2, .7); wv = t.n('TexWave', 1, Vector=t.coord((1, 3.2, 1), rot=(0, 0, .35)), Scale=2.6, Distortion=5., Detail=1., Detail_Scale=1.6)
    col = t.mix(t.ramp(big, (.38, 0.), (.66, 1.)), (.27, .235, .195), (.46, .41, .345)); col = t.mix(t.math('MULTIPLY', t.ramp(g, (.35, 0.), (.65, 1.)), .35), col, (.17, .13, .10)); w = t.math('MULTIPLY', t.ramp(big, (.36, 1.), (.55, 0.)), wet)
    col = t.mix(w, col, (.105, .092, .078)); h = t.math('ADD', t.math('MULTIPLY', wv, .55), t.math('MULTIPLY', m, .9)); nr = t.bump(h, .035, .55); nr = t.bump(g, .0012, .6, nr)
    p = t.n('BsdfPrincipled', Base_Color=col, Roughness=t.math('SUBTRACT', .92, t.math('MULTIPLY', w, .9)), Normal=nr, Specular_IOR_Level=.35)
    d = t.n('CameraData', 'View Distance'); f = t.math('SUBTRACT', 1., t.math('POWER', 2.718, t.math('DIVIDE', d, -far))); return t.surf(t.n('MixShader', i0=f, i1=p, i2=t.n('Emission', Color=(*HAZE, 1), Strength=1.)))
def ground(flat=26., wet=.35, far=520., dents=(), res=1., R=900.):
    """polar grid: dense near the origin, coarse at the horizon"""
    rs = [0.]; q = .10 / res
    while rs[-1] < R: rs.append(rs[-1] + max(q, rs[-1] * .028 / res))
    n = int(220 * res); vs = [V((0, 0, height(0, 0, flat)))]; f = []
    for r in rs[1:]:
        for j in range(n):
            a = j / n * tau; x, y = r * math.cos(a), r * math.sin(a); z = height(x, y, flat)
            for (dx, dy, dr, dz) in dents:
                e = math.hypot(x - dx, y - dy) / dr
                if e < 1.6: z += dz * (-(1 - sm(e)) + .35 * math.exp(-((e - 1.1) / .25) ** 2))
            vs.append(V((x, y, z)))
    for j in range(n): f.append((0, 1 + j, 1 + (j + 1) % n))
    for i in range(len(rs) - 2):
        a, b = 1 + i * n, 1 + (i + 1) * n; f += [(a + j, b + j, b + (j + 1) % n, a + (j + 1) % n) for j in range(n)]
    return obj('Sand', (vs, f), sandmat(wet, far), angle=180)
def footprints(paths, step=.62):
    """instanced prints pressed in along walking paths"""
    B, r = [], random.Random(5)
    for pts in paths:
        for a, b in zip(pts, pts[1:]):
            a, b = V((*a, 0)), V((*b, 0)); d = (b - a).normalized(); s = V((-d.y, d.x, 0)); n = int((b - a).length / step)
            for i in range(n): p = a.lerp(b, i / n) + s * (.10 if i % 2 else -.10) + V((r.uniform(-.05, .05), r.uniform(-.05, .05), 0)); B.append((p, d.angle_signed if 0 else math.atan2(d.y, d.x)))
    m = N('print'); t = m; t.bsdf(Base_Color=(.12, .104, .083), Roughness=.9)
    rim = loft([[V((math.cos(j / 14 * tau) * a, math.sin(j / 14 * tau) * b * (1. if math.cos(j / 14 * tau) > 0 else .8), z)) for j in range(14)] for a, b, z in ((.175, .080, -.006), (.155, .066, .0015), (.135, .05, -.001), (.125, .043, .0005), (.02, .01, .001))], cap=False); o = obj('Print', rim, [sandmat(.35, 520.)], angle=180); o.hide_render = True
    for i in instance('Print', o.data, [Matrix.Translation(p + V((0, 0, height(p.x, p.y) + .004))) @ Matrix.Rotation(a, 4, 'Z') for p, a in B]): pass
def grass(places, seed=1, wind=(-.5, -.75), h=.55):
    r = random.Random(seed); M = []
    for k in range(4):
        G = []
        for i in range(46):
            a = r.uniform(0, tau); q = r.uniform(0, .13); b = V((math.cos(a) * q, math.sin(a) * q, -.02)); L = h * r.uniform(.55, 1.15); w = V((wind[0], wind[1], 0)) * r.uniform(.7, 1.25) + V((math.cos(a), math.sin(a), 0)) * .35; P = [b + V((0, 0, L * (u - .28 * u * u))) + w * L * u * u * .8 for u in (0, .25, .5, .75, 1)]; G.append(tube(P, [(.0030, .0009), (.0028, .0008), (.0022, .0006), (.0014, .0004), (.0003, .0002)], 4))
        o = obj(f'Tuft{k}', join(*G), plain((.34, .285, .155), .7, .1), angle=180); o.hide_render = True; M.append(o.data)
    for i, (x, y, z, s) in enumerate(places): next(instance(f'G{i}', M[i % 4], [Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.uniform(-.3, .3), 4, 'Z') @ Matrix.Scale(s, 4)]))
def sky(sun_az=200., sun_el=11., cloud=.62, k=.17, sun=2.2, seed=0., soft=3.):
    """Rayleigh/Mie sky with an overcast deck broken near the sun; azimuth 0 = +Y, clockwise"""
    w = bpy.context.scene.world; T = w.node_tree; T.nodes.clear(); t = N.__new__(N); t.t = T; t.out = T.nodes.new('ShaderNodeOutputWorld'); q = T.nodes.new('ShaderNodeTexSky'); q.sky_type = 'MULTIPLE_SCATTERING'; q.sun_disc = False; q.sun_elevation = math.radians(sun_el); q.sun_rotation = math.radians(sun_az); q.air_density = 1.1; q.aerosol_density = 2.2 if hasattr(q, 'aerosol_density') else 0
    g = t.n('TexCoord', 'Generated'); x = T.nodes.new('ShaderNodeSeparateXYZ'); T.links.new(g, x.inputs[0]); z = t.math('ADD', t.math('MAXIMUM', x.outputs[2], 0.), .16); cv = t.n('CombineXYZ', X=t.math('DIVIDE', x.outputs[0], z), Y=t.math('DIVIDE', x.outputs[1], z), Z=seed); c1 = t.noise(cv, .55, 7, .58); c2 = t.noise(cv, 2.1, 5, .6); c = t.math('ADD', t.math('MULTIPLY', c1, .75), t.math('MULTIPLY', c2, .25)); m = t.ramp(c, (.62 - cloud * .42, 0.), (.80 - cloud * .30, 1.))
    skyc = t.mix(1., q.outputs[0], (k, k, k), 'MULTIPLY'); deck = t.mix(t.ramp(c, (.42, 0.), (.66, 1.)), (.74, .77, .81), (.47, .51, .57)); hz = t.ramp(x.outputs[2], (.0, 1.), (.16, 0.)); col = t.mix(t.math('MULTIPLY', m, .86), skyc, deck); col = t.mix(t.math('MULTIPLY', hz, .85), col, HAZE)
    b = t.n('Background', Color=col, Strength=1.); T.links.new(b, t.out.inputs[0])
    if sun: a = math.radians(sun_az); e = math.radians(sun_el); d = V((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))); return light('SUN', d * 50, (0, 0, 0), sun, math.radians(soft), (1., .86, .68))
def sea(y=170., side=1):
    t = N('sea'); n = t.noise(t.coord((.02, .5, 1)), 3, 6); m = t.surf(t.n('Emission', Color=t.mix(t.ramp(n, (.56, 0.), (.68, 1.)), (.30, .345, .385), (.60, .64, .67)), Strength=1.)); return obj('Sea', box((0, y + 800, 1.2 + 0), (4000, 1600, .3)), m)
def camp(x, y, yaw=0., glow=0.):
    """the two low wooden camp buildings"""
    b = wood((.20, .175, .15), (.11, .095, .08), 0, .8); r = empty('Camp', (x, y, 0)); r.rotation_quaternion = Quaternion((0, 0, 1), math.radians(yaw))
    for ox, L, h in ((0, 7.4, 2.5), (8.8, 13.2, 2.7)):
        P = [box((ox, s * 2.45, .15 + i * .19), (L, .025 + .008 * (i % 2), .185)) for s in (-1, 1) for i in range(int(h / .19))] + [box((ox + s * L / 2, 0, .15 + i * .19), (.025 + .008 * (i % 2), 4.9, .185)) for s in (-1, 1) for i in range(int(h / .19))]; obj('CampWalls', join(*P), b, parent=r, smooth=False)
        a = h - .02; obj('CampRoof', join(*[([V((ox - L / 2 - .25, s * 2.75, a - .12)), V((ox + L / 2 + .25, s * 2.75, a - .12)), V((ox + L / 2 + .25, 0, a + 1.05)), V((ox - L / 2 - .25, 0, a + 1.05)), V((ox - L / 2 - .25, s * 2.75, a - .06)), V((ox + L / 2 + .25, s * 2.75, a - .06)), V((ox + L / 2 + .25, 0, a + 1.11)), V((ox - L / 2 - .25, 0, a + 1.11))], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]) for s in (-1, 1)], ([V((ox + e * L / 2, s * 2.45, a - .02)) if s else V((ox + e * L / 2, 0, a + 1.02)) for e in (-1, 1) for s in (-1, 1, 0)], [(0, 1, 2), (3, 4, 5)])), plain((.075, .07, .066), .9, 0., .6, 12.), parent=r, smooth=False)
    if glow: obj('CampWindow', box((1.2, -2.48, 1.45), (.7, .03, .6)), emit((1., .55, .22), glow), parent=r)
    return r
def rail(y0=-14.5, L=18.29, x=0., z=.0):
    """60 ft of 2x4 on edge, laid end to end, on cross sleepers; kept faceted on purpose"""
    w = wood((.44, .33, .21), (.27, .19, .11), 1, .6); P = []; n = 4; seg = L / n
    for i in range(n): P.append(box((x + .004 * (-1) ** i, y0 + seg * (i + .5), z + .095), (.045, seg - .008, .092)))
    obj('Rail', join(*P), w, smooth=False, bevel=.003); s = obj('Sleeper', box((0, 0, 0), (.62, .092, .045)), wood((.40, .31, .21), (.22, .16, .10), 0, .7), smooth=False, bevel=.003); s.hide_render = True; r = random.Random(4)
    for o in instance('Sleeper', s.data, [Matrix.Translation((x + r.uniform(-.03, .03), y0 + .3 + i * (L - .6) / 23, z + .026)) @ Matrix.Rotation(r.uniform(-.06, .06), 4, 'Z') for i in range(24)]): pass
    obj('RailIron', box((x, y0 + L / 2, z + .1435), (.022, L, .004)), iron_(), smooth=False)
def iron_(): return metal((.30, .27, .25), .4, .2, 0., .5)
def dolly(y, x=0., z=.146):
    """plank on two bicycle-hub wheels in line"""
    e = empty('Dolly', (x, y, z)); w = wood((.45, .34, .2), (.28, .19, .1), 0, .6); obj('DollyPlank', join(box((0, 0, .105), (1.62, .14, .045)), box((0, 0, .06), (.05, .62, .05)), *[box((s * .045, k * .24, .05), (.012, .05, .09)) for s in (-1, 1) for k in (-1, 1)]), w, smooth=False, bevel=.003, parent=e)
    for k in (-1, 1): obj('Hub', lathe([(-.045, 0), (-.045, .010), (-.03, .012), (-.028, .035), (-.022, .035), (-.02, .022), (.02, .022), (.022, .035), (.028, .035), (.03, .012), (.045, .010), (.045, 0)], (0, k * .24, .034), (1, 0, 0), 28), steel(), parent=e)
    return e
