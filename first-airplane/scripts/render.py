"""render.py SHOT [key=value ...]   mode=look|still|plate|motion  scale=.3 spp=16 from=0 to=0 out=dir"""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenes
from lib import *
from bpy_extras.object_utils import world_to_camera_view as W2C
A = dict(mode='look', scale='.3', spp='16', out='.', th='0'); A.update(a.split('=') for a in sys.argv[2:]); sid = int(sys.argv[1]); t0 = time.time(); s = reset(); D = getattr(scenes, f's{sid:02d}')(); r = s.render; c = s.cycles
r.resolution_x, r.resolution_y = (1080, 1920); r.resolution_percentage = 100; k = float(A['scale']); r.resolution_x = round(1080 * k / 2) * 2; r.resolution_y = round(1920 * k / 2) * 2; c.samples = int(A['spp']); os.makedirs(A['out'], exist_ok=True)
if A['th'] != '0': r.threads_mode = 'FIXED'; r.threads = int(A['th'])
F = D.get('focus', [None]); cam = [camera(l, t, mm, D.get('fstop', 0.), F[0]) for l, t, mm in D['cams']]; mode = A['mode']; n = D.get('n', 1); cuts = D.get('cuts', [])
def pick(f): return cam[sum(f >= q for q in cuts)] if len(cam) > 1 else cam[0]
def setf(f):
    s.frame_set(f); s.camera = pick(f)
    if 'campath' in D: aim(cam[0], *D['campath'](min(f, n - 1)))
def shoot(p): r.filepath = p; t = time.time(); bpy.ops.render.render(write_still=True); print('DONE', os.path.basename(p), '%.1fs' % (time.time() - t), flush=True)
if mode == 'look':
    r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '8'; s.view_settings.view_transform = 'ACES 1.3'; s.view_settings.exposure = float(A.get('ev', .6))
    for f in [int(q) for q in A['f'].split(',')] if 'f' in A else [0]: setf(f); r.use_motion_blur = n > 1 and D.get('movers', False); shoot(f"{A['out']}/look_{sid:02d}_{f:03d}.png")
elif mode == 'cams':                       # exact camera per frame, for the in-betweens
    o = {}
    for f in range(n):
        setf(f); bpy.context.view_layer.update(); o[f] = dict(M=[list(q) for q in s.camera.matrix_world], P=[list(q) for q in s.camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=r.resolution_x, y=r.resolution_y)])
    json.dump(o, open(f"{A['out']}/cams.json", 'w'))
elif mode == 'still':
    for i, q in enumerate(F):
        if q: cam[0].data.dof.focus_distance = (V(q) - cam[0].location).length
        s.view_layers[0].use_pass_z = i == 0 and True; r.image_settings.file_format = 'OPEN_EXR'; shoot(f"{A['out']}/still_{i}.exr")
    # depth for the parallax moves
    c.samples = 1; c.use_denoising = False; cam[0].data.dof.use_dof = False; m = bpy.data.materials.new('Z'); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); e = T.nodes.new('ShaderNodeEmission'); z = T.nodes.new('ShaderNodeCameraData'); T.links.new(z.outputs['View Z Depth'], e.inputs[1]); T.links.new(e.outputs[0], T.nodes.new('ShaderNodeOutputMaterial').inputs[0]); s.view_layers[0].material_override = m; bg((60, 60, 60), 1.); r.resolution_x //= 2; r.resolution_y //= 2; shoot(f"{A['out']}/depth.exr")
    json.dump(dict(mm=D['cams'][0][2], breath=[tuple(W2C(s, cam[0], V(b))) for b in D.get('breath', [])]), open(f"{A['out']}/meta.json", 'w'))
else:
    mv = [o for o in s.objects if o.type == 'MESH' and (o.name.split('_')[0] in ('Wilbur', 'Orville', 'Orv2', 'Lunge', 'Rolled') or (o.parent and (o.parent.name == 'Flyer' or (o.parent.parent and o.parent.parent.name == 'Flyer'))))] if D.get('movers') else []
    if mode == 'plate':
        for o in mv: o.hide_render = True; o.animation_data_clear() if o.animation_data and o.name.startswith('Orv2') else None
        for i, q in enumerate([0] + cuts): setf(q); shoot(f"{A['out']}/plate_{i}.exr")
    else:
        r.use_motion_blur = bool(D.get('movers')); a, b = int(A.get('from', 0)), int(A.get('to', n)); a, b = max(0, a), min(n, b)
        if not D.get('movers'):                 # exact vectors and depth for the in-between frames
            vl = s.view_layers[0]; vl.use_pass_vector = vl.use_pass_z = True; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'ZIP'
        if D.get('movers'):
            r.use_border = True; r.use_crop_to_border = False; r.image_settings.color_mode = 'RGBA'
        st = int(A.get('step', D['step'])); L = list(range(a, b, st))
        if st > 1: L = sorted({*L, *[q - 1 for q in cuts if a <= q - 1 < b], *[q for q in cuts if a <= q < b], *([n - 1] if b == n else [])})
        for f in L:
            p = f"{A['out']}/f{f:04d}.exr"
            if os.path.exists(p): continue
            setf(f)
            if D.get('movers'):
                bpy.context.view_layer.update(); B = [W2C(s, s.camera, o.matrix_world @ V(q)) for o in mv for q in o.bound_box if not o.hide_render]; sd = [o for o in s.objects if o.type == 'LIGHT' and o.data.type == 'SUN'][0].location.normalized(); G = [W2C(s, s.camera, V((q.x - sd.x / sd.z * q.z * h_, q.y - sd.y / sd.z * q.z * h_, 0))) for h_ in (0, 1) for q in [o.matrix_world @ V(e) for o in mv for e in o.bound_box if not o.hide_render]]; B = [q for q in B + G if q.z > .5]; m = .035
                r.border_min_x, r.border_max_x = max(0, min(q.x for q in B) - m), min(1, max(q.x for q in B) + m); r.border_min_y, r.border_max_y = max(0, min(q.y for q in B) - m), min(1, max(q.y for q in B) + m)
            shoot(p)
print('ALL %.0fs' % (time.time() - t0))
