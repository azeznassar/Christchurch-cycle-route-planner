import rasterio, numpy as np, gzip, json, struct, sys, os
from rasterio.fill import fillnodata
r=rasterio.open('/mnt/user-data/uploads/dem_full3.tif'); a=r.read(1).astype('float32')
H,W=a.shape; print('grid',W,H,r.bounds,r.res)
land=np.load(os.environ.get('LAND','land.npy')); assert land.shape==a.shape
nd=(a==r.nodata)|np.isnan(a)
px=(0.0001*111.32*np.cos(np.radians(43.55)))*(0.0001*110.95)
sea_nd=nd&~land; land_nd=nd&land
print('nodata sea km2 %.1f | land km2 %.1f'%(sea_nd.sum()*px, land_nd.sum()*px))
ys,xs=np.where(land_nd); 
if len(ys): print('land gap bbox lon %.3f..%.3f lat %.3f..%.3f'%(172.4+xs.min()*1e-4,172.4+xs.max()*1e-4,-43.4-ys.max()*1e-4,-43.4-ys.min()*1e-4))
# speck check
from scipy import ndimage as ndi
lab,n=ndi.label(land_nd); sz=ndi.sum(land_nd,lab,range(1,n+1))*px
print('land gap components',n,'sizes km2',sorted([round(float(s),2) for s in sz],reverse=True)[:6])
# fill: sea->0, land gaps -> IDW from valid neighbours (coast=0 pulls toward sea level)
b=a.copy(); b[sea_nd]=0
valid=(~land_nd).astype('uint8')
b[land_nd]=0
f=fillnodata(b,mask=valid,max_search_distance=1500,smoothing_iterations=3)
assert not np.isnan(f).any()
filled=f[land_nd]; print('land-fill elev min/med/max',filled.min(),np.median(filled),filled.max())
g=np.clip(np.rint(f),-10,2000).astype('int32')
np.save('/home/claude/pipe/dem_int.npy',g.astype('int16'))
def enc(g,step_mult,name):
    if step_mult>1:
        g=g[::step_mult,::step_mult]
    h,w=g.shape
    p=np.zeros_like(g); p[0,1:]=g[0,:-1]; p[1:,0]=g[:-1,0]; p[1:,1:]=g[1:,:-1]+g[:-1,1:]-g[:-1,:-1]
    d=g-p; z=np.where(d>=0,d<<1,((-d)<<1)-1).astype('int64')
    esc=z>=255; res=np.where(esc,255,z).astype('uint8')
    ev=z[esc].astype('<u2')
    hdr=json.dumps({"w":w,"h":h,"west":172.4+0.5e-4*step_mult,"north":-43.4-0.5e-4*step_mult,"step":1e-4*step_mult,"nesc":int(esc.sum())},separators=(',',':')).encode()
    raw=struct.pack('<I',len(hdr))+hdr+res.tobytes()+ev.tobytes()
    gz=gzip.compress(raw,9)
    print(name,'cells',w*h,'escapes',int(esc.sum()),'raw %.1f MB gz %.2f MB'%(len(raw)/1e6,len(gz)/1e6))
    return gz,raw
for m in (1,2):
    gz,raw=enc(g,m,f'step x{m}')
    open(f'/home/claude/pipe/dem_x{m}.wasm','wb').write(gz)
