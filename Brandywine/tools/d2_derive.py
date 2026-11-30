"""Re-derive out/{tag}_depth_ft.tif (10-ft, mean depth of the wet part of each cell) from d2/{tag}.tif."""
import sys, numpy as np, rasterio
from rasterio.warp import reproject, Resampling, calculate_default_transform
for tag in sys.argv[1:]:
    with rasterio.open(f'd2/{tag}.tif') as r:
        D = r.read(1); tr = r.transform; H, W = D.shape
    Df = np.where(D > 0, D / 100.0, np.nan).astype('float32')
    dt, dw, dh = calculate_default_transform(3857, 2272, W, H, *rasterio.transform.array_bounds(H, W, tr), resolution=10)
    T = np.full((dh, dw), np.nan, 'float32')
    reproject(Df, T, src_transform=tr, src_crs=3857, dst_transform=dt, dst_crs=2272, resampling=Resampling.average, src_nodata=np.nan, dst_nodata=np.nan)
    with rasterio.open(f'out/{tag}_depth_ft.tif', 'w', driver='GTiff', height=dh, width=dw, count=1, dtype='float32', crs='EPSG:2272', transform=dt, nodata=np.nan, compress='deflate') as o: o.write(T, 1)
    print(tag, flush=True)
