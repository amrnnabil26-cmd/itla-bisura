"""5 s at 24 fps. Every channel is a function of time, keyed on pose bones only.
Rotations everywhere, translation only on hips and the foot controls; never scale."""
import math
from mathutils import Vector, Matrix, Quaternion
import bpy
sm = lambda x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(max(0., min(1., x)))
seg = lambda t, a, b: sm((t - a) / (b - a))
rad = math.radians
YAW0 = -30.                                   # starts three-quarter, ends facing camera
BLINKS = (17 / 24, 89 / 24)
def up_down(t, a, b, c, d): return seg(t, a, b) * (1 - seg(t, c, d))
def blink(t):
    for b in BLINKS:
        x = (t - b) * 24                      # close 2 frames, hold 1, open 3
        if -.01 <= x <= 6: return x / 2 if x < 2 else 1. if x <= 3 else 1 - (x - 3) / 3
    return 0.
def pose(t):
    p = {}; br = math.sin(t * math.tau / 2.5); sw = math.sin(t * 1.9 + .4); s2 = math.sin(t * 3.3 + 1.1)
    shift = math.sin((t - .35) * math.tau / 5)                    # one slow weight shift
    body = 1 - seg(t, 3.50, 4.45); head = 1 - seg(t, 3.30, 4.05); chest = 1 - seg(t, 3.42, 4.28)
    # wave phases: elbow first, upper arm 2-3 frames later, shoulder last
    e = up_down(t, 1.22, 1.72, 3.12, 3.72); u = up_down(t, 1.32, 1.92, 3.18, 3.85); sh = up_down(t, 1.44, 2.04, 3.26, 3.95)
    osc = math.sin((t - 1.95) * math.tau / .56) * up_down(t, 1.88, 2.05, 2.98, 3.12)          # two full turns of the wrist
    lag = math.sin((t - 1.95 + .06) * math.tau / .56) * up_down(t, 1.85, 2.02, 2.98, 3.15)     # forearm runs ahead of the hand
    p['hips'] = dict(yaw=YAW0 * body, roll=1.6 * shift, x=5.5 * shift, z=-2.2 - .6 * abs(shift))
    p['spine'] = dict(yaw=YAW0 * (chest - body) * .5, roll=-1.5 * shift + .7 * sw - 1.8 * u, pitch=.5 * s2)
    p['chest'] = dict(yaw=YAW0 * (chest - body) * .5, roll=-.9 * shift + .5 * s2 - 1.4 * u, pitch=-1.3 * br)
    look = 1 - seg(t, 3.30, 3.9)
    p['neck'] = dict(yaw=YAW0 * (head - chest) * .4 + 5 * u * look, pitch=.5 * br, roll=.4 * sw)
    p['head'] = dict(yaw=YAW0 * (head - chest) * .6 + 7 * u * look, pitch=.5 * br + 1.2 * s2 * .5, roll=1.0 * sw + .8 * shift + 3.5 * up_down(t, 1.7, 2.2, 3.1, 3.6))
    p['shoulder.L'] = dict(roll=-(1.0 * br + 9 * sh)); p['shoulder.R'] = dict(roll=1.0 * br)
    p['wave'] = (e, u, osc, lag); p['sway'] = (sw, s2, br, shift)
    p['gaze'] = (8 * seg(t, 1.05, 1.2) * (1 - seg(t, 3.35, 4.0)), 1.5 * s2)
    p['lid'] = blink(t)
    p['feet'] = [(YAW0 * (1 - seg(t, a, a + .42)), 13 * math.sin(math.pi * max(0, min(1, (t - a) / .42))) ** 2) for a in (3.56, 3.98)]
    return p
def animate(arm, ARM, S, LID, frames=range(1, 121)):
    B = arm.pose.bones; R0 = {b.name: b.bone.matrix_local.to_3x3() for b in B}; prev = {}
    def setq(n, q):
        if n in prev and prev[n].dot(q) < 0: q = -q
        prev[n] = q.copy(); B[n].rotation_quaternion = q
    def world(n, yaw=0, pitch=0, roll=0):         # angles about the character's up / right / forward axes
        W = Matrix.Rotation(rad(yaw), 3, 'Z') @ Matrix.Rotation(rad(pitch), 3, 'X') @ Matrix.Rotation(rad(roll), 3, 'Y'); setq(n, (R0[n].inverted() @ W @ R0[n]).to_quaternion())
    def frame(Y, Z): X = Y.cross(Z).normalized(); Y = Y.normalized(); return Matrix((X, Y, X.cross(Y))).transposed()
    used = [n for n in R0 if n not in ('root',) and not n.startswith(('shin', 'thigh')) and n not in ('foot.L', 'foot.R')]
    for f in frames:
        t = (f - 1) / 24; p = pose(t); h = p['hips']
        for n in ('hips', 'spine', 'chest', 'neck', 'head', 'shoulder.L', 'shoulder.R'): world(n, **{k: v for k, v in p[n].items() if k in ('yaw', 'pitch', 'roll')})
        B['hips'].location = R0['hips'].inverted() @ (Vector((h['x'], 0, h['z'])) * S)
        e, u, osc, lag = p['wave']; sw, s2, br, shift = p['sway']
        for s, g in ((1, '.L'), (-1, '.R')):
            w = u if s > 0 else 0; el = e if s > 0 else 0
            a = rad(17 + 1.2 * sw * s); fw = rad(2 + 1.5 * s2)
            Y0 = Vector((s * math.sin(a), -math.sin(fw), -math.cos(a))); Q0 = frame(Y0, Vector((0, -1, 0)))
            up = rad(20 + 3 * lag); Y1 = Vector((s * math.cos(up), -.16, math.sin(up))); Q1 = frame(Y1, Vector((s * .05, -.10, 1)))
            q = Q0.to_quaternion().slerp(Q1.to_quaternion(), w); setq('upper_arm' + g, (R0['upper_arm' + g].inverted() @ q.to_matrix()).to_quaternion())
            B['forearm' + g].rotation_euler = (rad(16 + 1.5 * s2 + (33 + 11 * lag) * el), 0, 0)
            hx = (6 + 1.5 * sw) * (1 - el) + 24 * osc + (-9 * el if s > 0 else 0); setq('hand' + g, Quaternion((1, 0, 0), rad(hx)) @ Quaternion((0, 1, 0), rad((14 * osc + 34 * (1 - el)) * s)))
            gx, gy = p['gaze']; setq('eye' + g, (R0['eye' + g].inverted() @ (Matrix.Rotation(rad(gx), 3, 'Z') @ Matrix.Rotation(rad(gy), 3, 'X')) @ R0['eye' + g]).to_quaternion())
            B['lid_up' + g].rotation_euler = (rad(-LID[s][0] * p['lid']), 0, 0); B['lid_low' + g].rotation_euler = (rad(LID[s][1] * p['lid']), 0, 0)
            yaw, lift = p['feet'][0 if s > 0 else 1]; n = 'foot_ik' + g; W = Matrix.Rotation(rad(yaw + 7 * s), 3, 'Z'); H = B[n].bone.matrix_local.translation
            tgt = Matrix.Rotation(rad(yaw), 3, 'Z') @ H + Vector((0, 0, lift * S)); B[n].location = R0[n].inverted() @ (tgt - H); setq(n, (R0[n].inverted() @ W @ R0[n]).to_quaternion())
        for n in used:
            b = B[n]; b.keyframe_insert('rotation_euler' if b.rotation_mode == 'XYZ' else 'rotation_quaternion', frame=f, group=n)
            if n == 'hips' or n.startswith('foot_ik'): b.keyframe_insert('location', frame=f, group=n)
    if arm.animation_data and arm.animation_data.action: arm.animation_data.action.name = 'IdleWaveTurn'
