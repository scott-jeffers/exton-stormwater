"""Watershed-wide NWS flood-stage map for Brandywine Flood Watch.

Each place is governed by one NWS flood-stage gauge (the gauge it drains past, or on the West Branch the
nearest gauge along the river). For each NWS level at that gauge (Action, Minor, Moderate, Major, Record crest)
we find where that level sits between our design-storm runs at the gauge, then apply the same position to every
model cell in the area the gauge governs (tributaries included): between two runs the peak water surface is
interpolated; below the smallest run the depth is scaled down. Depth = water surface - 30-ft lidar ground.
This treats the storm as even across the area (a design-storm assumption).

Output: Brandywine/data/gauges/watershed.png  (R = first NWS level that floods the pixel: 1 action .. 5 record,
G = governing gauge index, 0 = dry) and watershed.json.
"""
import json, os, numpy as np, rasterio, geopandas as gpd
from rasterio.merge import merge
from rasterio.features import rasterize
from rasterio.warp import reproject, calculate_default_transform, transform_bounds
from rasterio.enums import Resampling
from scipy.spatial import cKDTree
from scipy import ndimage
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import linemerge
from pyproj import Transformer
from PIL import Image

OUT = '/home/claude/exton-stormwater/Brandywine/data/gauges'
GM = json.load(open(f'{OUT}/gauges.json'))
RAT = json.load(open('/tmp/ratings.json'))
T = Transformer.from_crs(4326, 2272, always_xy=True)
R = 30.0
DESIGN = ['p12', 'p03', 'p14', 'p17']          # design storms only (Ida is not even across the watershed)
GORDER = ['HNBP1', 'COTP1', 'MODP1', 'DWNP1', 'CDFP1']
GAUGE_MODEL = {'HNBP1': 'M04', 'COTP1': 'M04', 'MODP1': 'M04', 'DWNP1': 'M02', 'CDFP1': 'M05'}
DATUM = {'HNBP1': 591.3, 'COTP1': 305.05, 'MODP1': 262.52, 'DWNP1': 194.0, 'CDFP1': 149.7}
QKNOWN = {'COTP1': {'p14': 5180}, 'MODP1': {'p14': 6200, 'p17': 16550}, 'DWNP1': {'p03': 7050, 'p17': 17400}, 'CDFP1': {'p03': 12895}}
ZONE_OF_MODEL = {'M03': 'DWNP1', 'M02': 'DWNP1', 'M01': 'DWNP1', 'M12': 'CDFP1', 'M05': 'CDFP1', 'M04': None}  # M04 split along the West Branch
PER = json.load(open('perims.json'))
MODELS = ['M01', 'M03', 'M02', 'M12', 'M04', 'M05']
have = lambda m, p: os.path.exists(f'cells/{m}_{p}.npz')

# ---- grid over the modeled watershed
polys = {m: gpd.read_file(PER[m]).to_crs(2272).geometry.union_all() for m in MODELS}
allp = gpd.GeoSeries(list(polys.values()), crs=2272).union_all(); x0, y0, x1, y1 = allp.bounds
W = int((x1 - x0) / R) + 1; H = int((y1 - y0) / R) + 1; tr = rasterio.transform.from_origin(x0, y1, R, R)
DEMS = [rasterio.open(f'/home/claude/{g}/dem10ft.tif') for g in ('ebb', 'wb', 'bm')]
Z = np.full((H, W), np.nan, 'float32')
for d in DEMS:
    t = np.full((H, W), np.nan, 'float32')
    reproject(rasterio.band(d, 1), t, dst_transform=tr, dst_crs='EPSG:2272', resampling=Resampling.average, src_nodata=d.nodata, dst_nodata=np.nan)
    Z = np.where(np.isnan(Z), t, Z)
Z[Z < -1000] = np.nan
owner = np.zeros((H, W), 'uint8')            # model index + 1 (first perimeter wins)
for i, m in enumerate(MODELS):
    mk = rasterize([(polys[m], 1)], out_shape=(H, W), transform=tr).astype(bool)
    owner[mk & (owner == 0)] = i + 1
rr, cc = np.nonzero(owner); xs = x0 + (cc + .5) * R; ys = y1 - (rr + .5) * R
print('grid', W, H, 'model px', len(rr))

# ---- governing gauge per pixel
zone = np.full((H, W), 255, 'uint8')
for m, g in ZONE_OF_MODEL.items():
    if g: zone[owner == MODELS.index(m) + 1] = GORDER.index(g)
# West Branch model: split along the river at the midpoints between Honey Brook, Coatesville and Modena
st = gpd.read_file('/home/claude/bm/gis/streams.gpkg'); wb = st[st.NAME == 'West Branch Brandywine Creek']
lines = list(getattr(linemerge(MultiLineString([g for geom in wb.geometry for g in getattr(geom, 'geoms', [geom])])), 'geoms', []))
line = max(lines, key=lambda l: l.length)
pos = {g: line.project(Point(*T.transform(GM[g]['lon'], GM[g]['lat']))) for g in ('HNBP1', 'COTP1', 'MODP1')}
if pos['HNBP1'] > pos['MODP1']:  # orient upstream -> downstream
    line = LineString(line.coords[::-1]); pos = {g: line.length - v for g, v in pos.items()}
cuts = [(pos['HNBP1'] + pos['COTP1']) / 2, (pos['COTP1'] + pos['MODP1']) / 2]
sts = np.arange(0, line.length, 100); P = np.array([line.interpolate(s).coords[0] for s in sts]); kt = cKDTree(P)
m4 = owner == MODELS.index('M04') + 1; r4, c4 = np.nonzero(m4)
_, k = kt.query(np.c_[x0 + (c4 + .5) * R, y1 - (r4 + .5) * R]); s = sts[k]
zone[r4, c4] = np.where(s < cuts[0], 0, np.where(s < cuts[1], 1, 2))

# ---- gauge ladders: stage of each design run at its gauge (bias-corrected like the reach maps)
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
cat = np.zeros((H, W), 'uint8')
info = {}
for gi, g in enumerate(GORDER):
    Wg, bedg, lvl = gauge_levels(g)
    zmask = zone == gi
    for mi, m in enumerate(MODELS):
        px = zmask & (owner == mi + 1)
        if not px.any(): continue
        runs = [p for p in DESIGN if p in Wg and have(m, p)]
        if not runs: continue
        runs.sort(key=lambda p: Wg[p]); Wk = np.array([Wg[p] for p in runs])
        pr, pc = np.nonzero(px); X = x0 + (pc + .5) * R; Y = y1 - (pr + .5) * R; zz = Z[pr, pc]
        WS = []
        for p in runs:
            z = np.load(f'cells/{m}_{p}.npz'); d, i = cKDTree(z['xy']).query(np.c_[X, Y]); w = z['wse'][i].astype('float32'); w[d > 200] = np.nan; WS.append(w)
        WS = np.array(WS)
        prev = np.zeros(len(pr), bool); first = np.zeros(len(pr), 'uint8')
        for li, stage in enumerate(LEVELS[gi]):
            t = lvl(stage)
            if t <= Wk[0]: dep = (WS[0] - zz) * max(0.0, (t - bedg) / max(0.1, Wk[0] - bedg))
            elif t >= Wk[-1]: dep = WS[-1] + (t - Wk[-1]) - zz if t - Wk[-1] < 3 else WS[-1] + 3 - zz
            else:
                k = int(np.searchsorted(Wk, t)) - 1; f = (t - Wk[k]) / max(1e-6, Wk[k + 1] - Wk[k]); dep = WS[k] + f * (WS[k + 1] - WS[k]) - zz
            wet = np.nan_to_num(dep) >= 0.5
            # keep connected flooding of 2+ acres (same rule as the flood maps)
            G = np.zeros((H, W), bool); G[pr[wet], pc[wet]] = True
            lab, n = ndimage.label(G, structure=np.ones((3, 3))); sz = ndimage.sum(G, lab, range(1, n + 1)) * R * R / 43560
            ok = np.zeros(n + 1, bool); ok[1:] = sz >= 2.0; wet = ok[lab[pr, pc]]
            new = wet & ~prev; first[new] = li + 1; prev |= wet
        cat[pr, pc] = np.where(first > 0, first, cat[pr, pc])
        info.setdefault(g, {})[m] = {'runs': runs, 'px': int(px.sum()), 'wet': {k: int((first == k + 1).sum()) for k in range(5)}}
    print(g, {m: v['wet'] for m, v in info.get(g, {}).items()})

# ---- web mercator image: R = level, G = gauge zone
dt, dw, dh = calculate_default_transform('EPSG:2272', 'EPSG:3857', W, H, x0, y0, x1, y1, resolution=9.0)
def wm(a, nd):
    o = np.full((dh, dw), nd, 'uint8'); reproject(a, o, src_transform=tr, src_crs='EPSG:2272', dst_transform=dt, dst_crs='EPSG:3857', resampling=Resampling.nearest, src_nodata=nd, dst_nodata=nd); return o
C = wm(cat, 0); Zn = wm(np.where(cat > 0, zone, 255).astype('uint8'), 255)
rgba = np.zeros((dh, dw, 4), 'uint8'); rgba[..., 0] = C; rgba[..., 1] = Zn; rgba[..., 3] = np.where(C > 0, 255, 0)
w_, s_, e_, n_ = transform_bounds('EPSG:3857', 'EPSG:4326', *rasterio.transform.array_bounds(dh, dw, dt))
Image.fromarray(rgba, 'RGBA').save(f'{OUT}/watershed.png', optimize=True)
json.dump({'bounds': [[round(s_, 6), round(w_, 6)], [round(n_, 6), round(e_, 6)]], 'gauges': GORDER, 'levels': LEVELS, 'img': 'data/gauges/watershed.png',
           'runs': {g: {m: v['runs'] for m, v in d.items()} for g, d in info.items()}}, open(f'{OUT}/watershed.json', 'w'), separators=(',', ':'))
print('watershed.png', rgba.shape, os.path.getsize(f'{OUT}/watershed.png') // 1024, 'KB')
