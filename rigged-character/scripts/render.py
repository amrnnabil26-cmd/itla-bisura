"""python render.py START END [STEP] [PERCENT] [OUTDIR]  - renders the .blend's own frames with alpha"""
import bpy, sys, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=os.path.join(R, 'character.blend')); s = bpy.context.scene
if len(a) > 3: s.render.resolution_percentage = int(a[3])
out = a[4] if len(a) > 4 else os.path.join(R, 'frames', 'alpha'); os.makedirs(out, exist_ok=True)
for f in range(int(a[0]), int(a[1]) + 1, int(a[2]) if len(a) > 2 else 1):
    s.frame_set(f); s.render.filepath = os.path.join(out, f'f_{f:04d}.png'); bpy.ops.render.render(write_still=True)
