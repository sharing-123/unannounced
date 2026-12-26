"""Tile the shots from look.py. usage: sheet.py PREFIX COUNT COLS WIDTH OUT"""
import sys
from PIL import Image
pre, n, cols, w, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
ims = [Image.open(f"{pre}_{i}.jpg") for i in range(n)]
h = round(w * ims[0].height / ims[0].width)
s = Image.new("RGB", (cols * w, -(-n // cols) * h))
for i, im in enumerate(ims): s.paste(im.resize((w, h)), ((i % cols) * w, i // cols * h))
s.save(out, quality=80)
