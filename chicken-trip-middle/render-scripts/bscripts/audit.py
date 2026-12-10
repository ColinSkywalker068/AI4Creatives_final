import bpy, collections
from mathutils.bvhtree import BVHTree
SKIPK=('screen','fx','drama','aura','spark','smoke','dust','flash','ray','streak','steam','burst','glow','cone','pool','shadow','ring','shard','ember','flame','wave','dome','focus','gloom','vignette','!!','?','sweat','ink','debris','speed','line')
def chain(o):
    while o: yield o; o=o.parent
def bad(o): return any(any(k in p.name.lower() for k in SKIPK) for p in chain(o))
def bvh(o,dg):
    e=o.evaluated_get(dg); m=e.to_mesh(); mw=e.matrix_world
    v=[mw@x.co for x in m.vertices]; f=[tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(v,f) if f else None
for s in bpy.data.scenes:
    if not s.name[:2].isdigit(): continue
    bpy.context.window.scene=s; tot=collections.Counter(); frames=collections.defaultdict(list)
    for f in range(s.frame_start, s.frame_end+1, 3):
        s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
        objs=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not bad(o)]
        ch=[o for o in objs if o.parent and o.parent.type=='ARMATURE']
        env=[o for o in objs if not(o.parent and o.parent.type=='ARMATURE')]
        if not ch: continue
        cb=[(o,bvh(o,dg)) for o in ch]; eb=[(o,bvh(o,dg)) for o in env]
        for co,ct in cb:
            if not ct: continue
            for eo,et in eb:
                if not et: continue
                n=len(ct.overlap(et))
                if n>2:
                    key=(co.name.split(' ')[0][:22]+'|'+co.name[-14:], eo.name[:30]); tot[key]+=n; frames[key].append(f)
    print('SCENE',s.name)
    for k,n in tot.most_common(8):
        fr=frames[k]; print('  HIT',k,'tris',n,'frames',fr[0],'-',fr[-1],'(',len(fr),'samples)')
