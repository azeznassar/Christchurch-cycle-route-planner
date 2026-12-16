import gzip, struct, json, collections, shutil, glob, os
from pmtiles.reader import Reader, MmapSource, all_tiles
KEEP={b'earth',b'landcover',b'landuse',b'places',b'pois',b'roads',b'water'}
def rv(b,i):
    n=0;s=0
    while True:
        c=b[i]; i+=1; n|=(c&127)<<s; s+=7
        if c<128: return n,i
def filt(raw):
    i=0; out=bytearray()
    while i<len(raw):
        st=i; tag,i=rv(raw,i); f,w=tag>>3,tag&7
        if w==2:
            ln,i=rv(raw,i); seg=raw[i:i+ln]; i+=ln
            if f==3:
                j=0; name=None
                while j<len(seg):
                    t2,j=rv(seg,j)
                    if t2>>3==1 and t2&7==2:
                        l2,j=rv(seg,j); name=bytes(seg[j:j+l2]); break
                    elif t2&7==2: l2,j=rv(seg,j); j+=l2
                    elif t2&7==0: _,j=rv(seg,j)
                    else: break
                if name in KEEP: out+=raw[st:i]
            else: out+=raw[st:i]
        elif w==0: _,i=rv(raw,i); out+=raw[st:i]
        else: raise ValueError('unexpected wiretype %d'%w)
    return bytes(out)
base={}; chunks=collections.defaultdict(dict); n_in=0; bytes_in=0
with open('/mnt/user-data/uploads/base.pmtiles','rb') as f:
    src=MmapSource(f)
    for (z,x,y),d in all_tiles(src):
        if z>13: continue
        n_in+=1; raw=gzip.decompress(d); bytes_in+=len(raw); o=filt(raw)
        if not o: continue
        if z<=10: base[(z,x,y)]=o
        else:
            s=z-10; chunks[f'{x>>s}_{y>>s}'][(z,x,y)]=o
def pack(tiles):
    ks=sorted(tiles); hdr=struct.pack('<I',len(ks))+b''.join(struct.pack('<BIII',z,x,y,len(tiles[(z,x,y)])) for z,x,y in ks)
    return gzip.compress(hdr+b''.join(tiles[k] for k in ks),9)
os.makedirs('/home/claude/out/d',exist_ok=True)
for f in glob.glob('/home/claude/out/d/c_*.wasm'): os.remove(f)
b=pack(base); open('/home/claude/out/d/base.wasm','wb').write(b)
tot=len(b); 
for k,t in chunks.items():
    c=pack(t); open(f'/home/claude/out/d/c_{k}.wasm','wb').write(c); tot+=len(c)
zh=collections.Counter(z for z,_,_ in base); ch=collections.Counter(z for t in chunks.values() for z,_,_ in t)
print('tiles in (z<=13)',n_in,'raw MB %.1f'%(bytes_in/1e6)); print('base',dict(sorted(zh.items())),'%.2f MB gz'%(len(b)/1e6)); print('chunks',len(chunks),dict(sorted(ch.items())),'total %.2f MB gz (all tile data)'%(tot/1e6))
json.dump(sorted(chunks),open('/home/claude/pipe/chunks.json','w')); print(sorted(chunks))
# shared glyphs from the original
for g in glob.glob('/mnt/user-data/outputs/artifacts/f4650b62-a392-45ab-84e4-9dd6c04cbe26/d/g_*.wasm'): shutil.copy(g,'/home/claude/out/d/')
print('glyph files copied',len(glob.glob('/home/claude/out/d/g_*.wasm')))
