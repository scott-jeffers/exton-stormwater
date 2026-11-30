"""Pre-render FEMA NFHL flood zones (layer 28) as one PNG for wide map zooms.

FEMA's zone layer only draws at map scales larger than 1:36,112, so live tiles are blank when a whole
watershed is in view. This script asks the export service for chunks at ~9 m/pixel (which it does draw),
stitches them in Web Mercator, and saves a palette PNG plus its corner coordinates.
usage: python fema_overlay.py west south east north out.png [width_px]
"""
import sys, io, json, math, time, urllib.request, urllib.parse
from PIL import Image

URL = 'https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/export'
DL = json.dumps([{'id': 28, 'source': {'type': 'mapLayer', 'mapLayerId': 28}, 'drawingInfo': {'showLabels': False}}])
R = 6378137.0
merc = lambda lon, lat: (math.radians(lon) * R, R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))

def fetch(bbox, w, h):
    q = urllib.parse.urlencode(dict(bbox=','.join(f'{v:.2f}' for v in bbox), bboxSR=3857, imageSR=3857, size=f'{w},{h}', dynamicLayers=DL,
                                    transparent='true', format='png32', dpi=96, f='image'))
    for k in range(4):
        try:
            with urllib.request.urlopen(URL + '?' + q, timeout=120) as r: return Image.open(io.BytesIO(r.read())).convert('RGBA')
        except Exception as e: print('  retry', k, e); time.sleep(5 * (k + 1))
    raise SystemExit('FEMA export failed')

def main():
    w, s, e, n = map(float, sys.argv[1:5]); out = sys.argv[5]; W = int(sys.argv[6]) if len(sys.argv) > 6 else 2400
    x0, y0 = merc(w, s); x1, y1 = merc(e, n)
    res = 9.0                                       # m per pixel: at 96 dpi this is about 1:34,000, inside the layer's scale range
    CH = 1024; cw = CH * res
    nx, ny = math.ceil((x1 - x0) / cw), math.ceil((y1 - y0) / cw)
    big = Image.new('RGBA', (nx * CH, ny * CH))
    for j in range(ny):
        for i in range(nx):
            bx = (x0 + i * cw, y1 - (j + 1) * cw, x0 + (i + 1) * cw, y1 - j * cw)
            print(f'chunk {j * nx + i + 1}/{nx * ny}'); big.paste(fetch(bx, CH, CH), (i * CH, j * CH))
    # crop to the requested box, then scale to the output width
    big = big.crop((0, 0, round((x1 - x0) / res), round((y1 - y0) / res)))
    H = round(W * big.height / big.width); img = big.resize((W, H), Image.LANCZOS)
    img.quantize(colors=48, method=Image.Quantize.FASTOCTREE).save(out, optimize=True)
    json.dump({'coordinates': [[w, n], [e, n], [e, s], [w, s]]}, open(out.replace('.png', '.json'), 'w'))
    print(out, img.size)

main()
