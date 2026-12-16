"""Rasterise the Protomaps 'earth' (land) polygon onto the DEM grid -> land.npy (True = land)."""
import rasterio, numpy as np, gzip, math, sys
from pmtiles.reader import Reader, MmapSource
import mapbox_vector_tile as mvt
from shapely.geometry import shape
from shapely.ops import unary_union, transform
from rasterio import features
from rasterio.transform import from_bounds
DEM = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads/dem_full3.tif'
PM  = sys.argv[2] if len(sys.argv) > 2 else '/mnt/user-data/uploads/base.pmtiles'
OUT = sys.argv[3] if len(sys.argv) > 3 else 'land.npy'
r = rasterio.open(DEM); H, W = r.height, r.width; Z = 11; n = 2 ** Z
def t(lon, lat):
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
x0, y0 = t(r.bounds.left, r.bounds.top); x1, y1 = t(r.bounds.right, r.bounds.bottom)
polys = []
with open(PM, 'rb') as f:
    rd = Reader(MmapSource(f))
    for x in range(int(x0), int(x1) + 1):
        for y in range(int(y0), int(y1) + 1):
            d = rd.get(Z, x, y)
            if not d: continue
            L = mvt.decode(gzip.decompress(d), default_options={'y_coord_down': False}).get('earth')
            if not L: continue
            ext = L.get('extent', 4096)
            def tr(xs, ys, *a, x=x, y=y, ext=ext):
                out = []
                for px, py in zip(xs, ys):
                    X, Y = x + px / ext, y + (1 - py / ext)
                    out.append((X / n * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n))))))
                return tuple(zip(*out))
            for ft in L['features']: polys.append(transform(tr, shape(ft['geometry'])))
land = unary_union(polys)
tf = from_bounds(r.bounds.left, r.bounds.bottom, r.bounds.right, r.bounds.top, W, H)
lm = features.rasterize([(land, 1)], out_shape=(H, W), transform=tf, fill=0, dtype='uint8').astype(bool)
np.save(OUT, lm); print('land fraction %.3f -> %s' % (lm.mean(), OUT))
