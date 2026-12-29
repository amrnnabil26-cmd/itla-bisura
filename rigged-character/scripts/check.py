"""Numeric checks on the saved .blend -> checks/report.json ; `check.py pose` also renders the bend sheet"""
import bpy, sys, os, math, json, bmesh
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = .0025
bpy.ops.wm.open_mainfile(filepath=os.path.join(R, 'character.blend')); sc = bpy.context.scene; arm = bpy.data.objects['Rig']; B = arm.pose.bones
D = bpy.data.objects; rad = math.radians; rep = {}
meshes = [o for o in sc.objects if o.type == 'MESH']
for o in meshes:                              # measure the mesh itself, not its ink hull
    for m in o.modifiers:
        if m.type == 'SOLIDIFY': m.show_viewport = False
def ev(n):
    dg = bpy.context.evaluated_depsgraph_get(); e = D[n].evaluated_get(dg); me = e.to_mesh(); r = [v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return r
def vol(g): v, f = g; return abs(sum(v[q[0]].dot(v[q[i]].cross(v[q[i + 1]])) for q in f for i in range(1, len(q) - 1)) / 6) / S ** 3
def selfhit(g):
    v, f = g; t = BVHTree.FromPolygons(v, f, epsilon=0); return sum(1 for a, b in t.overlap(t) if a < b and not set(f[a]) & set(f[b]))
def hits(a, b): return len(BVHTree.FromPolygons(*a).overlap(BVHTree.FromPolygons(*b)))
# ---- manifold, transforms
bad = {}
for o in meshes:
    b = bmesh.new(); b.from_mesh(o.data); n = sum(not e.is_manifold for e in b.edges)
    if n: bad[o.name] = n
    b.free()
rep['non_manifold_edges'] = bad; rep['unapplied_transforms'] = [o.name for o in meshes if o.matrix_world != Matrix.Identity(4)]
rep['mesh_vertices'] = sum(len(o.data.vertices) for o in meshes)
rep['unnormalised_or_unweighted_vertices'] = sum(abs(sum(g.weight for g in v.groups) - 1) > 1e-3 for o in meshes for v in o.data.vertices)
act = arm.animation_data.action
fcs = [f.data_path for l in act.layers for st in l.strips for cb in st.channelbags for f in cb.fcurves]
rep['keyed_scale_or_object_channels'] = sorted({p for p in fcs if not p.startswith('pose.bones') or p.endswith('scale')}); rep['objects_with_own_animation'] = [o.name for o in meshes if o.animation_data and o.animation_data.action]
# ---- every frame of the clip
SOLID = ['Head', 'Hair', 'Fringe', 'Ear.L', 'Ear.R', 'Hood', 'Hoodie', 'Leg.L', 'Leg.R', 'Neck']
def edges(n): v, f = ev(n); return [(v[a] - v[b]).length for q in f for a, b in zip(q, q[1:])]
sc.frame_set(1); ref = {n: edges(n) for n in ('Head', 'Hair', 'Shoe.L', 'Shoe.R')}; L0 = {b.name: b.bone.length for b in B}
hh, drift, scl, blen, floor, ankle, armself, vmin = {}, 0, 0, 0, 9, 0, {}, [0, 0]
for f in range(1, 121):
    sc.frame_set(f); G = {n: ev(n) for n in SOLID}
    for s in '.L', '.R':
        h = ev('Hand' + s); a = ev('Arm' + s)
        for n in SOLID:
            k = hits(h, G[n])
            if k: hh.setdefault('Hand' + s + ' x ' + n, []).append(f)
        k = selfhit(a)
        if k: armself.setdefault('Arm' + s, []).append(f)
        # sleeve below the elbow against head/torso
        o = D['Arm' + s]; ix = {v.index for v in o.data.vertices if any(o.vertex_groups[g.group].name.startswith('forearm') and g.weight > .6 for g in v.groups)}
        fa = (a[0], [q for q in a[1] if all(i in ix for i in q)])
        for n in ('Head', 'Hair', 'Hood', 'Hoodie', 'Leg.L', 'Leg.R'):
            if hits(fa, G[n]): hh.setdefault('Forearm' + s + ' x ' + n, []).append(f)
        V = vol(a); vmin = [min(vmin[0], V), max(vmin[1], V)] if vmin[1] else [V, V]
        ankle = max(ankle, (B['shin' + s].tail - B['foot_ik' + s].head).length / S)
    for n, r in ref.items(): drift = max(drift, max(abs(a - b) for a, b in zip(edges(n), r)) / S)
    for b in B: scl = max(scl, max(abs(x - 1) for x in b.matrix.to_scale())); blen = max(blen, abs((b.tail - b.head).length - L0[b.name]) / S)
    floor = min(floor, min(v.z for s in ('.L', '.R') for v in ev('Shoe' + s)[0]) / S)
rep['clip'] = dict(hand_or_forearm_intersections=hh, arm_self_intersections=armself, arm_volume_range=[round(x) for x in vmin], rigid_part_edge_change_max=drift, bone_scale_error_max=scl, bone_length_change_max=blen, lowest_shoe_point=floor, ankle_off_target_max=ankle)
# ---- bend tests on a clean rest pose
arm.animation_data.action = None
def clear():
    for b in B: b.matrix_basis = Matrix.Identity(4)
def keys(on):
    for n in ('Arm.L', 'Arm.R', 'Hoodie'):
        for k in D[n].data.shape_keys.key_blocks[1:]: k.mute = not on
clear(); bpy.context.view_layer.update(); V0 = vol(ev('Arm.L')); rep['elbow'] = {}
for d in (0, 45, 90, 120):
    r = {}
    for on in (0, 1):
        clear(); keys(on); B['forearm.L'].rotation_euler.x = rad(d); bpy.context.view_layer.update(); g = ev('Arm.L'); r['corrected' if on else 'skinning_only'] = dict(volume=round(vol(g) / V0, 3), crossings=selfhit(g))
        if on: r['key_values'] = {k.name: round(k.evaluated_get(bpy.context.evaluated_depsgraph_get()).value, 2) if 0 else round(D['Arm.L'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks[k.name].value, 2) for k in D['Arm.L'].data.shape_keys.key_blocks[1:]}
    rep['elbow'][d] = r
rep['elbow_worst_0_to_120'] = [9, 0, 0]
for d in range(0, 121, 5):
    clear(); B['forearm.L'].rotation_euler.x = rad(d); bpy.context.view_layer.update(); g = ev('Arm.L'); q = vol(g) / V0; w = rep['elbow_worst_0_to_120']; rep['elbow_worst_0_to_120'] = [round(min(w[0], q), 3), round(max(w[1], q), 3), max(w[2], selfhit(g))]
clear(); bpy.context.view_layer.update(); H0 = vol(ev('Hand.L')); T0 = vol(ev('Hoodie')); rep['wrist'] = {}; rep['shoulder'] = {}
for n, ax in (('bend_90', (1, 0, 0)), ('bend_-90', (-1, 0, 0)), ('side_90', (0, 0, 1)), ('twist_90', (0, 1, 0))):
    clear(); B['hand.L'].rotation_quaternion = Quaternion(ax, rad(90)); bpy.context.view_layer.update(); h = ev('Hand.L'); a = ev('Arm.L')
    M = B['forearm.L'].matrix.inverted(); st = [M @ h[0][i] for i in range(len(h[0]))]; ln = B['forearm.L'].length
    # the hand must still plug the cuff: part of it stays behind the wrist joint, inside the sleeve opening
    plug = [p for p in st if p.y < ln - .5 * S]; rep['wrist'][n] = dict(hand_volume=round(vol(h) / H0, 3), stub_vertices_inside_cuff=len(plug), widest_stub_radius=round(max(math.hypot(p.x, p.z) for p in plug) / S, 1) if plug else None)
for d in (45, 90, 130):
    clear(); b = B['upper_arm.L']; m = b.bone.matrix_local.to_3x3(); up = Matrix.Rotation(-rad(d - 40), 3, 'Y'); b.rotation_quaternion = (m.inverted() @ up @ m).to_quaternion(); bpy.context.view_layer.update(); g = ev('Hoodie')
    kv = D['Hoodie'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks['shoulder_lift.L'].value
    rep['shoulder'][d] = dict(torso_volume=round(vol(g) / T0, 3), key=round(kv, 2), torso_self_crossings=selfhit(g), arm_still_seated_in_torso=hits(ev('Arm.L'), g) > 0)
json.dump(rep, open(os.path.join(R, 'checks', 'report.json'), 'w'), indent=1); print(json.dumps(rep, indent=1))
if 'pose' in sys.argv:
    for o in meshes:
        for m in o.modifiers: m.show_viewport = True
    cam = sc.camera; out = sys.argv[-1]; sc.render.resolution_percentage = 45; cam.data.lens = 56
    def shot(n): bpy.context.view_layer.update(); sc.render.filepath = os.path.join(out, n + '.png'); bpy.ops.render.render(write_still=True)
    def lift(d): b = B['upper_arm.L']; m = b.bone.matrix_local.to_3x3(); b.rotation_quaternion = (m.inverted() @ Matrix.Rotation(-rad(d - 40), 3, 'Y') @ m).to_quaternion() @ Quaternion((0, 1, 0), rad(-90 if d > 60 else 0))
    for i, d in enumerate((0, 45, 90, 120)): clear(); lift(90); B['forearm.L'].rotation_euler.x = rad(d); shot(f'a{i}_elbow{d}')
    for i, ax in enumerate(((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1))): clear(); lift(90); B['hand.L'].rotation_quaternion = Quaternion(ax, rad(90)); shot(f'b{i}_wrist')
