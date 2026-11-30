"""Cut one storm's flood depth into web-map tiles (z10-z16) from the per-model d2/{M}_{p}.tif grids.

Tile encoding (PNG, 256 px): R,G = depth in 0.01 ft (R*256+G); B = share of the pixel that is wet (255 = all);
A = 255 where wet, 0 where dry. z16 is full detail (~1.8 m); lower zooms take the deepest water in each block for
colour and the wet share for opacity, so narrow streams stay visible without being drawn wider than they are.
The dashboard recolours tiles in the browser. usage: python3 tiles.py <storm id> <plan> M01,M02,... <out dir>
"""
import sys, os, math, json, numpy as np, rasterio
from rasterio.windows import Window
from PIL import Image
sid, plan, models, outdir = sys.argv[1], sys.argv[2], sys.argv[3].split(','), sys.argv[4]
Z = 16; ZMIN = 10
src = []
for m in models:
    f = f'/home/claude/dash/d2/{m}_{plan}.tif'
    if not os.path.exists(f): continue
    r = rasterio.open(f); O = 20037508.342789244; RES = 2 * O / (256 * 2 ** Z)
    c0 = round((r.transform.c + O) / RES); r0 = round((O - r.transform.f) / RES)
    src.append((r, c0 // 256, r0 // 256, r.width // 256, r.height // 256))
if not src: sys.exit('no grids for ' + plan)
x0 = min(s[1] for s in src); y0 = min(s[2] for s in src); x1 = max(s[1] + s[3] for s in src); y1 = max(s[2] + s[4] for s in src)
cur = {}          # (x, y) -> (depth uint16 256x256, wet-share float 256x256) for the current zoom
n = 0
for ty in range(y0, y1):
    for tx in range(x0, x1):
        d = None
        for r, sx, sy, w, h in src:
            if not (sx <= tx < sx + w and sy <= ty < sy + h): continue
            a = r.read(1, window=Window((tx - sx) * 256, (ty - sy) * 256, 256, 256))
            d = a if d is None else np.maximum(d, a)
        if d is None or not d.any(): continue
        cur[(tx, ty)] = (d, (d > 0).astype('float32'))
def write(z, x, y, d, s):
    os.makedirs(f'{outdir}/{z}/{x}', exist_ok=True)
    img = np.zeros((256, 256, 4), 'uint8')
    img[..., 0] = d >> 8; img[..., 1] = d & 255; img[..., 2] = np.clip(np.round(s * 255), 0, 255); img[..., 3] = np.where(d > 0, 255, 0)
    Image.fromarray(img, 'RGBA').save(f'{outdir}/{z}/{x}/{y}.png', optimize=True)
z = Z; total = 0; meta = {'zooms': [ZMIN, Z], 'tiles': {}, 'have': []}
while True:
    for (x, y), (d, s) in cur.items(): write(z, x, y, d, s); meta['have'].append(f'{z}/{x}/{y}')
    meta['tiles'][z] = len(cur); total += len(cur)
    if z == ZMIN: break
    par = {}
    for (x, y), (d, s) in cur.items():
        px, py = x // 2, y // 2
        if (px, py) not in par: par[(px, py)] = (np.zeros((256, 256), 'uint16'), np.zeros((256, 256), 'float32'))
        D, S = par[(px, py)]
        d2 = d.reshape(128, 2, 128, 2).max(axis=(1, 3)); s2 = s.reshape(128, 2, 128, 2).mean(axis=(1, 3))
        oy, ox = (y % 2) * 128, (x % 2) * 128
        D[oy:oy + 128, ox:ox + 128] = d2; S[oy:oy + 128, ox:ox + 128] = s2
    cur = par; z -= 1
# bounds for the source
O = 20037508.342789244
def lonlat(px, py, zz):
    n2 = 2 ** zz; lon = px / n2 * 360 - 180; lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * py / n2)))); return lon, lat
w_, n_ = lonlat(x0, y0, Z); e_, s_ = lonlat(x1, y1, Z)
meta['bounds'] = [round(w_, 5), round(s_, 5), round(e_, 5), round(n_, 5)]
json.dump(meta, open(f'{outdir}/tiles.json', 'w'))
print(sid, plan, [m for m in models], 'tiles', meta['tiles'], 'total', total)
