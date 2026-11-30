"""Apply the Flood Atlas display rule to a Valley Creek dashboard scenario file, in place.

The rule (the same one depth.py applies to every Brandywine model):
  * flooding is water 0.5 ft deep or more;
  * a wet patch (8-connected) is kept if it touches a stream corridor (FEMA 1% flood zone widened 100 ft)
    or holds at least 5 acres of water (real ponding behind roads and dams);
  * water piled against the model's outer edge is dropped unless it is in a stream corridor.
Rain falling on every model cell leaves thousands of small puddles in fields and lots; this drops them while keeping
every stream, however narrow.

usage: python3 clean_scenario.py SFHA.geojson scenario.js [scenario.js ...]
"""
import sys, io, json, base64, math, numpy as np, geopandas as gpd
from PIL import Image
from scipy import ndimage
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from pyproj import Transformer

T = Transformer.from_crs(4326, 3857, always_xy=True)
sfha = gpd.read_file(sys.argv[1]).to_crs(3857).buffer(30.5).union_all()   # 100 ft
bins = [0.25, 0.5, 1, 2, 3, 5, 1e9]
cols = [(173, 216, 240, 150), (116, 180, 230, 175), (49, 130, 206, 195), (20, 90, 180, 210), (8, 48, 140, 225), (60, 10, 110, 235)]
png = lambda a, mode: 'data:image/png;base64,' + base64.b64encode((lambda b: (Image.fromarray(a, mode).save(b, 'PNG', optimize=True), b.getvalue())[1])(io.BytesIO())).decode()

for path in sys.argv[2:]:
    txt = open(path).read(); head = txt[:txt.index('=', txt.index(']')) + 1]
    j = json.loads(txt[len(head):].strip().rstrip(';'))
    v = np.array(Image.open(io.BytesIO(base64.b64decode(j['value_png'].split(',')[1]))).convert('L'))
    k = j['value_scale']; D = np.where(v >= 250, np.nan, v * k).astype('float32')
    (s, w), (n, e) = j['bounds']; x0, y0 = T.transform(w, s); x1, y1 = T.transform(e, n)
    H, W = v.shape; tr = from_bounds(x0, y0, x1, y1, W, H); px = (x1 - x0) / W
    # ground area of one pixel (web mercator stretches by 1/cos(lat))
    pa = (px * math.cos(math.radians((s + n) / 2))) ** 2 * 10.7639 / 43560
    cor = rasterize([(sfha, 1)], out_shape=(H, W), transform=tr, dtype='uint8') == 1
    before = np.isfinite(D) & (D >= 0.5)
    wet = before.copy()
    # model footprint = every pixel the exporter computed (any depth); its outer edge is the boundary band
    foot = ndimage.binary_closing(np.isfinite(D) | (v < 255), iterations=6)
    foot = ndimage.binary_fill_holes(foot)
    edge = foot & ~ndimage.binary_erosion(foot, iterations=max(1, int(round(24 / px))))
    wet &= ~(edge & ~cor)
    lab, nl = ndimage.label(wet, structure=np.ones((3, 3)))
    idx = np.arange(1, nl + 1)
    sz = ndimage.sum(wet, lab, idx) * pa
    hit = ndimage.maximum(cor, lab, idx) > 0
    ok = np.zeros(nl + 1, bool); ok[1:] = hit | (sz >= 5.0)
    keep = ok[lab] & wet
    D2 = np.where(keep, D, np.nan)
    val = np.where(np.isfinite(D2), np.clip(np.round(D2 / k), 0, 254), 255).astype('uint8')
    rgba = np.zeros((H, W, 4), 'uint8')
    for i, c in enumerate(cols): rgba[(D2 >= bins[i]) & (D2 < bins[i + 1])] = c
    j['value_png'] = png(val, 'L'); j['depth_png'] = png(rgba, 'RGBA')
    st = j.setdefault('stats', {})
    st['flooded_acres_0p5ft'] = round(float(keep.sum() * pa), 1)
    j.setdefault('meta', {})['display_rule'] = '0.5 ft+, connected to a stream corridor or 5+ acres'
    open(path, 'w').write(head + json.dumps(j, separators=(',', ':')) + ';\n')
    print(path.split('/')[-1], 'acres 0.5ft+ before %.0f after %.0f' % (before.sum() * pa, keep.sum() * pa))
