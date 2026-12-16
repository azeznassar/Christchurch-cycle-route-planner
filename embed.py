import base64,glob,os,re
src='/home/claude/out/index.html'; s=open(src,encoding='utf8').read()
old="""async function fetchBin(path, track) {
  const r = await fetch(path);"""
new="""async function fetchBin(path, track) {
  // data ships inside this page as base64 blobs (a published page cannot load sibling files)
  const emb = document.querySelector(`script[data-blob="${path}"]`);
  if (emb) {
    const bin = atob(emb.textContent.trim()), u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    if (track) { prog.got[path] = u8.length; onProgress(); }
    return new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  }
  const r = await fetch(path);"""
assert s.count(old)==1; s=s.replace(old,new)
blobs=''
tot=0
for f in sorted(glob.glob('/home/claude/out/d/*.wasm')):
    b=base64.b64encode(open(f,'rb').read()).decode(); tot+=len(b)
    blobs+=f'<script type="text/plain" data-blob="d/{os.path.basename(f)}">{b}</script>\n'
anchor='<script type="text/plain" id="worker-src">'
assert s.count(anchor)==1; s=s.replace(anchor,blobs+anchor)
os.makedirs('/mnt/user-data/outputs/fogline-christchurch',exist_ok=True)
for f in glob.glob('/mnt/user-data/outputs/fogline-christchurch/d/*'): os.remove(f)
if os.path.isdir('/mnt/user-data/outputs/fogline-christchurch/d'): os.rmdir('/mnt/user-data/outputs/fogline-christchurch/d')
open('/mnt/user-data/outputs/fogline-christchurch/index.html','w',encoding='utf8').write(s)
print('base64 data %.2f MB; final html %.2f MB'%(tot/1e6,len(s.encode('utf8'))/1e6))
