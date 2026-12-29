"""Mesh, material and render helpers (metres)."""
import bpy, math, random, os
from mathutils import Vector as V, Matrix, Quaternion
tau = math.tau
def lerp(a, b, t): return a + (b - a) * t
def sm(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def loft(rings, close=False, cap=True):
    n = len(rings[0]); v = [p for r in rings for p in r]; f = []; m = len(rings)
    for i in range(m if close else m - 1):
        a, b = i * n, ((i + 1) % m) * n
        f += [(a + j, a + (j + 1) % n, b + (j + 1) % n, b + j) for j in range(n)]
    if cap and not close: f += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    return v, f
def oval(c, u, w, n=12, p=2.):
    return [c + u * math.copysign(abs(math.cos(a)) ** (2 / p), math.cos(a)) + w * math.copysign(abs(math.sin(a)) ** (2 / p), math.sin(a)) for a in (j / n * tau for j in range(n))]
def tube(pts, r, n=8, up=V((0, 0, 1)), close=False, p=2.):
    """r: radius, (side, up) or a list of either"""
    pts = [V(q) for q in pts]; m = len(pts); R = []
    rr = r if isinstance(r, list) else [r] * m; rr = [(q, q) if not isinstance(q, (tuple, list)) else q for q in rr]; last = None
    for i, q in enumerate(pts):
        t = (pts[(i + 1) % m] if close or i < m - 1 else q) - (pts[i - 1] if close or i else q); t = t.normalized() if t.length > 1e-9 else V((0, 0, 1))
        if last is None: s = t.cross(up); s = s.normalized() if s.length > .05 else t.cross(V((1, 0, 0))).normalized()
        else: s = (last - t * last.dot(t)).normalized()          # parallel transport: no flips
        last = s; w = s.cross(t); R.append(oval(q, s * rr[i][0], w * rr[i][1], n, p))
    return loft(R, close)
def stick(a, b, r, n=6, up=V((0, 1, 0)), p=2.): return tube([a, b], r, n, up, p=p)
def box(c, s, R=None):
    c = V(c); v = [V((x * s[0] / 2, y * s[1] / 2, z * s[2] / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    if R: v = [R @ q for q in v]
    return [c + q for q in v], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def ball(c, r, n=16, m=10):
    c = V(c); r = r if isinstance(r, (tuple, list)) else (r, r, r)
    return loft([oval(c + V((0, 0, -r[2] * math.cos(i / m * math.pi))), V((r[0] * math.sin(i / m * math.pi) + 1e-5, 0, 0)), V((0, r[1] * math.sin(i / m * math.pi) + 1e-5, 0)), n) for i in range(m + 1)])
def cyl(a, b, r, n=20): return tube([a, b], r, n)
def lathe(prof, c, axis, n=32):
    """prof: [(dist along axis, radius)]"""
    axis = V(axis).normalized(); u = axis.orthogonal().normalized(); w = axis.cross(u); c = V(c)
    return loft([oval(c + axis * d, u * max(r, 1e-5), w * max(r, 1e-5), n) for d, r in prof])
def join(*parts):
    A, F = [], []
    for v, f in parts: o = len(A); A += list(v); F += [tuple(i + o for i in q) for q in f]
    return A, F
def obj(name, geo, mat, smooth=True, sub=0, bevel=0, parent=None, angle=40):
    v, f = geo; me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.validate()
    for m in (mat if isinstance(mat, list) else [mat]): me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
        if angle < 180: me.set_sharp_from_angle(angle=math.radians(angle))
    if bevel: m = o.modifiers.new('bevel', 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'
    if sub: m = o.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = sub
    if parent: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc; o.rotation_mode = 'QUATERNION'; bpy.context.scene.collection.objects.link(o); o.parent = parent; return o
def instance(name, mesh, mats):
    """one master mesh, many placements (technique 1)"""
    for i, M in enumerate(mats): o = bpy.data.objects.new(f'{name}.{i}', mesh); o.matrix_world = M; bpy.context.scene.collection.objects.link(o); yield o

# ---------------------------------------------------------------- materials
class N:
    """tiny node-graph helper"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s, k, _out=0, **kw):
        q = s.t.nodes.new('ShaderNode' + k)
        for a, v in kw.items():
            if a.startswith('_'): setattr(q, a[1:], v)
            else:
                i = q.inputs[int(a[1:])] if a[0] == 'i' and a[1:].isdigit() else q.inputs[a.replace('_', ' ')]
                if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
                else: i.default_value = v
        return q.outputs[_out] if isinstance(_out, int) else q.outputs[_out]
    def coord(s, sc=(1, 1, 1), kind='Object', rot=(0, 0, 0)): return s.n('Mapping', Vector=s.n('TexCoord', kind), Scale=sc, Rotation=rot)
    def noise(s, vec, scale, detail=4, rough=.6): return s.n('TexNoise', 0, Vector=vec, Scale=scale, Detail=detail, Roughness=rough)
    def ramp(s, f, *st):
        q = s.t.nodes.new('ShaderNodeValToRGB'); s.t.links.new(f, q.inputs[0]); e = q.color_ramp.elements
        while len(e) < len(st): e.new(.5)
        for a, (p, c) in zip(e, st): a.position = p; a.color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        return q.outputs[0]
    def mix(s, f, a, b, mode='MIX'): 
        q = s.t.nodes.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = mode
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, q.inputs[i])
            else: q.inputs[i].default_value = v if i == 0 else (*v, 1)
        return q.outputs[2]
    def math(s, op, a, b=0.): return s.n('Math', _operation=op, i0=a, i1=b)
    def bump(s, h, dist, strength=1., normal=None):
        kw = dict(Height=h, Distance=dist, Strength=strength)
        if normal: kw['Normal'] = normal
        return s.n('Bump', **kw)
    def surf(s, x): s.t.links.new(x, s.out.inputs[0]); return s.m
    def bsdf(s, **kw): return s.surf(s.n('BsdfPrincipled', **{k: ((*v, 1) if k == 'Base_Color' and isinstance(v, tuple) else v) for k, v in kw.items()}))
CACHE = {}
def mat(f):
    def g(*a, **k):
        key = (f.__name__, a, tuple(sorted(k.items())))
        if key not in CACHE: CACHE[key] = f(*a, **k)
        return CACHE[key]
    return g
@mat
def wood(a=(.42, .24, .105), b=(.24, .125, .05), axis=0, rough=.55, scale=1., dirt=.35):
    """grain runs along the given object axis; knots, sheen, uneven roughness"""
    t = N('wood'); sc = [26, 26, 26]; sc[axis] = 1.1; c = t.coord(tuple(x * scale for x in sc)); g = t.noise(c, 2.2, 6, .65); fine = t.noise(c, 14, 3); big = t.noise(t.coord((3, 3, 3)), 1.3, 3)
    col = t.mix(t.ramp(g, (.32, 0.), (.68, 1.)), b, a); col = t.mix(t.math('MULTIPLY', t.ramp(fine, (.45, 0.), (.75, 1.)), .35), col, tuple(x * .45 for x in b)); col = t.mix(t.math('MULTIPLY', t.ramp(big, (.45, 0.), (.75, 1.)), dirt), col, (.10, .075, .05))
    return t.bsdf(Base_Color=col, Roughness=t.math('ADD', t.math('MULTIPLY', g, .28), rough - .14), Normal=t.bump(fine, .0012, .6), Sheen_Weight=.1)
def spruce(axis=0, **k): return wood((.50, .31, .145), (.30, .165, .068), axis, .5, **k)
def ash(axis=1, **k): return wood((.58, .47, .33), (.42, .32, .205), axis, .6, scale=1.7, **k)
@mat
def muslin(weave=0., tone=1., thick=.42, sheen=.18):
    """unbleached cotton with a paraffin sheen: light passes through, ribs read as shadows"""
    t = N('muslin'); o = t.coord(); st = t.noise(o, 1.7, 5); s2 = t.noise(o, 9, 4); base = t.mix(t.ramp(st, (.35, 0.), (.72, 1.)), (.80 * tone, .74 * tone, .62 * tone), (.66 * tone, .585 * tone, .45 * tone)); base = t.mix(t.math('MULTIPLY', t.ramp(s2, (.55, 0.), (.8, 1.)), .22), base, (.42, .35, .25))
    h = t.n('Math', _operation='ADD', i0=t.math('MULTIPLY', st, .6), i1=t.math('MULTIPLY', s2, .4)); nrm = t.bump(h, .012, .35)
    if weave:                                  # thread-level warp and weft for close range
        sx = t.n('SeparateXYZ', Vector=o); w = [t.math('SINE', t.math('MULTIPLY', t.t.nodes[-1].outputs[i] if 0 else sx.node.outputs[i], weave)) for i in (0, 1)]
        chk = t.math('MULTIPLY', w[0], w[1]); wh = t.math('ADD', t.math('MULTIPLY', t.math('ABSOLUTE', w[0]), .5), t.math('MULTIPLY', t.math('ABSOLUTE', w[1]), .5)); wh = t.math('ADD', wh, t.math('MULTIPLY', chk, .35))
        slub = t.noise(t.coord((weave * .5, weave * .02, 1)), 1, 3); nrm = t.bump(t.math('ADD', wh, t.math('MULTIPLY', slub, .8)), .00045, 1., nrm); base = t.mix(t.math('MULTIPLY', t.math('SUBTRACT', 1., wh), .55), base, (.36, .29, .19))
    p = t.n('BsdfPrincipled', Base_Color=base, Roughness=.62, Normal=nrm, Sheen_Weight=.35, Sheen_Roughness=.4, Coat_Weight=sheen, Coat_Roughness=.38)
    tr = t.n('BsdfTranslucent', Color=t.mix(.35, base, (1., .86, .62)), Normal=nrm)
    return t.surf(t.n('MixShader', i0=thick, i1=p, i2=tr))
@mat
def metal(col=(.62, .62, .62), rough=.35, pit=0., aniso=0., grime=.3, scale=1.):
    t = N('metal'); c = t.coord((scale,) * 3); g = t.noise(c, 18, 5); f = t.noise(c, 160, 2); base = t.mix(t.math('MULTIPLY', t.ramp(g, (.45, 0.), (.75, 1.)), grime), col, (.05, .04, .03))
    return t.bsdf(Base_Color=base, Metallic=1., Roughness=t.math('ADD', t.math('MULTIPLY', g, .35), rough - .1), Anisotropic=aniso, Normal=t.bump(f, .0008, pit))
def castal(): return metal((.46, .46, .45), .55, .55, 0., .4)
def iron(): return metal((.20, .19, .18), .48, .5, 0., .4)
def steel(): return metal((.42, .42, .41), .36, .05, 0., .3)
def copper(): return metal((.72, .36, .20), .36, .1, 0., .45)
@mat
def plain(col, rough=.8, sheen=0., bump=0., scale=60., spec=.3):
    t = N('plain'); c = t.coord(); g = t.noise(c, scale, 4); b = t.noise(c, 3, 3); base = t.mix(t.math('MULTIPLY', b, .5), col, tuple(x * .55 for x in col))
    return t.bsdf(Base_Color=base, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.5, Specular_IOR_Level=spec, Normal=t.bump(g, .004, bump))
def wool(col=(.022, .023, .028)): return plain(col, .95, .14, .9, 160., .1)
def skin(): return plain((.50, .285, .195), .55, .05, .15, 90., .4)
@mat
def emit(col, k):
    t = N('emit'); return t.surf(t.n('Emission', Color=(*col, 1), Strength=k))

# ---------------------------------------------------------------- render
def reset():
    CACHE.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = 30; s.world = bpy.data.worlds.new('W'); s.world.use_nodes = True
    r = s.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1080, 1920; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER' if 0 else 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; r.use_persistent_data = True; r.motion_blur_shutter = .5
    c = s.cycles; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.diffuse_bounces = 3; c.transparent_max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.sample_clamp_indirect = 6; c.device = 'CPU'
    return s
def camera(loc, target, mm, fstop=0., focus=None, roll=0.):
    s = bpy.context.scene; cd = bpy.data.cameras.new('Cam'); o = bpy.data.objects.new('Cam', cd); s.collection.objects.link(o); s.camera = o; o.rotation_mode = 'QUATERNION'
    cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.lens = mm; cd.clip_start = .01; cd.clip_end = 5000; aim(o, loc, target, roll)
    if fstop: cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = (V(focus or target) - V(loc)).length
    return o
def aim(o, loc, target, roll=0.): o.location = loc; o.rotation_quaternion = (V(target) - V(loc)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(roll))
def light(kind, loc, target, power, size=1., col=(1, 1, 1), sy=None):
    l = bpy.data.lights.new('L', kind); l.energy = power; l.color = col; o = bpy.data.objects.new('L', l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(target) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'AREA':
        l.size = size
        if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    elif kind == 'SPOT': l.spot_size = size
    elif kind == 'SUN': l.angle = size
    return o
def bg(col, k):
    n = bpy.context.scene.world.node_tree.nodes; b = n.get('Background') or n.new('ShaderNodeBackground'); b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = k
    o = [x for x in n if x.type == 'OUTPUT_WORLD']; o = o[0] if o else n.new('ShaderNodeOutputWorld'); bpy.context.scene.world.node_tree.links.new(b.outputs[0], o.inputs[0])
