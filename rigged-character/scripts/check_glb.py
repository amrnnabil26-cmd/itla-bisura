"""re-imports character.glb and compares skinned positions with the .blend"""
import bpy, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = (1, 21, 45, 58, 65, 92, 120); N = ('Hand.L', 'Arm.L', 'Hoodie', 'Head', 'LidUp.L', 'Leg.R', 'Shoe.L')
from mathutils.kdtree import KDTree
def grab():
    o = {}
    for f in F:
        bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for n in N:
            o[f, n] = []                       # the importer splits meshes with shape keys into one object per material
            for ob in [x for x in bpy.data.objects if x.type == 'MESH' and re.sub(r'\.\d{3}$', '', x.name) == n and x.data.materials[0].name != 'InkOutline']:
                for m in ob.modifiers:
                    if m.type == 'SOLIDIFY': m.show_viewport = False
                dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh(); o[f, n] += [e.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
            assert o[f, n], n
    return o
bpy.ops.wm.open_mainfile(filepath=os.path.join(R, 'character.blend')); a = grab()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 24; bpy.ops.import_scene.gltf(filepath=os.path.join(R, 'character.glb')); off = min(x.frame_range[0] for x in bpy.data.actions)
print('actions', [(x.name, tuple(x.frame_range)) for x in bpy.data.actions][:4]); w = {}
sc = bpy.context.scene; F0 = F
def grab2():
    global F; r = {}
    for f in F0: F = (int(f - 1 + off),); r.update({(f, k[1]): v for k, v in grab().items()})
    return r
b = grab2()
for k in a:
    t = KDTree(len(a[k])); [t.insert(p, i) for i, p in enumerate(a[k])]; t.balance(); w[k[1]] = max(w.get(k[1], 0), max(t.find(p)[2] for p in b[k]) * 1000)
print('worst distance, mm (character is 1.7 m):', {k: round(v, 3) for k, v in w.items()})
