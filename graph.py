import osmium, numpy as np, json, gzip, math, re, struct, collections, sys
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SCALE=1e5; ZS=2
dem=np.load('dem_int.npy').astype('float32'); DH,DW=dem.shape
W0,N0,STEP=172.40005,-43.40005,1e-4
def elev(lon,lat):
    c=np.clip((np.asarray(lon)-W0)/STEP,0,DW-1.001); r=np.clip((N0-np.asarray(lat))/STEP,0,DH-1.001)
    c0=c.astype(int); r0=r.astype(int); fc=c-c0; fr=r-r0
    return (dem[r0,c0]*(1-fc)*(1-fr)+dem[r0,c0+1]*fc*(1-fr)+dem[r0+1,c0]*(1-fc)*fr+dem[r0+1,c0+1]*fc*fr)
# ---------------- pass A: bicycle route relations
class RelH(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.ways=set()
    def relation(s,r):
        if r.tags.get('route')=='bicycle':
            for m in r.members:
                if m.type=='w': s.ways.add(m.ref)
rh=RelH(); rh.apply_file('christchurch_osm.pbf'); ROUTE=rh.ways; print('route ways',len(ROUTE))
# ---------------- classification
PAVED={'asphalt','paved','concrete','concrete:plates','concrete:lanes','paving_stones','sett','bricks','metal','wood','chipseal','tartan','rubber'}
GOOD={'compacted','fine_gravel','gravel','pebblestone','unpaved','cobblestone','unhewn_cobblestone','woodchips','shells'}
ROUGH={'dirt','ground','earth','grass','mud','sand','rock','clay','grass_paver','stepping_stones','snow','ice','salt'}
DEFSPEED={'trunk':100,'trunk_link':80,'primary':80,'primary_link':60,'secondary':70,'secondary_link':60,'tertiary':60,'tertiary_link':50,'unclassified':60,'residential':50,'living_street':30,'service':30}
ROADCLS={'residential':1,'living_street':1,'service':1,'unclassified':2,'tertiary':2,'tertiary_link':2,'secondary':3,'secondary_link':3,'primary':4,'primary_link':4,'trunk':5,'trunk_link':5}
def num(v,d=None):
    if not v: return d
    m=re.search(r'\d+(\.\d+)?',str(v)); return float(m.group()) if m else d
def classify(w,t):
    hw=t.get('highway'); 
    if not hw: return None
    bic=t.get('bicycle'); 
    if bic in ('no','dismount','private') : return None
    acc=t.get('access')
    if acc in ('no','private') and bic not in ('yes','designated','permissive'): return None
    if t.get('area')=='yes': return None
    des = bic in ('yes','designated','permissive')
    if hw=='cycleway': cls=0
    elif hw in ROADCLS:
        if hw=='service' and (t.get('service') in ('driveway','parking_aisle','drive-through','emergency_access') ): return None
        if t.get('motor_vehicle')=='private' and not des: return None
        cls=ROADCLS[hw]
    elif hw=='track': cls=6
    elif hw=='path': cls=0 if bic=='designated' else 7
    elif hw=='footway':
        if not des: return None
        cls=0 if bic=='designated' else 7
    elif hw=='pedestrian':
        if not des: return None
        cls=7
    elif hw=='bridleway':
        if not des: return None
        cls=7
    elif hw=='steps': cls=9
    elif hw in ('motorway','motorway_link'):
        if not des: return None
        cls=5
    else: return None
    # surface
    s=t.get('surface'); tt=t.get('tracktype')
    if s in PAVED: surf=0
    elif s in GOOD: surf=1
    elif s in ROUGH: surf=2
    elif s: surf=1 if hw in ROADCLS or hw=='track' else 1
    else:
        if hw in ('cycleway','footway','pedestrian','steps') or hw in ROADCLS: surf=0
        elif hw=='track': surf={'grade1':0,'grade2':1,'grade3':1,'grade4':2,'grade5':2}.get(tt,1)
        else: surf=1  # path
    if hw=='path' and not s and (t.get('mtb:scale') or t.get('sac_scale') or t.get('trail_visibility') in ('bad','poor','horrible','no')): surf=2
    if cls==9: surf=0
    tech=0
    ms=num(t.get('mtb:scale'),-1)
    if ms>=2 or t.get('sac_scale') in ('mountain_hiking','demanding_mountain_hiking','alpine_hiking','demanding_alpine_hiking','difficult_alpine_hiking'): tech=1
    # cycle infrastructure on road classes
    inf=0
    if 1<=cls<=5:
        vals=[t.get(k) for k in ('cycleway','cycleway:both','cycleway:left','cycleway:right')]
        for v in vals:
            if not v: continue
            if v in ('track','opposite_track'): inf=max(inf,3)
            elif v in ('lane','opposite_lane'): inf=max(inf,2)
            elif v in ('shared_lane','share_busway','shoulder','opposite_share_busway'): inf=max(inf,1)
        if t.get('shoulder') in ('yes','both','left','right') and hw in ('primary','secondary','trunk','tertiary'): inf=max(inf,1)
    elif cls==0: inf=3
    # direction
    ow=t.get('oneway'); f,b=1,1
    if ow in ('yes','true','1'): b=0
    elif ow=='-1': f=0
    elif t.get('junction')=='roundabout': b=0
    if (f==0 or b==0) and (t.get('oneway:bicycle')=='no' or any((t.get(k) or '').startswith('opposite') for k in ('cycleway','cycleway:left','cycleway:right','cycleway:both')) or t.get('cycleway:both')=='no' and False): f=b=1
    if cls==0 and ow not in ('yes','true','1','-1'): f=b=1
    onr=1 if (w.id in ROUTE or t.get('lcn')=='yes' or t.get('rcn')=='yes' or t.get('ncn')=='yes' or t.get('cycle_network')) else 0
    ms_=num((t.get('maxspeed') or '').split(';')[0],None)
    if ms_ is None: ms_=DEFSPEED.get(hw,0)
    spb=min(15,int(round(ms_*0.621371/5))) if cls in (1,2,3,4,5) else 0
    nl=num(t.get('lanes'),2); lanes=0 if nl<=2 else (1 if nl==3 else (2 if nl==4 else 3)) if cls in (2,3,4,5) else 0
    struct_=(t.get('bridge') not in (None,'no')) or (t.get('tunnel') not in (None,'no'))
    return dict(cls=cls,surf=surf,inf=inf,f=f,b=b,onr=onr,spb=spb,lanes=lanes,tech=tech,struct=struct_)
# ---------------- pass B: nodes + ways
class WH(osmium.SimpleHandler):
    def __init__(s):
        super().__init__(); s.sig={}; s.ways=[]; s.ferry=[]
    def node(s,n):
        t=n.tags
        if not t: return
        h=t.get('highway')
        if h=='traffic_signals': s.sig[n.id]=2
        elif h=='crossing':
            c=t.get('crossing')
            s.sig[n.id]=2 if c=='traffic_signals' else (1 if c in ('zebra','marked','uncontrolled') else 0)
        elif h=='stop': s.sig[n.id]=1
    def way(s,w):
        t=w.tags
        if t.get('route')=='ferry':
            s.ferry.append((w.id,{x.k:x.v for x in t},[(n.ref,n.lon,n.lat) for n in w.nodes if n.location.valid()])); return
        if 'highway' not in t: return
        tt={x.k:x.v for x in t}
        c=classify(w,tt)
        if not c: return
        pts=[(n.ref,n.lon,n.lat) for n in w.nodes if n.location.valid()]
        if len(pts)<2: return
        nm=tt.get('name') or tt.get('ref') or ''
        s.ways.append((w.id,c,nm,pts))
wh=WH(); wh.apply_file('christchurch_osm.pbf',locations=True)
print('rideable ways',len(wh.ways),'ferry ways',len(wh.ferry))
# ---------------- vertices & edges
cnt=collections.Counter()
for _,c,nm,pts in wh.ways:
    for i,(nid,_,_) in enumerate(pts): cnt[nid]+= 2 if (i==0 or i==len(pts)-1) else 1
isv=lambda nid: cnt[nid]>=2
vid={}; vlon=[]; vlat=[]
def getv(nid,lon,lat):
    v=vid.get(nid)
    if v is None: v=len(vlon); vid[nid]=v; vlon.append(lon); vlat.append(lat)
    return v
E=[]  # (u,v,pts[(lon,lat)],attr dict,name)
for wid,c,nm,pts in wh.ways:
    start=0
    for i in range(1,len(pts)):
        if isv(pts[i][0]) or i==len(pts)-1:
            seg=pts[start:i+1]
            if len(seg)>=2 and not (len(seg)==2 and seg[0][0]==seg[1][0]):
                u=getv(seg[0][0],seg[0][1],seg[0][2]); v=getv(seg[-1][0],seg[-1][1],seg[-1][2])
                if u!=v or len(seg)>3:
                    ns=sum(wh.sig.get(p[0],0) for p in seg[1:-1])
                    # end-vertex signals: half weight to each incident edge
                    ns+=(1 if wh.sig.get(seg[0][0],0)>=2 else 0)+(1 if wh.sig.get(seg[-1][0],0)>=2 else 0)
                    if c['cls']==0 or c['cls']==9: ns=min(ns,2) if ns else 0
                    E.append([u,v,[(p[1],p[2]) for p in seg],c,nm,min(15,ns),wid])
            start=i
print('road edges',len(E),'vertices',len(vlon))
# ---------------- ferries (snap ends to nearest road vertex)
FER=[]
_nv=len(vlon); _cc,_lab=connected_components(coo_matrix((np.ones(len(E)),([e[0] for e in E],[e[1] for e in E])),shape=(_nv,_nv)),directed=False)
_main=np.where(_lab==np.bincount(_lab).argmax())[0]   # road-only main component
kd=cKDTree(np.c_[np.array(vlon)[_main]*math.cos(math.radians(-43.55)),np.array(vlat)[_main]])
def mins(d):
    try:
        p=[int(x) for x in d.split(':')]; return p[0]*60+p[1] if len(p)==2 else p[0]
    except: return 15
for wid,t,pts in wh.ferry:
    if t.get('bicycle')=='no' or t.get('foot')=='no' and t.get('bicycle')!='yes': print('skip ferry',t.get('name')); continue
    ends=[pts[0],pts[-1]]; vs=[]
    for e in ends:
        d,i=kd.query([e[1]*math.cos(math.radians(-43.55)),e[2]])
        dm=d*111000
        vs.append((int(_main[i]),dm))
    print('ferry',t.get('name'),'snap distances m',[round(x[1]) for x in vs])
    if max(x[1] for x in vs)>600: print('  -> too far from road network, skipped'); continue
    geom=[(vlon[vs[0][0]],vlat[vs[0][0]])]+[(p[1],p[2]) for p in pts]+[(vlon[vs[1][0]],vlat[vs[1][0]])]
    FER.append((vs[0][0],vs[1][0],geom,t.get('name') or 'Ferry',mins(t.get('duration','00:15'))))
# ---------------- keep largest connected component
nv=len(vlon); uu=[e[0] for e in E]+[f[0] for f in FER]; vv=[e[1] for e in E]+[f[1] for f in FER]
cc,lab=connected_components(coo_matrix((np.ones(len(uu)),(uu,vv)),shape=(nv,nv)),directed=False)
big=np.bincount(lab).argmax(); keep=lab==big
print('components',cc,'largest has %.1f%% of vertices'%(100*keep.mean()))
newid=-np.ones(nv,int); order_keep=np.where(keep)[0]
# Morton order for spatial locality
X=((np.array(vlon)[order_keep]-172.3)/0.7*65535).astype(np.uint32); Y=((np.array(vlat)[order_keep]+43.8)/0.5*65535).astype(np.uint32)
def spread(a):
    a=(a|(a<<8))&0x00FF00FF; a=(a|(a<<4))&0x0F0F0F0F; a=(a|(a<<2))&0x33333333; a=(a|(a<<1))&0x55555555; return a
mort=spread(X)|(spread(Y)<<1)
ordv=order_keep[np.argsort(mort,kind='stable')]; newid[ordv]=np.arange(len(ordv)); NV=len(ordv)
VX=np.rint(np.array(vlon)[ordv]*SCALE).astype(np.int64); VY=np.rint(np.array(vlat)[ordv]*SCALE).astype(np.int64)
VZ=np.rint(elev(np.array(vlon)[ordv],np.array(vlat)[ordv])*ZS).astype(np.int64)
# ---------------- final edge list
names={}; 
def nameid(n):
    if not n: return 0
    if n not in names: names[n]=len(names)+1
    return names[n]
def hav(lo1,la1,lo2,la2):
    return math.hypot((lo2-lo1)*111320*math.cos(math.radians(la1)),(la2-la1)*110950)
rows=[]
def add_edge(u,v,geom,attr,nm,struct_=False):
    u2,v2=newid[u],newid[v]
    if u2<0 or v2<0: return
    f=attr['f']; b=attr['b']
    g=geom
    if u2>v2: u2,v2=v2,u2; g=g[::-1]; f,b=b,f
    inner=g[1:-1]
    la=np.array([p[1] for p in g]); lo=np.array([p[0] for p in g])
    z=elev(lo,la)*ZS
    if struct_ and len(g)>2:  # bridge/tunnel: interpolate between the ends, DEM is bare earth
        d=np.r_[0,np.cumsum([hav(lo[i],la[i],lo[i+1],la[i+1]) for i in range(len(g)-1)])]
        z=z[0]+(z[-1]-z[0])*(d/d[-1] if d[-1]>0 else 0)
    z[0]=VZ[u2] if True else z[0]; z[-1]=VZ[v2]
    if struct_ and len(g)>2:
        z[0]=VZ[u2]; z[-1]=VZ[v2]
    rows.append((u2,v2,np.rint(lo[1:-1]*SCALE).astype(np.int64),np.rint(la[1:-1]*SCALE).astype(np.int64),np.rint(z[1:-1]).astype(np.int64),f,b,attr,nm))
for u,v,geom,c,nm,ns,wid in E:
    attr=dict(c); attr['ns']=ns; attr['bid']=0
    add_edge(u,v,geom,attr,nm,c['struct'])
ferry_meta=[]
for u,v,geom,nm,mn in FER:
    attr=dict(cls=8,surf=0,inf=0,f=1,b=1,onr=0,spb=0,lanes=0,tech=0,ns=0,bid=0,struct=False)
    add_edge(u,v,geom,attr,nm,False); ferry_meta.append((rows[-1],mn,nm))
rows_sorted=sorted(range(len(rows)),key=lambda i:(rows[i][0],rows[i][1]))
NE=len(rows)
def zz(d): return (d<<1) if d>=0 else (((-d)<<1)-1)
def vint(buf,n):
    while n>=128: buf.append((n&127)|128); n>>=7
    buf.append(n)
s1=bytearray(); px=py=0
for k in range(NV): vint(s1,zz(int(VX[k]-px))); vint(s1,zz(int(VY[k]-py))); px,py=int(VX[k]),int(VY[k])
s2=bytearray(); pz=0
for k in range(NV): vint(s2,zz(int(VZ[k]-pz))); pz=int(VZ[k])
s3=bytearray(); s4=bytearray(); pu=0; npts=0; fer_out=[]
for newi,i in enumerate(rows_sorted):
    u,v,gx,gy,gz,f,b,a,nm=rows[i]
    bits=a['cls']|a['surf']<<4|a['inf']<<6|a['onr']<<8|f<<9|b<<10|a['bid']<<13|a['spb']<<16|a['ns']<<20|a['lanes']<<24|a['tech']<<26
    vint(s3,u-pu); vint(s3,v-u); vint(s3,bits); vint(s3,nameid(nm)); vint(s3,len(gx)); pu=u; npts+=len(gx)
    cx,cy,cz=int(VX[u]),int(VY[u]),int(VZ[u])
    for j in range(len(gx)):
        vint(s4,zz(int(gx[j])-cx)); vint(s4,zz(int(gy[j])-cy)); vint(s4,zz(int(gz[j])-cz)); cx,cy,cz=int(gx[j]),int(gy[j]),int(gz[j])
import pickle
named=[]
for r in rows:
    u,v,gx,gy,gz,f,b,a,nm=r
    if not nm or a['cls']==8: continue
    xs=[int(VX[u])]+[int(x) for x in gx]+[int(VX[v])]; ys=[int(VY[u])]+[int(y) for y in gy]+[int(VY[v])]
    d=[hav(xs[i]/SCALE,ys[i]/SCALE,xs[i+1]/SCALE,ys[i+1]/SCALE) for i in range(len(xs)-1)]; L=sum(d)
    if L<=0: continue
    h=L/2; acc=0; k=0
    while k<len(d)-1 and acc+d[k]<h: acc+=d[k]; k+=1
    t=(h-acc)/d[k] if d[k]>0 else 0
    named.append((nm,L,xs[k]+(xs[k+1]-xs[k])*t,ys[k]+(ys[k+1]-ys[k])*t,a['cls']))
pickle.dump(named,open('/home/claude/pipe/edges_named.pkl','wb')); print('named edges',len(named))
idx={id(rows[i]):n for n,i in enumerate(rows_sorted)}
fer_out=[[idx[id(r)],mn,nm,0] for r,mn,nm in ferry_meta]
nm_txt='\n'.join(names.keys()).encode('utf8')
hdr=json.dumps({"nv":NV,"ne":NE,"scale":SCALE,"zscale":ZS,"streams":[len(s1),len(s2),len(s3),len(s4),len(nm_txt)],"ferries":fer_out,"bridges":[],"npts":npts},separators=(',',':'),ensure_ascii=False).encode()
raw=struct.pack('<I',len(hdr))+hdr+bytes(s1)+bytes(s2)+bytes(s3)+bytes(s4)+nm_txt
gz=gzip.compress(raw,9); open('/home/claude/out/d/graph.wasm','wb').write(gz)
print('GRAPH: nv',NV,'ne',NE,'npts',npts,'names',len(names),'raw %.1f MB gz %.2f MB'%(len(raw)/1e6,len(gz)/1e6))
cl=collections.Counter(r[7]['cls'] for r in rows); print('edges by class',dict(sorted(cl.items())))
np.savez('/home/claude/pipe/graph_dbg.npz',VX=VX,VY=VY,VZ=VZ)
json.dump({'names':list(names.keys())},open('/home/claude/pipe/names.json','w'))
