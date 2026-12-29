"""Geometry helpers. All shapes are authored in the reference drawing's own
units (rig.py: x right, y DOWN, head at 0,0) plus a depth d (+ = away from camera)."""
import math, bpy, bmesh
from mathutils import Vector, Matrix
S = 0.0025            # drawing unit -> metres
GROUND = 512          # drawing y of the floor
def P(x, y, d=0.): return Vector((x * S, d * S, (GROUND - y) * S))
def rgb(h):           # sRGB hex -> linear
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v)
def shade(h):         # same shadow rule as the 2D cast
    v = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return ''.join('%02X' % int(round(a * k)) for a, k in zip(v, (.74, .68, .76)))
def mul(h, k): return ''.join('%02X' % min(255, int(int(h[i:i + 2], 16) * k)) for i in (0, 2, 4))

def loft(rings, close=False):
    """rings of equal length -> closed manifold (pole caps, or a torus)"""
    n = len(rings[0]); v = [p for r in rings for p in r]; f = []; m = len(rings)
    for i in range(m if close else m - 1):
        a, b = i * n, ((i + 1) % m) * n
        for j in range(n): f.append((a + j, a + (j + 1) % n, b + (j + 1) % n, b + j))
    if not close:
        for base, flip in ((0, 1), ((m - 1) * n, 0)):
            c = sum((v[base + j] for j in range(n)), Vector()) / n; v.append(c); k = len(v) - 1
            for j in range(n):
                t = (base + j, base + (j + 1) % n, k); f.append(t[::-1] if flip else t)
    return v, f
def oval(c, u, w, n=24, p=2.):
    """superellipse ring round c spanned by u, w"""
    o = []
    for j in range(n):
        a = j / n * math.tau; co, si = math.cos(a), math.sin(a)
        o.append(c + u * math.copysign(abs(co) ** (2 / p), co) + w * math.copysign(abs(si) ** (2 / p), si))
    return o
def tube(pts, rad, n=10, up=Vector((0, -1, 0)), close=False):
    """rad: list of (r_side, r_up) in metres"""
    R = []; m = len(pts)
    for i, p in enumerate(pts):
        a = pts[(i - 1) % m] if close or i else p; b = pts[(i + 1) % m] if close or i < m - 1 else p
        t = (b - a).normalized(); s = t.cross(up)
        s = s.normalized() if s.length > 1e-6 else t.orthogonal().normalized(); w = s.cross(t)
        R.append(oval(p, s * rad[i][0], w * rad[i][1], n))
    return loft(R, close)
def ball(c, X, Y, Z, n=24, m=14):
    """ellipsoid, poles on +-Y"""
    return loft([oval(c - Y * math.cos(i / m * math.pi), X * math.sin(i / m * math.pi), Z * math.sin(i / m * math.pi), n) for i in range(1, m)])
def shell(fn, nu, nv):
    """closed thin solid: fn(u, v, k) with k=0 inner, 1 outer"""
    v = [fn(i / nu, j / nv, k) for k in (0, 1) for i in range(nu + 1) for j in range(nv + 1)]
    I = lambda i, j, k: k * (nu + 1) * (nv + 1) + i * (nv + 1) + j; f = []
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            f.append([I(*a, 1) for a in q]); f.append([I(*a, 0) for a in q][::-1])
    for i in range(nu):
        for j in (0, nv): f.append([I(i, j, 0), I(i + 1, j, 0), I(i + 1, j, 1), I(i, j, 1)])
    for j in range(nv):
        for i in (0, nu): f.append([I(i, j, 0), I(i, j + 1, 0), I(i, j + 1, 1), I(i, j, 1)])
    return v, f
def join(*parts):
    V, F = [], []
    for v, f in parts:
        o = len(V); V += list(v); F += [[i + o for i in q] for q in f]
    return V, F

MATS = {}
def mat(name, base, sh=None, attr=False):
    """crisp two-tone toon: threshold on N.L, no lamps, so it cannot flicker"""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; N = T.nodes; N.clear()
    L = T.links.new; sh = sh or shade(base)
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); L(em.outputs[0], out.inputs[0])
    if sh == base: em.inputs[0].default_value = (*rgb(base), 1)
    else:
        g = N.new('ShaderNodeNewGeometry'); d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'
        d.inputs[1].default_value = Vector((-.62, -.62, .48)).normalized()
        r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = -.13; r.inputs['From Max'].default_value = -.10
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'
        L(g.outputs['Normal'], d.inputs[0]); L(d.outputs['Value'], r.inputs['Value']); L(r.outputs[0], x.inputs[0])
        x.inputs[6].default_value = (*rgb(sh), 1); x.inputs[7].default_value = (*rgb(base), 1); L(x.outputs[2], em.inputs[0])
        if attr:                       # blush is painted in a vertex colour
            a = N.new('ShaderNodeVertexColor'); a.layer_name = 'Blush'; y = N.new('ShaderNodeMix'); y.data_type = 'RGBA'
            y.inputs[7].default_value = (*rgb('ED6A4E'), 1); L(x.outputs[2], y.inputs[6]); L(a.outputs[0], y.inputs[0]); L(y.outputs[2], em.inputs[0])
    m['base'] = base; m.diffuse_color = (*rgb(base), 1); m.use_backface_culling = False
    MATS[name] = m; return m
def ink():
    m = mat('Ink', '130E13', '130E13'); return m
def ink_hull():
    m = mat('InkOutline', '130E13', '130E13'); m.use_backface_culling = True; return m

def obj(name, geo, mats, fm=None, line=3.0, flat=False):
    v, f = geo; me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f)
    for m in mats: me.materials.append(m)
    if fm:
        for p in me.polygons: p.material_index = fm(p.index, p)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    for p in me.polygons: p.use_smooth = not flat
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o['line'] = line
    return o
def outline(o):
    """constant-width ink line = inverted hull, evaluated AFTER the armature"""
    if not o['line']: return
    o.data.materials.append(ink_hull()); m = o.modifiers.new('Outline', 'SOLIDIFY')
    m.thickness = o['line'] * S; m.offset = 1; m.use_flip_normals = True; m.use_rim = False
    m.material_offset = 99; m.use_quality_normals = True
