import osmium, json, gzip, pickle, math, re, collections, numpy as np
from scipy.spatial import cKDTree
dem=np.load('dem_int.npy').astype('float32')
def ele_dem(lon,lat):
    c=int(round((lon-172.40005)/1e-4)); r=int(round((-43.40005-lat)/1e-4))
    return int(dem[min(max(r,0),dem.shape[0]-1),min(max(c,0),dem.shape[1]-1)])
Q=lambda lon,lat:(int(round(lon*1e5)),int(round(lat*1e5)))
RANK={'city':5,'town':4,'suburb':3,'village':3,'quarter':2,'neighbourhood':2,'hamlet':2,'locality':2}
class H(osmium.SimpleHandler):
    def __init__(s):
        super().__init__(); s.d=collections.defaultdict(list)
    def node(s,n):
        t=n.tags
        if not t or not n.location.valid(): return
        lon,lat=n.location.lon,n.location.lat; x,y=Q(lon,lat); nm=t.get('name')
        p=t.get('place')
        if p in RANK and nm: 
            try: pop=int(re.sub(r'\D','',t.get('population','0')) or 0)
            except: pop=0
            s.d['place'].append([nm,x,y,RANK[p],pop])
        am=t.get('amenity'); sh=t.get('shop'); tu=t.get('tourism'); nat=t.get('natural')
        if am=='cafe' and nm: s.d['cafe'].append([nm,x,y])
        elif sh=='bicycle' and nm: s.d['bikeshop'].append([nm,x,y])
        elif am=='drinking_water': s.d['water'].append([x,y])
        elif am=='toilets': s.d['wc'].append([x,y])
        elif am=='bicycle_repair_station': s.d['repair'].append([x,y])
        elif am=='ferry_terminal' and nm: s.d['ferry'].append([nm,x,y])
        elif t.get('railway')=='station' and nm: s.d['station'].append([nm,x,y])
        elif nat=='peak' and nm:
            e=t.get('ele'); 
            try: e=int(round(float(str(e).split()[0])))
            except: e=ele_dem(lon,lat)
            s.d['peak'].append([nm,x,y,e])
        elif tu=='viewpoint' and nm: s.d['view'].append([nm,x,y])
        elif t.get('leisure') in ('park','nature_reserve') and nm: s.d['park'].append([nm,x,y])
    def area(s,a):
        t=a.tags; nm=t.get('name')
        if not nm: return
        if t.get('leisure') in ('park','nature_reserve') or t.get('boundary') in ('national_park','protected_area'):
            xs=[];ys=[]
            for ring in a.outer_rings():
                for n in ring: xs.append(n.lon); ys.append(n.lat)
            if xs:
                x,y=Q((min(xs)+max(xs))/2,(min(ys)+max(ys))/2); s.d['park'].append([nm,x,y])
h=H(); h.apply_file('christchurch_osm.pbf',locations=True)
d=h.d
# de-dup by name (+ proximity) for named kinds
def dedup(lst,tol=400):
    out=[]; seen=collections.defaultdict(list)
    for r in lst:
        k=r[0]; ok=True
        for (x,y) in seen[k]:
            if math.hypot((r[1]-x)*0.81,(r[2]-y))<tol: ok=False;break
        if ok: seen[k].append((r[1],r[2])); out.append(r)
    return out
for k in ('place','cafe','bikeshop','ferry','station','peak','view','park'): d[k]=dedup(d[k], 600 if k=='park' else 150 if k in('cafe','bikeshop') else 100)
# keep only ferry terminals that are real (Diamond Harbour, Lyttelton)
d['ferry']=[f for f in d['ferry'] if 'Jetty' in f[0] or 'Ferry' in f[0] or 'Terminal' in f[0]]
# road gazetteer from graph named edges
named=pickle.load(open('edges_named.pkl','rb'))
towns=[p for p in d['place'] if p[3]>=3]
tk=cKDTree(np.array([[p[1]*0.7249,p[2]] for p in towns]))
agg=collections.defaultdict(lambda:[0.0,0.0,0.0,0.0])  # len, bestlen, x, y
tn=lambda x,y: towns[int(tk.query([x*0.7249,y])[1])][0]
SKIP=re.compile(r'^(path|footpath|cycleway|track|walkway|bridge|underpass|ramp|sidewalk)$',re.I)
for nm,L,x,y,cls in named:
    if SKIP.match(nm) or re.match(r'^(SH|State Highway)\s*\d+$',nm): continue
    k=(nm,tn(x,y)); a=agg[k]; a[0]+=L
    if L>a[1]: a[1]=L; a[2]=x; a[3]=y
roads=[[k[0],int(a[2]),int(a[3]),k[1],int(a[0])] for k,a in agg.items() if a[0]>=300]
roads.sort(key=lambda r:-r[4]); d['road']=roads
for k in ('water','wc','repair'): pass
out={k:d[k] for k in ('place','ferry','cafe','bikeshop','station','water','wc','peak','view','repair','park','road')}
for k,v in out.items(): print(k,len(v),json.dumps(v[:2],ensure_ascii=False)[:140])
raw=json.dumps(out,separators=(',',':'),ensure_ascii=False).encode('utf8'); gz=gzip.compress(raw,9)
open('/home/claude/out/d/pois.wasm','wb').write(gz); print('POIS raw %.0f KB gz %.0f KB'%(len(raw)/1e3,len(gz)/1e3))
