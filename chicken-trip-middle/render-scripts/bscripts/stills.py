import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
s = bpy.context.scene; s.render.resolution_percentage = int(a[1])
for f in a[2].split(','):
    s.frame_set(int(f)); s.render.filepath = f"{a[0]}/{s.name[:2]}_{int(f):04d}.png"
    bpy.ops.render.render(write_still=True)
