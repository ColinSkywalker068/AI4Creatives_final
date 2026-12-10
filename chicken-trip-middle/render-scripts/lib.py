# Shared helpers for building the Chicken Trip 20-40 s shots inside the project's .blend
import bpy, math, random
from mathutils import Vector, Matrix, Euler, Quaternion
D = bpy.data
SRC = D.scenes['10 • Fall from the sky']
RIG0 = D.objects['Stretch Rooster Rig.005']

# ---------------------------------------------------------------- easing / tracks
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def sss(x): x = clamp(x); return x * x * x * (x * (x * 6 - 15) + 10)
EASE = {
    'io': ss, 'io5': sss, 'lin': lambda u: u,
    'i': lambda u: u * u, 'i3': lambda u: u ** 3,
    'o': lambda u: 1 - (1 - u) ** 2, 'o3': lambda u: 1 - (1 - u) ** 3,
    'back': lambda u: 1 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2,
    'back2': lambda u: 1 + 4.0 * (u - 1) ** 3 + 3.0 * (u - 1) ** 2,
    'elastic': lambda u: 1 - math.exp(-6 * u) * math.cos(u * 11) if u < 1 else 1,
    'hold': lambda u: 0.0,
}
def lerp(a, b, w):
    if isinstance(a, (tuple, list)): return tuple(x + (y - x) * w for x, y in zip(a, b))
    return a + (b - a) * w

class Tr:
    """Keyed track: keys are (frame, value[, ease_of_segment_starting_here])."""
    def __init__(self, *keys, ease='io'):
        self.k = sorted([(k[0], k[1], k[2] if len(k) > 2 else ease) for k in keys], key=lambda k: k[0])
    def __call__(self, f):
        k = self.k
        if f <= k[0][0]: return k[0][1]
        if f >= k[-1][0]: return k[-1][1]
        for i in range(len(k) - 1):
            f0, v0, e = k[i]; f1, v1, _ = k[i + 1]
            if f0 <= f <= f1:
                u = (f - f0) / (f1 - f0) if f1 > f0 else 1
                return lerp(v0, v1, EASE[e](u))

def spring(t, freq=1.2, damp=4.0):
    """0->1 damped response starting at t=0 (t in seconds)."""
    if t <= 0: return 0.0
    return 1 - math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)

def decay_shake(f, f0, amp, dur=18, freq=0.9, seed=0):
    if f < f0: return (0.0, 0.0)
    t = f - f0
    env = amp * math.exp(-t / (dur / 3.0))
    f1 = min(1.25, freq * 1.1); f2 = min(1.0, freq * 0.85)
    return (env * math.sin(t * f1 + seed), env * math.cos(t * f2 + seed * 2.3))

# ---------------------------------------------------------------- scenes
def new_scene(name, nframes):
    if name in D.scenes: D.scenes.remove(D.scenes[name])
    s = D.scenes.new(name)
    r, r0 = s.render, SRC.render
    r.engine = r0.engine
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.fps, r.fps_base = 30, 1.0
    r.filter_size = r0.filter_size
    r.film_transparent = False
    s.eevee.taa_render_samples = SRC.eevee.taa_render_samples
    for a in ('view_transform', 'look', 'exposure', 'gamma'):
        setattr(s.view_settings, a, getattr(SRC.view_settings, a))
    s.display_settings.display_device = SRC.display_settings.display_device
    if 'CT • paper teal world' not in D.worlds:
        w = D.worlds.new('CT • paper teal world'); w.use_nodes = True
        w.node_tree.nodes['Background'].inputs['Color'].default_value = (*hex2lin('#235e63'), 1)
    s.world = D.worlds['CT • paper teal world']
    s.frame_start, s.frame_end = 1, nframes
    r.image_settings.file_format = 'PNG'
    return s

def coll(scene, name, parent=None):
    c = D.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c

def link_coll(scene, cname):
    scene.collection.children.link(D.collections[cname])

def copy_objects(objs, dest, xform=None, suffix=''):
    """Copy objects (sharing mesh data) into collection dest; xform(world_matrix)->world_matrix."""
    out = {}
    for o in list(objs):
        c = o.copy(); c.name = o.name + suffix
        if c.animation_data: c.animation_data_clear()
        c.parent = None
        mw = o.matrix_world.copy()
        c.matrix_world = xform(mw) if xform else mw
        c.hide_render = False
        dest.objects.link(c); out[o.name] = c
    return out

def scale_about(pivot, k):
    P = Matrix.Translation(Vector(pivot))
    return lambda mw: P @ Matrix.Scale(k, 4) @ P.inverted() @ mw

# ---------------------------------------------------------------- materials
def paper_mat(name, dark, light, base='Feather 0'):
    if name in D.materials: return D.materials[name]
    m = D.materials[base].copy(); m.name = name
    for nd in m.node_tree.nodes:
        if nd.type == 'VALTORGB':
            nd.color_ramp.elements[0].color = (*dark, 1)
            nd.color_ramp.elements[-1].color = (*light, 1)
    return m

def hex2lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def tone(hexcol, d=0.55, l=1.12):
    c = hex2lin(hexcol)
    return tuple(x * d for x in c), tuple(x * l for x in c)

def tint_mat(src, name, mult):
    """Copy of material whose output is multiplied by a colour, with the mix factor keyable (node 'TINT')."""
    if name in D.materials: return D.materials[name]
    m = D.materials[src].copy(); m.name = name
    nt = m.node_tree
    ramp = [n for n in nt.nodes if n.type == 'VALTORGB'][0]
    em = [n for n in nt.nodes if n.type == 'EMISSION'][0]
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.name = 'TINT'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Color2'].default_value = (*mult, 1); mix.inputs['Fac'].default_value = 1.0
    nt.links.new(ramp.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(mix.outputs['Color'], em.inputs['Color'])
    return m

def outline(o, thick=0.05, ink='Carbon ink'):
    me = o.data
    if ink not in [m.name for m in me.materials if m]: me.materials.append(D.materials[ink])
    idx = [m.name if m else '' for m in me.materials].index(ink)
    md = o.modifiers.new('Ink outline', 'SOLIDIFY')
    md.thickness = thick; md.offset = 1.0; md.use_flip_normals = True
    md.material_offset = idx; md.use_rim = False
    return md

def mesh_obj(name, verts, faces, mats, dest, loc=(0, 0, 0)):
    me = D.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for m in mats: me.materials.append(D.materials[m] if isinstance(m, str) else m)
    o = D.objects.new(name, me); o.location = loc; dest.objects.link(o)
    return o

def prim(kind, name, dest, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), mats=(), **kw):
    import bmesh
    bm = bmesh.new()
    if kind == 'cube': bmesh.ops.create_cube(bm, size=1.0)
    elif kind == 'sphere': bmesh.ops.create_uvsphere(bm, u_segments=kw.get('u', 24), v_segments=kw.get('v', 14), radius=1.0)
    elif kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get('seg', 24), radius1=1.0, radius2=kw.get('r2', 1.0), depth=1.0)
    elif kind == 'plane': bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    if kw.get('smooth'):
        for p in me.polygons: p.use_smooth = True
    for m in mats: me.materials.append(D.materials[m] if isinstance(m, str) else m)
    o = D.objects.new(name, me); o.location = loc; o.rotation_euler = rot; o.scale = scale
    dest.objects.link(o)
    return o

def cloud_obj(name, dest, mats, seed=0, lobes=4):
    """Lumpy ink-outlined dust cloud: several merged spheres in one mesh."""
    import bmesh
    rnd = random.Random(seed)
    bm = bmesh.new()
    for i in range(lobes):
        a = i / lobes * 2 * math.pi + rnd.uniform(-0.4, 0.4)
        r = rnd.uniform(0.45, 0.7) if i else 0.75
        c = (math.cos(a) * 0.55 * (i > 0), math.sin(a) * 0.25 * (i > 0), rnd.uniform(-0.05, 0.25) * (i > 0))
        g = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=r)
        bmesh.ops.translate(bm, vec=c, verts=g['verts'])
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    for m in mats: me.materials.append(D.materials[m] if isinstance(m, str) else m)
    o = D.objects.new(name, me); dest.objects.link(o)
    return o

# ---------------------------------------------------------------- rig
def _retarget(idblock, old, new):
    ad = getattr(idblock, 'animation_data', None)
    if not ad: return
    for d in ad.drivers:
        for v in d.driver.variables:
            for t in v.targets:
                if t.id == old: t.id = new

def dup_rig(scene, name, dest=None, data_copy=False):
    dest = dest or coll(scene, name)
    rig = RIG0.copy(); rig.name = name
    if rig.animation_data: rig.animation_data.action = None
    _retarget(rig, RIG0, rig)
    dest.objects.link(rig)
    kids = {}
    for ch in RIG0.children:
        c = ch.copy(); c.name = ch.name.replace('.005', '').replace('.004', '').replace('.006', '') + ' ' + name
        if data_copy and c.type == 'MESH': c.data = ch.data.copy()
        if c.animation_data: c.animation_data.action = None; _retarget(c, RIG0, rig)
        c.parent = rig; c.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
        for m in c.modifiers:
            if m.type == 'ARMATURE': m.object = rig
        dest.objects.link(c); kids[ch.name] = c
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    rig['Leg IK L'] = 0.0; rig['Leg IK R'] = 0.0
    rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, 0); rig.scale = (1, 1, 1)
    return rig, kids, dest

def arm_rot(pb, r):
    R = Euler(r, 'XYZ').to_matrix()
    B = pb.bone.matrix_local.to_3x3()
    return (B.inverted() @ R @ B).to_euler('XYZ')

def arm_loc(pb, v):
    B = pb.bone.matrix_local.to_3x3()
    return B.inverted() @ Vector(v)

def ik_target(pb, arm_pos):
    """Location for an IK bone (parent Motion unposed) so its head sits at arm_pos."""
    return arm_loc(pb, Vector(arm_pos) - pb.bone.head_local)

class Animator:
    """Per-frame keyer: pose_fn(f) returns {bone: {'r':(x,y,z) armature-space euler, 'l':arm offset, 's':(x,y,z) local, 'ik':arm pos}}
    and optional '__obj__': {'loc','rot','scale'}, '__props__': {prop: value}."""
    def __init__(self, rig): self.rig = rig
    def bake(self, f0, f1, pose_fn):
        rig = self.rig
        for f in range(f0, f1 + 1):
            P = pose_fn(f)
            ob = P.pop('__obj__', None)
            if ob:
                if 'loc' in ob: rig.location = ob['loc']; rig.keyframe_insert('location', frame=f)
                if 'rot' in ob: rig.rotation_euler = ob['rot']; rig.keyframe_insert('rotation_euler', frame=f)
                if 'scale' in ob:
                    sc = ob['scale']; rig.scale = (sc, sc, sc) if not isinstance(sc, tuple) else sc
                    rig.keyframe_insert('scale', frame=f)
            props = P.pop('__props__', None)
            if props:
                for k, v in props.items(): rig[k] = v; rig.keyframe_insert(f'["{k}"]', frame=f)
            for bn, d in P.items():
                pb = rig.pose.bones[bn]
                if 'r' in d: pb.rotation_euler = arm_rot(pb, d['r']); pb.keyframe_insert('rotation_euler', frame=f)
                if 'lr' in d: pb.rotation_euler = d['lr']; pb.keyframe_insert('rotation_euler', frame=f)
                if 'l' in d: pb.location = arm_loc(pb, d['l']); pb.keyframe_insert('location', frame=f)
                if 'ik' in d: pb.location = ik_target(pb, d['ik']); pb.keyframe_insert('location', frame=f)
                if 's' in d:
                    sc = d['s']; pb.scale = (sc, sc, sc) if not isinstance(sc, tuple) else sc
                    pb.keyframe_insert('scale', frame=f)
        linearize(rig)

def linearize(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return
    for fc in ad.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

# ---------------------------------------------------------------- camera
def make_cam(scene, name, ortho=10.0, dest=None):
    cd = D.cameras.new(name); cd.type = 'ORTHO'; cd.ortho_scale = ortho; cd.clip_start = 0.1; cd.clip_end = 1000
    co = D.objects.new(name, cd); (dest or scene.collection).objects.link(co)
    scene.camera = co
    return co

def bake_cam(cam, f0, f1, fn):
    """fn(f) -> (loc, rot, ortho)"""
    for f in range(f0, f1 + 1):
        loc, rot, osc = fn(f)
        cam.location = loc; cam.rotation_euler = rot; cam.data.ortho_scale = osc
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('ortho_scale', frame=f)
    linearize(cam); linearize(cam.data)

def look_rot(loc, target, roll=0.0):
    d = Vector(target) - Vector(loc)
    q = d.to_track_quat('-Z', 'Y')
    e = q.to_euler('XYZ')
    if roll:
        e = (q @ Quaternion((0, 0, 1), roll)).to_euler('XYZ')
    return tuple(e)

def key_vis(o, f_on=None, f_off=None):
    """Visible from f_on (inclusive) until f_off (exclusive)."""
    def k(val, f):
        o.hide_render = val; o.hide_viewport = val
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    if f_on is not None: k(True, 0); k(False, f_on)
    if f_on is None and f_off is not None: k(False, 0)
    if f_off is not None: k(True, f_off)
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path.startswith('hide'):
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def key_xf(o, f, loc=None, rot=None, scale=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if not isinstance(scale, (tuple, list)) else scale
        o.keyframe_insert('scale', frame=f)

# ---------------------------------------------------------------- walking
class Gait:
    """IK foot placement for a walking rig. root_fn(f)->(x,y) world, yaw_fn(f)->yaw.
    steps: list of (foot, f_lift, f_land, landing (x,y) world or None, lead) ; lead = forward offset for auto landing."""
    def __init__(self, k, root_fn, yaw_fn, steps, f0, lat=0.95, h=0.9, ground=0.0):
        self.k, self.root, self.yaw, self.lat, self.h, self.g = k, root_fn, yaw_fn, lat, h, ground
        self.plan = {'L': [], 'R': []}
        cur = {}
        for side, sg in (('L', 1), ('R', -1)):
            cur[side] = self._auto(f0, sg, 0.0)
        for st in sorted(steps, key=lambda s: s[1]):
            side, fl, fd, pos, lead = (list(st) + [0.0])[:5] if len(st) < 5 else st
            sg = 1 if side == 'L' else -1
            to = Vector((pos[0], pos[1])) if pos else self._auto(fd, sg, lead)
            self.plan[side].append((fl, fd, cur[side].copy(), to))
            cur[side] = to
        self.start = {s: self._auto(f0, 1 if s == 'L' else -1, 0.0) for s in 'LR'}
    def _auto(self, f, sg, lead):
        x, y = self.root(f); yw = self.yaw(f)
        off = Matrix.Rotation(yw, 2) @ Vector((lead, sg * self.lat * self.k))
        return Vector((x, y)) + off
    def foot(self, side, f):
        """world (x,y,z_lift) and swing phase (0 planted)"""
        p = self.start[side]; ph = 0.0
        for fl, fd, a, b in self.plan[side]:
            if f >= fd: p = b; continue
            if f > fl:
                u = (f - fl) / (fd - fl)
                w = sss(u)
                q = a.lerp(b, w)
                return Vector((q.x, q.y, self.h * self.k * math.sin(math.pi * u) ** 0.8)), u
            p = a; break
        return Vector((p.x, p.y, 0.0)), ph
    def ik(self, side, f, rootz):
        w, u = self.foot(side, f)
        x, y = self.root(f); yw = self.yaw(f)
        rel = Vector((w.x - x, w.y - y))
        rel = Matrix.Rotation(-yw, 2) @ rel
        az = (self.g + 0.2 * self.k + w.z - rootz) / self.k
        return (rel.x / self.k, rel.y / self.k, az), u

# ---------------------------------------------------------------- model refinement (all rooster copies inherit it)
LIGHT_DIR = Vector((0.55, -0.45, 0.75)).normalized()
REFINE_SKIP = ('brow', 'catchlight', 'crease', 'deep mouth', 'eyelid')


def cel_mat(src, name, shadow, mid, light):
    """Paper material with soft 3-band cel shading from the smoothed normals (keeps the paper grain)."""
    if name in D.materials: return D.materials[name]
    m = D.materials[src].copy(); m.name = name; nt = m.node_tree; N = nt.nodes; L = nt.links
    em = [n for n in N if n.type == 'EMISSION'][0]; noise = [n for n in N if n.type == 'TEX_NOISE'][0]
    geo = N.new('ShaderNodeNewGeometry')
    dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = tuple(LIGHT_DIR)
    L.new(geo.outputs['Normal'], dot.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1.0; mr.inputs['From Max'].default_value = 1.0
    L.new(dot.outputs['Value'], mr.inputs['Value'])
    cel = N.new('ShaderNodeValToRGB'); cr = cel.color_ramp; cr.interpolation = 'EASE'
    cr.elements[0].position = 0.30; cr.elements[0].color = (*shadow, 1)
    cr.elements[1].position = 0.40; cr.elements[1].color = (*mid, 1)
    e = cr.elements.new(0.74); e.color = (*mid, 1)
    e = cr.elements.new(0.82); e.color = (*light, 1)
    L.new(mr.outputs['Result'], cel.inputs['Fac'])
    grain = N.new('ShaderNodeMapRange'); grain.inputs['To Min'].default_value = 0.92; grain.inputs['To Max'].default_value = 1.07
    L.new(noise.outputs['Fac'], grain.inputs['Value'])
    mul = N.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
    L.new(cel.outputs['Color'], mul.inputs['Color1']); L.new(grain.outputs['Result'], mul.inputs['Color2'])
    L.new(mul.outputs['Color'], em.inputs['Color'])
    return m


def _ramp_ends(name):
    r = [n for n in D.materials[name].node_tree.nodes if n.type == 'VALTORGB'][0].color_ramp
    return tuple(r.elements[0].color[:3]), tuple(r.elements[-1].color[:3])


def cel_of(base):
    nm = 'CEL • ' + base
    if nm in D.materials: return D.materials[nm]
    d, l = _ramp_ends(base)
    lp = lambda a, b, w: tuple(x + (y - x) * w for x, y in zip(a, b))
    return cel_mat(base, nm, lp(d, l, 0.42), lp(d, l, 0.72), lp(d, l, 0.95))


CEL_MAP = {**{f'Feather {i}': 'Feather 1' for i in range(5)}, **{f'Ochre {i}': 'Ochre 1' for i in range(4)},
           **{f'Comb {i}': 'Comb 1' for i in range(4)}, 'Eggshell highlight': 'Eggshell highlight'}


def refine_rig(rig, levels=2):
    """Smooth, subdivided, cel-shaded rooster: rounder eyes/beak/comb, no faceted patchwork."""
    if rig.get('refined'): return
    for c in rig.children:
        if c.type != 'MESH': continue
        nm = c.name.lower()
        if 'comb' in nm:                      # keep the sculpted crown: round its edges instead of melting it
            for p in c.data.polygons: p.use_smooth = True
            sub = c.modifiers.new('Refine', 'BEVEL'); sub.offset_type = 'PERCENT'; sub.width_pct = 22; sub.segments = 3
            sub.limit_method = 'ANGLE'; sub.harden_normals = True
            types = [md.type for md in c.modifiers]
            c.modifiers.move(len(types) - 1, types.index('ARMATURE') + 1 if 'ARMATURE' in types else 0)
        elif not any(k in nm for k in REFINE_SKIP):
            for p in c.data.polygons: p.use_smooth = True
            sub = c.modifiers.new('Refine', 'SUBSURF'); sub.levels = sub.render_levels = levels
            sub.quality = 3
            types = [md.type for md in c.modifiers]
            c.modifiers.move(len(types) - 1, types.index('ARMATURE') + 1 if 'ARMATURE' in types else 0)
        for i, sl in enumerate(c.material_slots):
            if sl.material and sl.material.name in CEL_MAP:
                mat = cel_of(CEL_MAP[sl.material.name]); sl.link = 'OBJECT'; sl.material = mat
    rig['refined'] = 1


refine_rig(RIG0)


# ---------------------------------------------------------------- collision: SDF colliders + per-frame solvers
class BoxCollider:
    """Oriented-box signed distance (from the object's local bound box, follows its animation).
    Pushes out through the face that looks toward `side` (the character's side), so thin walls never push through."""
    def __init__(self, obj, pad=0.0, min_half=0.06):
        self.o = obj; self.pad = pad; self.min_half = min_half

    def update(self, dg):
        e = self.o.evaluated_get(dg); M = e.matrix_world
        bb = [Vector(c) for c in e.bound_box]
        lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        loc, rot, sca = M.decompose()
        self.R = rot.to_matrix(); self.Ri = self.R.transposed()
        c = (lo + hi) / 2; h = (hi - lo) / 2
        self.c = M @ c
        self.h = Vector((max(abs(h[i] * sca[i]) + self.pad, self.min_half) for i in range(3)))

    def push(self, p, side):
        """None if p is outside, else the world vector that moves p out (toward `side`)."""
        q = self.Ri @ (p - self.c); h = self.h
        if abs(q.x) >= h.x or abs(q.y) >= h.y or abs(q.z) >= h.z: return None
        s = self.Ri @ (side - self.c)
        best = None
        for i in range(3):
            for sg in (1, -1):
                if s[i] * sg <= 0 and abs(s[i]) > h[i]: continue          # face points away from the character
                d = h[i] - sg * q[i]
                if best is None or d < best[0]: best = (d, i, sg)
        if best is None: return None
        d, i, sg = best; n = Vector((0, 0, 0)); n[i] = sg
        return self.R @ (n * d)


def eval_verts(objs, dg):
    out = []
    for o in objs:
        e = o.evaluated_get(dg); m = e.to_mesh(); mw = e.matrix_world
        out += [mw @ v.co for v in m.vertices]; e.to_mesh_clear()
    return out


def penetration(scene, f, chars, cols, side_fn):
    """Deepest push vector of any character vertex inside any collider at frame f."""
    bpy.context.window.scene = scene; scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for c in cols: c.update(dg)
    side = side_fn(f, dg); best = Vector((0, 0, 0))
    for p in eval_verts([o for o in chars if not o.hide_render], dg):
        for c in cols:
            v = c.push(p, side)
            if v is not None and v.length > best.length: best = v
    return best


def _smooth_max(vals, win=2, blur=2):
    n = len(vals); m = [max(vals[max(0, i - win):i + win + 1]) for i in range(n)]
    out = []
    for i in range(n):
        ws = [(math.exp(-((j - i) / max(blur, 1e-3)) ** 2), m[j]) for j in range(max(0, i - 2 * blur), min(n, i + 2 * blur + 1))]
        out.append(max(m[i] * 0.85, sum(w * v for w, v in ws) / sum(w for w, _ in ws)))
    return out


def solve_scalar(scene, rig, f0, f1, pose_p, chars, cols, side_fn, tol=0.01, it=7, tag=''):
    """Per frame, smallest p in [0,1] that clears penetration (bisection), then smoothed in time and re-baked.
    pose_p(f, p) -> pose dict (p=0: authored pose, p=1: fully corrected)."""
    A = Animator(rig); ps = []
    for f in range(f0, f1 + 1):
        A.bake(f, f, lambda ff: pose_p(ff, 0.0))
        if penetration(scene, f, chars, cols, side_fn).length <= tol: ps.append(0.0); continue
        lo, hi = 0.0, 1.0
        for _ in range(it):
            mid = (lo + hi) / 2; A.bake(f, f, lambda ff: pose_p(ff, mid))
            if penetration(scene, f, chars, cols, side_fn).length <= tol: hi = mid
            else: lo = mid
        ps.append(hi)
    ps = _smooth_max(ps)
    A.bake(f0, f1, lambda ff: pose_p(ff, ps[ff - f0]))
    res = max(penetration(scene, f, chars, cols, side_fn).length for f in range(f0, f1 + 1))
    print(f'SOLVE {tag} p max {max(ps):.2f} residual {res:.3f}')
    return ps


def solve_offset(scene, rig, f0, f1, pose_off, chars, cols, side_fn, tol=0.01, it=6, horizontal=True, margin=0.04, tag=''):
    """Per frame root offset that pushes the character out of the colliders (SDF push-out), smoothed and re-baked.
    pose_off(f, Vector) -> pose dict."""
    A = Animator(rig); offs = []
    for f in range(f0, f1 + 1):
        off = Vector((0, 0, 0))
        for _ in range(it):
            A.bake(f, f, lambda ff: pose_off(ff, off))
            v = penetration(scene, f, chars, cols, side_fn)
            if horizontal: v.z = 0
            if v.length <= tol: break
            off = off + v + v.normalized() * margin
        offs.append(off)
    xs = _smooth_max([abs(o.x) for o in offs]); ys = _smooth_max([abs(o.y) for o in offs])
    sm = [Vector((math.copysign(xs[i], offs[i].x or 1), math.copysign(ys[i], offs[i].y or 1), offs[i].z)) for i in range(len(offs))]
    # keep sign consistent with the strongest push in the neighbourhood
    sgx = math.copysign(1, sum(o.x for o in offs) or 1); sgy = math.copysign(1, sum(o.y for o in offs) or 1)
    sm = [Vector((sgx * xs[i], sgy * ys[i], offs[i].z)) for i in range(len(offs))]
    A.bake(f0, f1, lambda ff: pose_off(ff, sm[ff - f0]))
    res = max(penetration(scene, f, chars, cols, side_fn).length for f in range(f0, f1 + 1))
    print(f'SOLVE {tag} offset max {max(v.length for v in sm):.2f} residual {res:.3f}')
    return sm


def plant_feet(scene, rig, f0, f1, ground=0.0, tol=0.004, sides='LR'):
    """Raise each Foot IK target so the (subdivided, outlined) foot sole rests on the ground instead of sinking."""
    feet = {sd: [c for c in rig.children if c.type == 'MESH' and ('foot.' + sd).lower() in c.name.lower()] for sd in sides}
    fixed = 0
    for f in range(f0, f1 + 1):
        for _ in range(2):
            bpy.context.window.scene = scene; scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            moved = False
            for sd in sides:
                vs = eval_verts(feet[sd], dg)
                if not vs: continue
                low = min(v.z for v in vs)
                if low < ground - tol:
                    pb = rig.pose.bones[f'Foot IK.{sd}']
                    dz_arm = rig.matrix_world.inverted().to_3x3() @ Vector((0, 0, ground - low))
                    M = pb.matrix.copy(); M.translation += dz_arm; pb.matrix = M
                    pb.keyframe_insert('location', frame=f); moved = True; fixed += 1
            if not moved: break
    print(f'PLANT {rig.name} corrections {fixed}')


def sky_push_back(scene, coll_name, cam, dist, frame=1):
    """Swap a shared backdrop collection for a scene-local copy pushed back along the (ortho) view axis:
    nothing moves on screen, but the giant can no longer poke through the sky cards."""
    src = D.collections[coll_name]
    if coll_name in [c.name for c in scene.collection.children]: scene.collection.children.unlink(src)
    dst = D.collections.new(f'{coll_name} • {scene.name[:2]} far'); scene.collection.children.link(dst)
    piv = D.objects.new(f'{scene.name[:2]} sky push', None); dst.objects.link(piv)
    bpy.context.window.scene = scene; scene.frame_set(frame); dg = bpy.context.evaluated_depsgraph_get()
    d = cam.evaluated_get(dg).matrix_world.to_quaternion() @ Vector((0, 0, -1))
    piv.location = d * dist
    m = {}
    for o in src.all_objects:
        c = o.copy(); dst.objects.link(c); m[o] = c
    for o, c in m.items():
        if o.parent in m: c.parent = m[o.parent]
        elif o.parent is None: c.parent = piv; c.matrix_parent_inverse = Matrix.Identity(4)
    return piv


def convex_ground_sim(objs, f_hit, f_end, vel, angv, ground=0.0, g=0.06, rest=0.32, fric=0.72, spin_damp=0.65):
    """Rigid-body flight for debris with convex-hull vs ground-plane contact: falls, bounces, tumbles, skids, settles.
    vel/angv: dict obj -> world Vector per frame. Keys location/rotation in each object's parent space."""
    for o in objs:
        me = o.data
        Ppar = (o.parent.matrix_world @ o.matrix_parent_inverse) if o.parent else Matrix.Identity(4)
        Mw = Ppar @ o.matrix_basis                   # fresh even when matrix_world is not evaluated yet
        Pinv = Ppar.inverted()
        loc, rot, sca = Mw.decompose()
        hull = [Vector((v.co.x * sca.x, v.co.y * sca.y, v.co.z * sca.z)) for v in me.vertices]
        if len(hull) > 64: hull = hull[::max(1, len(hull) // 64)]
        pos = loc.copy(); R = rot.to_matrix(); v = vel[o].copy(); w = angv[o].copy(); resting = False
        prev_e = o.rotation_euler.copy()
        for f in range(f_hit + 1, f_end + 1):
            if not resting:
                v.z -= g; pos += v
                if w.length > 1e-6: R = Matrix.Rotation(w.length, 3, w.normalized()) @ R
                low = min((R @ h).z for h in hull) + pos.z
                if low < ground:
                    pos.z += ground - low
                    if v.z < 0: v.z = -v.z * rest
                    v.x *= fric; v.y *= fric; w *= spin_damp
                    if v.length < 0.02 and w.length < 0.02: resting = True; v = Vector((0, 0, 0)); w = Vector((0, 0, 0))
            Mw = Matrix.Translation(pos) @ R.to_4x4() @ Matrix.Diagonal((*sca, 1))
            L = Pinv @ Mw; l, r, _s = L.decompose()
            o.location = l; e = r.to_euler('XYZ', prev_e); o.rotation_euler = e; prev_e = e
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
