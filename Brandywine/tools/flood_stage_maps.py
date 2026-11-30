"""NWS flood-category inundation for the Brandywine Flood Watch gauge view.

For each NWS forecast/flood-category gauge, trace the named river through the gauge, build a modeled
peak water-surface profile for each finished HEC-RAS run, and map the profile onto 10-ft lidar
(height-above-river method, like NOAA's flood inundation map libraries). The gauge reading sets the
profile: runs that bracket it are interpolated; below the smallest run the depth above the channel
is scaled down. Each pixel stores the lowest gauge stage that wets it, connected to the river.

Output: Brandywine/data/gauges/<lid>.png (8-bit, stage*10, 255 = dry) + gauges.json
"""
import json, os, io, numpy as np, rasterio, geopandas as gpd
from rasterio.merge import merge
from rasterio.warp import reproject, calculate_default_transform, transform_bounds
from rasterio.enums import Resampling
from rasterio.features import rasterize
from shapely.ops import linemerge, substring
from shapely.geometry import Point, MultiLineString
from scipy.spatial import cKDTree
from scipy import ndimage
from pyproj import Transformer
from PIL import Image

OUT = '/home/claude/exton-stormwater/Brandywine/data/gauges'; os.makedirs(OUT, exist_ok=True)
C = json.load(open('/tmp/nwps_cats.json')); RAT = json.load(open('/tmp/ratings.json'))
T = Transformer.from_crs(4326, 2272, always_xy=True)
MI = 5280
# lid: river name, model, runs with model peak flow at the gauge (None = not measured), datum in NAVD88 ft,
#      reach upstream / downstream of the gauge (mi)
G = {
 'HNBP1': ('West Branch Brandywine Creek', 'M04', {'p03': None, 'p14': None, 'p17': None}, 591.3, 2.5, 2.5),
 'COTP1': ('West Branch Brandywine Creek', 'M04', {'p03': None, 'p14': 5180, 'p17': None, 'p19w': None}, 306.05 - 1.0, 3.0, 1.0),
 'MODP1': ('West Branch Brandywine Creek', 'M04', {'p03': None, 'p14': 6200, 'p17': 16550, 'p19w': None}, 262.52, 1.0, 3.0),
 'DWNP1': ('East Branch Brandywine Creek', 'M02', {'p03': 7050, 'p14': None, 'p17': 17400, 'p19w': None}, 195.0 - 1.0, 3.0, 3.0),
 'CDFP1': ('Brandywine Creek', 'M05', {'p03': 12895, 'p17': None}, 149.7, 3.0, 2.0),
}
streams = gpd.read_file('/home/claude/bm/gis/streams.gpkg')
DEMS = [rasterio.open(f'/home/claude/{g}/dem10ft.tif') for g in ('wb', 'ebb', 'bm')]
COL = {'action': '#f5c400', 'minor': '#f08a24', 'moderate': '#e0352b', 'major': '#a23cc8'}
meta = {}

def river_line(name, gx, gy):
    s = streams[streams.NAME == name]
    m = linemerge(MultiLineString([g for geom in s.geometry for g in getattr(geom, 'geoms', [geom])]))
    lines = list(getattr(m, 'geoms', [m]))
    # chain: start with the line nearest the gauge, then greedily glue neighbours end-to-end
    p = Point(gx, gy); base = min(lines, key=lambda l: l.distance(p))
    return base, lines

def oriented(line, prof_z):
    return line

for lid, (name, mdl, runs, datum, up_mi, dn_mi) in G.items():
    c = C[lid]; gx, gy = T.transform(c['lon'], c['lat']); gp = Point(gx, gy)
    line, lines = river_line(name, gx, gy)
    # extend the chain both ways with touching lines (linemerge stops at junctions)
    from shapely.geometry import LineString
    coords = list(line.coords); used = {id(line)}
    for _ in range(40):
        grown = False
        for l in lines:
            if id(l) in used: continue
            a, b = l.coords[0], l.coords[-1]
            if np.hypot(a[0] - coords[-1][0], a[1] - coords[-1][1]) < 30: coords += list(l.coords)[1:]; used.add(id(l)); grown = True
            elif np.hypot(b[0] - coords[0][0], b[1] - coords[0][1]) < 30: coords = list(l.coords)[:-1] + coords; used.add(id(l)); grown = True
            elif np.hypot(b[0] - coords[-1][0], b[1] - coords[-1][1]) < 30: coords += list(l.coords)[::-1][1:]; used.add(id(l)); grown = True
            elif np.hypot(a[0] - coords[0][0], a[1] - coords[0][1]) < 30: coords = list(l.coords)[::-1][:-1] + coords; used.add(id(l)); grown = True
        if not grown: break
    line = LineString(coords)
    # stations every 100 ft; orient upstream -> downstream using the DEM
    n = int(line.length / 100) + 1; st = np.linspace(0, line.length, n); P = np.array([line.interpolate(s).coords[0] for s in st])
    cells = {p: np.load(f'cells/{mdl}_{p}.npz') for p in runs}
    c0 = cells[next(iter(runs))]; tree = cKDTree(c0['xy'])
    def chan(z, pts, r=200):
        out = np.full(len(pts), np.nan); bed = np.full(len(pts), np.nan)
        for i, ii in enumerate(tree.query_ball_point(pts, r)):
            if not ii: continue
            ii = np.array(ii); b = ii[np.argsort(c0['zmin'][ii])[:4]]; out[i] = np.median(z['wse'][b]); bed[i] = c0['zmin'][b].min()
        return out, bed
    _, bed = chan(c0, P)
    ok = np.isfinite(bed)
    if np.nanmean(bed[:max(5, n // 10)]) < np.nanmean(bed[-max(5, n // 10):]):
        line = LineString(line.coords[::-1]); P = P[::-1]; bed = bed[::-1]
    s0 = line.project(gp); a, b = max(0, s0 - up_mi * MI), min(line.length, s0 + dn_mi * MI)
    reach = substring(line, a, b)
    n = int(reach.length / 100) + 1; st = np.linspace(0, reach.length, n); P = np.array([reach.interpolate(s).coords[0] for s in st])
    gi = int(np.argmin(np.hypot(P[:, 0] - gx, P[:, 1] - gy)))
    prof = {}
    for p, z in cells.items():
        w, bd = chan(z, P); prof[p] = w
    bed = chan(c0, P)[1]
    keep = np.isfinite(bed) & np.all([np.isfinite(v) for v in prof.values()], axis=0)
    def smooth(v):  # running median, then no rise going downstream (peak envelope)
        v = ndimage.median_filter(np.where(np.isfinite(v), v, np.nanmedian(v)), size=7, mode='nearest')
        return np.minimum.accumulate(v)
    bed_s = ndimage.minimum_filter1d(np.where(np.isfinite(bed), bed, np.nanmax(bed[np.isfinite(bed)])), 9)
    bed_s = np.minimum.accumulate(bed_s)
    for p in prof: prof[p] = np.maximum(smooth(prof[p]), bed_s + 0.5)
    # gauge: model water level per run, and model bias vs the USGS rating where the run's flow is known
    rs, rq = np.array(RAT[lid][0]), np.array(RAT[lid][1])
    Wg = {p: float(prof[p][gi]) for p in prof}
    bias = [(Wg[p], Wg[p] - (datum + np.interp(Q, rq, rs))) for p, Q in runs.items() if Q and Q <= rq.max()]
    bias.sort()
    def model_level(stage):  # gauge stage -> model water level at the gauge
        e = datum + stage
        if not bias: return e
        return e + float(np.interp(e, [b0 for b0, _ in bias], [b1 for _, b1 in bias]))
    order = sorted(prof, key=lambda p: Wg[p]); W = np.array([Wg[p] for p in order]); PR = np.array([prof[p] for p in order])
    bg = bed_s[gi]
    def profile(stage):
        t = model_level(stage)
        if t <= W[0]: return bed_s + (PR[0] - bed_s) * max(0, (t - bg)) / max(0.1, W[0] - bg), 'scaled'
        if t >= W[-1]: return PR[-1] + (t - W[-1]), 'extrapolated' if t > W[-1] + 0.3 else 'modeled'
        k = int(np.searchsorted(W, t)) - 1; f = (t - W[k]) / max(1e-6, W[k + 1] - W[k])
        return PR[k] + f * (PR[k + 1] - PR[k]), 'interpolated'
    # DEM window around the reach (lateral 3,000 ft), 10 ft
    bx = reach.buffer(3000).bounds
    Z, ztr = merge(DEMS, bounds=bx, res=10, nodata=-9999); Z = Z[0].astype('float32'); Z[Z < -1000] = np.nan
    H, Wd = Z.shape
    rr, cc = np.indices(Z.shape); xs = ztr.c + (cc + .5) * ztr.a; ys = ztr.f + (rr + .5) * ztr.e
    st_tree = cKDTree(P); dist, idx = st_tree.query(np.c_[xs.ravel(), ys.ravel()]); dist = dist.reshape(Z.shape); idx = idx.reshape(Z.shape)
    inside = (dist < 3000) & (idx > 0) & (idx < n - 1) & np.isfinite(Z)
    # keep to the valley: within the 100-yr (or biggest) modeled flood footprint grown by 300 ft
    big = order[-1]; zb = cells[big]; wet = (zb['wse'] - zb['zmin']) > 0.3
    wt = cKDTree(zb['xy'][wet]); dd, _ = wt.query(np.c_[xs.ravel(), ys.ravel()], distance_upper_bound=300)
    inside &= np.isfinite(dd).reshape(Z.shape)
    chan_px = rasterize([(reach, 1)], out_shape=Z.shape, transform=ztr, all_touched=True).astype(bool)
    lo = c['cats']['action']['stage'] - 3; hi = max(c['crests'][0][1] if c['crests'] else 0, c['cats']['major']['stage']) + 3
    stages = np.round(np.arange(lo, hi + 0.01, 0.2), 1)
    thr = np.full(Z.shape, 255, 'uint8'); kinds = {}
    for s in stages:
        pr, kind = profile(s); kinds[float(s)] = kind
        wl = pr[idx]; fl = inside & (wl - Z > 0)
        lab, nl = ndimage.label(fl); keepl = np.unique(lab[chan_px & fl]); keepl = keepl[keepl > 0]
        conn = np.isin(lab, keepl)
        new = conn & (thr == 255); thr[new] = int(round(s * 10))
    # web mercator
    dt, dw, dh = calculate_default_transform('EPSG:2272', 'EPSG:3857', Wd, H, *rasterio.transform.array_bounds(H, Wd, ztr), resolution=4.0)
    M = np.full((dh, dw), 255, 'uint8')
    reproject(thr, M, src_transform=ztr, src_crs='EPSG:2272', dst_transform=dt, dst_crs='EPSG:3857', resampling=Resampling.nearest, src_nodata=255, dst_nodata=255)
    rows = np.where((M != 255).any(1))[0]; cols = np.where((M != 255).any(0))[0]
    M = M[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    dt2 = dt * rasterio.Affine.translation(cols[0], rows[0])
    w_, s_, e_, n_ = transform_bounds('EPSG:3857', 'EPSG:4326', *rasterio.transform.array_bounds(M.shape[0], M.shape[1], dt2))
    Image.fromarray(M, 'L').save(f'{OUT}/{lid}.png', optimize=True)
    # stage at which the model runs sit at the gauge (so the UI can say what is interpolated)
    inv = {p: round(float(np.interp(Wg[p], [model_level(x) for x in stages], stages)), 1) for p in order}
    r4 = lambda a: [round(x, 5) for x in a]
    rl = [T.transform(x, y, direction='INVERSE') for x, y in reach.coords]
    meta[lid] = dict(lid=lid, usgs=c['usgs'], name=c['name'], lat=c['lat'], lon=c['lon'], river=name,
        cats=c['cats'], crests=[dict(date=d, stage=s, flow=q) for d, s, q in c['crests']], impacts=[dict(stage=s, text=t) for s, t in c['impacts']],
        bounds=[[round(s_, 6), round(w_, 6)], [round(n_, 6), round(e_, 6)]], img=f'data/gauges/{lid}.png',
        stage_min=float(stages[0]), stage_max=float(stages[-1]), run_stage=inv, model_range=[min(inv.values()), max(inv.values())],
        reach=[r4(p) for p in rl[::max(1, len(rl) // 200)]], datum=round(datum, 2), model=mdl,
        wet_px={k: int((M <= int(round(v['stage'] * 10))).sum()) for k, v in c['cats'].items()})
    print(lid, 'reach %.1f mi' % (reach.length / MI), 'runs at gauge (stage):', inv, 'bias pts', [(round(a, 1), round(b, 1)) for a, b in bias],
          'img', M.shape, os.path.getsize(f'{OUT}/{lid}.png') // 1024, 'KB', {k: meta[lid]['wet_px'][k] for k in COL})
json.dump(meta, open(f'{OUT}/gauges.json', 'w'), separators=(',', ':'))
