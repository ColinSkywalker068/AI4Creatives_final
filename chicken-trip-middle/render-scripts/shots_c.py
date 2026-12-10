# Interior: shots 14 (steps in), 15 (over-the-shoulder, freeze, !!), 16 (roast close-up, steam, push)
import bpy, math, random
from mathutils import Vector, Matrix, Euler
from lib import *
from shots_b import base_pose_strut

def gingham_mat():
    if 'INTERIOR • gingham' in D.materials: return D.materials['INTERIOR • gingham']
    m = D.materials['Feather 0'].copy(); m.name = 'INTERIOR • gingham'
    nt = m.node_tree; N = nt.nodes; L = nt.links
    ramp = [n for n in N if n.type == 'VALTORGB'][0]
    mixg = [n for n in N if n.type == 'MIX_RGB'][0]
    tc = [n for n in N if n.type == 'TEX_COORD'][0]
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    def stripe(sock, freq):
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = freq
        fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'
        lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.5
        L.new(sock, mul.inputs[0]); L.new(mul.outputs[0], fr.inputs[0]); L.new(fr.outputs[0], lt.inputs[0])
        return lt.outputs[0]
    a = stripe(sep.outputs['X'], 3.2); b = stripe(sep.outputs['Y'], 3.2); c = stripe(sep.outputs['Z'], 3.2)
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'; L.new(a, add.inputs[0]); L.new(b, add.inputs[1])
    add2 = N.new('ShaderNodeMath'); add2.operation = 'ADD'; L.new(add.outputs[0], add2.inputs[0]); L.new(c, add2.inputs[1])
    mn = N.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; mn.inputs[1].default_value = 2.0; L.new(add2.outputs[0], mn.inputs[0])
    half = N.new('ShaderNodeMath'); half.operation = 'MULTIPLY'; half.inputs[1].default_value = 0.5; L.new(mn.outputs[0], half.inputs[0])
    g = N.new('ShaderNodeValToRGB'); cr = g.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (*hex2lin('#f1e2c0'), 1)
    e = cr.elements.new(0.45); e.color = (*hex2lin('#de7d6a'), 1)
    cr.elements[-1].position = 0.9; cr.elements[-1].color = (*hex2lin('#b5261c'), 1)
    L.new(half.outputs[0], g.inputs['Fac'])
    # paper grain: multiply with grain ramp from original noise
    mul = N.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
    ramp.color_ramp.elements[0].color = (0.78, 0.78, 0.78, 1); ramp.color_ramp.elements[-1].color = (1.05, 1.05, 1.05, 1)
    L.new(g.outputs['Color'], mul.inputs['Color1']); L.new(ramp.outputs['Color'], mul.inputs['Color2'])
    em = [n for n in N if n.type == 'EMISSION'][0]; L.new(mul.outputs['Color'], em.inputs['Color'])
    return m

def glow_mat(name, hexc, alpha=0.35):
    if name in D.materials: return D.materials[name]
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = alpha
    em.inputs['Color'].default_value = (*hex2lin(hexc), 1)
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'
    return m

def make_roast(dest, name, loc, yaw=0.0, k=1.0):
    root = D.objects.new(name, None); dest.objects.link(root); root.location = loc; root.rotation_euler = (0, 0, yaw); root.scale = (k,) * 3
    roast = paper_mat('ROAST • glazed skin', hex2lin('#6b2a0c'), tuple(c * 1.15 for c in hex2lin('#e39a3f')))
    gold = paper_mat('ROAST • glaze light', hex2lin('#c9772c'), tuple(c * 1.1 for c in hex2lin('#f6c66b')))
    bone = paper_mat('ROAST • bone and frill', hex2lin('#cdbb93'), tuple(c * 1.1 for c in hex2lin('#fbf2da')))
    plate = paper_mat('ROAST • plate', hex2lin('#9fb2ae'), tuple(c * 1.08 for c in hex2lin('#eef0e4')))
    herb = 'Banana leaf mid green' if 'Banana leaf mid green' in D.materials else 'FIELD • Cypress green'
    parts = []
    def P(kind, nm, l, r, sc, mats, ol=0.025, **kw):
        o = prim(kind, f'{name} {nm}', dest, loc=l, rot=r, scale=sc, mats=mats, smooth=True, **kw)
        o.parent = root
        if ol: outline(o, ol)
        parts.append(o); return o
    P('cyl', 'plate', (0, 0, 0.03), (0, 0, 0), (0.78, 0.78, 0.06), [plate], 0.02, seg=40)
    P('cyl', 'plate well', (0, 0, 0.062), (0, 0, 0), (0.55, 0.55, 0.01), [D.materials['Feather 1']], 0.0, seg=40)
    P('sphere', 'body', (0, 0, 0.33), (0, 0.12, 0), (0.56, 0.44, 0.32), [roast])
    P('sphere', 'breast L', (0.12, 0.15, 0.52), (0, 0.2, 0.3), (0.3, 0.17, 0.11), [gold], 0.0)
    P('sphere', 'breast R', (0.12, -0.15, 0.52), (0, 0.2, -0.3), (0.3, 0.17, 0.11), [gold], 0.0)
    for sg in (1, -1):
        P('sphere', f'drum {sg}', (0.36, 0.33 * sg, 0.36), (0, -0.55, 0.35 * sg), (0.32, 0.17, 0.17), [roast])
        P('cyl', f'bone {sg}', (0.66, 0.42 * sg, 0.56), (0, math.radians(55), 0.35 * sg), (0.045, 0.045, 0.28), [bone], 0.012)
        P('cyl', f'frill {sg}', (0.75, 0.46 * sg, 0.63), (0, math.radians(55), 0.35 * sg), (0.08, 0.08, 0.1), [bone], 0.012, r2=0.7)
        P('sphere', f'wing {sg}', (-0.12, 0.42 * sg, 0.3), (0.3 * sg, 0, 0), (0.25, 0.1, 0.14), [roast])
        for j in range(3):
            a = (j - 1) * 0.5 + (math.pi if sg < 0 else 0) + 2.2
            P('sphere', f'herb {sg}{j}', (0.62 * math.cos(a), 0.62 * math.sin(a), 0.09), (0, 0, a), (0.16, 0.07, 0.03), [herb], 0.012, u=10, v=6)
    for j, (x, y) in enumerate(((0.0, 0.05), (-0.18, -0.12), (0.25, -0.05))):
        P('sphere', f'glint {j}', (x, y, 0.64 - 0.05 * j), (0, 0, 0.4 * j), (0.07, 0.035, 0.01), ['Eggshell highlight'], 0.0, u=10, v=6)
    return root, parts

def steam(dest, name, base, n=4, seed=0, height=2.2, period=34, offset=0):
    rnd = random.Random(seed)
    mat = paper_mat('STEAM • cream wisp', *tone('#f4e6c2', 0.85, 1.12))
    objs = []
    for i in range(n):
        cu = D.curves.new(f'{name} {i}', 'CURVE'); cu.dimensions = '3D'
        cu.bevel_depth = 0.024; cu.bevel_resolution = 2; cu.resolution_u = 20
        sp = cu.splines.new('BEZIER'); npt = 6; sp.bezier_points.add(npt - 1)
        ph = rnd.uniform(0, 6); amp = rnd.uniform(0.12, 0.22)
        for q in range(npt):
            u = q / (npt - 1)
            p = Vector((amp * math.sin(u * 7 + ph), 0.05 * math.cos(u * 5 + ph), u * height))
            bp = sp.bezier_points[q]; bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
            bp.radius = 0.6 + 0.8 * math.sin(math.pi * u)
        o = D.objects.new(f'{name} {i}', cu); dest.objects.link(o)
        o.location = Vector(base) + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.15, 0.15), 0))
        cu.materials.append(mat)
        st = offset + i * period / n
        f = st - period
        while f < 140:
            cu.bevel_factor_start = 0; cu.bevel_factor_end = 0
            cu.keyframe_insert('bevel_factor_start', frame=f); cu.keyframe_insert('bevel_factor_end', frame=f)
            cu.bevel_factor_end = 1; cu.keyframe_insert('bevel_factor_end', frame=f + period * 0.55)
            cu.bevel_factor_start = 1; cu.keyframe_insert('bevel_factor_start', frame=f + period)
            f += period
        for q in range(0, 140, 6):
            o.rotation_euler = (0, 0.12 * math.sin(q * 0.11 + ph), 0); o.keyframe_insert('rotation_euler', frame=q)
        objs.append(o)
    return objs

ROOM = {}
def build_room():
    if ROOM: return ROOM
    dest = D.collections.new('Interior • farmhouse kitchen')
    plaster = 'FIELD • Farmhouse plaster'
    green = 'Village wall green' if 'Village wall green' in D.materials else 'FIELD • Dark teal meadow'
    wood = paper_mat('INTERIOR • waxed wood', hex2lin('#5a2e14'), tuple(c * 1.1 for c in hex2lin('#a8622c')))
    floor = paper_mat('INTERIOR • terracotta floor', hex2lin('#7d2e17'), tuple(c * 1.1 for c in hex2lin('#c9653a')))
    gx0, gx1, gz = -7.6, -4.9, 3.9       # doorway gap in back wall
    WY = 6.0
    def box(nm, x0, x1, y0, y1, z0, z1, mats, ol=0.0):
        o = prim('cube', nm, dest, loc=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), scale=(x1 - x0, y1 - y0, z1 - z0), mats=mats)
        if ol: outline(o, ol)
        return o
    box('floor', -14, 14, -8, WY, -0.2, 0.0, [floor])
    for i in range(-9, 10):
        box(f'floor seam x{i}', i * 1.5 - 0.02, i * 1.5 + 0.02, -8, WY, 0.0, 0.01, ['Print black'])
    for j in range(0, 10):
        y = WY - 0.75 - j * 1.5
        box(f'floor seam y{j}', -14, 14, y - 0.03, y + 0.03, 0.0, 0.01, ['Print black'])
    box('back wall L', -14, gx0, WY, WY + 0.4, 0, 11, [plaster])
    box('back wall R', gx1, 14, WY, WY + 0.4, 0, 11, [plaster])
    box('back wall lintel', gx0, gx1, WY, WY + 0.4, gz, 11, [plaster])
    box('side wall', 9.6, 10.0, -8, WY + 0.4, 0, 11, [plaster])
    box('side wainscot', 9.55, 9.6, -8, WY, 0, 2.3, [green]); box('side rail', 9.5, 9.6, -8, WY, 2.3, 2.42, [wood])
    cal = paper_mat('INTERIOR • calendar', *tone('#efe3c4', 0.8, 1.08))
    box('side calendar', 9.5, 9.55, -0.2, 1.2, 3.4, 5.2, [cal], 0.02); box('side calendar head', 9.48, 9.5, -0.2, 1.2, 4.75, 5.2, ['Comb 1'])
    box('side pan', 9.45, 9.55, 2.6, 3.6, 4.0, 4.9, ['Print black'], 0.0)
    box('wainscot L', -14, gx0, WY - 0.05, WY, 0, 2.3, [green]); box('wainscot R', gx1, 14, WY - 0.05, WY, 0, 2.3, [green])
    box('rail L', -14, gx0, WY - 0.1, WY, 2.3, 2.42, [wood]); box('rail R', gx1, 14, WY - 0.1, WY, 2.3, 2.42, [wood])
    box('door frame L', gx0 - 0.25, gx0, WY - 0.12, WY + 0.4, 0, gz + 0.25, [wood], 0.02)
    box('door frame R', gx1, gx1 + 0.25, WY - 0.12, WY + 0.4, 0, gz + 0.25, [wood], 0.02)
    box('door frame top', gx0 - 0.25, gx1 + 0.25, WY - 0.12, WY + 0.4, gz, gz + 0.25, [wood], 0.02)
    # outside through the doorway
    box('outside meadow', -12, 0, 11.5, 11.6, -2, 1.6, ['FIELD • Teal meadow'])
    box('outside straw', -12, 0, 11.3, 11.4, 1.2, 1.45, ['FIELD • Ochre grasses'])
    sky = 'FIELD • Teal sky / halftone' if 'FIELD • Teal sky / halftone' in D.materials else 'Ultramarine sky'
    box('outside sky', -12, 0, 12, 12.1, 1.4, 9, [sky])
    spill = glow_mat('INTERIOR • daylight spill', '#f6e7b8', 0.4)
    me = D.meshes.new('daylight spill'); me.from_pydata([(gx0, WY - 0.01, 0.015), (gx1, WY - 0.01, 0.015), (gx1 + 1.4, 1.5, 0.015), (gx0 + 0.6, 1.5, 0.015)], [], [(0, 1, 2, 3)])
    me.materials.append(spill); o = D.objects.new('daylight spill', me); dest.objects.link(o)
    # window right
    box('window sky', 4.4, 7.4, WY - 0.06, WY - 0.03, 3.2, 5.6, [sky])
    box('window hills', 4.4, 7.4, WY - 0.07, WY - 0.06, 3.2, 3.9, ['FIELD • Teal meadow'])
    for nm, a in (('wf L', (4.25, 4.4, 3.05, 5.75)), ('wf R', (7.4, 7.55, 3.05, 5.75)), ('wf B', (4.25, 7.55, 3.05, 3.2)), ('wf T', (4.25, 7.55, 5.6, 5.75)), ('wf M', (5.85, 5.95, 3.2, 5.6))):
        box('window ' + nm, a[0], a[1], WY - 0.14, WY - 0.05, a[2], a[3], [wood])
    sh = 'Shutter' if 'Shutter' in D.materials else green
    box('shutter L', 3.0, 4.15, WY - 0.12, WY - 0.06, 3.05, 5.75, [sh], 0.02)
    box('shutter R', 7.65, 8.8, WY - 0.12, WY - 0.06, 3.05, 5.75, [sh], 0.02)
    # shelf + jars + wall plates
    box('shelf', -3.2, 0.4, WY - 0.6, WY - 0.05, 4.4, 4.52, [wood], 0.02)
    jar = paper_mat('INTERIOR • jar glaze', hex2lin('#1f4f55'), tuple(c * 1.1 for c in hex2lin('#4f9a92')))
    for j, (x, h, r) in enumerate(((-2.7, 0.7, 0.28), (-2.05, 0.5, 0.22), (-1.4, 0.85, 0.3), (-0.6, 0.55, 0.26))):
        m = [jar, 'Ochre 1', 'Comb 1', jar][j]
        o = prim('cyl', f'jar {j}', dest, loc=(x, WY - 0.33, 4.52 + h / 2), scale=(r, r, h), mats=[m], seg=20); outline(o, 0.02)
    dish = paper_mat('INTERIOR • wall dish', hex2lin('#c3cbbd'), tuple(c * 1.08 for c in hex2lin('#f3efe0')))
    for j, x in enumerate((-2.4, -0.6)):
        o = prim('cyl', f'wall plate {j}', dest, loc=(x, WY - 0.05, 6.3), rot=(math.pi / 2, 0, 0), scale=(0.55, 0.55, 0.06), mats=[dish], seg=32); outline(o, 0.02)
        o = prim('cyl', f'wall plate band {j}', dest, loc=(x, WY - 0.09, 6.3), rot=(math.pi / 2, 0, 0), scale=(0.36, 0.36, 0.02), mats=[jar if j else 'Comb 1'], seg=32)
    # table with gingham cloth
    TX, TY, TZ = 2.2, 1.6, 1.55
    gm = gingham_mat()
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f'table leg {sx}{sy}', TX + sx * 2.1 - 0.1, TX + sx * 2.1 + 0.1, TY + sy * 1.0 - 0.1, TY + sy * 1.0 + 0.1, 0, TZ - 0.1, [wood], 0.02)
    box('table top', TX - 2.4, TX + 2.4, TY - 1.3, TY + 1.3, TZ - 0.12, TZ, [wood], 0.02)
    box('cloth top', TX - 2.5, TX + 2.5, TY - 1.4, TY + 1.4, TZ, TZ + 0.04, [gm], 0.025)
    box('cloth skirt front', TX - 2.5, TX + 2.5, TY - 1.42, TY - 1.38, TZ - 0.55, TZ + 0.04, [gm], 0.02)
    box('cloth skirt L', TX - 2.52, TX - 2.48, TY - 1.4, TY + 1.4, TZ - 0.55, TZ + 0.04, [gm], 0.02)
    box('cloth skirt R', TX + 2.48, TX + 2.52, TY - 1.4, TY + 1.4, TZ - 0.55, TZ + 0.04, [gm], 0.02)
    # chair
    box('chair seat', TX + 3.0, TX + 4.0, TY - 0.4, TY + 0.6, 0.95, 1.07, [wood], 0.02)
    for sx in (0, 1):
        for sy in (0, 1):
            box(f'chair leg {sx}{sy}', TX + 3.05 + sx * 0.8, TX + 3.15 + sx * 0.8, TY - 0.35 + sy * 0.85, TY - 0.25 + sy * 0.85, 0, 0.95, [wood], 0.015)
    box('chair back', TX + 3.85, TX + 3.97, TY - 0.4, TY + 0.6, 1.07, 2.5, [wood], 0.02)
    # roasts
    r1, _ = make_roast(dest, 'Roast A', (TX - 1.1, TY - 0.2, TZ + 0.04), yaw=math.radians(-28), k=1.0)
    r2, _ = make_roast(dest, 'Roast B', (TX + 1.15, TY + 0.15, TZ + 0.04), yaw=math.radians(-60), k=1.0)
    st1 = steam(dest, 'Steam A', (TX - 1.1, TY - 0.2, TZ + 0.6), n=3, seed=1, height=2.0, period=36)
    st2 = steam(dest, 'Steam B', (TX + 1.15, TY + 0.15, TZ + 0.6), n=3, seed=2, height=2.0, period=40, offset=9)
    # pendant lamp (pivot at ceiling)
    shade = paper_mat('INTERIOR • mustard enamel', hex2lin('#9c6a12'), tuple(c * 1.1 for c in hex2lin('#e2b13c')))
    piv = D.objects.new('Lamp pivot', None); dest.objects.link(piv); piv.location = (TX, TY, 11.0)
    cord = prim('cyl', 'lamp cord', dest, loc=(0, 0, -3.0), scale=(0.025, 0.025, 6.0), mats=['Print black'], seg=8); cord.parent = piv
    sh_ = prim('cyl', 'lamp shade', dest, loc=(0, 0, -6.15), scale=(0.95, 0.95, 0.6), mats=[shade], seg=32, r2=0.18); sh_.parent = piv; outline(sh_, 0.03)
    bulb = prim('sphere', 'lamp bulb', dest, loc=(0, 0, -6.5), scale=(0.2, 0.2, 0.2), mats=[paper_mat('INTERIOR • bulb', *tone('#fff1b0', 1.0, 1.4))]); bulb.parent = piv
    cone_m = glow_mat('INTERIOR • lamp light cone', '#ffd36b', 0.11)
    me = D.meshes.new('lamp cone')
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=2.6, radius2=0.9, depth=4.5); bm.to_mesh(me); bm.free()
    me.materials.append(cone_m)
    cone = D.objects.new('lamp light cone', me); dest.objects.link(cone); cone.parent = piv; cone.location = (0, 0, -6.45 - 2.25)
    pool = prim('cyl', 'lamp light pool', dest, loc=(0, 0, -11.0 + TZ + 0.05), scale=(2.2, 1.25, 0.005), mats=[glow_mat('INTERIOR • lamp pool', '#ffe08a', 0.16)], seg=40)
    pool.parent = piv
    for f in range(-40, 200, 3):
        piv.rotation_euler = (0.035 * math.sin(f * 0.09), 0.05 * math.sin(f * 0.07 + 1.0), 0)
        piv.keyframe_insert('rotation_euler', frame=f)
    ROOM.update(dest=dest, T=(TX, TY, TZ), door=(gx0, gx1, WY), r1=r1, r2=r2)
    return ROOM

def interior_scene(name, n):
    s = new_scene(name, n)
    R = build_room(); s.collection.children.link(R['dest'])
    return s, R

def vignette(scr, dest, tag, keys, hexc='#090c12', r0=0.55, r1=1.4):
    """Screen-space soft vignette; strength keyed on value node 'AMT'."""
    m = D.materials.new(f'FX • {tag} vignette'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*hex2lin(hexc), 1)
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    tc = N.new('ShaderNodeTexCoord')
    sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    mul2 = N.new('ShaderNodeVectorMath'); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = (2.0, 2.0, 0.0)
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    L.new(tc.outputs['Generated'], sub.inputs[0]); L.new(sub.outputs['Vector'], mul2.inputs[0]); L.new(mul2.outputs['Vector'], ln.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = r0; mr.inputs['From Max'].default_value = r1
    mr.interpolation_type = 'SMOOTHSTEP'
    amt = N.new('ShaderNodeValue'); amt.name = 'AMT'
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.use_clamp = True
    L.new(ln.outputs['Value'], mr.inputs['Value']); L.new(mr.outputs['Result'], mul.inputs[0]); L.new(amt.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], mx.inputs['Fac']); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'
    for f, v in keys:
        amt.outputs[0].default_value = v; amt.outputs[0].keyframe_insert('default_value', frame=f)
    pl = prim('plane', f'{tag} vignette', dest, loc=(0, 0, 0.0005), scale=(1.06, 0.6, 1), mats=[m]); pl.parent = scr
    return pl


def wall_depth(s, cam, f, near, fallback):
    """Distance along the view axis to the first surface farther than `near` (the back wall)."""
    bpy.context.window.scene = s; s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    mw = cam.matrix_world; o = mw.translation.copy(); d = (mw.to_quaternion() @ Vector((0, 0, -1))).normalized()
    p = o.copy(); best = None
    for _ in range(12):
        hit, loc, nrm, idx, ob, _m = s.ray_cast(dg, p, d, distance=200)
        if not hit: break
        dist = (loc - o).dot(d)
        if dist > near: best = dist; break
        p = loc + d * 0.02
    return best if best else fallback


def ray_backdrop(s, cam, dest, tag, F, N, depth, center, n=26, cols=('#7d1216', '#2a070c'), spin=0.004):
    """Crimson/dark radial burst that wipes open behind the subject at frame F (camera-locked, at `depth`)."""
    lay = screen_layer(s, cam, 1, N, depth=depth)
    mats = [paper_mat(f'FX • drama {i}', *tone(cols[i], 0.8, 1.1)) for i in range(2)]
    piv = D.objects.new(f'{tag} drama pivot', None); dest.objects.link(piv); piv.parent = lay
    for i in range(n):
        a0 = 2 * math.pi * i / n; a1 = 2 * math.pi * (i + 1) / n
        w = mesh_obj(f'{tag} drama ray {i}', [(0, 0, 0), (1.6 * math.cos(a0), 1.6 * math.sin(a0), 0), (1.6 * math.cos(a1), 1.6 * math.sin(a1), 0)],
                     [(0, 1, 2)], [mats[i % 2]], dest)
        w.parent = piv
    for f in range(F - 1, N + 1):
        u = EASE['back'](clamp((f - F + 1) / 4.0))
        piv.location = (center[0], center[1], 0); piv.scale = (max(0.001, u),) * 3
        piv.rotation_euler = (0, 0, spin * (f - F))
        piv.keyframe_insert('location', frame=f); piv.keyframe_insert('scale', frame=f); piv.keyframe_insert('rotation_euler', frame=f)
    for o in [piv] + list(piv.children): key_vis(o, F)
    return piv


def gloom_lines(scr, dest, tag, F, N, n=18, seed=0):
    """Manga 'gloom' lines dropping from the top of frame."""
    rnd = random.Random(seed); ink = D.materials['Print black']
    for i in range(n):
        x = -0.5 + (i + rnd.uniform(0.15, 0.85)) / n; L_ = rnd.uniform(0.08, 0.24); w = rnd.uniform(0.004, 0.009)
        o = mesh_obj(f'{tag} gloom {i}', [(-w, 0, 0), (w, 0, 0), (0, -L_, 0)], [(0, 1, 2)], [ink], dest); o.parent = scr
        f0 = F + rnd.randint(0, 4)
        for f in range(f0, N + 1):
            u = EASE['o'](clamp((f - f0) / 5.0))
            o.location = (x + 0.002 * math.sin(f * 0.7 + i), 0.29 + 0.2 * (1 - u), 0.003); o.keyframe_insert('location', frame=f)
        key_vis(o, f0)


def spot_cone(dest, tag, keys):
    """Scene-local brighter copy of the lamp cone (the shared room cone stays untouched)."""
    src = D.objects['lamp light cone']
    c = src.copy(); dest.objects.link(c); c.parent = src.parent; c.matrix_parent_inverse = src.matrix_parent_inverse.copy()
    m = glow_mat(f'INTERIOR • {tag} spot', '#ffe7a0', 0.0); c.data = src.data.copy(); c.data.materials.clear(); c.data.materials.append(m)
    c.scale = (0.98, 0.98, 1.0)
    mix = [n for n in m.node_tree.nodes if n.type == 'MIX_SHADER'][0]
    for f, v in keys:
        mix.inputs['Fac'].default_value = v; mix.inputs['Fac'].keyframe_insert('default_value', frame=f)
    return c


def build14(OUT):
    s, R = interior_scene('14 • Steps inside', 40)
    gx0, gx1, WY = R['door']; TX, TY, TZ = R['T']
    rig, kids, rc = dup_rig(s, '14 rooster')
    k = 0.42; rootz = -1.36 * k
    A = Vector(((gx0 + gx1) / 2, WY + 2.2)); Bp = Vector((-3.6, 2.4))
    PX = Tr((1, A.x), (24, Bp.x, 'o'), (40, Bp.x + 0.1))
    PY = Tr((1, A.y), (24, Bp.y, 'o'), (40, Bp.y))
    OFF = {}
    def root(f):
        o = OFF.get(f, Vector((0, 0, 0))); return (PX(f) + o.x, PY(f) + o.y)
    walk_yaw = math.atan2(Bp.y - A.y, Bp.x - A.x)
    YAW = Tr((1, walk_yaw), (22, walk_yaw), (34, 0.25, 'io'), (40, 0.2))
    steps = [('R', -1, 4, None, 0.75), ('L', 4.5, 10, None, 0.75), ('R', 10.5, 16, None, 0.7), ('L', 16.5, 22, None, 0.55),
             ('R', 22.5, 27, None, 0.2), ('L', 29, 34, None, 0.1)]
    G = Gait(k, root, YAW, steps, f0=-6, lat=0.95, h=1.4)
    def pose(f):
        duck = 1 - ss((f - 10) / 10.0)
        ph = (f + 1) / 11.0 * 2 * math.pi
        P = base_pose_strut(f, ph, 0.7 * (1 - ss((f - 22) / 8)))
        P['Body']['r'] = tuple(lerp(P['Body']['r'], (0, 0.35, 0), duck))
        P['Neck'] = {'r': (0, lerp(0.1, 0.4, duck), 0)}
        sniff = ss((f - 28) / 5.0)
        P['Head']['r'] = (0.0, lerp(P['Head']['r'][1], -0.6, duck) - 0.25 * sniff + 0.06 * math.sin(f * 0.77) * sniff + 0.5 * duck, 0.35 * ss((f - 29) / 4.0))
        P['Eye.L'] = {'s': 1.0 + 0.15 * sniff}; P['Eye.R'] = {'s': 1.0 + 0.15 * sniff}
        for sd in 'LR':
            a, u = G.ik(sd, f, rootz)
            P[f'Foot IK.{sd}'] = {'ik': a, 'r': (0, 0.8 * math.sin(math.pi * u), 0)}
            P[f'Thigh.{sd}'] = {'s': (1.0, 1.12, 1.0)}; P[f'Shin.{sd}'] = {'s': (1.0, 1.12, 1.0)}
        x, y = root(f)
        P['__obj__'] = {'loc': (x, y, rootz), 'rot': (0, 0, YAW(f)), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        return P
    Animator(rig).bake(1, 40, pose)
    # ---- walk through the doorway without clipping the frame/walls: SDF push-out of the root, then plant the feet
    cols = [BoxCollider(o) for o in R['dest'].all_objects if o.type == 'MESH'
            and any(o.name.startswith(k) for k in ('door frame', 'back wall', 'wainscot', 'side wall', 'skirting'))]
    def pose_off(f, v): OFF[f] = v; return pose(f)
    solve_offset(s, rig, 1, 30, pose_off, [c for c in rig.children if c.type == 'MESH'], cols,
                 lambda f, dg: Vector((PX(f), PY(f), 1.0)), tag='14 doorway')
    plant_feet(s, rig, 1, 40)
    cam = make_cam(s, '14 cam', 15.0)
    def cf(f):
        push = ss((f - 18) / 22.0)
        tgt = Vector((-0.2 + 0.4 * ss(f / 40) + 1.6 * push, 2.0, 3.4 - 0.3 * push)); eye = tgt + Vector((0, -30, 4.2))
        return tuple(eye), look_rot(eye, tgt), 15.6 - 0.8 * ss(f / 40) - 2.6 * push
    bake_cam(cam, 1, 40, cf)
    fx = coll(s, '14 fx')
    scr = screen_layer(s, cam, 1, 40)
    vignette(scr, fx, '14', [(1, 0.0), (17, 0.0), (22, 1.0), (40, 1.0)], hexc='#05070b', r0=0.4, r1=1.2)
    spot_cone(fx, '14', [(1, 0.0), (17, 0.0), (19, 0.28), (22, 0.2), (40, 0.22)])
    def head14(f):
        bpy.context.window.scene = s; s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg)
        return screen_pt(s, cam, r.matrix_world @ r.pose.bones['Head'].tail, f)
    q = bang_text(fx, '14 ?', '?'); q.parent = scr
    for f in range(28, 41):
        c = head14(f); sc = 0.075 * EASE['back2'](clamp((f - 28) / 4.0))
        q.location = (c.x + 0.03, c.y + 0.07 + 0.004 * math.sin(f * 0.9), 0.004); q.scale = (sc,) * 3
        q.rotation_euler = (0, 0, 0.15 * math.sin(f * 0.6))
        q.keyframe_insert('location', frame=f); q.keyframe_insert('scale', frame=f); q.keyframe_insert('rotation_euler', frame=f)
    key_vis(q, 28)
    s.render.filepath = OUT + '/C14/'
    return s

def bang_text(dest, name, txt='!!'):
    cu = D.curves.new(name, 'FONT'); cu.body = txt; cu.extrude = 0.04; cu.align_x = 'CENTER'; cu.size = 1.0
    cu.materials.append(D.materials['Comb 1'])
    o = D.objects.new(name, cu); dest.objects.link(o)
    # outline: a fatter black copy behind
    cu2 = cu.copy(); cu2.materials.clear(); cu2.materials.append(D.materials['Print black']); cu2.offset = 0.06; cu2.extrude = 0.02
    o2 = D.objects.new(name + ' ink', cu2); dest.objects.link(o2); o2.parent = o; o2.location = (0, 0, -0.05)
    return o

# ---------------------------------------------------------------- screen-space FX (normalized frame coords)
ASPECT = 9 / 16


def screen_layer(s, cam, f0, f1, depth=1.0):
    """Empty parented to the ortho camera, scaled each frame by ortho_scale, so children live in normalized
    frame coordinates: x in [-0.5, 0.5], y in [-0.28, 0.28], z = 0 at `depth` in front of the lens."""
    e = D.objects.new(cam.name + ' screen', None); s.collection.objects.link(e); e.parent = cam
    bpy.context.window.scene = s
    for f in range(f0, f1 + 1):
        s.frame_set(f); o = cam.data.ortho_scale
        e.location = (0, 0, -depth); e.scale = (o, o, o)
        e.keyframe_insert('location', frame=f); e.keyframe_insert('scale', frame=f)
    linearize(e)
    return e


def screen_pt(s, cam, p, f):
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.window.scene = s; s.frame_set(f); uv = world_to_camera_view(s, cam, p)
    return Vector(((uv.x - 0.5), (uv.y - 0.5) * ASPECT))


def wedge(name, dest, r0, r1, w, mat):
    """Thin tapered ink stroke along +x from r0 (tip) to r1 (base, width w)."""
    return mesh_obj(name, [(r0, 0, 0), (r1, -w / 2, 0), (r1, w / 2, 0)], [(0, 1, 2)], [mat], dest)


def teardrop(name, dest, mat, n=14):
    vs = [(0, 0.9, 0)] + [(0.42 * math.cos(a), -0.15 + 0.42 * math.sin(a), 0)
                          for a in [math.radians(-30 + 240 * i / (n - 1)) + math.pi for i in range(n)]]
    vs = [vs[0]] + [(x, y, z) for (x, y, z) in vs[1:]]
    c = len(vs); vs.append((0, -0.15, 0))
    fs = [(c, i, i + 1) for i in range(c - 1)] + [(c, c - 1, 0)]
    return mesh_obj(name, vs, fs, [mat], dest)


def shock_take(s, cam, head_fn, F, N, tag, lines=52, seed=0):
    """Manga surprise take at frame F: focus lines converging on the head, shock strokes, '!!', sweat, flash."""
    rnd = random.Random(seed)
    scr = screen_layer(s, cam, 1, N)
    dest = coll(s, tag + ' take')
    ink = D.materials['Print black']
    hp = {f: head_fn(f) for f in range(F - 1, N + 1)}
    # 1) focus lines: pivots follow the head, lines flicker every 2 frames, slide out at the end
    for j in range(lines):
        a = j / lines * 2 * math.pi + rnd.uniform(-0.04, 0.04)
        piv = D.objects.new(f'{tag} focus pivot {j}', None); dest.objects.link(piv); piv.parent = scr
        ln = wedge(f'{tag} focus {j}', dest, rnd.uniform(0.36, 0.47), 1.1, rnd.uniform(0.01, 0.026), ink); ln.parent = piv
        piv.rotation_euler = (0, 0, a)
        for f in range(F - 1, N + 1):
            c = (hp[f] + Vector((0.08, 0.0))) * 0.5
            out = ss((f - F - 16) / 6.0)
            k = 2.2 if f < F else (1.0 + rnd.uniform(-0.06, 0.08) if (f - F) % 2 == 0 else k) * 1.0
            piv.location = (c.x, c.y, 0.0); piv.scale = (k * (1 + 1.6 * out),) * 3
            piv.keyframe_insert('location', frame=f); piv.keyframe_insert('scale', frame=f)
        key_vis(ln, F, F + 23)
    # 2) shock strokes radiating from the head, pulsing
    for j, (a, r) in enumerate(((62, 0.16), (90, 0.175), (118, 0.16), (35, 0.15), (145, 0.15))):
        piv = D.objects.new(f'{tag} shock pivot {j}', None); dest.objects.link(piv); piv.parent = scr
        st = wedge(f'{tag} shock {j}', dest, r, r + 0.075, 0.024, ink); st.parent = piv
        st.data.vertices[0].co.x = r + 0.075; st.data.vertices[1].co.x = r; st.data.vertices[2].co.x = r
        st.data.vertices[1].co.y = -0.007; st.data.vertices[2].co.y = 0.007; st.data.vertices[0].co.y = 0.0
        piv.rotation_euler = (0, 0, math.radians(a))
        for f in range(F, N + 1):
            c = hp[f]; pulse = 1.0 + 0.18 * EASE['back2'](clamp((f - F) / 3.0)) * (1 if (f - F) % 4 < 2 else 0.85)
            piv.location = (c.x, c.y, 0.001); piv.scale = (pulse,) * 3
            piv.keyframe_insert('location', frame=f); piv.keyframe_insert('scale', frame=f)
        key_vis(st, F, F + 22)
    # 3) '!!' beside the head
    bang = bang_text(dest, f'{tag} !!'); bang.parent = scr
    for f in range(F - 1, N + 1):
        c = hp[f]; p = Vector((min(0.4, c.x + 0.2), min(0.19, c.y + 0.12), 0.002))
        sc = 0.12 * EASE['back2'](clamp((f - F + 1) / 4.0)) * (1 + 0.05 * math.sin(f * 1.3))
        bang.location = p + Vector((0.004 * math.sin(f * 1.7), 0.004 * math.sin(f * 1.1), 0)); bang.scale = (sc,) * 3
        bang.rotation_euler = (0, 0, -0.12 + 0.05 * math.sin(f * 0.9))
        bang.keyframe_insert('location', frame=f); bang.keyframe_insert('scale', frame=f); bang.keyframe_insert('rotation_euler', frame=f)
    key_vis(bang, F)
    # 4) sweat drops flying off
    sweat = paper_mat('FX • sweat', *tone('#bfe6ee', 0.8, 1.15))
    for j, (vx, vy) in enumerate(((0.012, 0.016), (-0.011, 0.018), (0.016, 0.009))):
        d = teardrop(f'{tag} sweat {j}', dest, sweat); d.parent = scr; outline(d, 0.08)
        f0 = F + 1 + j
        for f in range(f0, f0 + 14):
            t = f - f0; c = hp[f0]
            d.location = (c.x + 0.1 * (1 if vx > 0 else -1) + vx * t, c.y + 0.1 + vy * t - 0.0016 * t * t, 0.003)
            d.rotation_euler = (0, 0, math.atan2(-(vy - 0.0032 * t), -vx) - math.pi / 2)
            d.scale = (0.034 * min(1, t / 2.0 + 0.3),) * 3
            d.keyframe_insert('location', frame=f); d.keyframe_insert('rotation_euler', frame=f); d.keyframe_insert('scale', frame=f)
        key_vis(d, f0, f0 + 14)
    # 5) flash
    fm = glow_mat(f'FX • {tag} flash', '#fff6dc', 0.0)
    mix = [n for n in fm.node_tree.nodes if n.type == 'MIX_SHADER'][0]
    for f, v in ((F - 1, 0.0), (F, 0.55), (F + 1, 0.2), (F + 3, 0.0)):
        mix.inputs['Fac'].default_value = v; mix.inputs['Fac'].keyframe_insert('default_value', frame=f)
    fl = prim('plane', f'{tag} flash', dest, loc=(0, 0, 0.004), scale=(1.2, 0.7, 1), mats=[fm]); fl.parent = scr
    key_vis(fl, F - 1, F + 4)
    return scr


def build15(OUT):
    s, R = interior_scene('15 • The two roasts', 61)
    TX, TY, TZ = R['T']
    rig, kids, rc = dup_rig(s, '15 rooster')
    k = 0.42; rootz = -1.36 * k
    RX, RY = -3.3, 2.0
    def pose(f):
        P = base_pose_strut(f, 0.0, 0.0)
        lean = ss((f - 1) / 18.0) * (1 - ss((f - 24) / 2.0))
        frz = ss((f - 24) / 2.0)
        bob = 0.07 * math.sin(f * 0.9) * (1 - frz)
        trem = 0.02 * math.sin(f * 1.3) * frz + 0.015 * math.sin(f * 1.5) * frz
        P['Body'] = {'r': (trem, 0.35 * lean - 0.35 * frz, trem), 'l': (0.3 * lean, 0, -0.45 + 0.25 * frz)}
        for i in range(1, 6):
            P[f'Neck Bend 0{i}'] = {'r': (trem, 0.06 * lean - 0.05 * frz + bob * 0.5, 0), 's': (1, 1 + 0.2 * lean + 0.12 * frz, 1)}
        P['Neck'] = {'r': (0, 0.2 + 0.35 * lean - 0.4 * frz, 0)}
        P['Head'] = {'r': (trem, -0.25 * lean + bob + 0.25 * frz, 0)}
        pop = 1.0 + 0.85 * frz * (1 + 0.1 * math.sin(f * 1.3))
        P['Eye.L'] = {'s': pop}; P['Eye.R'] = {'s': pop}
        P['Jaw'] = {'r': (0, 0.55 * frz, 0)}
        P['Comb'] = {'r': (0, -0.4 * frz, 0), 's': (1, 1 + 0.25 * frz, 1)}
        P['Tail Fan'] = {'r': (0, -0.7 * frz, 0)}
        for i in range(1, 6): P[f'Tail Plume 0{i}'] = {'r': (0, -0.5 * frz, 0)}
        for sd, sg in (('L', 1), ('R', -1)):
            P[f'Wing.{sd}'] = {'r': (sg * (0.5 + 0.9 * frz), 0.1, sg * 0.3 * frz)}
            P[f'Wing Tip.{sd}'] = {'r': (0, 0.4 - 0.3 * frz, 0)}
            for c in (1, 2, 3): P[f'Claw 0{c}.{sd}'] = {'r': (sg * 0.35 * (c - 2) * frz, -0.3 * frz, 0)}
            P[f'Foot IK.{sd}'] = {'ik': (-0.3, 0.95 * sg, 1.56)}
            P[f'Thigh.{sd}'] = {'s': (1.0, 1.12, 1.0)}; P[f'Shin.{sd}'] = {'s': (1.0, 1.12, 1.0)}
        P['__obj__'] = {'loc': (RX, RY, rootz + 0.1 * frz * math.exp(-(f - 25) / 4) * (f >= 25)), 'rot': (0, 0, 0.05), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        return P
    Animator(rig).bake(1, 61, pose)
    head = Vector((RX + 0.55, RY, 3.6))
    tgt0 = Vector((TX - 0.3, TY, TZ + 0.5))
    cam = make_cam(s, '15 cam', 5.4)
    d = (head - tgt0); d.z = 0; d.normalize()
    side = Vector((-d.y, d.x, 0))
    def cf(f):
        tgt = tgt0.lerp(head, 0.5) + Vector((0, 0, 0.0))
        eye = tgt + d * 16 + Vector((0, -4.0, 2.6))
        z = 5.0 - 0.4 * ss(f / 24) - 0.6 * EASE['back'](clamp((f - 25) / 4.0)) - 0.25 * ss((f - 30) / 31)
        dx, dz = decay_shake(f, 25, 0.06, dur=10, seed=4)
        return tuple(eye + Vector((dx, 0, dz))), look_rot(eye, tgt), z
    bake_cam(cam, 1, 61, cf)
    def head15(f):
        bpy.context.window.scene = s; s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg)
        p = r.matrix_world @ r.pose.bones['Head'].head
        return screen_pt(s, cam, p, f)
    shock_take(s, cam, head15, 25, 61, '15', seed=15)
    fx15 = coll(s, '15 drama')
    bpy.context.window.scene = s; s.frame_set(25); dg = bpy.context.evaluated_depsgraph_get()
    dist = (cam.evaluated_get(dg).matrix_world.translation - tgt0.lerp(head, 0.5)).length
    dep = wall_depth(s, cam, 25, dist + 1.2, dist + 3.0) - 0.15
    print('DRAMA15 depth', round(dist, 2), round(dep, 2))
    h = head15(25)
    ray_backdrop(s, cam, fx15, '15', 25, 61, dep, ((h.x + 0.15) * 0.5, h.y * 0.5))
    vignette(screen_layer(s, cam, 1, 61, depth=0.9), fx15, '15', [(1, 0.15), (24, 0.25), (25, 0.7), (61, 0.6)], hexc='#14060a')
    s.render.filepath = OUT + '/C15/'
    return s

def build16(OUT):
    s, R = interior_scene('16 • Roast close-up', 64)
    TX, TY, TZ = R['T']
    r1 = R['r1']; c = Vector(r1.location) + Vector((0, 0, 0.35))
    cam = make_cam(s, '16 cam', 2.6)
    def cf(f):
        ang = math.radians(-12 + 6 * ss(f / 64))
        eye = c + Vector((math.sin(ang) * 14, -math.cos(ang) * 14, 7.5))
        z = 2.9 - 0.45 * ss(f / 32) - 0.2 * EASE['back'](clamp((f - 23) / 3.0)) - 0.6 * EASE['back'](clamp((f - 32) / 4.0)) - 0.25 * ss((f - 37) / 27)
        dx, dz = decay_shake(f, 32, 0.06, dur=12, seed=6)
        dx2, dz2 = decay_shake(f, 23, 0.03, dur=8, seed=61); dx += dx2; dz += dz2
        tgt = c + Vector((0, 0, 0.45 * ss(f / 64)))
        return tuple(eye + Vector((dx, 0, dz))), look_rot(eye, tgt, roll=math.radians(-3 * ss((f - 32) / 10))), z
    bake_cam(cam, 1, 64, cf)
    fx = coll(s, '16 drama')
    dist = (cam.matrix_world.translation - c).length if False else None
    bpy.context.window.scene = s; s.frame_set(23); dg = bpy.context.evaluated_depsgraph_get()
    dist = (cam.evaluated_get(dg).matrix_world.translation - c).length
    dep = dist + 1.3
    rp = screen_pt(s, cam, c, 23)
    ray_backdrop(s, cam, fx, '16', 23, 64, dep, (rp.x, rp.y), n=30, cols=('#5a0a10', '#12060a'), spin=-0.006)
    scr = screen_layer(s, cam, 1, 64)
    gloom_lines(scr, fx, '16', 23, 64, seed=16)
    beat = [(1, 0.3), (22, 0.35), (23, 0.95), (27, 0.5), (31, 0.55), (32, 1.0), (36, 0.6), (57, 0.6), (58, 1.0), (62, 0.65), (64, 0.65)]
    vignette(scr, fx, '16', beat, hexc='#3a0508', r0=0.35, r1=1.3)
    s.render.filepath = OUT + '/C16/'
    return s
