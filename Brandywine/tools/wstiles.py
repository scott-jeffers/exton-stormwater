"""Generic flood-level tiler: 2-band uint8 tifs on the z16 grid (band 1 = first NWS level 1..5, band 2 = gauge zone)
-> {OUTT}/{z}/{x}/{y}.png (R = level, G = zone) + tiles.json, and {G}/watershed.png + watershed.json (z14 summary)."""
import os, json, math, numpy as np, rasterio
from PIL import Image
O = 20037508.342789244; RES = 2 * O / (256 * 2 ** 16)
def summary(cur, G, extra):
    # one image at z14 (~7 m) for clicks and the address check: R = level, G = zone (same layout as wshed.py)
    xs = [k[0] for k in cur]; ys = [k[1] for k in cur]; tx0, tx1, ty0, ty1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
    img = np.zeros(((ty1 - ty0) * 256, (tx1 - tx0) * 256, 4), 'uint8')
    for (x, y), (L, Zn) in cur.items():
        o = img[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256]; o[..., 0] = L; o[..., 1] = np.where(L > 0, Zn, 0); o[..., 3] = np.where(L > 0, 255, 0)
    def ll(px, py, zz=14):
        n2 = 2 ** zz; return px / n2 * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * py / n2))))
    w_, n_ = ll(tx0, ty0); e_, s_ = ll(tx1, ty1)
    Image.fromarray(img, 'RGBA').save(f'{G}/watershed.png', optimize=True)
    J = json.load(open(f'{G}/watershed.json'))
    J.update({'bounds': [[round(s_, 6), round(w_, 6)], [round(n_, 6), round(e_, 6)]], 'tiles': 'data/gauges/wstiles', 'method': 'lidar z16, 0.25 ft, specks < 1/4 acre removed'}); J.update(extra)
    json.dump(J, open(f'{G}/watershed.json', 'w'), separators=(',', ':'))
    print('summary', img.shape)

def tiles(OUTT, G, tifs, extra={}):
    import shutil
    if os.path.isdir(OUTT): shutil.rmtree(OUTT)
    src = []
    for f in tifs:
        r = rasterio.open(f); c0 = round((r.transform.c + O) / RES); r0 = round((O - r.transform.f) / RES)
        src.append((r, c0 // 256, r0 // 256, r.width // 256, r.height // 256))
    from rasterio.windows import Window
    x0 = min(s[1] for s in src); y0 = min(s[2] for s in src); x1 = max(s[1] + s[3] for s in src); y1 = max(s[2] + s[4] for s in src)
    cur = {}
    for ty in range(y0, y1):
        for tx in range(x0, x1):
            L = None
            for r, sx, sy, w, h in src:
                if not (sx <= tx < sx + w and sy <= ty < sy + h): continue
                a = r.read(window=Window((tx - sx) * 256, (ty - sy) * 256, 256, 256))
                if L is None: L, Zn = a[0].copy(), a[1].copy(); continue
                take = (a[0] > 0) & ((L == 0) | (a[0] < L)); L[take] = a[0][take]; Zn[take] = a[1][take]
            if L is None or not L.any(): continue
            cur[(tx, ty)] = (L, Zn)
    meta = {'zooms': [10, 16], 'tiles': {}, 'have': []}; z = 16
    def write(z, x, y, L, Zn):
        os.makedirs(f'{OUTT}/{z}/{x}', exist_ok=True); img = np.zeros((256, 256, 4), 'uint8')
        img[..., 0] = L; img[..., 1] = Zn; img[..., 3] = np.where(L > 0, 255, 0)
        Image.fromarray(img, 'RGBA').save(f'{OUTT}/{z}/{x}/{y}.png', optimize=True)
    while True:
        for (x, y), (L, Zn) in cur.items(): write(z, x, y, L, Zn); meta['have'].append(f'{z}/{x}/{y}')
        meta['tiles'][z] = len(cur)
        if z == 14: summary(cur, G, extra)
        if z == 10: break
        par = {}
        for (x, y), (L, Zn) in cur.items():
            px, py = x // 2, y // 2
            if (px, py) not in par: par[(px, py)] = (np.zeros((256, 256), 'uint8'), np.zeros((256, 256), 'uint8'))
            PL, PZ = par[(px, py)]
            l4 = L.reshape(128, 2, 128, 2).transpose(0, 2, 1, 3).reshape(128, 128, 4); z4 = Zn.reshape(128, 2, 128, 2).transpose(0, 2, 1, 3).reshape(128, 128, 4)
            key = np.where(l4 > 0, l4, 99); k = key.argmin(axis=2)[..., None]       # lowest level in each 2x2 block
            ll = np.take_along_axis(l4, k, 2)[..., 0]; zz = np.take_along_axis(z4, k, 2)[..., 0]
            oy, ox = (y % 2) * 128, (x % 2) * 128; PL[oy:oy + 128, ox:ox + 128] = ll; PZ[oy:oy + 128, ox:ox + 128] = zz
        cur = par; z -= 1
    json.dump(meta, open(f'{OUTT}/tiles.json', 'w'))
    print('tiles', meta['tiles'])

