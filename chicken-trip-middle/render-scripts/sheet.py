import sys, glob, os
from PIL import Image
files = sys.argv[2:]
w, h = 640, 360
cols = 2
rows = (len(files) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w, rows * h))
for k, f in enumerate(files):
    im = Image.open(f).convert('RGB').resize((w, h))
    sheet.paste(im, ((k % cols) * w, (k // cols) * h))
sheet.save(sys.argv[1], quality=88)
