"""Opaque, stronger colors for the pre-rendered FEMA image (FEMA draws it semi-transparent), so it reads over
satellite imagery and flood depth: 100-yr teal, 500-yr orange, floodway hatching red. usage: fema_recolor.py in.png [out.png]"""
import sys, colorsys
from PIL import Image
src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else src
im = Image.open(src).convert('RGBA'); px = im.load(); W, H = im.size
for y in range(H):
    for x in range(W):
        r, g, b, a = px[x, y]
        if a < 40: px[x, y] = (0, 0, 0, 0); continue
        h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if 0.42 < h < 0.6: px[x, y] = (0, 170, 215, 255)          # 100-yr
        elif 0.04 < h < 0.17: px[x, y] = (240, 145, 40, 255)      # 500-yr
        elif h > 0.92 or h < 0.04: px[x, y] = (205, 40, 60, 255)  # floodway hatch
        else: px[x, y] = (0, 0, 0, 0)
im.quantize(colors=8, method=Image.Quantize.FASTOCTREE).save(out, optimize=True); print(out)
