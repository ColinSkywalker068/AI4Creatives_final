import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, lib; importlib.reload(lib)
OUT = sys.argv[-1]
which = sys.argv[-2].split(',')
F = OUT + '/frames'
import shots_a, shots_b, shots_c, shots_d
if 'a' in which: shots_a.build(F)
if 'b' in which: shots_b.build12(F); shots_b.build13(F)
if 'c' in which: shots_c.build14(F); shots_c.build15(F); shots_c.build16(F)
for fn in shots_d.ALL:
    if 'd' in which or fn[-2:] in which:
        getattr(shots_d, fn)(F)
print('BUILD_OK')
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/work.blend', copy=True)
