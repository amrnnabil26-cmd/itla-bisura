# Rigged character: "YOU" (teal hoodie, red streak)

One mesh, one armature, posed on bones. Head, hair, eye, hoodie-collar and colour values come from the
saved 2D cast (`rig.py`); everything below the chest is new, because the 2D reference stops there.

| File | What it is |
|---|---|
| `character.blend` | Rig, corrective keys, 120-frame action `IdleWaveTurn`, camera, render settings |
| `character.glb` | Same rig and animation, outline baked as a skinned hull, standard materials |
| `test_5s_dark.mp4` | 1080x1920, 24 fps, H.264 |
| `test_5s_transparent.webm` / `.mov` | Alpha versions, VP9 / ProRes 4444 (H.264 cannot store transparency) |
| `frames/alpha` | The 120 rendered PNGs; `frames/dark` and the `.mov` are rebuilt by `render_all.sh` |
| `checks/` | Measured results and bend-test pictures |

## Weights fixed by hand

Automatic weights were run first, then measured. **Arms:** about 45% of each sleeve's vertices were partly
driven by the shoulder or hand bone, so the top of the tube would not have followed the upper arm; both were removed and
the elbow got an even 84-unit ramp between upper arm and forearm. **Hoodie:** 85% of its vertices were pulled by
bones that should not touch it, mostly the thighs at the hem; those were stripped, leaving hips, spine, chest and shoulders,
and the result smoothed. **Wrists:** automatic weights used the right bones, but the blend was moved so that it
finishes inside the cuff and the seam stays hidden at 90 degrees. **Legs and shoes:** foot weights were removed from the trousers,
the knee got an even ramp, and shoes were made fully rigid to the foot (they were up to 48% shin). Every vertex
has at most 4 influences, so the `.glb` deforms the same as the `.blend`.

## Corrective shape keys

`elbow_045/090/120` on each arm (driven by forearm X rotation) and `shoulder_lift.L/R` on the hoodie (driven by the
upper-arm swing angle). Weights alone lose 7.7% of arm volume at 90 degrees and 11.5% at 120, with the
inner elbow crossing itself; with the keys, volume stays within +1.7% from 0 to 120 degrees and nothing crosses.

## Rebuild

    pip install bpy numpy          # Blender as a Python module, tested with 5.3.1 on Python 3.13
    cd scripts
    python build.py                # .blend + .glb   (motion is in motion.py)
    python check.py                # -> checks/report.json
    python check_glb.py            # .glb against .blend
    bash render_all.sh             # frames + videos

For a new shot, edit `pose(t)` in `motion.py` or animate the rig in Blender. Never rebuild the character per shot.
Move the feet with `foot_ik.L/R`; bend the forearm on X only (limited to 0-125 degrees).
