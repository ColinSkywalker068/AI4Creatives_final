# Shots 12 (strut past the farmhouse) and 13 (grab knob, push door, poke head in)
import bpy, math, random, bmesh
from mathutils import Vector, Matrix, Euler, Quaternion
from lib import *

def door_frame():
    d = D.objects['Dark front door']
    me = d.data
    big = max(me.polygons, key=lambda p: p.area)
    n = (d.matrix_world.to_3x3() @ big.normal).normalized()
    if n.y > 0: n = -n
    bb = [d.matrix_world @ Vector(c) for c in d.bound_box]
    c = sum(bb, Vector()) / 8
    zmin = min(v.z for v in bb); zmax = max(v.z for v in bb)
    return c, n, zmin, zmax

def farm_copy(scene, name, K, target_door=(0, 0)):
    """Copy farmhouse + cypresses, rotate to face -Y, scale K about door foot, move door to target."""
    c, n, zmin, zmax = door_frame()
    yaw = math.atan2(-1, 0) - math.atan2(n.y, n.x)       # rotate normal onto -Y
    foot = Vector((c.x, c.y, 0.0))
    M = (Matrix.Translation((target_door[0], target_door[1], 0)) @ Matrix.Scale(K, 4) @
         Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation(-foot))
    dest = coll(scene, name)
    objs = copy_objects(D.collections['03 • Farmhouse and trees'].all_objects, dest, xform=lambda mw: M @ mw, suffix=' ' + name)
    info = dict(door_c=M @ c, door_z=(zmin * K, zmax * K), door_w=0.525 * K, M=M, yaw=yaw)
    yard = prim('plane', name + ' yard ground', dest, loc=(target_door[0], target_door[1] + 10.0, -0.002), scale=(90.0, 28.0, 1.0),
                mats=['FIELD • Teal meadow'])
    objs[yard.name] = yard
    return dest, objs, info

def make_door(dest, dc, z0, z1, W, tag, hinge_y=None):
    """Blue-green plank door leaf hinged on its left edge, covering the painted doorway."""
    plank = D.materials.get('DOOR • blue-green planks') or paper_mat('DOOR • blue-green planks', *tone('#2f6f6a', 0.55, 1.05))
    hinge = D.objects.new(f'{tag} door hinge', None); dest.objects.link(hinge)
    hinge.location = (dc.x - W / 2, dc.y - 0.38 if hinge_y is None else hinge_y, z0)
    leaf = prim('cube', f'{tag} door leaf', dest, loc=(W / 2, 0.06, (z1 - z0) / 2), scale=(W * 0.98, 0.1, (z1 - z0) * 0.99), mats=[plank])
    leaf.parent = hinge; outline(leaf, 0.03)
    for i in range(3):
        sl = prim('cube', f'{tag} door batten {i}', dest, loc=(W / 2, -0.005, (z1 - z0) * (0.18 + i * 0.32)), scale=(W * 0.9, 0.04, 0.09), mats=['FIELD • Carbon blue ink'])
        sl.parent = hinge
    knob = prim('sphere', f'{tag} knob', dest, loc=(W * 0.85, -0.08, (z1 - z0) * 0.5), scale=(0.11,) * 3, mats=['Ochre 1'], u=12, v=8)
    knob.parent = hinge; outline(knob, 0.02)
    return hinge

def cut_doorway(house, cx, W, z_top):
    """Cut a real rectangular opening (x = cx +- W/2, up to z_top) out of the house's front wall."""
    import bmesh
    mw = house.matrix_world.copy(); inv = mw.inverted(); nm = mw.to_3x3().transposed()
    bm = bmesh.new(); bm.from_mesh(house.data)
    for co, no in (((cx - W / 2, 0, 0), (1, 0, 0)), ((cx + W / 2, 0, 0), (1, 0, 0)), ((0, 0, z_top), (0, 0, 1))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=inv @ Vector(co), plane_no=(nm @ Vector(no)).normalized())
    kill = []; wall_y = None; z0 = 1e9
    for f in bm.faces:
        c = mw @ f.calc_center_median(); n = (mw.to_3x3() @ f.normal).normalized()
        if n.y < -0.8:
            wall_y = c.y
            if abs(c.x - cx) < W / 2 and c.z < z_top:
                kill.append(f); z0 = min(z0, min((mw @ v.co).z for v in f.verts))
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(house.data); bm.free()
    print('DOORWAY cut', len(kill), 'wall y', wall_y, 'z0', z0)
    return wall_y, z0, z_top


def build_peek_room(dest, cx, wy, fz):
    """Small warm kitchen glimpsed through the doorway (matches the shot 14-16 kitchen)."""
    from shots_c import gingham_mat, glow_mat, make_roast, steam
    wood = paper_mat('INTERIOR • waxed wood', hex2lin('#5a2e14'), tuple(c * 1.1 for c in hex2lin('#a8622c')))
    floor = paper_mat('INTERIOR • terracotta floor', hex2lin('#7d2e17'), tuple(c * 1.1 for c in hex2lin('#c9653a')))
    warm = tint_mat('FIELD • Farmhouse plaster', 'INTERIOR • lamplit plaster', (1.12, 0.9, 0.62))
    dim = tint_mat('FIELD • Farmhouse plaster', 'INTERIOR • plaster in shade', (0.62, 0.42, 0.3))
    green = 'Village wall green' if 'Village wall green' in D.materials else 'FIELD • Dark teal meadow'
    x0, x1, y0, y1, zc = cx - 3.4, cx + 3.4, wy + 0.02, wy + 5.0, fz + 3.0
    def box(nm, a, b, c, d, e, f, mats, ol=0.0):
        o = prim('cube', '13 room ' + nm, dest, loc=((a + b) / 2, (c + d) / 2, (e + f) / 2), scale=(b - a, d - c, f - e), mats=mats)
        if ol: outline(o, ol)
        return o
    box('floor', x0, x1, y0, y1, fz - 0.05, fz, [floor])
    for i in range(-5, 6):
        box(f'seam x{i}', cx + i * 0.66 - 0.01, cx + i * 0.66 + 0.01, y0, y1, fz, fz + 0.004, ['Print black'])
    for j in range(1, 8):
        box(f'seam y{j}', x0, x1, y0 + j * 0.66 - 0.012, y0 + j * 0.66 + 0.012, fz, fz + 0.004, ['Print black'])
    box('back wall', x0, x1, y1, y1 + 0.1, fz, zc, [warm])
    box('back wainscot', x0, x1, y1 - 0.03, y1, fz, fz + 1.0, [green]); box('back rail', x0, x1, y1 - 0.06, y1, fz + 1.0, fz + 1.06, [wood])
    box('left wall', x0 - 0.1, x0, y0, y1, fz, zc, [dim])
    box('right wall', x1, x1 + 0.1, y0, y1, fz, zc, [warm])
    box('ceiling', x0, x1, y0, y1, zc, zc + 0.1, [dim])
    # door frame (jambs + lintel) proud of the outside wall, so the opening reads as a real doorway
    fw = 0.12
    box('jamb L', cx - 0.6 - fw, cx - 0.6, wy - 0.08, wy + 0.25, fz - 0.05, fz + 1.86 + fw, [wood], 0.015)
    box('jamb R', cx + 0.6, cx + 0.6 + fw, wy - 0.08, wy + 0.25, fz - 0.05, fz + 1.86 + fw, [wood], 0.015)
    box('lintel', cx - 0.6 - fw, cx + 0.6 + fw, wy - 0.08, wy + 0.25, fz + 1.86, fz + 1.86 + fw, [wood], 0.015)
    box('reveal L', cx - 0.6, cx - 0.58, wy, wy + 0.25, fz, fz + 1.86, [dim])
    box('reveal R', cx + 0.58, cx + 0.6, wy, wy + 0.25, fz, fz + 1.86, [dim])
    box('threshold', cx - 0.6, cx + 0.6, wy - 0.12, wy + 0.25, fz - 0.06, fz + 0.02, [wood], 0.01)
    # shelf + jars on the back wall
    jar = paper_mat('INTERIOR • jar glaze', hex2lin('#1f4f55'), tuple(c * 1.1 for c in hex2lin('#4f9a92')))
    box('shelf', cx - 2.4, cx - 0.6, y1 - 0.28, y1, fz + 1.95, fz + 2.0, [wood], 0.012)
    for j, (x, h, r) in enumerate(((-2.2, 0.32, 0.12), (-1.85, 0.24, 0.1), (-1.5, 0.38, 0.13), (-1.1, 0.26, 0.11))):
        o = prim('cyl', f'13 room jar {j}', dest, loc=(cx + x, y1 - 0.15, fz + 2.0 + h / 2), scale=(r, r, h), mats=[[jar, 'Ochre 1', 'Comb 1', jar][j]], seg=16)
        outline(o, 0.01)
    # table with gingham cloth and a steaming roast
    TX, TY, TZ = cx - 0.9, wy + 2.6, fz + 0.72
    gm = gingham_mat()
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f'leg {sx}{sy}', TX + sx * 0.8 - 0.05, TX + sx * 0.8 + 0.05, TY + sy * 0.45 - 0.05, TY + sy * 0.45 + 0.05, fz, TZ - 0.05, [wood], 0.01)
    box('cloth top', TX - 1.0, TX + 1.0, TY - 0.6, TY + 0.6, TZ - 0.04, TZ, [gm], 0.012)
    box('cloth skirt', TX - 1.0, TX + 1.0, TY - 0.62, TY - 0.6, TZ - 0.28, TZ, [gm], 0.01)
    make_roast(dest, '13 peek roast', (TX + 0.15, TY - 0.05, TZ), yaw=math.radians(-35), k=0.42)
    steam(dest, '13 peek steam', (TX + 0.15, TY - 0.05, TZ + 0.25), n=3, seed=4, height=0.9, period=30)
    # pendant lamp + light cone over the table
    shade = paper_mat('INTERIOR • mustard enamel', hex2lin('#9c6a12'), tuple(c * 1.1 for c in hex2lin('#e2b13c')))
    o = prim('cyl', '13 room lamp cord', dest, loc=(TX, TY, (zc + fz + 2.25) / 2), scale=(0.012, 0.012, zc - fz - 2.25), mats=['Print black'], seg=8)
    o = prim('cyl', '13 room lamp shade', dest, loc=(TX, TY, fz + 2.1), scale=(0.42, 0.42, 0.26), mats=[shade], seg=24, r2=0.08); outline(o, 0.015)
    import bmesh
    me = D.meshes.new('13 room lamp cone'); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=1.05, radius2=0.38, depth=1.9); bm.to_mesh(me); bm.free()
    me.materials.append(glow_mat('INTERIOR • lamp light cone', '#ffd36b', 0.11))
    cone = D.objects.new('13 room lamp cone', me); dest.objects.link(cone); cone.location = (TX, TY, fz + 1.0)
    pool = prim('cyl', '13 room light pool', dest, loc=(TX, TY, fz + 0.006), scale=(1.1, 0.7, 0.002), mats=[glow_mat('INTERIOR • lamp pool', '#ffe08a', 0.16)], seg=32)
    return dest


def base_pose_strut(f, phase, amp=1.0):
    """upper-body strut overlay: returns dict of bone specs"""
    P = {}
    s1 = math.sin(phase); s2 = math.sin(2 * phase)
    P['Body'] = {'r': (0.05 * s1 * amp, -0.18 + 0.04 * s2 * amp, 0.10 * s1 * amp), 'l': (0, 0, -0.5 - 0.16 * math.cos(2 * phase) * amp)}
    for i in range(1, 6):
        d = phase - i * 0.35
        P[f'Neck Bend 0{i}'] = {'r': (0, 0.07 * math.sin(2 * d) * amp, 0.02 * math.sin(d) * amp)}
    P['Neck'] = {'r': (0, 0.10 + 0.08 * math.sin(2 * phase - 0.4) * amp, 0)}
    P['Head'] = {'r': (0, -0.12 - 0.12 * math.sin(2 * phase - 1.6) * amp, 0)}
    for side, sg in (('L', 1), ('R', -1)):
        sw = -sg * s1 * amp
        P[f'Wing.{side}'] = {'r': (sg * 0.55, 0.15, 0.55 * sw + sg * 0.1)}
        P[f'Wing Tip.{side}'] = {'r': (0, 0.55 + 0.2 * sw, sg * 0.25)}
        P[f'Wing edge.{side}'] = {'r': (0, 0.2, 0)}
    P['Tail Fan'] = {'r': (0.12 * s1 * amp, -0.1, 0)}
    P['Comb'] = {'r': (0.08 * math.sin(2 * phase - 2.2) * amp, 0, 0)}
    return P

def build12(OUT):
    s = new_scene('12 • Strut past the door', 69)
    for n in ['02 • Meadow, fields and fence', '04 • Hills and sky']: link_coll(s, n)
    K = 2.3
    fh, objs, info = farm_copy(s, '12 farmhouse', K, target_door=(0, 18.0))
    dc = info['door_c']
    make_door(fh, dc, info['door_z'][0], info['door_z'][1], info['door_w'], '12')
    rig, kids, rc = dup_rig(s, '12 rooster')
    k = 0.42
    ry = dc.y - 3.2
    rootz = -1.36 * k
    X = Tr((1, -1.6), (36, 3.0, 'o'), (44, 3.0), (58, 0.35, 'io'), (67, 0.2), (69, 0.17))
    def root(f): return (X(f), ry)
    YAW = Tr((1, 0.0), (58, 0.0), (66, 0.9, 'io'))
    # steps on the music beat (8.57 frames) during strut; frozen mid-stride; then 3 quick back steps
    steps = []
    side = 'R'; f = -2.0
    while f + 7 <= 36:
        steps.append((side, f, f + 6.5, None, 0.78)); side = 'L' if side == 'R' else 'R'; f += 8.57
    steps.append(('L', 33.5, 36.5, None, 0.95))       # freeze foot lands at 36.5
    steps.append(('R', 44, 48.5, None, -0.4 * k * 2.6))
    steps.append(('L', 48, 52.5, None, -0.4 * k * 2.6))
    steps.append(('R', 52, 56.5, None, -0.2 * k * 2.6))
    steps.append(('L', 59, 63, None, 0.0))
    G = Gait(k, root, YAW, steps, f0=-6, lat=0.95, h=1.6)
    def pose(f):
        strut = 1.0 - ss((f - 33) / 4.0)
        phase = (f + 2.0) / 17.14 * 2 * math.pi
        P = base_pose_strut(f, phase, strut)
        # freeze take: lean back, eyes pop, head whips back toward the door
        take = ss((f - 36) / 3.0) - ss((f - 58) / 6.0)
        back = ss((f - 44) / 3.0) * (1 - ss((f - 57) / 4.0))
        turn = ss((f - 57) / 8.0)
        P['Body']['r'] = tuple(lerp(P['Body']['r'], (0.0, -0.32 + 0.15 * turn, 0.3 * turn), max(take, turn)))
        P['Body']['l'] = (0, 0, lerp(P['Body']['l'][2], -0.5 + 0.1 * math.sin(f * 1.4) * back, max(take, back)))
        P['Head']['r'] = tuple(lerp(P['Head']['r'], (0.0, 0.1, 1.2 * (1 - turn) + 0.3 * turn), take))
        P['Neck']['r'] = tuple(lerp(P['Neck']['r'], (0.0, -0.15 + 0.4 * turn, 0.3 * take), max(take, turn)))
        for i in range(1, 6):
            P[f'Neck Bend 0{i}']['r'] = tuple(lerp(P[f'Neck Bend 0{i}']['r'], (0, -0.04 + 0.05 * turn, 0.08 * take), take))
        pop = 1.0 + 0.55 * (ss((f - 36) / 2.0) - ss((f - 46) / 5.0)) + 0.25 * turn
        P['Eye.L'] = {'s': pop}; P['Eye.R'] = {'s': pop}
        P['Jaw'] = {'r': (0, 0.35 * take, 0)}
        for side_, sg in (('L', 1), ('R', -1)):
            w = P[f'Wing.{side_}']['r']
            P[f'Wing.{side_}']['r'] = tuple(lerp(w, (sg * 1.0, -0.3, sg * 0.5), take * 0.9))
        P['Tail Fan']['r'] = tuple(lerp(P['Tail Fan']['r'], (0, -0.5, 0), take))
        for sd in 'LR':
            a, u = G.ik(sd, f, rootz)
            if 36.5 <= f < 44 and sd == 'R':   # frozen foot stays up
                a = (a[0], a[1], a[2] + 0.0)
            P[f'Foot IK.{sd}'] = {'ik': a, 'r': (0, 0.9 * math.sin(math.pi * u), 0)}
        for sd in 'LR':
            P[f'Thigh.{sd}'] = {'s': (1.0, 1.12, 1.0)}; P[f'Shin.{sd}'] = {'s': (1.0, 1.12, 1.0)}
        x, y = root(f)
        P['__obj__'] = {'loc': (x, y, rootz), 'rot': (0, 0, YAW(f)), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        return P
    Animator(rig).bake(1, 69, pose)
    plant_feet(s, rig, 1, 69)
    cam = make_cam(s, '12 cam', 9.0)
    CX = Tr((1, -1.4), (36, 2.2, 'o'), (44, 2.3), (60, 0.6, 'io'), (67, 0.5), (69, 0.48))
    def cf(f):
        dx, dz = decay_shake(f, 36, 0.06, dur=8, seed=2)
        x = CX(f)
        eye = Vector((x + dx, ry - 22, 2.4 + dz)); tgt = Vector((x + dx, ry + 2, 1.9 + dz))
        return tuple(eye), look_rot(eye, tgt), 8.6 - 0.8 * ss((f - 50) / 17.0)
    bake_cam(cam, 1, 69, cf)
    s.render.filepath = OUT + '/B12/'
    return s, info

def build13(OUT):
    s = new_scene('13 • Knob, push, peek', 41)
    for n in ['02 • Meadow, fields and fence', '04 • Hills and sky']: link_coll(s, n)
    K = 2.3
    fh, objs, info = farm_copy(s, '13 farmhouse', K, target_door=(0, 18.0))
    dc = info['door_c']; z0, z1 = info['door_z']; W = info['door_w']
    house = objs['Cream gabled farmhouse']; house.data = house.data.copy()
    door_old = objs['Dark front door']; door_old.hide_render = True; door_old.hide_viewport = True
    WALL_Y, DZ0, DZ1 = cut_doorway(house, dc.x, W, 2.41)
    interior = build_peek_room(fh, dc.x, WALL_Y, DZ0)
    # door leaf hinged on the left edge, swinging inward into the room
    hinge = make_door(fh, dc, z0, z1, W, '13', hinge_y=WALL_Y - 0.1)
    HA = Tr((1, 0.0), (15, 0.0), (17, 0.06, 'i'), (26, 1.55, 'o3'), (41, 1.72))
    for f in range(1, 42):
        hinge.rotation_euler = (0, 0, HA(f)); hinge.keyframe_insert('rotation_euler', frame=f)
    linearize(hinge)
    # warm light spilling out onto the yard as the door opens
    from shots_c import glow_mat
    me = D.meshes.new('13 light spill')
    me.from_pydata([(-W / 2, 0, 0), (W / 2, 0, 0), (W / 2 + 0.9, -2.6, 0), (-W / 2 + 0.2, -2.6, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(glow_mat('INTERIOR • door light spill', '#ffb44a', 0.55))
    spill = D.objects.new('13 light spill', me); fh.objects.link(spill); spill.location = (dc.x, WALL_Y - 0.02, 0.02)
    key_xf(spill, 16, scale=(1, 0.001, 1)); key_xf(spill, 27, scale=(1, 1, 1))
    # rooster facing the door
    rig, kids, rc = dup_rig(s, '13 rooster')
    k = 0.42; rootz = -1.36 * k
    RX = dc.x + 0.2; RY = dc.y - 1.75
    knob_w = Vector((dc.x - W / 2 + W * 0.85, dc.y - 0.12, z0 + (z1 - z0) * 0.5))
    Mrig = Matrix.Translation((RX, RY, rootz)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Scale(k, 4)
    knob_a = Mrig.inverted() @ knob_w
    sh = rig.pose.bones['Wing.R'].bone.head_local
    rest_dir = (rig.pose.bones['Wing.R'].bone.tail_local - sh).normalized()
    to_knob = (knob_a - sh)
    q_reach = rest_dir.rotation_difference(to_knob.normalized()).to_euler('XYZ')
    reach_len = to_knob.length
    arm_len = 1.078 + 0.989 + 0.437 + 0.38
    stretch = reach_len / arm_len
    print('KNOB arm', knob_a, 'stretch', stretch)
    HR = [0.0] * 50; HD = [0.0] * 50          # solved: hand retract (stops ON the door), head duck (clears the lintel)
    def pose(f):
        hr = HR[f]; hd = HD[f]
        P = base_pose_strut(f, 0.0, 0.0)
        sneak = ss((f - 18) / 8.0)
        P['Wing.L'] = {'r': (lerp(0.35, 0.15, sneak), lerp(0.2, -0.55, sneak), lerp(0.1, -0.2, sneak))}
        P['Wing Tip.L'] = {'r': (0, lerp(0.6, 0.9, sneak), 0.15)}
        reach = ss((f - 2) / 9.0) * (1 - ss((f - 24) / 8.0))
        push = ss((f - 14) / 6.0)
        peek = ss((f - 22) / 12.0)
        P['Body'] = {'r': (0, -0.1 + 0.25 * peek + 0.15 * hd, 0), 'l': (0.15 * peek, 0, -0.3 - 0.12 * peek - 1.6 * hd)}
        P['Wing.R'] = {'r': tuple(lerp((-0.2, -0.45, 0.15), tuple(q_reach), reach)), 's': (1, lerp(1.0, stretch * 1.02, reach) * (1 - 0.3 * hr), 1)}
        P['Wing Tip.R'] = {'r': tuple(lerp((0, 0.55, -0.25), (0, 0.0, 0.0), reach)), 's': (1, lerp(1.0, stretch * 1.02 + 0.35 * push * reach, reach) * (1 - 0.45 * hr), 1)}
        P['Wing edge.R'] = {'r': (0, 0.25 * (1 - reach) + 0.3 * push * reach, 0)}
        for c in (1, 2, 3):
            grip = ss((f - 9) / 3.0) * reach
            P[f'Claw 0{c}.R'] = {'r': (0, 1.1 * grip, 0)}
            P[f'Claw tip 0{c}.R'] = {'r': (0, 0.9 * grip, 0)}
        # head: sneaky lean, eyes narrow-curious, then neck stretches through the doorway
        for i in range(1, 6):
            P[f'Neck Bend 0{i}'] = {'r': (0, 0.05 + 0.11 * peek, 0.02 * math.sin(f * 0.3 + i) * (1 - peek)), 's': (1, 1 + 0.18 * peek, 1)}
        P['Neck'] = {'r': (0, 0.12 + 0.48 * peek, 0)}
        P['Head'] = {'r': (0, -0.1 - 1.25 * peek - 0.35 * hd, 0.15 * math.sin(f * 0.25) * (1 - peek) + 0.12 * math.sin(f * 0.35) * peek)}
        pop = 1.0 + 0.2 * ss((f - 16) / 4.0)
        P['Eye.L'] = {'s': pop}; P['Eye.R'] = {'s': pop}
        for sd in 'LR':
            a = (-0.35, (0.95 if sd == 'L' else -0.95), 1.56)
            P[f'Foot IK.{sd}'] = {'ik': a}
            P[f'Thigh.{sd}'] = {'s': (1.0, 1.12, 1.0)}; P[f'Shin.{sd}'] = {'s': (1.0, 1.12, 1.0)}
        heel = 0.25 * peek
        P['Foot IK.L']['ik'] = (-0.35, 0.95, 1.56 + heel); P['Foot IK.R']['ik'] = (-0.35, -0.95, 1.56 + heel)
        P['__obj__'] = {'loc': (RX, RY, rootz), 'rot': (0, 0, math.pi / 2), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        return P
    Animator(rig).bake(1, 41, pose)
    # ---- contact solve against box colliders (door leaf follows its swing; frame + lintel are static)
    side = lambda f, dg: Vector((RX, RY, 1.0))
    ch = [c for c in rig.children if c.type == 'MESH']
    hand = [c for c in ch if ('claw' in c.name.lower()) and '.R ' in c.name]
    head = [c for c in ch if any(k in c.name.lower() for k in ('comb', 'beak', 'mouth', 'eye white', 'pupil', 'wattle', 'tongue', 'eyelid'))]
    cols = lambda *ns: [BoxCollider(D.objects[n]) for n in ns if n in D.objects]
    def pose_h(f, p): HR[f] = p; return pose(f)
    def pose_d(f, p): HD[f] = p; return pose(f)
    solve_scalar(s, rig, 2, 26, pose_h, hand, cols('13 door leaf', '13 room jamb R', '13 room jamb L'), side, tag='13 hand/door')
    solve_scalar(s, rig, 20, 41, pose_d, head, cols('13 room lintel', '13 room jamb R', '13 room jamb L'), side, tag='13 head/lintel')
    cam = make_cam(s, '13 cam', 6.5)
    def cf(f):
        tgt = Vector((dc.x - 0.15, dc.y - 1.0, 2.1 - 0.2 * ss((f - 20) / 15)))
        ang = math.radians(lerp(34, 30, ss(f / 20)) - 20 * ss((f - 22) / 14))
        eye = tgt + Vector((math.sin(ang) * 20, -math.cos(ang) * 20, 3.0))
        return tuple(eye), look_rot(eye, tgt), 7.0 - 0.3 * ss((f - 5) / 36)
    bake_cam(cam, 1, 41, cf)
    s.render.filepath = OUT + '/B13/'
    return s, info
