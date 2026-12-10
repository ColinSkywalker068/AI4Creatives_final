# Gather rendered shot frames in edit order and encode with the 20-40 s music slice.
import os, sys, shutil, subprocess, glob
S = sys.argv[1]; OUT = sys.argv[2]; FF = sys.argv[3]; AUDIO = sys.argv[4]
# cut points chosen so key hits land on the music's accents (accent grid 0.109 s + k*1.1425 s, pulse = accent/4)
order = [('A', 45, 125), ('B12', 1, 69), ('B13', 1, 41), ('C14', 1, 38), ('C15', 2, 61), ('C16', 1, 64),
         ('D17', 10, 80), ('D18', 1, 39), ('D19', 1, 27), ('D20', 1, 41), ('D21', 1, 35), ('D22', 1, 20), ('D23', 1, 53)]
seq = os.path.join(S, 'seq'); shutil.rmtree(seq, ignore_errors=True); os.makedirs(seq)
n = 0; missing = []
for d, a, b in order:
    for f in range(a, b + 1):
        src = os.path.join(S, 'frames', d, f'{f:04d}.png')
        if not os.path.exists(src): missing.append(src); continue
        shutil.copyfile(src, os.path.join(seq, f'{n:04d}.png')); n += 1
print('frames', n, 'missing', len(missing), missing[:3])
cmd = [FF, '-y', '-framerate', '30', '-i', os.path.join(seq, '%04d.png'), '-i', AUDIO,
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k',
       '-t', f'{n / 30:.3f}', '-shortest', '-movflags', '+faststart', OUT]
subprocess.run(cmd, check=True)
print('WROTE', OUT)
