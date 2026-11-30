"""Flood depth from a model run, the way RAS Mapper does it, on 1-m USGS lidar.

For each model cell we have its peak water-surface elevation (cells/{M}_{p}.npz). The water surface is
interpolated smoothly between cell centres (no flat shelves at cell edges), sampled onto the web-map z16 pixel
grid (~1.8 m on the ground), and the lidar ground (averaged from 1 m) is subtracted. Water at least
MIN_FT deep counts as flooding; isolated wet specks under SPECK_AC acres are removed. Nothing else is filtered.

Writes:
  d2/{M}_{p}.tif          uint16 depth in 0.01 ft, EPSG:3857 on the global z16 grid (0 = dry)   -> map tiles
  out/{M}_{p}_depth_ft.tif float32 depth (ft), 10 ft EPSG:2272                                 -> buildings, roads, lookups
  out/{M}_{p}.png          Atlas overlay;  out/meta.json acres
usage: python3 depth2.py M04_p17 [M02_p03 ...]
"""
import sys, os, glob, json, math, numpy as np, rasterio, geopandas as gpd
from rasterio.features import rasterize
from rasterio.warp import reproject, Resampling, calculate_default_transform, transform_bounds
from rasterio.transform import Affine
from scipy.interpolate import LinearNDInterpolator
from scipy import ndimage
from pyproj import Transformer
from PIL import Image

MIN_FT = 0.25
SPECK_AC = 0.25
O = 20037508.342789244; Z = 16; RES = 2 * O / (256 * 2 ** Z)          # z16 pixel, mercator metres
PER = json.load(open('/home/claude/dash/perims.json'))
LIDAR = sorted(glob.glob('/home/claude/ebb/lidar/*.tif'))
_lb = [(f, rasterio.open(f).bounds) for f in LIDAR]
CO = 8                                                                 # coarse WSE grid step (fine px)
BINS = [0.5, 1, 2, 4, 8]; COL = [(198, 219, 239), (158, 202, 225), (107, 174, 214), (49, 130, 189), (8, 81, 156), (8, 48, 107)]
os.makedirs('d2', exist_ok=True)

def ground(tr, h, w):
    """Lidar ground (ft NAVD88) averaged onto the given EPSG:3857 grid."""
    out = np.full((h, w), np.nan, 'float32')
    b = transform_bounds(3857, 26918, *rasterio.transform.array_bounds(h, w, tr))
    for f, lb in _lb:
        if lb.right < b[0] or lb.left > b[2] or lb.top < b[1] or lb.bottom > b[3]: continue
        with rasterio.open(f) as r:
            t = np.full((h, w), np.nan, 'float32')
            reproject(rasterio.band(r, 1), t, dst_transform=tr, dst_crs=3857, resampling=Resampling.average, src_nodata=r.nodata, dst_nodata=np.nan)
        out = np.where(np.isnan(out), t, out)
    return out * 3.28084                                                # lidar is metres; model is US feet

def run(tag):
    m, p = tag.split('_', 1)
    poly = gpd.read_file(PER[m]).to_crs(3857).geometry.union_all()
    x0, y0, x1, y1 = poly.bounds
    c0 = int(math.floor((x0 + O) / RES)) // 256 * 256; c1 = (int(math.ceil((x1 + O) / RES)) // 256 + 1) * 256
    r0 = int(math.floor((O - y1) / RES)) // 256 * 256; r1 = (int(math.ceil((O - y0) / RES)) // 256 + 1) * 256
    W, H = c1 - c0, r1 - r0; tr = Affine(RES, 0, -O + c0 * RES, 0, -RES, O - r0 * RES)
    # smooth water surface on a coarse grid, then bilinear to the fine grid
    C = np.load(f'cells/{tag}.npz'); t = Transformer.from_crs(2272, 3857, always_xy=True)
    cx, cy = t.transform(C['xy'][:, 0].astype('float64'), C['xy'][:, 1].astype('float64'))
    ok = np.isfinite(C['wse']) & (C['wse'] > -1000)
    f = LinearNDInterpolator(np.c_[cx[ok], cy[ok]], C['wse'][ok].astype('float64'))
    hc, wc = H // CO + 2, W // CO + 2
    gx = tr.c + (np.arange(wc) * CO + 0.5) * RES; gy = tr.f - (np.arange(hc) * CO + 0.5) * RES
    Wc = np.empty((hc, wc), 'float32')
    for i in range(0, hc, 256):
        X, Y = np.meshgrid(gx, gy[i:i + 256]); Wc[i:i + 256] = f(X, Y)
    D = np.zeros((H, W), 'uint16')
    inside = np.zeros((H, W), bool)
    S = 1024
    for a in range(0, H, S):
        h = min(S, H - a); ts = tr * Affine.translation(0, a)
        G = ground(ts, h, W)
        rr, cc = np.mgrid[a:a + h, 0:W]
        Ws = ndimage.map_coordinates(Wc, [(rr - 0.0) / CO, cc / CO], order=1, mode='nearest', cval=np.nan).astype('float32')
        ins = rasterize([(poly, 1)], out_shape=(h, W), transform=ts, dtype='uint8') == 1
        d = Ws - G; d[~ins | ~np.isfinite(d)] = 0
        D[a:a + h] = np.clip(np.round(d * 100), 0, 65000).astype('uint16') * (d >= MIN_FT)
        inside[a:a + h] = ins
        del G, rr, cc, Ws
    # remove isolated specks
    wet = D > 0
    lab, n = ndimage.label(wet, structure=np.ones((3, 3), bool))
    if n:
        ga = (RES * math.cos(math.radians(Transformer.from_crs(3857, 4326, always_xy=True).transform((x0 + x1) / 2, (y0 + y1) / 2)[1]))) ** 2
        sz = ndimage.sum(wet, lab, np.arange(1, n + 1)) * ga / 4046.86
        keep = np.zeros(n + 1, bool); keep[1:] = sz >= SPECK_AC
        D[~keep[lab]] = 0
        del lab
    prof = dict(driver='GTiff', height=H, width=W, count=1, dtype='uint16', crs='EPSG:3857', transform=tr, nodata=0, compress='deflate', predictor=2, tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(f'd2/{tag}.tif', 'w', **prof) as o: o.write(D, 1)
    # 10-ft EPSG:2272 grid for the building, road and lookup tools
    Df = np.where(D > 0, D / 100.0, np.nan).astype('float32')
    dt, dw, dh = calculate_default_transform(3857, 2272, W, H, *rasterio.transform.array_bounds(H, W, tr), resolution=10)
    T = np.full((dh, dw), np.nan, 'float32')
    reproject(Df, T, src_transform=tr, src_crs=3857, dst_transform=dt, dst_crs=2272, resampling=Resampling.average, src_nodata=np.nan, dst_nodata=np.nan)   # mean of the wet part
    p2 = dict(driver='GTiff', height=dh, width=dw, count=1, dtype='float32', crs='EPSG:2272', transform=dt, nodata=np.nan, compress='deflate')
    with rasterio.open(f'out/{tag}_depth_ft.tif', 'w', **p2) as o: o.write(T, 1)
    # Atlas overlay (~8 m), deepest water per pixel so narrow streams stay visible
    mt, mw, mh = calculate_default_transform(3857, 3857, W, H, *rasterio.transform.array_bounds(H, W, tr), resolution=8.0)
    M = np.full((mh, mw), np.nan, 'float32')
    reproject(Df, M, src_transform=tr, src_crs=3857, dst_transform=mt, dst_crs=3857, resampling=Resampling.max, src_nodata=np.nan, dst_nodata=np.nan)
    k = np.digitize(np.nan_to_num(M, nan=-1), BINS); rgba = np.zeros((mh, mw, 4), 'uint8')
    for i, c in enumerate(COL): rgba[k == i, :3] = c
    rgba[..., 3] = np.where(np.isnan(M), 0, 210)
    Image.fromarray(rgba).save(f'out/{tag}.png', optimize=True)
    tg = Transformer.from_crs(3857, 4326, always_xy=True); l, bo, r, tp = rasterio.transform.array_bounds(mh, mw, mt)
    lo1, la1 = tg.transform(l, bo); lo2, la2 = tg.transform(r, tp)
    ga = (RES * math.cos(math.radians((la1 + la2) / 2))) ** 2
    acres = float((D > 0).sum() * ga / 4046.86); acres05 = float((D >= 50).sum() * ga / 4046.86)
    print(tag, 'acres 0.25ft+', round(acres), '0.5ft+', round(acres05), 'max', round(D.max() / 100, 1), flush=True)
    return dict(bounds=[[la1, lo1], [la2, lo2]], acres=round(acres), acres05=round(acres05), tile_origin=[c0, r0], size=[W, H])

if __name__ == '__main__':
    meta = json.load(open('out/meta.json')) if os.path.exists('out/meta.json') else {}
    for a in sys.argv[1:]:
        meta[a] = run(a); json.dump(meta, open('out/meta.json', 'w'), indent=1)
