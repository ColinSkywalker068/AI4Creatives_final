# Shots 10-tail and 11: continue the opening's scene 10 past frame 44 (landing, slam, smell, hop-turn)
import bpy, math, random
from mathutils import Vector, Matrix, Euler
from lib import *

def fk_heads(rig):
    """Armature-space matrices of all bones from current basis channels (no constraints)."""
    M = {}
    for pb in rig.pose.bones:  # parents come first in pose.bones order
        b = pb.bone
        if b.parent: M[pb.name] = M[b.parent.name] @ (b.parent.matrix_local.inverted() @ b.matrix_local) @ pb.matrix_basis
        else: M[pb.name] = b.matrix_local @ pb.matrix_basis
    return M

def build(S_OUT):
    s = SRC; rig = RIG0
    act = rig.animation_data.action
    s.frame_end = 125
    # values at 44 for every channel
    base = {(fc.data_path, fc.array_index): fc.evaluate(44) for fc in act.fcurves}
    def b44(path, n=3): return tuple(base.get((path, i), 1.0 if 'scale' in path else 0.0) for i in range(n))
    for pb in rig.pose.bones:
        p = f'pose.bones["{pb.name}"]'
        pb.rotation_euler = b44(p + '.rotation_euler'); pb.scale = b44(p + '.scale')
        pb.location = b44(p + '.location')
    M = fk_heads(rig)
    ankL = M['Foot.L'].translation.copy(); ankR = M['Foot.R'].translation.copy()
    loc44 = Vector(b44('location')); rot44 = Vector(b44('rotation_euler')); sc44 = b44('scale')[0]
    vz = loc44.z - act.fcurves.find('location', index=2).evaluate(43)
    print('ANK44', ankL, ankR, 'loc44', loc44, rot44, sc44, 'vz', vz)
    k = sc44
    zL = -k * 1.37                        # sole on the meadow (z=0)
    F_LAND = 57
    yaw0 = rot44.z
    # landing stance in armature space (feet under hips, a touch wider)
    stL = Vector((-0.30, 0.95, 1.56)); stR = Vector((-0.20, -0.95, 1.56))
    # rest local values of bones we drive, blend from f44
    def bl(name, target_arm, w, kind='r'):
        pb = rig.pose.bones[name]
        b = Euler(b44(f'pose.bones["{name}"].rotation_euler'))
        t = arm_rot(pb, target_arm)
        return {'lr': tuple(lerp(tuple(b), tuple(t), w))}
    def scl(name, target, w):
        b = b44(f'pose.bones["{name}"].scale')
        t = target if isinstance(target, tuple) else (target,) * 3
        return tuple(lerp(b, t, w))

    def fall_z(f):
        if f >= F_LAND: return zL
        # cubic from loc44.z (slope vz) to zL with accelerating arrival
        T = F_LAND - 44; u = (f - 44) / T
        z0, z1 = loc44.z, zL
        m0 = vz * T; m1 = (z1 - z0) * 1.9
        h00 = 2*u**3 - 3*u**2 + 1; h10 = u**3 - 2*u**2 + u; h01 = -2*u**3 + 3*u**2; h11 = u**3 - u**2
        return h00*z0 + h10*m0 + h01*z1 + h11*m1

    HOP0, HOP1 = 106, 115
    yaw_house = math.atan2(17.0 - loc44.y, 7.5 - loc44.x)
    yaw1 = yaw0 + 1.05     # three-quarter turn toward the farmhouse

    def pose(f):
        P = {}
        t = f - F_LAND
        wfall = ss((f - 44) / 6.0)
        # ---- object
        z = fall_z(f)
        yaw = yaw0
        if f > HOP0:
            u = (f - HOP0) / (HOP1 - HOP0)
            z += 0.55 * k * math.sin(math.pi * clamp(u)) * (1 if u < 1 else 0)
            yaw = lerp(yaw0, yaw1, EASE['io'](clamp(u)))
        rx = lerp(rot44.x, 0.0, ss((f - 44) / 10)); ry = lerp(rot44.y, 0.0, ss((f - 44) / 10))
        P['__obj__'] = {'loc': (loc44.x, loc44.y, z), 'rot': (rx, ry, yaw), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        # ---- feet (IK, armature space)
        wst = ss((f - 46) / 9.0)
        fL = ankL.lerp(stL, wst); fR = ankR.lerp(stR, wst)
        if f > HOP0:
            u = clamp((f - HOP0) / (HOP1 - HOP0))
            tuck = math.sin(math.pi * u) * 0.9
            fL = fL + Vector((0.2 * tuck, 0, tuck)); fR = fR + Vector((0.2 * tuck, 0, tuck * 0.8))
        P['Foot IK.L'] = {'ik': tuple(fL)}; P['Foot IK.R'] = {'ik': tuple(fR)}
        # ---- squash on impact (Body drops, springs back), second small squash on hop landing
        sq = 0.0
        if t >= 0: sq += -0.85 * math.exp(-t / 5.0) * math.cos(t * 0.33)
        if f >= HOP1: tt = f - HOP1; sq += -0.55 * math.exp(-tt / 4.0) * math.cos(tt * 0.4)
        if HOP0 - 4 <= f < HOP0: sq += -0.5 * math.sin(math.pi * (f - HOP0 + 4) / 8)     # anticipation dip
        brace = -0.25 * ss((f - 50) / 7.0) * (1 if f < F_LAND else 0)
        P['Body'] = {'l': (0, 0, sq + brace)}
        # body pitch: lean forward on impact, ruffle wobble after
        wob = 0.10 * math.exp(-max(0, f - 78) / 8.0) * math.sin((f - 78) * 1.3) if f >= 78 else 0
        lean = 0.35 * math.exp(-max(0, t) / 6.0) if t >= 0 else 0.1 * wfall
        sniff = 0.0
        if f >= 88: sniff = 0.22 * ss((f - 88) / 10.0)
        P['Body'].update(bl('Body', (wob, lean + sniff * 0.6, 0.0), 1.0))
        # ---- neck chain: compress at impact, then stretch up & toward smell
        neck_sq = 0.75 + 0.25 * spring(max(0, t) / 30.0, 1.3, 5) if t >= 0 else 1.0
        reach = ss((f - 92) / 8.0) - 0.0
        follow = ss((f - 96) / 14.0)
        for i in range(1, 6):
            n = f'Neck Bend 0{i}'
            delay = i * 1.2
            ti = t - delay
            whip = 0.12 * math.exp(-max(0, ti) / 6) * math.sin(max(0, ti) * 0.6) if ti >= 0 else 0
            pitch = whip + 0.06 * reach - 0.03 * (i - 3) * reach
            twist = 0.10 * follow
            P[n] = bl(n, (0, pitch, twist), wfall)
            P[n]['s'] = scl(n, (1.0, neck_sq * (1 + 0.10 * reach), 1.0), wfall)
        P['Neck'] = bl('Neck', (0, -0.05 + 0.2 * reach * 0, 0.15 * follow), wfall)
        # head: eyes pop at impact, sniff tilt upward then look toward house
        head_pitch = -0.18 * reach + 0.08 * math.sin(f * 0.9) * (ss((f - 92) / 3) - ss((f - 104) / 3))
        P['Head'] = bl('Head', (0.0, head_pitch, 0.45 * follow), wfall)
        pop = 1.0 + 0.45 * math.exp(-max(0, t) / 7.0) * (1 if t >= 0 else 0) + 0.2 * (ss((f - 92) / 3) - ss((f - 110) / 6))
        P['Eye.L'] = {'s': pop}; P['Eye.R'] = {'s': pop}
        P['Jaw'] = bl('Jaw', (0, 0.0 + 0.5 * math.exp(-max(0, t) / 5) * (1 if t >= 0 else 0), 0), 1.0)
        P['Comb'] = bl('Comb', (0.0, 0.25 * math.exp(-max(0, t - 2) / 6) * math.sin(max(0, t - 2) * 0.8), 0), 1.0)
        # ---- arms: flail up on impact, then drop and swing; during hop flap
        for side, sgn in (('L', 1), ('R', -1)):
            up = 1.05 * math.exp(-max(0, t) / 9.0) if t >= 0 else 0.4 * wfall
            settle = ss((f - 70) / 16.0)
            flap = 0.5 * math.sin(math.pi * clamp((f - HOP0) / (HOP1 - HOP0))) if f > HOP0 else 0
            rx_ = sgn * (0.55 * (1 - settle) + up * 0.7 + flap + 0.12)
            P[f'Wing.{side}'] = bl(f'Wing.{side}', (rx_, -0.25 * settle, sgn * 0.15 * settle), wfall)
            P[f'Wing.{side}']['s'] = scl(f'Wing.{side}', 1.0, wfall)
            P[f'Wing Tip.{side}'] = bl(f'Wing Tip.{side}', (sgn * (0.2 * up - 0.15 * settle), 0.35 * settle, 0), wfall)
            P[f'Wing Tip.{side}']['s'] = scl(f'Wing Tip.{side}', 1.0, wfall)
            P[f'Wing edge.{side}'] = bl(f'Wing edge.{side}', (0, 0.2 * settle, 0), wfall)
            P[f'Wing edge.{side}']['s'] = scl(f'Wing edge.{side}', 1.0, wfall)
            for c in (1, 2, 3):
                spread = 0.35 * math.exp(-max(0, t) / 6) if t >= 0 else 0
                P[f'Claw 0{c}.{side}'] = bl(f'Claw 0{c}.{side}', (sgn * spread * (c - 2) * 0.5, 0.2 * settle, 0), wfall)
        P['Tail Fan'] = bl('Tail Fan', (0, -0.35 * math.exp(-max(0, t) / 8) * (1 if t >= 0 else 0), 0.08 * math.sin(f * 0.5) * settle), wfall)
        for side in 'LR':
            P[f'Thigh.{side}'] = {'s': scl(f'Thigh.{side}', 1.0, wfall)}
            P[f'Shin.{side}'] = {'s': scl(f'Shin.{side}', 1.0, wfall)}
        return P

    Animator(rig).bake(45, 125, pose)
    plant_feet(s, rig, 57, 125)
    # IK on from 45 (props keyed in bake); make sure f44 and earlier stay FK
    rig['Leg IK L'] = 0.0; rig['Leg IK R'] = 0.0
    rig.keyframe_insert('["Leg IK L"]', frame=44); rig.keyframe_insert('["Leg IK R"]', frame=44)
    for fc in act.fcurves:
        if 'Leg IK' in fc.data_path or 'Foot IK' in fc.data_path:
            for kp in fc.keyframe_points:
                if kp.co[0] <= 45: kp.interpolation = 'CONSTANT'

    # speed lines: ride down with the rooster (lagging a little, so they trail above it), gone just before touchdown
    for o in s.objects:
        if o.name.startswith('Vertical falling speed line'):
            l0 = Vector(o.location)
            for f in range(45, F_LAND):
                o.location = l0 + Vector((0, 0, 0.8 * (fall_z(f) - loc44.z) + 0.05 * k * (f - 44)))
                o.keyframe_insert('location', frame=f)
            key_xf(o, 44, loc=tuple(l0))
            key_vis(o, None, F_LAND - 2)

    # ---------------- world-space contact points
    def world_of(arm, f):
        z = fall_z(f)
        Mo = Matrix.Translation((loc44.x, loc44.y, z)) @ Euler((0, 0, yaw0)).to_matrix().to_4x4() @ Matrix.Scale(k, 4)
        return Mo @ Vector(arm)
    pL = world_of(stL, F_LAND); pR = world_of(stR, F_LAND)
    pL.z = pR.z = 0.012
    mid = (pL + pR) / 2
    print('FEET', pL, pR)
    # contact shadow: grows and darkens as the rooster nears the ground, so the fall reads as a fall
    sh_m = paper_mat('SLAM • contact shadow', *tone('#06191b', 0.9, 1.0))
    shadow = prim('cyl', 'Rooster contact shadow', s.collection, loc=(mid.x, mid.y, 0.28), scale=(k * 1.9, k * 0.95, 0.002), mats=[sh_m], seg=40)
    shadow.rotation_euler = (0, 0, yaw0)
    for f in range(44, F_LAND + 1):
        h = clamp((fall_z(f) - zL) / max(1e-3, loc44.z - zL))
        sc = lerp(1.0, 0.35, h) * ss((f - 44) / 3.0)
        shadow.scale = (k * 1.9 * sc, k * 0.95 * sc, 0.002); shadow.keyframe_insert('scale', frame=f)
    key_xf(shadow, F_LAND + 8, scale=(k * 1.9 * 0.6, k * 0.95 * 0.6, 0.002))
    key_vis(shadow, 45)

    fx = coll(s, '11 • Slam FX')
    rnd = random.Random(11)
    # ink cracks radiating from each foot
    for ci, cen in enumerate((pL, pR)):
        for j in range(7):
            ang = j / 7 * 2 * math.pi + rnd.uniform(-0.3, 0.3) + ci
            L = rnd.uniform(1.4, 3.2)
            pts = [Vector((0, 0, 0))]
            d = Vector((math.cos(ang), math.sin(ang), 0))
            nrm = Vector((-d.y, d.x, 0))
            segs = 5
            for q in range(1, segs + 1):
                pts.append(d * (L * q / segs) + nrm * rnd.uniform(-0.22, 0.22))
            verts, faces = [], []
            for q, pnt in enumerate(pts):
                w = 0.13 * (1 - q / segs) + 0.012
                verts += [tuple(pnt + nrm * w), tuple(pnt - nrm * w)]
            for q in range(segs):
                a = 2 * q; faces.append((a, a + 1, a + 3, a + 2))
            o = mesh_obj(f'Crack {ci}.{j}', verts, faces, ['Print black'], fx, loc=tuple(cen + Vector((0, 0, 0.05))))
            d0 = F_LAND + rnd.randint(0, 2)
            key_xf(o, d0 - 1, scale=0.001); key_xf(o, d0 + 3, scale=1.0)
            for fc in o.animation_data.action.fcurves:
                fc.keyframe_points[-1].interpolation = 'LINEAR'
                fc.keyframe_points[0].interpolation = 'BEZIER'
            key_vis(o, d0)
    # flat expanding ink rings
    import bmesh
    for ri in range(3):
        bm = bmesh.new()
        R0, R1, nseg = 1.0, 0.95, 64
        vs = []
        for q in range(nseg):
            a = q / nseg * 2 * math.pi
            vs.append((bm.verts.new((R0 * math.cos(a), R0 * math.sin(a), 0)), bm.verts.new((R1 * math.cos(a), R1 * math.sin(a), 0))))
        for q in range(nseg):
            a0, b0 = vs[q]; a1, b1 = vs[(q + 1) % nseg]; bm.faces.new((a0, a1, b1, b0))
        me = D.meshes.new(f'Slam ring {ri}'); bm.to_mesh(me); bm.free()
        me.materials.append(D.materials['FIELD • Cap specks and impact marks'])
        o = D.objects.new(f'Slam ring {ri}', me); fx.objects.link(o)
        o.location = (mid.x, mid.y, 0.02 + ri * 0.002)
        f0 = F_LAND + ri * 3
        key_xf(o, f0, scale=(0.5, 0.5, 1)); key_xf(o, f0 + 14, scale=(4.5 + ri * 1.5, 4.5 + ri * 1.5, 1))
        key_vis(o, f0, f0 + 13)
    # dust puffs
    puffmat = paper_mat('SLAM • dust cloud', *tone('#f0dfb6', 0.78, 1.1))
    for j in range(14):
        ang = j / 16 * 2 * math.pi + rnd.uniform(-0.2, 0.2)
        cen = pL if j % 2 == 0 else pR
        o = cloud_obj(f'Dust puff {j}', fx, [puffmat], seed=j, lobes=4); o.location = tuple(cen)
        o.rotation_euler = (0, 0, ang)
        outline(o, 0.035)
        r = rnd.uniform(0.22, 0.38)
        d = Vector((math.cos(ang), math.sin(ang), 0))
        f0 = F_LAND + rnd.randint(0, 2)
        dist = rnd.uniform(0.9, 2.0)
        key_xf(o, f0, loc=tuple(cen + Vector((0, 0, 0.1))), scale=0.05)
        key_xf(o, f0 + 6, loc=tuple(cen + d * dist * 0.7 + Vector((0, 0, r * 0.5))), scale=(r * 1.2, r * 1.2, r * 1.0))
        key_xf(o, f0 + 18, loc=tuple(cen + d * dist + Vector((0, 0, r * 2.6))), scale=(r * 1.5, r * 1.5, r * 1.3))
        key_xf(o, f0 + 24, loc=tuple(cen + d * dist * 1.05 + Vector((0, 0, r * 3.6))), scale=0.01)
        key_vis(o, f0, f0 + 25)
        lin_ = o.animation_data.action.fcurves
        for fc in lin_:
            if fc.data_path in ('location', 'scale'):
                for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'EASE_OUT'

    # ---------------- smell trail from farmhouse door to the beak
    cu = D.curves.new('Smell trail', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.045; cu.bevel_resolution = 3; cu.resolution_u = 24
    sp = cu.splines.new('BEZIER')
    door = Vector((7.45, 16.8, 0.75)); beak = world_of(Vector((1.4, 0.0, 8.4)), 125)
    beak = Vector((loc44.x + 0.3, loc44.y - 0.6, zL + k * 8.6))
    npt = 7; sp.bezier_points.add(npt - 1)
    for q in range(npt):
        u = q / (npt - 1)
        p = door.lerp(beak, u) + Vector((0, 0, 1.6 * math.sin(math.pi * u))) + Vector((0.6 * math.sin(u * 9), 0, 0.5 * math.sin(u * 7 + 1)))
        bp = sp.bezier_points[q]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
        bp.radius = 0.5 + 0.9 * math.sin(math.pi * u) + 0.3
    so = D.objects.new('Smell trail', cu); fx.objects.link(so)
    cu.materials.append(paper_mat('SMELL • warm cream', *tone('#f3dfae', 0.75, 1.15)))
    cu.bevel_factor_start = 0.0; cu.bevel_factor_end = 0.0
    cu.keyframe_insert('bevel_factor_end', frame=80); cu.keyframe_insert('bevel_factor_start', frame=80)
    cu.bevel_factor_end = 1.0; cu.keyframe_insert('bevel_factor_end', frame=96)
    cu.bevel_factor_start = 0.0; cu.keyframe_insert('bevel_factor_start', frame=104)
    cu.bevel_factor_start = 1.0; cu.keyframe_insert('bevel_factor_start', frame=118)
    # little wavy motion
    so.location = (0, 0, 0)
    for f in range(80, 126, 4):
        so.location = (0.08 * math.sin(f * 0.5), 0, 0.1 * math.sin(f * 0.37)); so.keyframe_insert('location', frame=f)

    # ---------------- cameras
    cam10 = s.camera
    # continue original camera with impact shake
    loc_c = Vector(cam10.location); rot_c = Vector(cam10.rotation_euler)
    for f in range(45, 62):
        dx, dz = decay_shake(f, F_LAND, 0.35, dur=16, seed=1)
        cam10.location = (loc_c.x + dx, loc_c.y, loc_c.z + dz - 0.12 * ss((f - 44) / 14))
        cam10.rotation_euler = (rot_c.x, rot_c.y + dx * 0.02, rot_c.z)
        cam10.keyframe_insert('location', frame=f); cam10.keyframe_insert('rotation_euler', frame=f)
    cam11 = make_cam(s, '11 • Low slam camera', 4.5, fx)
    s.camera = cam10
    foot_tgt = Vector((mid.x, mid.y, 0.95))
    head_tgt = Vector((loc44.x - 0.2, loc44.y, zL + k * 6.8))
    def c11(f):
        t = f - 61
        w = EASE['io'](clamp((t - 14) / 30.0))
        tgt = foot_tgt.lerp(head_tgt, w)
        tgt.x += 1.2 * ss((t - 40) / 24.0)
        eye = tgt + Vector((0.0, -5.5, lerp(1.25, 1.0, w)))
        eye.x += lerp(-0.8, 0.6, w)
        dx, dz = decay_shake(f, F_LAND, 0.22, dur=20, seed=3)
        dx2, dz2 = decay_shake(f, 117, 0.08, dur=10, seed=5)
        eye = eye + Vector((dx + dx2, 0, dz + dz2)); tgt = tgt + Vector((dx + dx2, 0, dz + dz2))
        osc = lerp(5.4, 9.2, w) + 0.6 * ss((t - 44) / 20)
        return tuple(eye), look_rot(eye, tgt, roll=0.03 * math.sin(t * 0.08) + (dx * 0.05)), osc
    bake_cam(cam11, 60, 125, c11)
    for m in list(s.timeline_markers):
        if m.frame >= 45: s.timeline_markers.remove(m)
    mk = s.timeline_markers.new('11 • cut', frame=62); mk.camera = cam11
    mk0 = s.timeline_markers.new('10 • tail', frame=1); mk0.camera = cam10
    s.render.image_settings.file_format = 'PNG'
    s.render.filepath = S_OUT + '/A/'
    return s
