"""Watershed-wide NWS flood-level map at lidar detail, as web-map tiles (same method as the storm maps).

Same governing-gauge logic and level ladder as wshed.py (each place takes the NWS levels of the gauge it drains
past; between design runs the peak water surface is interpolated, below the smallest run depth is scaled down).
What changed is the depth step, now the same as depth2.py: the water surface is interpolated smoothly between
model cell centres, sampled on the z16 web-map grid (~1.8 m) and the 1-m lidar ground is subtracted. A pixel is
wet at 0.25 ft; wet specks under 1/4 acre are dropped. Nothing else is filtered.

Writes ws2/{M}.tif (uint8 level 1..5, 0 dry; band 2 = gauge zone) on the global z16 grid, then
Brandywine/data/gauges/wstiles/{z}/{x}/{y}.png  (R = level, G = zone, A = 255 where wet) + tiles.json
usage: python3 wshed2.py [M04 M02 ...]   (no args = all models, then tiles)
"""
import sys, os, json, math, numpy as np, rasterio, geopandas as gpd
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
from scipy import ndimage
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import linemerge
from pyproj import Transformer
from PIL import Image
sys.argv, _args = sys.argv[:1], sys.argv[1:]
exec(open('/home/claude/dash/depth2.py').read().split('def run(tag):')[0])    # ground(), grid constants, PER
OUTT = '/home/claude/exton-stormwater/Brandywine/data/gauges/wstiles'
GM = json.load(open('/home/claude/exton-stormwater/Brandywine/data/gauges/gauges.json'))
RAT = json.load(open('/tmp/ratings.json'))
T = Transformer.from_crs(4326, 2272, always_xy=True); TM = Transformer.from_crs(3857, 2272, always_xy=True)
DESIGN = ['p03', 'p14', 'p17']
GORDER = ['HNBP1', 'COTP1', 'MODP1', 'DWNP1', 'CDFP1']
GAUGE_MODEL = {'HNBP1': 'M04', 'COTP1': 'M04', 'MODP1': 'M04', 'DWNP1': 'M02', 'CDFP1': 'M05'}
DATUM = {'HNBP1': 591.3, 'COTP1': 305.05, 'MODP1': 262.52, 'DWNP1': 194.0, 'CDFP1': 149.7}
QKNOWN = {'COTP1': {'p14': 5180}, 'MODP1': {'p14': 6200, 'p17': 16550}, 'DWNP1': {'p03': 7050, 'p17': 17400}, 'CDFP1': {'p03': 12895}}
ZONE_OF_MODEL = {'M03': 'DWNP1', 'M02': 'DWNP1', 'M01': 'DWNP1', 'M12': 'CDFP1', 'M05': 'CDFP1', 'M04': None}
MODELS = ['M01', 'M03', 'M02', 'M12', 'M04', 'M05']
have = lambda m, p: os.path.exists(f'cells/{m}_{p}.npz')
os.makedirs('ws2', exist_ok=True)

def gauge_levels(g):
    m = GAUGE_MODEL[g]; gx, gy = T.transform(GM[g]['lon'], GM[g]['lat']); out = {}; bed = None
    rs, rq = np.array(RAT[g][0]), np.array(RAT[g][1])
    for p in DESIGN:
        if not have(m, p): continue
        z = np.load(f'cells/{m}_{p}.npz'); ii = np.array(cKDTree(z['xy']).query_ball_point([gx, gy], 250))
        b = ii[np.argsort(z['zmin'][ii])[:5]]; out[p] = float(np.median(z['wse'][b])); bed = float(z['zmin'][b].min())
    bias = sorted((out[p], out[p] - (DATUM[g] + np.interp(q, rq, rs))) for p, q in QKNOWN.get(g, {}).items() if p in out and q <= rq.max())
    lvl = lambda stage: DATUM[g] + stage + (float(np.interp(DATUM[g] + stage, [a for a, _ in bias], [b for _, b in bias])) if bias else 0.0)
    return out, bed, lvl
LEVELS = []
for g in GORDER:
    c = GM[g]['cats']; LEVELS.append([c['action']['stage'], c['minor']['stage'], c['moderate']['stage'], c['major']['stage'], max(GM[g]['crests'][0]['stage'], c['major']['stage'] + 1)])
LADDER = {g: gauge_levels(g) for g in GORDER}

# West Branch split along the river between Honey Brook, Coatesville and Modena (as wshed.py)
st = gpd.read_file('/home/claude/bm/gis/streams.gpkg'); wb = st[st.NAME == 'West Branch Brandywine Creek']
line = max(getattr(linemerge(MultiLineString([g for geom in wb.geometry for g in getattr(geom, 'geoms', [geom])])), 'geoms', []), key=lambda l: l.length)
pos = {g: line.project(Point(*T.transform(GM[g]['lon'], GM[g]['lat']))) for g in ('HNBP1', 'COTP1', 'MODP1')}
if pos['HNBP1'] > pos['MODP1']:
    line = LineString(line.coords[::-1]); pos = {g: line.length - v for g, v in pos.items()}
cuts = [(pos['HNBP1'] + pos['COTP1']) / 2, (pos['COTP1'] + pos['MODP1']) / 2]
sts = np.arange(0, line.length, 100); KT = cKDTree(np.array([line.interpolate(s).coords[0] for s in sts]))

def run(m):
    poly = gpd.read_file(PER[m]).to_crs(3857).geometry.union_all()
    x0, y0, x1, y1 = poly.bounds
    c0 = int(math.floor((x0 + O) / RES)) // 256 * 256; c1 = (int(math.ceil((x1 + O) / RES)) // 256 + 1) * 256
    r0 = int(math.floor((O - y1) / RES)) // 256 * 256; r1 = (int(math.ceil((O - y0) / RES)) // 256 + 1) * 256
    W, H = c1 - c0, r1 - r0; tr = Affine(RES, 0, -O + c0 * RES, 0, -RES, O - r0 * RES)
    hc, wc = H // CO + 2, W // CO + 2
    gx = tr.c + (np.arange(wc) * CO + 0.5) * RES; gy = tr.f - (np.arange(hc) * CO + 0.5) * RES
    GX, GY = np.meshgrid(gx, gy)
    # gauge zone of each coarse node
    if ZONE_OF_MODEL[m]: Zc = np.full((hc, wc), GORDER.index(ZONE_OF_MODEL[m]), 'uint8')
    else:
        X2, Y2 = TM.transform(GX.ravel(), GY.ravel()); _, k = KT.query(np.c_[X2, Y2]); s = sts[k]
        Zc = np.where(s < cuts[0], 0, np.where(s < cuts[1], 1, 2)).astype('uint8').reshape(hc, wc)
    # smooth peak water surface of each design run on the coarse grid
    WSc = {}; FLc = {}; FWc = {}
    t = Transformer.from_crs(2272, 3857, always_xy=True)
    for p in DESIGN:
        if not have(m, p): continue
        C = np.load(f'cells/{m}_{p}.npz'); cx, cy = t.transform(C['xy'][:, 0].astype('float64'), C['xy'][:, 1].astype('float64'))
        ok = np.isfinite(C['wse']) & (C['wse'] > -1000)
        f = LinearNDInterpolator(np.c_[cx[ok], cy[ok]], C['wse'][ok].astype('float64'))
        a = np.empty((hc, wc), 'float32')
        for i in range(0, hc, 256): a[i:i + 256] = f(GX[i:i + 256], GY[i:i + 256])
        WSc[p] = a
        # where this run is real flooding (model cell 1 ft+ deep at its low point), not the thin rain sheet on dry ground
        cd = np.where(ok, C['wse'] - C['zmin'], 0); _, nn = cKDTree(np.c_[cx, cy]).query(np.c_[GX.ravel(), GY.ravel()], distance_upper_bound=60)
        fl = np.zeros(nn.shape, bool); g = nn < len(cd); fl[g] = cd[nn[g]] >= 2.0
        FLc[p] = ndimage.binary_dilation(fl.reshape(hc, wc), iterations=3)       # ~40 m margin for the rise to spread
        # cells this run actually floods (0.5 ft+ at the low point): river/creek water, not the rain film on every cell
        fw = np.zeros(nn.shape, bool); fw[g] = cd[nn[g]] >= 1.0
        FWc[p] = ndimage.binary_dilation(fw.reshape(hc, wc), iterations=1)
    # per level: an effective water surface (coarse) and a depth factor per zone
    LW = np.full((5, hc, wc), np.nan, 'float32'); LF = np.ones((5, hc, wc), 'float32'); LM = np.zeros((5, hc, wc), 'uint8')
    used = {}
    for gi, g in enumerate(GORDER):
        zm = Zc == gi
        if not zm.any(): continue
        Wg, bedg, lvl = LADDER[g]
        runs = sorted([p for p in DESIGN if p in Wg and p in WSc], key=lambda p: Wg[p])
        if not runs: continue
        used[g] = runs; Wk = np.array([Wg[p] for p in runs]); WS = [WSc[p] for p in runs]
        for li, stage in enumerate(LEVELS[gi]):
            tt = lvl(stage)
            if tt <= Wk[0]: w = WS[0]; LF[li][zm] = max(0.0, (tt - bedg) / max(0.1, Wk[0] - bedg)); fm = FWc[runs[0]]
            elif tt >= Wk[-1]: w = WS[-1] + min(3.0, tt - Wk[-1]) * FLc[runs[-1]]; fm = FWc[runs[-1]] | FLc[runs[-1]]      # raise only the flooded areas
            else:
                k = int(np.searchsorted(Wk, tt)) - 1; fr = (tt - Wk[k]) / max(1e-6, Wk[k + 1] - Wk[k]); w = WS[k] + fr * (WS[k + 1] - WS[k]); fm = FWc[runs[k + 1]]
            LW[li][zm] = w[zm]; LM[li][zm] = fm[zm]
    del WSc, FLc, FWc, GX, GY
    sb = gpd.GeoSeries([poly], crs=3857).to_crs(2272).total_bounds
    stl = gpd.read_file('/home/claude/bm/gis/streams.gpkg', bbox=tuple(sb)); stl = stl[stl.STREAM_ORD >= 2].geometry.buffer(8).to_crs(3857)
    SM = np.zeros((H, W), bool)
    first = np.zeros((H, W), 'uint8'); zone = np.zeros((H, W), 'uint8')
    S = 512
    for a in range(0, H, S):
        h = min(S, H - a); ts = tr * Affine.translation(0, a)
        G = ground(ts, h, W)
        rr, cc = np.mgrid[a:a + h, 0:W].astype('float32'); crd = [rr / CO, cc / CO]
        ins = rasterize([(poly, 1)], out_shape=(h, W), transform=ts, dtype='uint8') == 1
        fz = ndimage.map_coordinates(Zc, crd, order=0, mode='nearest')
        SM[a:a + h] = rasterize([(g, 1) for g in stl if g is not None and not g.is_empty], out_shape=(h, W), transform=ts, dtype='uint8', all_touched=True) == 1
        blk = np.zeros((h, W), 'uint8')
        for li in range(4, -1, -1):                    # highest level first, lower levels overwrite
            w = ndimage.map_coordinates(LW[li], crd, order=1, mode='nearest', cval=np.nan)
            fct = ndimage.map_coordinates(LF[li], crd, order=0, mode='nearest')
            d = (w - G) * fct
            fmk = ndimage.map_coordinates(LM[li], crd, order=0, mode='nearest') == 1
            blk[ins & fmk & np.isfinite(d) & (d >= MIN_FT)] = li + 1
        first[a:a + h] = blk; zone[a:a + h] = np.where(blk > 0, fz, 0)
        del G, rr, cc, w, d, fz
    # drop specks under 1/4 acre at every level (levels nest, so test each cumulative extent)
    ga = (RES * math.cos(math.radians(Transformer.from_crs(3857, 4326, always_xy=True).transform((x0 + x1) / 2, (y0 + y1) / 2)[1]))) ** 2
    keep_first = np.zeros_like(first)
    for li in range(5, 0, -1):
        mk = (first > 0) & (first <= li)
        lab, n = ndimage.label(mk, structure=np.ones((3, 3), bool))
        if n:
            # keep only flooding connected to a mapped creek or river channel (drops isolated ponding and specks)
            k = np.bincount(lab[SM], minlength=n + 1) > 0; k[0] = False
            keep_first[k[lab]] = li                    # smallest level whose extent keeps the pixel
        del lab, mk
    first = keep_first; zone[first == 0] = 0; del SM
    prof = dict(driver='GTiff', height=H, width=W, count=2, dtype='uint8', crs='EPSG:3857', transform=tr, nodata=0, compress='deflate', tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(f'ws2/{m}.tif', 'w', **prof) as o: o.write(first, 1); o.write(zone, 2)
    print(m, 'runs', used, 'px by level', [int((first == k).sum()) for k in range(1, 6)], flush=True)

def summary(cur):
    # one image at z14 (~7 m) for clicks and the address check: R = level, G = zone (same layout as wshed.py)
    xs = [k[0] for k in cur]; ys = [k[1] for k in cur]; tx0, tx1, ty0, ty1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
    img = np.zeros(((ty1 - ty0) * 256, (tx1 - tx0) * 256, 4), 'uint8')
    for (x, y), (L, Zn) in cur.items():
        o = img[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256]; o[..., 0] = L; o[..., 1] = np.where(L > 0, Zn, 0); o[..., 3] = np.where(L > 0, 255, 0)
    def ll(px, py, zz=14):
        n2 = 2 ** zz; return px / n2 * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * py / n2))))
    w_, n_ = ll(tx0, ty0); e_, s_ = ll(tx1, ty1)
    G = '/home/claude/exton-stormwater/Brandywine/data/gauges'
    Image.fromarray(img, 'RGBA').save(f'{G}/watershed.png', optimize=True)
    J = json.load(open(f'{G}/watershed.json'))
    J.update({'bounds': [[round(s_, 6), round(w_, 6)], [round(n_, 6), round(e_, 6)]], 'levels': LEVELS, 'tiles': 'data/gauges/wstiles', 'method': 'lidar z16, 0.25 ft, model-flooded cells (1 ft+) connected to a creek', 'creek': True})
    json.dump(J, open(f'{G}/watershed.json', 'w'), separators=(',', ':'))
    print('summary', img.shape)

def tiles():
    import shutil
    if os.path.isdir(OUTT): shutil.rmtree(OUTT)
    src = []
    for m in MODELS:
        f = f'ws2/{m}.tif'
        if not os.path.exists(f): continue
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
        if z == 14: summary(cur)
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

if __name__ == '__main__':
    for m in (_args or MODELS):
        if m != 'tiles': run(m)
    if not _args or 'tiles' in _args: tiles()
