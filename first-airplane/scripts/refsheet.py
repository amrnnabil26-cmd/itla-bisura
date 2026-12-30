"""Canonical reference sheet: side, front, three-quarter, top of the one machine every shot uses. refsheet.py OUT.png"""
import sys, os, tempfile; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *; from flyer import *
from PIL import Image, ImageDraw, ImageFont
import json; import numpy as np
s = reset(); H = flyer(); bpy.context.view_layer.update(); r = s.render; s.cycles.samples = 24; r.threads_mode = 'FIXED'; r.threads = 2
P = [o.matrix_world @ V(b) for o in s.objects if o.type == 'MESH' for b in o.bound_box]; lo = V([min(p[k] for p in P) for k in range(3)]); hi = V([max(p[k] for p in P) for k in range(3)]); c = (lo + hi) / 2; print('span %.3f length %.3f height %.3f' % tuple(hi - lo))
bg((.8, .82, .85), 1.); light('AREA', (6, 9, 14), tuple(c), 1400, 8., (1, 1, 1)); r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; s.view_settings.view_transform = 'Standard'; W, Hh = 1100, 700; r.resolution_x, r.resolution_y = W, Hh; r.resolution_percentage = 100; T = []; D = tempfile.mkdtemp()
for n, d, sc in (('Side', (-1, 0, 0), 8.6), ('Front', (0, 1, 0), 13.6), ('Three-quarter', (-.75, 1, .42), 13.6), ('Top', (0, 0, 1), 13.6)):
    cam = camera(tuple(c + V(d).normalized() * 40), tuple(c), 50); cam.data.type = 'ORTHO'; cam.data.ortho_scale = sc; cam.data.clip_end = 200; s.camera = cam; r.filepath = f'{D}/{n}.png'; bpy.ops.render.render(write_still=True); T.append(n)
F = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'facts.json'))); I = Image.new('RGB', (W * 2, Hh * 2 + 220), (214, 214, 210)); g = ImageDraw.Draw(I); f = ImageFont.load_default(34)
for k, n in enumerate(T): q = Image.open(f'{D}/{n}.png'); I.paste(q, (W * (k % 2), Hh * (k // 2)), q); g.text((W * (k % 2) + 30, Hh * (k // 2) + 24), n, fill=(40, 40, 40), font=f)
for k, (a, b) in enumerate((('Wingspan', 'wingspan'), ('Length', 'length'), ('Height', 'height'), ('Wing area', 'wing_area'), ('Gap', 'gap'), ('Propellers', 'propeller_diameter'))): g.text((40 + (k % 3) * 720, Hh * 2 + 40 + (k // 3) * 70), f"{a}: {F[b]['imperial']} ({F[b]['metric']})", fill=(20, 20, 20), font=f)
I.save(sys.argv[1])
