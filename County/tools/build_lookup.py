"""Build compact depth-lookup images for 'Check a location': one PNG per storm, EPSG:4326 grid,
red channel = depth in 0.1 ft (1..249), 0 = dry/not modeled; alpha 255 where a model covers the cell.
Usage: python3 build_lookup.py <depth tif dir> <out dir> <perimeters.json: {model: perimeter file}>"""
import sys, json, numpy as np, rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from PIL import Image
src, out, perf = sys.argv[1:4]
import geopandas as gpd
from rasterio.features import geometry_mask
PER = json.load(open(perf))
STORMS = {'p03': ('10-year, 6-hour storm', ['M03', 'M12', 'M02', 'M04', 'M05', 'M01']),
          'p17': ('100-year, 24-hour storm', ['M03', 'M12', 'M02', 'M04', 'M05', 'M01']),
          'p19w': ('Hurricane Ida, Sept 1, 2021 (best-match run)', ['M03', 'M12', 'M02', 'M04', 'M05'])}
W, S, E, N, RES = -75.98, 39.84, -75.55, 40.18, 0.00018   # ~55-65 ft cells
w, h = int((E - W) / RES), int((N - S) / RES); T = from_origin(W, N, RES, RES)
meta = {'bounds': [[S, W], [N, E]], 'size': [w, h], 'encoding': 'red = depth x10 ft (1-249), 0 = dry; alpha 0 = outside modeled area', 'storms': {}}
for p, (name, models) in STORMS.items():
    acc = np.full((h, w), np.nan, 'float32'); cov = np.zeros((h, w), bool)
    for m in models:
        with rasterio.open(f'{src}/{m}_{p}_depth_ft.tif') as r:
            a = r.read(1).astype('float32')
            dst = np.full((h, w), np.nan, 'float32'); reproject(a, dst, src_transform=r.transform, src_crs=r.crs, dst_transform=T, dst_crs='EPSG:4326', resampling=Resampling.max, src_nodata=np.nan, dst_nodata=np.nan)
            acc = np.fmax(acc, dst)
        poly = gpd.read_file(PER[m]).to_crs(4326).geometry.union_all()
        cov |= ~geometry_mask([poly], (h, w), T)
    v = np.where(np.isfinite(acc) & cov, np.clip(np.round(acc * 10), 0, 249), 0).astype('uint8')
    alpha = np.where(cov, 255, 0).astype('uint8')
    rgba = np.dstack([v, np.zeros_like(v), np.zeros_like(v), alpha])
    Image.fromarray(rgba, 'RGBA').save(f'{out}/{p}.png', optimize=True)
    meta['storms'][p] = {'name': name, 'models': models}
    print(p, name, int((v > 4).sum()), 'wet cells')
json.dump(meta, open(f'{out}/lookup.json', 'w'), indent=1)
