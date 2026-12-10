# Shots 17 (scream) 18 (red giant) 19 (roof burst) 20 (over town) 21 (punch) 22 (eye) 23 (neck lash)
import bpy, math, random, bmesh
from mathutils import Vector, Matrix, Euler, Quaternion
from lib import *
from shots_b import farm_copy

RED = (0.95, 0.16, 0.10)


# ---------------------------------------------------------------- giant look: cel-shaded crimson skin + sweep
LIGHT = Vector((0.55, -0.45, 0.75)).normalized()
SKIN = dict(shadow='#5c0a14', mid='#b8211d', light='#ff5532', rim=(2.4, 0.75, 0.18))
COMB = dict(shadow='#2a0306', mid='#6e0b12', light='#a8161a', rim=(1.6, 0.3, 0.1))
OCHRE = dict(shadow='#b86a12', mid='#e9a82a', light='#ffd767', rim=(2.2, 1.5, 0.4))
EYE = dict(shadow='#d98a10', mid='#ffc93a', light='#fff3a0', rim=(2.6, 2.0, 0.6), boost=1.9)


def giant_skin(src, name, pal, var=1.0):
    """Copy `src` (original paper material) and add a cel-shaded giant colour on top, revealed by a rising
    sweep plane (value node 'SWEEP', world z) with a white-hot band at its edge (value node 'HOT')."""
    if name in D.materials: return D.materials[name]
    m = D.materials[src].copy(); m.name = name
    nt = m.node_tree; N = nt.nodes; L = nt.links
    em = [n for n in N if n.type == 'EMISSION'][0]
    orig = em.inputs['Color'].links[0].from_socket
    noise = [n for n in N if n.type == 'TEX_NOISE'][0]
    geo = N.new('ShaderNodeNewGeometry')
    dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = tuple(LIGHT)
    L.new(geo.outputs['Normal'], dot.inputs[0])
    cel = N.new('ShaderNodeValToRGB'); cr = cel.color_ramp; cr.interpolation = 'CONSTANT'
    boost = pal.get('boost', 1.0)
    cols = [tuple(c * var * boost for c in hex2lin(pal[k])) for k in ('shadow', 'mid', 'light')]
    cr.elements[0].position = 0.0; cr.elements[0].color = (*cols[0], 1)
    cr.elements[1].position = 0.38; cr.elements[1].color = (*cols[1], 1)
    e = cr.elements.new(0.78); e.color = (*cols[2], 1)
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1.0; mr.inputs['From Max'].default_value = 1.0
    L.new(dot.outputs['Value'], mr.inputs['Value']); L.new(mr.outputs['Result'], cel.inputs['Fac'])
    # paper grain: reuse the material's own noise, very subtle
    grain = N.new('ShaderNodeMapRange'); grain.inputs['To Min'].default_value = 0.9; grain.inputs['To Max'].default_value = 1.08
    L.new(noise.outputs['Fac'], grain.inputs['Value'])
    mulg = N.new('ShaderNodeMixRGB'); mulg.blend_type = 'MULTIPLY'; mulg.inputs['Fac'].default_value = 1.0
    L.new(cel.outputs['Color'], mulg.inputs['Color1']); L.new(grain.outputs['Result'], mulg.inputs['Color2'])
    # hot rim at grazing angles (key 'RIM' to pulse it)
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
    rimv = N.new('ShaderNodeValue'); rimv.name = 'RIM'; rimv.outputs[0].default_value = 0.55
    rimf = N.new('ShaderNodeMath'); rimf.operation = 'MULTIPLY'
    rstep = N.new('ShaderNodeMapRange'); rstep.inputs['From Min'].default_value = 0.55; rstep.inputs['From Max'].default_value = 0.75
    L.new(lw.outputs['Facing'], rstep.inputs['Value']); L.new(rstep.outputs['Result'], rimf.inputs[0]); L.new(rimv.outputs[0], rimf.inputs[1])
    mixr = N.new('ShaderNodeMixRGB'); mixr.inputs['Color2'].default_value = (*pal['rim'], 1)
    L.new(rimf.outputs[0], mixr.inputs['Fac']); L.new(mulg.outputs['Color'], mixr.inputs['Color1'])
    # sweep: below SWEEP (world z) is giant colour; band around it glows white-hot
    sw = N.new('ShaderNodeValue'); sw.name = 'SWEEP'; sw.outputs[0].default_value = 1e4
    hot = N.new('ShaderNodeValue'); hot.name = 'HOT'; hot.outputs[0].default_value = 0.0
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
    d = N.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; L.new(sep.outputs['Z'], d.inputs[0]); L.new(sw.outputs[0], d.inputs[1])
    fac = N.new('ShaderNodeMapRange'); fac.inputs['From Min'].default_value = -0.15; fac.inputs['From Max'].default_value = 0.15
    fac.inputs['To Min'].default_value = 1.0; fac.inputs['To Max'].default_value = 0.0
    L.new(d.outputs[0], fac.inputs['Value'])
    mixs = N.new('ShaderNodeMixRGB'); L.new(fac.outputs['Result'], mixs.inputs['Fac']); L.new(orig, mixs.inputs['Color1']); L.new(mixr.outputs['Color'], mixs.inputs['Color2'])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(d.outputs[0], ab.inputs[0])
    band = N.new('ShaderNodeMapRange'); band.inputs['From Min'].default_value = 0.0; band.inputs['From Max'].default_value = 0.45
    band.inputs['To Min'].default_value = 1.0; band.inputs['To Max'].default_value = 0.0
    L.new(ab.outputs[0], band.inputs['Value'])
    bh = N.new('ShaderNodeMath'); bh.operation = 'MULTIPLY'; L.new(band.outputs['Result'], bh.inputs[0]); L.new(hot.outputs[0], bh.inputs[1])
    mixh = N.new('ShaderNodeMixRGB'); mixh.inputs['Color2'].default_value = (3.2, 2.2, 0.9, 1)
    L.new(bh.outputs[0], mixh.inputs['Fac']); L.new(mixs.outputs['Color'], mixh.inputs['Color1'])
    L.new(mixh.outputs['Color'], em.inputs['Color'])
    return m


def giant_mats(prefix):
    """Map original material name -> giant version."""
    m = {}
    skin = giant_skin(cel_of('Feather 1').name, f'{prefix} • skin', SKIN)
    for n in ['Feather 0', 'Feather 1', 'Feather 2', 'Feather 3', 'Feather 4']: m[n] = skin
    comb = giant_skin(cel_of('Comb 1').name, f'{prefix} • comb', COMB)
    for n in ['Comb 0', 'Comb 1', 'Comb 2', 'Comb 3']: m[n] = comb
    ochre = giant_skin(cel_of('Ochre 1').name, f'{prefix} • ochre', OCHRE)
    for n in ['Ochre 0', 'Ochre 1', 'Ochre 2', 'Ochre 3']: m[n] = ochre
    m['Eggshell highlight'] = giant_skin(cel_of('Eggshell highlight').name, f'{prefix} • glowing eye', EYE)
    return m


def giant_key(mats, node, keys):
    """Key a value node ('SWEEP', 'HOT', 'RIM') on every giant material: keys = [(frame, value), ...]."""
    for m in set(mats.values()):
        nd = m.node_tree.nodes.get(node)
        if not nd: continue
        for f, v in keys:
            nd.outputs[0].default_value = v; nd.outputs[0].keyframe_insert('default_value', frame=f)


def giant_aura(scene, kids, name, keys):
    """Glowing halo behind the silhouette: per-mesh copies that render only a back-face-culled outer shell.
    keys = [(frame, thickness), ...]"""
    from shots_c import glow_mat
    aura = D.materials.get('GIANT • aura')
    if not aura:
        aura = D.materials.new('GIANT • aura'); aura.use_nodes = True; N = aura.node_tree.nodes
        em = N['Emission'] if 'Emission' in N else N.new('ShaderNodeEmission')
        for n in list(N):
            if n.type not in ('OUTPUT_MATERIAL',): N.remove(n)
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.5, 0.16, 0.04, 1)
        aura.node_tree.links.new(em.outputs[0], N['Material Output'].inputs[0])
        aura.use_backface_culling = True
    clear = glow_mat('GIANT • invisible', '#000000', 0.0)
    dest = coll(scene, name)
    out = []
    for o in kids.values():
        if o.type != 'MESH' or not any(md.type == 'SOLIDIFY' for md in o.modifiers): continue
        if 'Pupil' in o.name or 'Tongue' in o.name: continue
        ink = max(md.thickness for md in o.modifiers if md.type == 'SOLIDIFY')
        c = o.copy(); c.data = o.data.copy(); dest.objects.link(c); c.parent = o.parent; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        for md in list(c.modifiers):
            if md.type == 'SOLIDIFY': c.modifiers.remove(md)
        me = c.data; n = len(me.materials)
        for si in range(n): me.materials[si] = clear
        me.materials.append(aura)
        md = c.modifiers.new('Aura', 'SOLIDIFY'); md.offset = 1.0; md.use_flip_normals = True; md.use_rim = False
        md.material_offset = n
        for f, th in keys:
            md.thickness = ink * 1.15 + th; c.keyframe_insert(f'modifiers["Aura"].thickness', frame=f)
            c.hide_render = th < 0.012; c.keyframe_insert('hide_render', frame=f)
        out.append(c)
    return out


def make_giant(scene, name, prefix='GIANT', mats=None, aura=0.07):
    rig, kids, c = dup_rig(scene, name, data_copy=True)
    mats = mats or giant_mats(prefix)
    for k_, o in kids.items():
        if o.type != 'MESH': continue
        for i, sl in enumerate(o.data.materials):
            if sl and sl.name in mats: o.data.materials[i] = mats[sl.name]
        if 'Pupil' in o.name: o.hide_render = True
        if o.data.shape_keys and 'Squint' in o.data.shape_keys.key_blocks:
            o.data.shape_keys.key_blocks['Squint'].value = 0.55
        for sl in o.material_slots: sl.link = 'DATA'          # giant uses its own red skin, not the rooster cel
    if aura:
        giant_aura(scene, kids, name + ' aura', [(1, aura)])
    return rig, kids, mats


def bulk(w=1.0):
    """giant muscle scales, w in 0..1"""
    def L(a, b): return a + (b - a) * w
    P = {'Body': {'s': (L(1, 1.55), L(1, 1.08), L(1, 1.45))},
         'Neck': {'s': (L(1, 1.2), L(1, 0.9), L(1, 1.2))}}
    for sd in 'LR':
        P[f'Wing.{sd}'] = {'s': (L(1, 1.45), L(1, 0.97), L(1, 1.45))}
        P[f'Wing Tip.{sd}'] = {'s': (L(1, 1.25), 1.0, L(1, 1.25))}
        P[f'Thigh.{sd}'] = {'s': (L(1, 1.4), L(1, 0.92), L(1, 1.4))}
        P[f'Shin.{sd}'] = {'s': (L(1, 1.2), L(1, 0.95), L(1, 1.2))}
    return P


def add_glare(s, thr=1.6):
    s.use_nodes = True; nt = s.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers'); rl.scene = s; gl = nt.nodes.new('CompositorNodeGlare'); co = nt.nodes.new('CompositorNodeComposite')
    gl.glare_type = 'FOG_GLOW'; gl.threshold = thr; gl.size = 7; gl.quality = 'HIGH'; gl.mix = 0.0
    nt.links.new(rl.outputs['Image'], gl.inputs['Image']); nt.links.new(gl.outputs['Image'], co.inputs['Image'])
    s.render.use_compositing = True


def star_burst(dest, name, spikes=12, r0=0.45, r1=1.0, mat='FIELD • Sunlit harvest', seed=0):
    rnd = random.Random(seed)
    vs = [(0, 0, 0)]
    for i in range(spikes * 2):
        a = i / (spikes * 2) * 2 * math.pi
        r = (r1 * rnd.uniform(0.75, 1.15)) if i % 2 == 0 else r0
        vs.append((r * math.cos(a), r * math.sin(a), 0))
    fs = [(0, i + 1, (i + 1) % (spikes * 2) + 1) for i in range(spikes * 2)]
    return mesh_obj(name, vs, fs, [mat], dest)


def _copy_mods(src, dst, scale):
    for md in src.modifiers:
        if md.type != 'SOLIDIFY': continue
        nm = dst.modifiers.new(md.name, 'SOLIDIFY')
        for a in ('offset', 'use_flip_normals', 'use_rim', 'use_rim_only', 'material_offset', 'material_offset_rim', 'use_even_offset'):
            setattr(nm, a, getattr(md, a))
        nm.thickness = md.thickness * scale


def mesh_piece(src, cuts, name, dest, fill=None):
    """World-space copy of src clipped by half-spaces: keep dot(p - co, no) >= 0 for every (co, no).
    Returns an object with its origin at the piece centroid, or None if nothing is left."""
    bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world)
    closed = not any(e.is_boundary for e in bm.edges)
    for co, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
        if not bm.faces: bm.free(); return None
    area = sum(f.calc_area() for f in bm.faces)
    if area < 0.01: bm.free(); return None
    if (closed if fill is None else fill):
        be = [e for e in bm.edges if e.is_boundary]
        if be: bmesh.ops.holes_fill(bm, edges=be, sides=0)
    c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    bmesh.ops.translate(bm, vec=-c, verts=bm.verts)
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in src.data.materials: me.materials.append(m)
    o = D.objects.new(name, me); dest.objects.link(o); o.location = c; o.matrix_world = Matrix.Translation(c)
    _copy_mods(src, o, max(src.matrix_world.to_scale()))
    return o


def sector_cuts(center, a0, a1):
    """Half-spaces (in the XZ plane, camera looking along +Y) that keep the wedge between angles a0 < a1."""
    nA = Vector((-math.sin(a0), 0, math.cos(a0))); nB = Vector((math.sin(a1), 0, -math.cos(a1)))
    return [(center, nA), (center, nB)]


def fracture(srcs, center, n=8, seed=0, dest=None, extra=(), jitter=0.3, tag='shard'):
    """Split each object into n angular shards around `center` (plus extra half-space cuts)."""
    rnd = random.Random(seed)
    base = rnd.uniform(0, 2 * math.pi)
    angs = [base + 2 * math.pi * (i + rnd.uniform(-jitter, jitter)) / n for i in range(n)]
    angs.append(angs[0] + 2 * math.pi)
    out = []
    for src in srcs:
        for i in range(n):
            c = Vector(center) + Vector((rnd.uniform(-0.25, 0.25), 0, rnd.uniform(-0.25, 0.25)))
            for k, ex in enumerate(extra if extra else [()]):
                o = mesh_piece(src, sector_cuts(c, angs[i], angs[i + 1]) + list(ex), f'{tag} {src.name[:18]} {i}.{k}',
                               dest or list(src.users_collection)[0])
                if o: out.append(o)
    return out


def debris(objs, f_hit, center, power=1.0, seed=0, spin=6.0, g=0.035, horiz=(1, 1), up=1.0, fmax=80, push=(0, 0, 0), shrink=0,
           ground=0.0):
    """Shards fly out from `center`, then real convex-hull rigid-body contact with the ground (bounce, skid, settle)."""
    rnd = random.Random(seed)
    if ground is not None:
        vel, angv = {}, {}
        for o in objs:
            Pp = (o.parent.matrix_world @ o.matrix_parent_inverse) if o.parent else Matrix.Identity(4)
            d = ((Pp @ o.matrix_basis).translation - Vector(center)); d.z = max(d.z, 0.2); d.normalize()
            vel[o] = Vector((d.x * horiz[0], d.y * horiz[1], 0)) * power * rnd.uniform(0.12, 0.3) + Vector((0, 0, up * power * rnd.uniform(0.15, 0.35))) + Vector(push) * rnd.uniform(0.7, 1.3)
            angv[o] = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * spin * 0.02
            s0 = Vector(o.scale)
            key_xf(o, f_hit, loc=Vector(o.location), rot=Vector(o.rotation_euler))
            if shrink:
                key_xf(o, f_hit, scale=tuple(s0))
                for f in range(f_hit + 1, fmax):
                    o.scale = s0 * max(0.0, 1 - 0.75 * ss((f - f_hit) / shrink)); o.keyframe_insert('scale', frame=f)
        convex_ground_sim(objs, f_hit, fmax - 1, vel, angv, ground=ground, g=g)
        for o in objs: linearize(o)
        return
    for o in objs:
        p0 = Vector(o.location); r0 = Vector(o.rotation_euler); s0 = Vector(o.scale)
        d = (Vector(o.matrix_world.translation) - Vector(center)); d.z = max(d.z, 0.2)
        d.normalize()
        v = Vector((d.x * horiz[0], d.y * horiz[1], 0)) * power * rnd.uniform(0.12, 0.3) + Vector((0, 0, up * power * rnd.uniform(0.15, 0.35))) + Vector(push) * rnd.uniform(0.7, 1.3)
        w = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * spin * 0.02
        key_xf(o, f_hit, loc=p0, rot=r0)
        if shrink: key_xf(o, f_hit, scale=tuple(s0))
        for f in range(f_hit + 1, fmax):
            t = f - f_hit
            o.location = p0 + v * t + Vector((0, 0, -0.5 * g * t * t)); o.rotation_euler = r0 + w * t
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
            if shrink:
                o.scale = s0 * max(0.0, 1 - 0.75 * ss(t / shrink)); o.keyframe_insert('scale', frame=f)
        linearize(o)


def fingers(P, grip=1.0, sides='LR'):
    for sd in sides:
        for cc in (1, 2, 3):
            P[f'Claw 0{cc}.{sd}'] = {'r': (0, 1.5 * grip, 0)}; P[f'Claw tip 0{cc}.{sd}'] = {'r': (0, 1.4 * grip, 0)}


def angry(P, a=1.0):
    P['Brow.L'] = {'r': (-0.5 * a, 0, 0), 'l': (0, 0, -0.1 * a)}; P['Brow.R'] = {'r': (0.5 * a, 0, 0), 'l': (0, 0, -0.1 * a)}


# ======================================================================= 17
def build17(OUT):
    s = new_scene('17 • The scream', 80)
    S8 = D.scenes['08 • The scream']
    bg = coll(s, '17 backdrop')
    for o in list(S8.collection.objects):
        if o.name == 'Ochre and red scream burst' or o.name.startswith('Scattered feather shard'): continue
        bg.objects.link(o)
    burst = D.objects['Ochre and red scream burst'].copy(); burst.animation_data_clear(); bg.objects.link(burst)
    rig, kids, c = dup_rig(s, '17 rooster')
    rig.location = (0, 0, 0.04)
    head = Vector((0.55, 0.0, 8.35))
    print('BURST', tuple(burst.location), tuple(burst.rotation_euler), tuple(burst.dimensions))

    def pose(f):
        nerv = ss(f / 30.0)
        anti = ss((f - 24) / 10.0) * (1 - ss((f - 35) / 2.0))
        scr = ss((f - 35) / 2.5)
        trem = (0.006 + 0.01 * nerv) * math.sin(f * 0.55) + 0.006 * nerv * math.sin(f * 0.83)
        vib = 0.02 * scr * math.sin(f * 0.9)
        P = {}
        P['Body'] = {'r': (trem * 0.5, -0.1 * anti + 0.15 * scr, 0), 'l': (0, 0, -0.25 * anti + 0.2 * scr)}
        P['Neck'] = {'r': (vib * 0.3, -0.25 * anti - 0.05 * scr, 0)}
        for i in range(1, 6):
            P[f'Neck Bend 0{i}'] = {'r': (trem + vib * 0.4, -0.05 * anti + 0.03 * scr, 0), 's': (1, 1 - 0.12 * anti + 0.15 * scr, 1)}
        P['Head'] = {'r': (vib, 0.25 * anti - 0.3 * scr + 0.04 * math.sin(f * 0.95) * scr, trem * 0.5)}
        eye = 1.0 + 0.45 * nerv - 0.35 * anti + 0.35 * scr + 0.04 * math.sin(f * 0.8) * scr
        P['Eye.L'] = {'s': (eye, eye, eye * (1 - 0.3 * anti))}; P['Eye.R'] = {'s': (eye, eye, eye * (1 - 0.3 * anti))}
        P['Brow.L'] = {'l': (0, 0, 0.25 * nerv + 0.35 * scr - 0.2 * anti)}; P['Brow.R'] = {'l': (0, 0, 0.25 * nerv + 0.35 * scr - 0.2 * anti)}
        P['Jaw'] = {'r': (0, -0.05 * anti + 1.65 * scr + 0.1 * math.sin(f * 1.17) * scr, 0)}
        P['Tongue'] = {'r': (0, 0.3 * scr * math.sin(f * 0.85), 0)}
        P['Comb'] = {'r': (0, -0.35 * scr + 0.15 * math.sin(f * 0.77) * scr, vib)}
        P['Comb tip'] = {'r': (0, -0.3 * scr + 0.2 * math.sin(f * 0.77 - 0.8) * scr, 0)}
        P['Wattle'] = {'r': (0, 0.4 * scr * math.sin(f * 0.8 - 0.5), 0.2 * scr)}
        for sd, sg in (('L', 1), ('R', -1)):
            P[f'Wing.{sd}'] = {'r': (sg * (0.2 + 1.4 * scr), 0.0, sg * (0.3 * nerv - 0.2 * scr))}
            P[f'Wing Tip.{sd}'] = {'r': (sg * 0.4 * scr, 0.2, 0)}
            for cc in (1, 2, 3): P[f'Claw 0{cc}.{sd}'] = {'r': (sg * 0.4 * (cc - 2) * scr, -0.4 * scr, 0)}
        return P
    Animator(rig).bake(1, 80, pose)
    cam = make_cam(s, '17 cam', 5.0)

    def cf(f):
        scr = ss((f - 35) / 2.5)
        tgt = head + Vector((0.4 * scr, 0.6 * scr, -0.35 - 0.3 * ss((f - 24) / 10) * (1 - scr) + 1.75 * scr))
        eye = tgt + Vector((22, -2.2, 0.9))
        dx, dz = decay_shake(f, 37, 0.12, dur=20, freq=1.3, seed=7)
        jit = 0.0
        z = 4.6 - 0.9 * ss(f / 34) + 1.7 * EASE['back'](clamp((f - 36) / 5.0)) - 0.6 * ss((f - 45) / 35)
        return tuple(eye + Vector((0, dx + jit, dz))), look_rot(eye, tgt, roll=0.02 * scr * math.sin(f * 0.45)), z
    bake_cam(cam, 1, 80, cf)
    r0 = Euler(burst.rotation_euler); s0 = Vector(burst.scale)
    for f in range(1, 81):
        scr = ss((f - 35) / 2.5)
        burst.rotation_euler = (r0.x + 0.004 * f + 0.014 * (f - 35) * scr, r0.y, r0.z)
        k = 1.0 + 0.08 * EASE['back'](clamp((f - 35) / 4)) + 0.02 * math.sin(f * 0.7) * scr
        burst.scale = (s0.x, s0.y * k, s0.z * k)
        burst.keyframe_insert('rotation_euler', frame=f); burst.keyframe_insert('scale', frame=f)
    linearize(burst)
    fx = coll(s, '17 fx')
    rnd = random.Random(17)
    shard_src = [o for o in S8.collection.objects if o.name.startswith('Scattered feather shard')]
    for j in range(18):
        o = shard_src[j % len(shard_src)].copy(); o.animation_data_clear(); fx.objects.link(o); o.parent = None
        a = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(0.12, 0.3)
        p0 = head + Vector((0.8, rnd.uniform(-0.3, 0.3), rnd.uniform(-0.6, 0.2)))
        for f in range(36, 81):
            t = f - 36
            o.location = p0 + Vector((0.05 * t, math.cos(a) * sp * t, math.sin(a) * sp * t - 0.004 * t * t))
            o.rotation_euler = (t * 0.3 * (j % 3 - 1), t * 0.2, a + t * 0.25)
            sc = 1.6 * min(1, t / 3.0); o.scale = (sc,) * 3
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('scale', frame=f)
        key_vis(o, 36 + (j % 4))
    s.render.filepath = OUT + '/D17/'
    return s


# ======================================================================= 18
def ring_mesh(name, dest, mat, R=1.0, r=0.045, seg=72, sides=8):
    bm = bmesh.new(); vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(sides):
            b = 2 * math.pi * j / sides
            vs.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
    for i in range(seg):
        for j in range(sides):
            i2 = (i + 1) % seg; j2 = (j + 1) % sides
            bm.faces.new((vs[i * sides + j], vs[i2 * sides + j], vs[i2 * sides + j2], vs[i * sides + j2]))
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    o = D.objects.new(name, me); dest.objects.link(o)
    return o


def body_rings(s, rig, mats, F_SW0, F_SW1, F_HIT, N, fx, mat, cam_off):
    """Gold loops that hug the giant: two ride up with the red wave, then at the climax four loops
    (waist + neck) snap tight and blast outward. Centre/axis come from the bone chain, radius from ray casts."""
    chain = ['Body', 'Neck'] + [f'Neck Bend 0{i}' for i in range(1, 6)] + ['Head']
    cd = Vector((cam_off.x, cam_off.y, 0)).normalized()
    hide = [o for o in s.objects if o.type == 'MESH' and (' aura' in o.name or o.name.startswith('18 ') or 'rays' in o.name.lower())]

    def axis_at(f, z):
        bpy.context.window.scene = s; s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg)
        pts = [r.matrix_world @ r.pose.bones[chain[0]].head] + [r.matrix_world @ r.pose.bones[b].tail for b in chain]
        z = min(z, max(p.z for p in pts[:-1]) - 0.35)
        for p0, p1 in zip(pts, pts[1:]):
            if (p0.z - z) * (p1.z - z) <= 0 and abs(p1.z - p0.z) > 1e-4:
                u = (z - p0.z) / (p1.z - p0.z); return p0.lerp(p1, u), (p1 - p0).normalized(), dg
        p = pts[0] if z < pts[0].z else pts[-1]
        return Vector((p.x, p.y, z)), Vector((0, 0, 1)), dg

    def radius_at(c, ax, dg):
        u = ax.orthogonal().normalized(); v = ax.cross(u).normalized(); ds = []
        for i in range(16):
            a = i / 16 * 2 * math.pi; dr = u * math.cos(a) + v * math.sin(a)
            hit, loc, nrm, idx, ob, mw = s.ray_cast(dg, c, dr, distance=4.0)
            if hit and ob and ob.name not in hidenames: ds.append((loc - c).length)
        ds.sort()
        return ds[len(ds) // 2] if ds else 1.0
    hidenames = {o.name for o in hide}

    def place(o, f, z, grow=1.0, thick=1.0, lift=0.0):
        c, ax, dg = axis_at(f, z)
        r = radius_at(c, ax, dg)
        n = (ax + 0.42 * cd).normalized()
        o.location = c + ax * lift
        o.rotation_euler = Vector((0, 0, 1)).rotation_difference(n).to_euler()
        R = (r * 1.12 + 0.12) * grow
        o.scale = (R, R, R * thick)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('scale', frame=f)

    sweep = lambda f: lerp(2.4, 9.8, EASE['io'](clamp((f - F_SW0) / (F_SW1 - F_SW0))))
    # riding loops
    for j, dz in enumerate((0.0, -0.7)):
        o = ring_mesh(f'18 wave loop {j}', fx, mat); outline(o, 0.02)
        for f in range(F_SW0, F_SW1 + 3):
            place(o, f, min(sweep(f) + dz, 9.2), grow=1.0 + 0.06 * math.sin(f * 1.7 + j), thick=1.0)
        key_vis(o, F_SW0 + 1 + j, F_SW1 + 2)
    # climax loops: tight at the hit, then blast outward and thin out
    for j, z in enumerate((3.2, 5.0, 6.4, 7.7)):
        o = ring_mesh(f'18 power loop {j}', fx, mat, r=0.06); outline(o, 0.02)
        f0 = F_HIT - 1 + (j > 1)
        for f in range(f0, min(N, f0 + 10) + 1):
            u = ss((f - f0) / 8.0)
            place(o, f, z, grow=1.0 + 2.2 * u, thick=1.0 - 0.6 * u, lift=0.5 * u)
        key_vis(o, f0, f0 + 9)
    s.frame_set(1)


def hue_shift_copy(obj, prefix, hexc, f0, f1):
    """Give obj its own materials whose colour shifts hue toward hexc between f0 and f1 (node 'HUESHIFT')."""
    obj.data = obj.data.copy()
    for i, sl in enumerate(obj.data.materials):
        if not sl: continue
        nm = f'{prefix} • {sl.name}'
        m = D.materials.get(nm)
        if not m:
            m = sl.copy(); m.name = nm
            nt = m.node_tree; em = [n for n in nt.nodes if n.type == 'EMISSION']
            if em and em[0].inputs['Color'].links:
                src = em[0].inputs['Color'].links[0].from_socket
                hue = nt.nodes.new('ShaderNodeMixRGB'); hue.blend_type = 'HUE'; hue.name = 'HUESHIFT'
                hue.inputs['Color2'].default_value = (*hex2lin(hexc), 1)
                sat = nt.nodes.new('ShaderNodeMixRGB'); sat.blend_type = 'SATURATION'
                sat.inputs['Color2'].default_value = (*hex2lin(hexc), 1)
                nt.links.new(src, hue.inputs['Color1']); nt.links.new(hue.outputs['Color'], sat.inputs['Color1'])
                nt.links.new(sat.outputs['Color'], em[0].inputs['Color'])
                for nd in (hue, sat):
                    nd.inputs['Fac'].default_value = 0.0; nd.inputs['Fac'].keyframe_insert('default_value', frame=f0)
                    nd.inputs['Fac'].default_value = 1.0; nd.inputs['Fac'].keyframe_insert('default_value', frame=f1)
        obj.data.materials[i] = m


def build18(OUT):
    """Transformation: red wave climbs the body with a white-hot edge, energy streaks converge, muscles swell,
    eyes ignite, double-biceps flex; climax flash flips the rays to crimson, burst + rings + shards, steam."""
    from shots_c import glow_mat
    N = 39; F_SW0, F_SW1, F_HIT = 4, 17, 26
    s = new_scene('18 • Red giant', N)
    bg = coll(s, '18 backdrop')
    rays = D.objects['Teal transformation rays'].copy(); rays.animation_data_clear(); bg.objects.link(rays)
    hue_shift_copy(rays, 'RAYS18', '#b3141c', F_HIT - 2, F_HIT + 1)
    rig, kids, mats = make_giant(s, '18 giant', prefix='GIANT18', aura=0)
    # red wave from the feet up (z 0 -> 9.6), hot edge on while it travels, rim flares at the climax
    giant_key(mats, 'SWEEP', [(f, lerp(2.4, 9.8, EASE['io'](clamp((f - F_SW0) / (F_SW1 - F_SW0))))) for f in range(1, N + 1)])
    giant_key(mats, 'HOT', [(1, 0.0), (F_SW0, 0.0), (F_SW0 + 2, 1.0), (F_SW1 - 1, 1.0), (F_SW1 + 2, 0.0)])
    giant_key(mats, 'RIM', [(1, 0.0), (F_SW1, 0.45), (F_HIT - 1, 0.7), (F_HIT + 1, 1.4), (F_HIT + 6, 0.7), (N, 0.6)])
    for o in kids.values():
        if 'Pupil' in o.name:
            o.hide_render = False; key_vis(o, None, F_SW1 - 2)
    rnd = random.Random(18)
    giant_aura(s, kids, '18 aura', [(f, max(0.0, (0.02 + 0.07 * ss((f - 8) / 12.0) + 0.2 * (ss((f - F_HIT + 1) / 1.5) - ss((f - F_HIT - 2) / 5.0)) +
                                               0.0 * ss((f - F_HIT) / 2.0)) * (1 + 0.15 * rnd.uniform(-1, 1)) * ss((f - 6) / 4.0)))
                                    for f in range(1, N + 1)])
    add_glare(s)
    k = 1.0

    def pose(f):
        sw = ss((f - F_SW0) / (F_SW1 - F_SW0))
        crouch = ss((f - 2) / 7.0) * (1 - ss((f - 16) / 6.0))
        rise = ss((f - 16) / 9.0)
        hit = ss((f - F_HIT) / 2.0)
        breath = 0.04 * math.sin(f * 0.5) * hit
        shake = 0.02 * math.sin(f * 1.3) * sw * (1 - hit)
        P = bulk(sw)
        P['Body'].update({'r': (shake, 0.45 * crouch + 0.05 * rise - 0.05 * hit, 0), 'l': (0, 0, -0.55 * crouch + 0.08 * hit + breath)})
        P['Neck'].update({'r': (0, 0.25 * crouch - 0.08 * rise, 0)})
        for i in range(1, 6):
            P[f'Neck Bend 0{i}'] = {'r': (shake, 0.02 * crouch, 0), 's': (1 + 0.05 * sw, 1 - 0.02 * sw, 1 + 0.05 * sw)}
        P['Head'] = {'r': (0, -0.35 * crouch + 0.05 * rise, 0)}
        P['Jaw'] = {'r': (0, 0.9 * crouch + 0.55 * hit + 0.08 * math.sin(f * 0.9) * crouch, 0)}
        angry(P, sw)
        e = 1.0 + 0.35 * crouch * (1 - sw) + 0.15 * (ss((f - F_SW1 + 2) / 2.0) - 0.5 * hit)
        P['Eye.L'] = {'s': e}; P['Eye.R'] = {'s': e}
        fingers(P, ss((f - 8) / 6.0))
        for sd, sg in (('L', 1), ('R', -1)):
            # build-up: fists clenched low and out; rise: double-biceps (upper arm out, forearm straight up)
            P[f'Wing.{sd}'].update({'r': (sg * lerp(-0.25, 0.15, rise), lerp(0.25, -0.2, rise), sg * lerp(0.35, 0.0, rise))})
            P[f'Wing Tip.{sd}'].update({'r': (sg * lerp(-0.2, 1.55, rise), lerp(0.4, -0.15, rise), 0)})
            P[f'Wing edge.{sd}'] = {'r': (0, lerp(0.2, 0.0, rise), 0)}
            P[f'Foot IK.{sd}'] = {'ik': (-0.3 + 0.1 * sg, sg * lerp(0.95, 1.6, sw), 1.56)}
        P['Tail Fan'] = {'r': (0, -0.6 * hit, 0), 's': 1 + 0.4 * sw}
        P['__obj__'] = {'loc': (0, 0, -1.36 * k), 'rot': (0, 0, 0), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        return P
    Animator(rig).bake(1, N, pose)
    cam = make_cam(s, '18 cam', 14.0)
    C_OFF = Vector((24, -4.5, -2.0))

    def cf(f):
        tgt = Vector((0.2, 0, 4.2 + 0.9 * ss((f - 12) / 14)))
        eye = tgt + C_OFF
        dx, dz = decay_shake(f, F_HIT, 0.32, dur=12, freq=1.1, seed=8)
        tr = 0.025 * math.sin(f * 1.1) * ss((f - 3) / 6) * (1 - ss((f - 18) / 4))
        z = 11.5 - 1.2 * ss((f - 2) / 12) + 3.2 * ss((f - 15) / 10) - 1.3 * EASE['back'](clamp((f - F_HIT) / 4)) + 0.5 * ss((f - 30) / 8)
        return tuple(eye + Vector((0, dx + tr, dz))), look_rot(eye, tgt), z
    bake_cam(cam, 1, N, cf)
    crot = Euler(look_rot(C_OFF, Vector()))
    r0 = Euler(rays.rotation_euler); sc0 = Vector(rays.scale)
    for f in range(1, N + 1):
        rays.rotation_euler = (r0.x + 0.006 * f + 0.02 * (f - 14) * ss((f - 14) / 6) + 0.25 * ss((f - F_HIT) / 6), r0.y, r0.z)
        rays.scale = sc0 * (1 + 0.08 * EASE['back'](clamp((f - F_HIT) / 4)))
        rays.keyframe_insert('rotation_euler', frame=f); rays.keyframe_insert('scale', frame=f)
    linearize(rays)
    fx = coll(s, '18 fx')
    gold = paper_mat('FX • energy gold', (1.6, 0.95, 0.2), (2.4, 1.7, 0.5))
    ember = paper_mat('FX • ember red', (1.4, 0.18, 0.06), (2.2, 0.45, 0.12))
    C = Vector((-0.6, 0, 4.6))
    # 1) converging energy streaks during the build-up
    for j in range(26):
        a = j / 26 * 2 * math.pi + rnd.uniform(-0.1, 0.1)
        d = Vector((0, math.cos(a), math.sin(a)))
        o = prim('cube', f'18 streak {j}', fx, scale=(0.02, 1.0, 0.07), mats=[gold if j % 3 else ember])
        o.rotation_euler = Euler((a, 0, 0))
        f0 = 2 + (j % 10); f1 = f0 + 7
        r_a, r_b = rnd.uniform(8.5, 11.0), rnd.uniform(1.8, 2.6)
        for f in range(f0, f1 + 1):
            u = EASE['i'](clamp((f - f0) / (f1 - f0)))
            o.location = C + d * lerp(r_a, r_b, u); o.keyframe_insert('location', frame=f)
            ln = lerp(0.4, 2.4, math.sin(math.pi * u)) * (1 - 0.6 * u)
            o.scale = (0.02, ln, 0.07 * (1 - u) + 0.01); o.keyframe_insert('scale', frame=f)
        key_vis(o, f0, f1 + 1)
    # 2) sparks popping off the body while it swells
    for j in range(16):
        b = star_burst(fx, f'18 spark {j}', spikes=4, r0=0.12, r1=0.55, mat=gold if j % 2 else ember, seed=60 + j)
        f0 = 9 + int(j * 1.3); a = rnd.uniform(0, 2 * math.pi)
        p = C + Vector((0.6, math.cos(a) * rnd.uniform(1.4, 3.2), math.sin(a) * rnd.uniform(1.6, 3.6)))
        b.location = p; b.rotation_euler = crot
        key_xf(b, f0, scale=0.05); key_xf(b, f0 + 2, scale=rnd.uniform(0.6, 1.1)); key_xf(b, f0 + 5, scale=0.02)
        key_vis(b, f0, f0 + 6)
    # 3) climax: flash card in front of the camera
    flash_m = glow_mat('FX18 • climax flash', '#fff2c4', 0.0)
    mix = [n for n in flash_m.node_tree.nodes if n.type == 'MIX_SHADER'][0]
    for f, v in ((F_HIT - 1, 0.0), (F_HIT, 0.42), (F_HIT + 1, 0.12), (F_HIT + 2, 0.0)):
        mix.inputs['Fac'].default_value = v; mix.inputs['Fac'].keyframe_insert('default_value', frame=f)
    fl = prim('plane', '18 flash card', fx, loc=(0, 0, -2.0), scale=(60, 60, 1), mats=[flash_m]); fl.parent = cam
    key_vis(fl, F_HIT - 1, F_HIT + 5)
    # 4) ink-star burst behind the giant
    for j, (sc, col) in enumerate(((7.5, 'Print black'), (6.6, 'FX • energy gold'), (5.2, 'FX • ember red'))):
        b = star_burst(fx, f'18 burst {j}', spikes=14 + 2 * j, r0=0.5, r1=1.0, mat=col, seed=80 + j)
        b.location = C + Vector((-3.0 + 0.05 * j, 0, 0.3)); b.rotation_euler = crot
        key_xf(b, F_HIT, scale=0.3 * sc); key_xf(b, F_HIT + 2, scale=sc); key_xf(b, F_HIT + 9, scale=sc * 1.12)
        key_vis(b, F_HIT, F_HIT + 9 - j)
    # 5) energy loops wrapped around the body and neck (measured from the posed giant each frame)
    body_rings(s, rig, mats, F_SW0, F_SW1, F_HIT, N, fx, gold, C_OFF)
    # 6) feather shards blasted off
    S8 = D.scenes['08 • The scream']
    shard_src = [o for o in S8.collection.objects if o.name.startswith('Scattered feather shard')]
    for j in range(16):
        o = shard_src[j % len(shard_src)].copy(); o.animation_data_clear(); fx.objects.link(o); o.parent = None
        a = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(0.25, 0.5)
        p0 = C + Vector((0.8, math.cos(a) * 1.2, math.sin(a) * 1.8))
        for f in range(F_HIT, N + 1):
            tt = f - F_HIT
            o.location = p0 + Vector((0.08 * tt, math.cos(a) * sp * tt, math.sin(a) * sp * tt - 0.01 * tt * tt))
            o.rotation_euler = (tt * 0.25, tt * 0.15 * (j % 3 - 1), a + tt * 0.2)
            o.scale = (2.0 * min(1, tt / 2.0),) * 3
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('scale', frame=f)
        key_vis(o, F_HIT)
    # 7) anger steam from the head
    puff = paper_mat('SLAM • dust cloud', *tone('#f0dfb6', 0.78, 1.1))
    for j in range(8):
        o = cloud_obj(f'18 steam {j}', fx, [puff], seed=90 + j); o.rotation_euler = crot; outline(o, 0.03)
        sd = 1 if j % 2 else -1; f0 = F_HIT + 2 + j
        base = Vector((0.5, sd * 1.0, 8.6))
        key_xf(o, f0, loc=tuple(base), scale=0.05)
        key_xf(o, f0 + 5, loc=tuple(base + Vector((0, sd * 0.9, 0.9))), scale=0.55)
        key_xf(o, min(N + 4, f0 + 14), loc=tuple(base + Vector((0, sd * 1.6, 2.4))), scale=0.02)
        key_vis(o, f0)
    s.render.filepath = OUT + '/D18/'
    return s


# ======================================================================= 19
def build19(OUT):
    s = new_scene('19 • Through the roof', 27)
    for n in ['02 • Meadow, fields and fence', '04 • Hills and sky']: link_coll(s, n)
    fh, objs, info = farm_copy(s, '19 farmhouse', 2.3, target_door=(0, 18.0))
    dc = info['door_c']
    rig, kids, mats = make_giant(s, '19 giant')
    add_glare(s)
    k = 1.25
    HX, HY = dc.x + 0.2, dc.y + 2.6
    Z = Tr((1, -9.5), (3, -8.8, 'i'), (10, -1.9, 'o3'), (25, -1.5))

    def pose(f):
        up = ss((f - 1) / 8.0)
        P = bulk(1.0)
        P['Body'].update({'r': (0.03 * math.sin(f * 1.1), -0.15, 0), 'l': (0, 0, 0)})
        P['Neck'].update({'r': (0, -0.2, 0)})
        P['Head'] = {'r': (0.05 * math.sin(f * 0.77), 0.25 - 0.1 * up, 0)}
        P['Jaw'] = {'r': (0, 0.9 + 0.1 * math.sin(f * 0.99), 0)}
        angry(P)
        fingers(P)
        for sd, sg in (('L', 1), ('R', -1)):
            P[f'Wing.{sd}'].update({'r': (sg * 2.3, -0.3, sg * 0.1)})
            P[f'Wing Tip.{sd}'].update({'r': (sg * 0.3, -0.5 * up, 0)})
        P['__obj__'] = {'loc': (HX, HY, Z(f)), 'rot': (0, 0, -math.pi / 2), 'scale': k}
        return P
    Animator(rig).bake(1, 27, pose)
    F_B = 4
    pick = lambda *ks: [o for n, o in objs.items() if n.startswith(ks)]
    house = pick('Cream gabled farmhouse')[0]
    slopes = pick('Roof slope'); seams = pick('Terracotta tile seam'); chim = pick('Chimney')
    gwin = pick('Farmhouse shutter.002', 'Pale window mullion.002')
    top = Vector((HX, HY, 5.4))
    # anticipation: the house rattles, the roof heaves up before it blows
    rnd = random.Random(191)
    for o in [house] + slopes + seams + chim + gwin:
        p0 = Vector(o.location); ph = rnd.uniform(0, 6)
        lift = 1.0 if o in slopes + seams + chim + gwin else 0.0
        for f in range(1, F_B + 1):
            a = 0.05 * f
            o.location = p0 + Vector((a * math.sin(f * 2.3 + ph), 0, lift * 0.09 * f * f / F_B + a * 0.4 * math.sin(f * 1.9 + ph)))
            o.keyframe_insert('location', frame=f)
        o.location = p0
    # the house: a V-shaped broken stump stays, everything above the notch shatters
    zc = 3.3; th = math.radians(30); cc = Vector((HX, 0, zc))
    nR = Vector((-math.sin(th), 0, math.cos(th))); nL = Vector((math.sin(th), 0, math.cos(th)))
    stump = mesh_piece(house, [(cc, -nR), (cc, -nL)], '19 house stump', fh)
    key_vis(stump, F_B); key_vis(house, None, F_B)
    for o in slopes: key_vis(o, None, F_B)
    upper = fracture([house], top + Vector((0, 0, -0.6)), n=11, seed=193, dest=fh, tag='19 wall shard',
                     extra=[[(cc, nR)], [(cc, nL), (cc, -nR)]])
    roof = fracture(slopes, top, n=12, seed=194, dest=fh, tag='19 roof shard')
    for o in upper + roof: key_vis(o, F_B)
    wood = paper_mat('INTERIOR • waxed wood', hex2lin('#5a2e14'), tuple(c * 1.1 for c in hex2lin('#a8622c')))
    planks = []
    for j in range(14):
        o = prim('cube', f'19 plank {j}', fh, loc=(HX + rnd.uniform(-2.5, 2.5), HY + rnd.uniform(-2, 1), 4.4 + rnd.uniform(0, 1.4)),
                 rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)), scale=(rnd.uniform(0.9, 1.8), 0.22, 0.09),
                 mats=[wood if j % 3 else 'FIELD • Terracotta roof'])
        outline(o, 0.03); planks.append(o); key_vis(o, F_B)
    debris(roof + seams, F_B, top + Vector((0, 0, -1.0)), power=5.0, seed=19, spin=14, g=0.06, up=1.1, horiz=(2.6, 0.5), fmax=28, shrink=14)
    debris(upper + gwin, F_B, top + Vector((0, 0, -2.2)), power=4.4, seed=195, spin=12, g=0.06, up=0.9, horiz=(2.6, 0.4),
           push=(0, -0.1, 0), fmax=28, shrink=14)
    debris(chim, F_B, top + Vector((-1.5, 0, -0.5)), power=3.4, seed=196, spin=6, g=0.05, up=1.0, horiz=(1.8, 0.2), fmax=28)
    debris(planks, F_B, top + Vector((0, 0, -1.5)), power=4.6, seed=192, spin=14, g=0.06, up=1.0, horiz=(2.4, 0.6), fmax=28, shrink=16)
    # cracks racing down the front wall from the broken notch
    front_y = min(v.co.y + stump.location.y for v in stump.data.vertices) - 0.04
    ink = D.materials['Print black']
    for j, x0 in enumerate((-3.0, -1.6, -0.5, 0.9, 2.2, 3.2)):
        x = HX + x0; z = zc + math.tan(th) * abs(x0) - 0.05
        pts = [Vector((x, front_y, z))]
        for q in range(4):
            pts.append(pts[-1] + Vector((rnd.uniform(-0.35, 0.35), 0, -rnd.uniform(0.3, 0.6))))
        vs, fs = [], []
        for q, p in enumerate(pts):
            w = 0.07 * (1 - q / len(pts)) + 0.01
            vs += [tuple(p - Vector((0, 0, 0)) - Vector((w, 0, 0)) - Vector((0, 0, 0))), tuple(p + Vector((w, 0, 0)))]
        for q in range(len(pts) - 1):
            fs.append((2 * q, 2 * q + 1, 2 * q + 3, 2 * q + 2))
        o0 = pts[0]
        cr = mesh_obj(f'19 crack {j}', [tuple(Vector(v) - o0) for v in vs], fs, [ink], fh); cr.location = o0
        key_xf(cr, F_B, scale=(1, 1, 0.05)); key_xf(cr, F_B + 3, scale=(1, 1, 1.0)); key_vis(cr, F_B)
    # ink burst behind the roofline, dust boiling out of the hole and the windows
    crot = Euler(look_rot(Vector((-2.5, -24, 1.2)), Vector()))
    for j, (sc, col) in enumerate(((7.0, 'Print black'), (6.0, 'FIELD • Sunlit harvest'), (4.4, 'FX • ember red'))):
        b = star_burst(fh, f'19 burst {j}', spikes=13 + 2 * j, r0=0.5, r1=1.0, mat=col, seed=70 + j)
        b.location = top + Vector((0, 3.0 - 0.05 * j, 0.6)); b.rotation_euler = crot
        key_xf(b, F_B, scale=0.25 * sc); key_xf(b, F_B + 2, scale=sc); key_xf(b, F_B + 8, scale=sc * 1.1)
        key_vis(b, F_B, F_B + 9 - j)
    puff = paper_mat('SLAM • dust cloud', *tone('#f0dfb6', 0.78, 1.1))
    for j in range(14):
        o = cloud_obj(f'19 dust {j}', fh, [puff], seed=300 + j); o.rotation_euler = (math.pi / 2, 0, 0); outline(o, 0.04)
        a = math.pi * (j + 0.5) / 14; d = Vector((math.cos(a), 0, math.sin(a) * 0.6))
        base = Vector((HX, front_y - 0.5, zc + 0.6)) + Vector((math.cos(a) * 3.2, 0, math.sin(a) * 1.2))
        f0 = F_B + rnd.randint(0, 2); r = rnd.uniform(0.7, 1.2)
        key_xf(o, f0, loc=tuple(base), scale=0.1)
        key_xf(o, f0 + 5, loc=tuple(base + d * rnd.uniform(1.0, 1.8)), scale=r)
        key_xf(o, min(28, f0 + 22), loc=tuple(base + d * rnd.uniform(2.2, 3.0) + Vector((0, 0, 0.8))), scale=0.05)
        key_vis(o, f0)
    cam = make_cam(s, '19 cam', 15.0)

    def cf(f):
        w = EASE['io'](clamp((f - 3) / 11.0))
        tgt = Vector((dc.x + 0.4, dc.y, lerp(5.6, 6.5, w) + 0.1 * ss((f - 14) / 11)))
        eye = tgt + Vector((-2.5, -24, 1.2))
        dx, dz = decay_shake(f, 4, 0.35, dur=16, freq=1.1, seed=9)
        return tuple(eye + Vector((dx, 0, dz))), look_rot(eye, tgt, roll=0.008 * dx), lerp(13.0, 20.3, w) + 0.4 * ss((f - 14) / 11)
    bake_cam(cam, 1, 27, cf)
    s.render.filepath = OUT + '/D19/'
    return s


# ======================================================================= village shots
def village_scene(name, n, copy_village=False):
    s = new_scene(name, n)
    for cn in ['01 • Sky and dawn', '03 • Terracotta roof']: link_coll(s, cn)
    objs = None
    if copy_village:
        dest = coll(s, name[:2] + ' village copy')
        objs = copy_objects(D.collections['02 • Village and foliage'].all_objects, dest, suffix=' ' + name[:2])
    else:
        link_coll(s, '02 • Village and foliage')
    add_glare(s, 1.7)
    return s, objs


def build20(OUT):
    s, _ = village_scene('20 • Giant over the town', 41)
    rig, kids, mats = make_giant(s, '20 giant')
    k = 1.45; RX, RY = 0.6, 9.0; RZ = -4.5

    def pose(f):
        P = bulk(1.0)
        roar = ss((f - 26) / 5.0)
        sway = math.sin(f * 0.16)
        pound = [ss((f - a) / 2.5) - ss((f - a - 4) / 4.0) for a in (4, 12, 20)]
        P['Body'].update({'r': (0.05 * sway, -0.12 - 0.2 * roar, 0.06 * sway), 'l': (0, 0, -0.2 + 0.05 * math.sin(f * 0.4))})
        P['Neck'].update({'r': (0, -0.05 - 0.1 * roar, 0.05 * sway)})
        for i in range(1, 6): P[f'Neck Bend 0{i}'] = {'r': (0.02 * sway, -0.05 * roar, 0)}
        P['Head'] = {'r': (0.04 * math.sin(f * 0.85) * roar, -0.22 * roar + 0.15, 0)}
        P['Jaw'] = {'r': (0, 0.25 + 1.1 * roar + 0.1 * math.sin(f * 1.08) * roar, 0)}
        angry(P)
        fingers(P)
        for sd, sg, pp in (('L', 1, pound[0] + pound[2]), ('R', -1, pound[1])):
            up = roar
            P[f'Wing.{sd}'].update({'r': (sg * lerp(1.0 - 0.5 * pp, 2.4, up), lerp(-0.6 - 0.5 * pp, -0.2, up), sg * lerp(0.6 * pp, 0.2, up))})
            P[f'Wing Tip.{sd}'].update({'r': (sg * 0.2, lerp(-1.4 + 0.6 * pp, -0.6, up), 0)})
            P[f'Foot IK.{sd}'] = {'ik': (-0.3, sg * 1.5, 1.56)}
        P['__obj__'] = {'loc': (RX, RY, RZ), 'rot': (0, 0, -math.pi / 2), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        return P
    Animator(rig).bake(1, 41, pose)
    cam = make_cam(s, '20 cam', 6.0)
    head_z = RZ + k * 8.3

    def cf(f):
        w = EASE['io5'](clamp((f - 2) / 36.0))
        tgt = Vector((RX * (1 - w), RY, lerp(head_z - 0.2, 5.4, w)))
        eye = tgt + Vector((0, -29, lerp(-4.0, 1.2, w)))
        dx, dz = decay_shake(f, 28, 0.18, dur=12, freq=1.2, seed=10)
        for a in (4, 12, 20):
            ex, ez = decay_shake(f, a + 2, 0.08, dur=6, seed=a); dx += ex; dz += ez
        return tuple(eye + Vector((dx, 0, dz))), look_rot(eye, tgt), lerp(7.0, 20.0, w)
    bake_cam(cam, 1, 41, cf)
    sky_push_back(s, '01 • Sky and dawn', s.camera, 7.5)
    s.render.filepath = OUT + '/D20/'
    return s


# ---------------------------------------------------------------- explosions that leave a hole
def house_parts(objs, card_name, sfx):
    """All print layers of one village house (by its gable card bbox). Returns (cards, small bits)."""
    g = [o for o in objs.values() if o.name == f'Gable ink silhouette{card_name} {sfx}'][0]
    bb = [g.matrix_world @ Vector(c) for c in g.bound_box]
    x0, x1 = min(p.x for p in bb) - 0.05, max(p.x for p in bb) + 0.05; yg = bb[0].y
    cards, bits = [], []
    for o in objs.values():
        if o.type != 'MESH' or o.name.startswith(('Leaf', 'Green leaf')): continue
        c = sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) / 8
        if x0 <= c.x <= x1 and abs(c.y - yg) < 0.12:
            (bits if o.name.startswith('Shutter slat') else cards).append(o)
    zt = max((o.matrix_world @ Vector(v)).z for o in cards for v in o.bound_box)
    return cards, bits, (x0, x1, yg, zt)


def palm_parts(objs, ids, sfx):
    import re
    out = []
    for o in objs.values():
        m = re.match(r'(?:Leaf ink silhouette|Leaf midrib)\.(\d+) ' + sfx + '$', o.name)
        if m and int(m.group(1)) in ids: out.append(o); continue
        m = re.match(r'Green leaf print\.(\d+) ' + sfx + '$', o.name)
        if m and int(m.group(1)) // 2 in ids: out.append(o)
    return out


RUIN_ZB = 1.05


def _stump_cuts(hx, zb, th):
    cc = Vector((hx, 0, zb))
    nR = Vector((-math.sin(th), 0, math.cos(th))); nL = Vector((math.sin(th), 0, math.cos(th)))
    return cc, nR, nL


def ruin(fx, cards, box, hx, tag, F_on, N, seed=0, smoke_from=None):
    """What is left: jagged V-shaped stumps of the walls, glowing torn edges, a smouldering rubble mound,
    licking flames and a smoke column rising until the end of the shot."""
    x0, x1, yg, zt = box
    rnd = random.Random(seed)
    zb = RUIN_ZB; th = math.radians(38)
    cc, nR, nL = _stump_cuts(hx, zb, th)
    stumps = [p for p in (mesh_piece(o, [(cc, -nR), (cc, -nL)], f'{tag} stump {o.name[:16]}', fx) for o in cards) if p]
    for o in stumps: key_vis(o, F_on)
    ember = paper_mat('FX • ember glow', (2.4, 0.7, 0.12), (3.0, 1.3, 0.3))
    soot = paper_mat('FX • soot', *tone('#231512', 0.7, 1.1))
    smoke = paper_mat('FX • smoke', *tone('#8a7a70', 0.72, 1.08))
    # glowing torn edge along the V cut
    for sd in (-1, 1):
        L = (x1 - x0) / 2 + 0.3; pts = []
        for q in range(9):
            u = q / 8; x = hx + sd * L * u
            pts.append(Vector((x, yg - 0.07, zb + math.tan(th) * L * u + rnd.uniform(-0.06, 0.06))))
        vs = []; fs = []
        for q, p in enumerate(pts):
            w = 0.07 + 0.03 * rnd.random(); vs += [tuple(p + Vector((0, 0, -w))), tuple(p + Vector((0, 0, w)))]
        for q in range(len(pts) - 1): fs.append((2 * q, 2 * q + 2, 2 * q + 3, 2 * q + 1))
        e = mesh_obj(f'{tag} torn edge {sd}', vs, fs, [ember], fx); key_vis(e, F_on)
    # rubble mound: jagged dark heap with an ember rim, in front of the stumps
    W = (x1 - x0) * 0.62; vs = [(hx, yg - 0.1, 0.2)]
    n = 18
    for i in range(n + 1):
        a = math.pi * i / n; r = W * (0.8 + 0.25 * rnd.random())
        vs.append((hx - math.cos(a) * r, yg - 0.1, 0.2 + math.sin(a) * (0.9 + 0.5 * rnd.random()) * (0.4 + 0.6 * math.sin(a))))
    fs = [(0, i, i + 1) for i in range(1, n + 1)]
    heap = mesh_obj(f'{tag} rubble', vs, fs, [soot], fx)
    rim = mesh_obj(f'{tag} rubble rim', [(x, y + 0.03, z if i == 0 else z + 0.12) for i, (x, y, z) in enumerate(vs)], fs, [ember], fx)
    for o in (heap, rim):
        key_xf(o, F_on, scale=(1, 1, 0.2)); key_xf(o, F_on + 4, scale=(1, 1, 1)); key_vis(o, F_on)
    for o in (heap,): outline(o, 0.03)
    # flames licking up from the rubble (flicker by rescaling every other frame)
    fire = paper_mat('FX • fire', (2.0, 0.75, 0.12), (2.8, 1.3, 0.25))
    for j in range(7):
        x = hx + rnd.uniform(-W * 0.8, W * 0.8)
        fl = mesh_obj(f'{tag} flame {j}', [(-0.25, 0, 0), (0.25, 0, 0), (rnd.uniform(-0.15, 0.15), 0, 1.0), (0.12, 0, 0.45), (-0.12, 0, 0.5)],
                      [(0, 1, 3), (0, 3, 2), (0, 2, 4)], [fire], fx)
        fl.location = (x, yg - 0.15, 0.8 + 0.3 * rnd.random()); outline(fl, 0.03)
        h = rnd.uniform(0.6, 1.3)
        for f in range(F_on, N + 1):
            k = h * (0.75 + 0.45 * rnd.random()) * min(1, (f - F_on + 1) / 3)
            fl.scale = (0.9 + 0.3 * rnd.random(), 1, k); fl.keyframe_insert('scale', frame=f)
        key_vis(fl, F_on)
    # smoke column: puffs keep rising from the heap and spreading
    f_start = F_on if smoke_from is None else smoke_from
    for j in range(14):
        o = cloud_obj(f'{tag} smoke {j}', fx, [smoke], seed=500 + j + seed); o.rotation_euler = (math.pi / 2, 0, rnd.uniform(-0.4, 0.4))
        outline(o, 0.03)
        f0 = f_start + j * 3 - 18; base = Vector((hx + rnd.uniform(-0.6, 0.6), yg + 0.2, 1.4))
        drift = Vector((rnd.uniform(0.2, 0.6), 0, 0))
        for f in range(max(f0, 1), N + 1):
            u = (f - f0) / 26.0
            if u > 1.15: break
            o.location = base + Vector((0, 0, 4.2 * u)) + drift * u * 2; o.scale = (max(0.02, (0.6 + 1.2 * u) * (1 - ss((u - 0.8) / 0.35))),) * 3
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
        key_vis(o, max(f0, F_on, 1), f0 + 31)
    return stumps


def blast(s, cam, fx, cards, bits, box, hit, F, N, tag, seed=0, away=Vector((1, 0, 0)), size=1.0, crot=None, extra_shatter=()):
    """Full explosion at frame F: 1-frame ink impact frame + white flash, fireball (core/flame/ember) turning
    into a rising smoke mushroom, ground shockwave, screen-facing shock circle, embers, shards of the house
    and leaves a ruin (stumps, rubble, flames, smoke)."""
    from shots_c import glow_mat, screen_layer, screen_pt
    x0, x1, yg, zt = box
    rnd = random.Random(seed)
    hx = hit.x
    # --- the house shatters above the V-shaped stump
    zb = RUIN_ZB; th = math.radians(38); cc, nR, nL = _stump_cuts(hx, zb, th)
    upper = fracture(cards, Vector((hx, 0, hit.z)), n=11, seed=seed + 1, dest=fx, tag=f'{tag} shard', extra=[[(cc, nR)], [(cc, nL), (cc, -nR)]])
    upper += fracture(list(extra_shatter), Vector((hx, 0, hit.z)), n=4, seed=seed + 2, dest=fx, tag=f'{tag} leaf')
    for o in cards + list(bits) + list(extra_shatter): key_vis(o, None, F)
    for o in upper: key_vis(o, F)
    debris(upper, F, Vector((hx, yg, hit.z)) - away * 1.4 + Vector((0, 0, -1.0)), power=4.4 * size, seed=seed, spin=15, g=0.06,
           horiz=(2.6, 0.3), up=0.85, fmax=N + 1, push=tuple(away * 0.3 + Vector((0, -0.12, 0))), shrink=16)
    ruin(fx, cards, box, hx, tag, F, N, seed=seed)
    # --- fireball
    core = paper_mat('FX • fire core', (2.6, 2.3, 1.3), (3.4, 3.1, 2.0))
    fire = paper_mat('FX • fire', (2.0, 0.75, 0.12), (2.8, 1.3, 0.25))
    red = paper_mat('FX • ember red', (1.4, 0.18, 0.06), (2.2, 0.45, 0.12))
    smoke = paper_mat('FX • smoke', *tone('#8a7a70', 0.72, 1.08))
    layers = [(core, 5, 0.95, -1.6, (0, 2, 5, 8)), (fire, 7, 1.35, -1.3, (0, 2, 7, 11)),
              (red, 7, 1.6, -1.0, (1, 3, 9, 14)), (smoke, 8, 1.1, 0.3, (4, 9, None, None))]
    c0 = Vector((hx, yg, hit.z + 0.3))
    for li, (mat, cnt, R, dy, (a, b, c, d)) in enumerate(layers):
        for j in range(cnt):
            o = cloud_obj(f'{tag} fireball {li}.{j}', fx, [mat], seed=seed * 10 + li * 20 + j); o.rotation_euler = (math.pi / 2, 0, rnd.uniform(0, 6))
            if li: outline(o, 0.035)
            ang = rnd.uniform(0, 2 * math.pi); off = Vector((math.cos(ang) * R * 0.55, dy, math.sin(ang) * R * 0.45 + 0.3 * li)) * size
            r = R * rnd.uniform(0.7, 1.0) * size
            key_xf(o, F + a, loc=tuple(c0), scale=0.15)
            key_xf(o, F + b, loc=tuple(c0 + off), scale=r)
            if c is not None:
                key_xf(o, F + c, loc=tuple(c0 + off * 1.25 + Vector((0, 0, 0.9))), scale=r * 1.1)
                key_xf(o, F + d, loc=tuple(c0 + off * 1.4 + Vector((0, 0, 1.8))), scale=0.02)
                key_vis(o, F + a, F + d + 1)
            else:      # smoke mushroom keeps rising and spreading to the end
                top = c0 + away * 1.2 + Vector((off.x * 1.3, off.y, 4.0 + 0.8 * math.sin(ang) + 0.3 * j / cnt))
                key_xf(o, N, loc=tuple(top + Vector((0, 0, 0.8))), scale=r * 1.25)
                key_vis(o, F + a)
    # --- shockwaves
    cream = paper_mat('FX • shock cream', (1.5, 1.4, 1.1), (1.9, 1.8, 1.45))
    for j in range(2):
        g = ring_mesh(f'{tag} ground wave {j}', fx, cream, r=0.07); g.location = (hx, yg - 0.3, 0.15)
        key_xf(g, F + j * 2, scale=(0.6, 0.4, 1)); key_xf(g, F + j * 2 + 9, scale=(11 * size, 3.5 * size, 0.3)); key_vis(g, F + j * 2, F + j * 2 + 10)
        o = ring_mesh(f'{tag} shock circle {j}', fx, cream if j else D.materials['Print black'], r=0.05); outline(o, 0.02)
        o.location = c0 + Vector((0, -2.0, 0)); o.rotation_euler = crot
        key_xf(o, F + j, scale=(0.4, 0.4, 1)); key_xf(o, F + j + 6, scale=(3.8 * size, 3.8 * size, 0.4)); key_vis(o, F + j, F + j + 7)
    dome_m = glow_mat(f'FX • {tag} dome', '#fff1c8', 0.0)
    mx = [n_ for n_ in dome_m.node_tree.nodes if n_.type == 'MIX_SHADER'][0]
    for f_, v in ((F, 0.0), (F + 1, 0.3), (F + 4, 0.0)):
        mx.inputs['Fac'].default_value = v; mx.inputs['Fac'].keyframe_insert('default_value', frame=f_)
    dome = prim('sphere', f'{tag} dome', fx, loc=tuple(c0), mats=[dome_m])
    key_xf(dome, F, scale=0.5); key_xf(dome, F + 4, scale=5.5 * size); key_vis(dome, F, F + 5)
    # --- embers
    gold = paper_mat('FX • energy gold', (1.6, 0.95, 0.2), (2.4, 1.7, 0.5))
    for j in range(26):
        o = prim('cube', f'{tag} ember {j}', fx, scale=(0.12, 0.12, 0.12), mats=[gold if j % 2 else red])
        v = Vector((rnd.uniform(-1, 1) * 0.55 + away.x * 0.25, -rnd.uniform(0.05, 0.25), rnd.uniform(0.25, 0.7))) * size
        for f_ in range(F, min(N, F + 24) + 1):
            tt = f_ - F
            o.location = c0 + v * tt + Vector((0, 0, -0.022 * tt * tt)); o.rotation_euler = (tt * 0.4, tt * 0.3, j)
            o.scale = (0.13 * (1 - tt / 26),) * 3
            o.keyframe_insert('location', frame=f_); o.keyframe_insert('rotation_euler', frame=f_); o.keyframe_insert('scale', frame=f_)
        key_vis(o, F, F + 24)
    # --- impact frame: one frame of black with a white burst at the hit, then a white flash
    scr = screen_layer(s, cam, 1, N)
    hp = screen_pt(s, cam, c0, F)
    blk = prim('plane', f'{tag} impact black', fx, loc=(0, 0, 0.01), scale=(1.3, 0.8, 1), mats=['Print black']); blk.parent = scr
    key_vis(blk, F, F + 1)
    wm = paper_mat('FX • impact white', (2.2, 2.15, 2.0), (2.6, 2.55, 2.4))
    st = star_burst(fx, f'{tag} impact star', spikes=17, r0=0.22, r1=1.0, mat=wm, seed=seed + 9); st.parent = scr
    st.location = (hp.x, hp.y, 0.02); st.scale = (0.55,) * 3; key_vis(st, F, F + 1)
    fm = glow_mat(f'FX • {tag} flash', '#fff6dc', 0.0)
    mix = [n_ for n_ in fm.node_tree.nodes if n_.type == 'MIX_SHADER'][0]
    for f_, v in ((F, 0.0), (F + 1, 0.5), (F + 2, 0.2), (F + 3, 0.0)):
        mix.inputs['Fac'].default_value = v; mix.inputs['Fac'].keyframe_insert('default_value', frame=f_)
    fl = prim('plane', f'{tag} flash', fx, loc=(0, 0, 0.03), scale=(1.3, 0.8, 1), mats=[fm]); fl.parent = scr
    key_vis(fl, F + 1, F + 5)
    s.frame_set(1)


def build21(OUT):
    s, objs = village_scene('21 • The punch', 35, copy_village=True)
    rig, kids, mats = make_giant(s, '21 giant')
    k = 1.45; RX, RY = -1.6, 9.0; RZ = -4.5

    def centre(o):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return sum(bb, Vector()) / 8
    cards, bits, box = house_parts(objs, '.002', '21')
    palms = palm_parts(objs, {4, 5, 6, 7}, '21')
    print('PUNCH house', len(cards), len(bits), 'palms', len(palms), [round(v, 2) for v in box])
    target = Vector((5.1, 5.4, 1.6))
    Mrig = Matrix.Translation((RX, RY, RZ)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Scale(k, 4)
    tgt_a = Mrig.inverted() @ target
    pbR = rig.pose.bones['Wing.R']
    sh = pbR.bone.head_local; rest_dir = (pbR.bone.tail_local - sh).normalized()
    to_t = tgt_a - sh
    q_hit = rest_dir.rotation_difference(to_t.normalized()).to_euler('XYZ')
    st_hit = to_t.length / (1.078 * 0.95 * 1.45 + 0.989 + 0.437 + 0.4)
    up_dir = rest_dir.rotation_difference(Vector((0.3, -0.6, 1.0)).normalized()).to_euler('XYZ')
    print('PUNCH stretch', st_hit)
    F_HIT = 21; W = 16

    def pose(f):
        P = bulk(1.0)
        wind = ss((f - 1) / (W - 2.0)); tense = 0.03 * math.sin(f * 1.4) * wind * (1 - ss((f - W) / 2.0))
        strike = clamp((f - W) / (F_HIT - W)) ** 2
        rec = ss((f - F_HIT - 6) / 12.0)
        P['Body'].update({'r': (tense, -0.15 * wind + 0.45 * strike - 0.2 * rec, -0.35 * wind + 0.6 * strike - 0.2 * rec), 'l': (0, 0, -0.2)})
        P['Neck'].update({'r': (0, 0.15 * strike, 0.1 * strike)})
        P['Head'] = {'r': (0, -0.1 + 0.15 * strike, 0.3 * strike)}
        P['Jaw'] = {'r': (0, 0.4 + 0.6 * strike * (1 - rec), 0)}
        angry(P)
        fingers(P)
        aim = tuple(lerp(tuple(up_dir), tuple(q_hit), strike))
        stretch = lerp(1.0, st_hit, strike) * (1 - 0.25 * rec)
        P['Wing.R'].update({'r': aim, 's': (1.6, 0.95 * stretch, 1.6)})
        P['Wing Tip.R'].update({'r': (0, lerp(-1.6, 0.0, strike), 0), 's': (1.25, stretch, 1.25)})
        P['Wing edge.R'] = {'r': (0, 0, 0)}
        P['Wing.L'].update({'r': (1.0, -0.4, 0.3)}); P['Wing Tip.L'].update({'r': (0.2, -1.2, 0)})
        for sd in 'LR':
            P[f'Foot IK.{sd}'] = {'ik': (-0.3, (1.5 if sd == 'L' else -1.5), 1.56)}
        P['__obj__'] = {'loc': (RX, RY, RZ), 'rot': (0, 0, -math.pi / 2), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        return P
    Animator(rig).bake(1, 35, pose)
    fx = coll(s, '21 fx')
    cam = make_cam(s, '21 cam', 9.5)
    ceye = Vector((1.2, -25.0, 6.7)); ctgt = Vector((2.0, 6.0, 4.7))

    def cf(f):
        tgt = ctgt + Vector((0, 0, 0.8 * (1 - ss((f - W) / 4)) - 0.3 * ss((f - W - 2) / 4) + 0.9 * ss((f - F_HIT - 6) / 13)))
        eye = tgt + (ceye - ctgt)
        dx, dz = decay_shake(f, F_HIT, 0.85, dur=18, freq=1.2, seed=11)
        return tuple(eye + Vector((dx, 0, dz))), look_rot(eye, tgt, roll=0.015 * dx), 17.0 - 2.3 * ss((f - 1) / (W + 2.0)) + 0.8 * EASE['back'](clamp((f - F_HIT) / 4))
    bake_cam(cam, 1, 35, cf)
    crot = Euler(look_rot(ceye, ctgt))
    blast(s, cam, fx, cards, bits, box, target, F_HIT, 35, '21', seed=21, away=Vector((1, 0, 0)), size=1.0, crot=crot, extra_shatter=palms)
    sky_push_back(s, '01 • Sky and dawn', s.camera, 6.0)
    s.render.filepath = OUT + '/D21/'
    return s


def build22(OUT):
    s, _ = village_scene('22 • Burning eye', 20)
    rig, kids, mats = make_giant(s, '22 giant', aura=0)
    k = 1.45; RX, RY, RZ = 0.6, 9.0, -2.6
    YAW = -math.pi / 2 + 0.25

    def pose(f):
        P = bulk(1.0)
        angry(P, 1.1)
        e = 1.0 + 0.05 * math.sin(f * 1.48)
        P['Eye.L'] = {'s': e}; P['Eye.R'] = {'s': e}
        P['Jaw'] = {'r': (0, 0.15, 0)}
        for sd in 'LR': P[f'Wing.{sd}'].update({'r': ((1 if sd == 'L' else -1) * 0.6, -0.3, 0)})
        back = ss((f - 4) / 14.0)
        P['__obj__'] = {'loc': (RX, RY + 3.0 * back, RZ + 0.4 * back), 'rot': (0, 0, YAW), 'scale': k}
        return P
    Animator(rig).bake(1, 20, pose)
    Mr = Matrix.Translation((RX, RY, RZ)) @ Matrix.Rotation(YAW, 4, 'Z') @ Matrix.Scale(k, 4)
    eyeR = Mr @ rig.pose.bones['Eye.R'].bone.head_local
    eyeL = Mr @ rig.pose.bones['Eye.L'].bone.head_local
    cam = make_cam(s, '22 cam', 1.3)

    def cf(f):
        back = ss((f - 4) / 14.0)
        tgt = eyeR.lerp((eyeR + eyeL) / 2 + Vector((0, 3.0, 0.4)), back)
        eye = tgt + Vector((0.0, -30, 0.3))
        jx = 0.01 * math.sin(f * 1.5) * (1 - back)
        return tuple(eye + Vector((jx, 0, 0))), look_rot(eye, tgt), lerp(2.6, 7.0, EASE['io5'](back))
    bake_cam(cam, 1, 20, cf)
    sky_push_back(s, '01 • Sky and dawn', s.camera, 6.5)
    s.render.filepath = OUT + '/D22/'
    return s


def build23(OUT):
    """Storyboard shot 23 (54 f): giant stays planted, the long neck whips in an arc and smashes a house on the right."""
    import re
    N = 53; F_HIT = 18; W = F_HIT - 5; SOLVE = 12
    s, objs = village_scene('23 • Neck lash', N, copy_village=True)
    rig, kids, mats = make_giant(s, '23 giant')
    k = 1.45; RY = 5.3
    pos = [-4.6, -3.2]                       # rig x, z
    curl = [1.0]                             # neck curl gain (solved so the beak lands on the target roof)

    def centre(o):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return sum(bb, Vector()) / 8
    # the victim: the cream cottage right of centre (house .002) -- clear the palm that hides it
    for o in objs.values():
        if re.match(r'(Leaf ink silhouette|Leaf midrib)\.00[4-7] 23$|Green leaf print\.0(0[89]|1[0-5]) 23$', o.name):
            o.hide_render = True; o.hide_viewport = True                  # palm already blown away by the punch
    old_cards, old_bits, old_box = house_parts(objs, '.002', '23')        # cottage destroyed in shot 21
    for o in old_cards + old_bits: o.hide_render = True; o.hide_viewport = True
    cards, bits, box = house_parts(objs, '.004', '23')                    # the tall house next to it is the victim
    print('LASH house', len(cards), len(bits), [round(v, 2) for v in box])
    target = Vector(((box[0] + box[1]) / 2, RY, 2.5))

    def pose(f):
        P = bulk(1.0)
        cock = ss((f - 1) / (W - 0.0))
        strike = clamp((f - W) / (F_HIT - W)) ** 1.7
        t = max(0.0, f - F_HIT)
        rec = math.exp(-t / 4.0) * math.sin(t * 0.9) if f >= F_HIT else 0.0      # bounce on impact
        tug = ss((f - N + 11) / 12.0)                                                 # starts to yank the head back
        a = lerp(-cock, 1.0, strike)
        P['Body'].update({'r': (0, 0.12 * a - 0.18 * cock * (1 - strike) + 0.04 * rec - 0.04 * tug, 0), 'l': (0, 0, -0.15 - 0.1 * strike)})
        P['Neck'].update({'r': (0, lerp(-0.35 * cock, 0.3, strike) + 0.03 * rec - 0.04 * tug, 0)})
        for i in range(1, 6):
            d = clamp((f - W - i * 0.45) / (F_HIT - W - 5 * 0.45)) ** 1.6
            ai = lerp(-cock, 1.0, d)
            th = lerp(-0.06 * cock, (0.1 + 0.05 * i) * curl[0], d)
            P[f'Neck Bend 0{i}'] = {'r': (0, th - 0.04 * rec * i / 5 - 0.05 * tug * i / 5, 0), 's': (1, 1 + 0.14 * d - 0.05 * rec - 0.02 * tug, 1)}
        P['Head'] = {'r': (0, lerp(-0.3 * cock, 0.3, strike) - 0.1 * tug, 0)}
        P['Jaw'] = {'r': (0, 0.25 + 0.6 * cock * (1 - strike) + 0.2 * strike, 0)}
        angry(P)
        fingers(P)
        for sd, sg in (('L', 1), ('R', -1)):
            P[f'Wing.{sd}'].update({'r': (sg * (0.7 + 0.3 * strike), -0.4 - 0.4 * strike, sg * 0.4)})
            P[f'Wing Tip.{sd}'].update({'r': (0, -1.2 + 0.3 * strike, 0)})
            P[f'Foot IK.{sd}'] = {'ik': (-0.6 * sg + 0.3, sg * 1.4, 1.56)}
        P['__obj__'] = {'loc': (pos[0], RY, pos[1]), 'rot': (0, 0, 0), 'scale': k}
        P['__props__'] = {'Leg IK L': 1.0, 'Leg IK R': 1.0}
        return P

    def head_at(f, sub=0.0):
        bpy.context.window.scene = s; s.frame_set(f, subframe=sub)
        dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg)
        return r.matrix_world @ r.pose.bones['Head'].tail
    for it in range(SOLVE):
        Animator(rig).bake(1, N, pose)
        h = head_at(F_HIT)
        pos[0] += target.x - h.x
        nc = curl[0] + 0.08 * (h.z - target.z); curl[0] = max(0.3, min(1.6, nc))
        if nc != curl[0]: pos[1] += 0.8 * (target.z - h.z)
    Animator(rig).bake(1, N, pose)
    print('LASH head at hit', tuple(round(v, 2) for v in head_at(F_HIT)), 'rig', pos, 'curl', curl)
    path = [head_at(f, q / 4.0) for f in range(W + 2, F_HIT) for q in range(4)] + [head_at(F_HIT)]

    fx = coll(s, '23 fx')
    cam = make_cam(s, '23 cam', 22.0)
    ceye_off = Vector((0, -30, 1.4))

    def cf(f):
        follow = ss((f - W + 4) / 12.0)
        tgt = Vector((0.2 + 1.2 * follow, RY, 5.0 - 0.3 * follow))
        dx, dz = decay_shake(f, F_HIT, 0.9, dur=18, freq=1.1, seed=23)
        osc = 23.5 - 1.0 * follow + 0.9 * EASE['back'](clamp((f - F_HIT) / 4.0)) - 0.6 * ss((f - F_HIT - 7) / 34)
        eye = tgt + ceye_off
        return tuple(eye + Vector((dx, 0, dz))), look_rot(eye, tgt, roll=0.012 * dx), osc
    bake_cam(cam, 1, N, cf)
    crot = Euler(look_rot(ceye_off, Vector()))

    # arc smear lines tracing the head's path (drawn on during the strike, wiped off after)
    for j, (off, w, mat) in enumerate(((0.0, 0.09, 'Print black'), (0.55, 0.05, 'FIELD • Sunlit harvest'), (-0.5, 0.05, 'Print black'))):
        cu = D.curves.new(f'23 smear {j}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = w; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(len(path) - 1)
        for i, p in enumerate(path):
            c = p + Vector((0, -0.6 - 0.1 * j, 0)) + Vector((0, 0, off)) * (1 - i / len(path)) * 2
            sp.points[i].co = (c.x, c.y, c.z, 1)
        cu.materials.append(D.materials[mat])
        o = D.objects.new(cu.name, cu); fx.objects.link(o)
        for f, a, b in ((W - 1, 0, 0), (F_HIT, 0, 1), (F_HIT + 2, 0.25, 1), (F_HIT + 8, 1, 1)):
            cu.bevel_factor_start = a; cu.bevel_factor_end = b
            cu.keyframe_insert('bevel_factor_start', frame=f); cu.keyframe_insert('bevel_factor_end', frame=f)
        key_vis(o, W, F_HIT + 9)

    ruin(fx, old_cards, old_box, 5.1, '23 old', 1, N, seed=7, smoke_from=1)
    blast(s, cam, fx, cards, bits, box, target, F_HIT, N, '23', seed=23, away=Vector((1, 0, 0)), size=1.15, crot=crot)
    sky_push_back(s, '01 • Sky and dawn', s.camera, 4.0)
    s.render.filepath = OUT + '/D23/'
    return s


ALL = ['build17', 'build18', 'build19', 'build20', 'build21', 'build22', 'build23']
