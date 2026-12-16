const {JSDOM,VirtualConsole}=require('jsdom'); const fs=require('fs'),vm=require('vm'),path=require('path');
const ROOT=process.argv[2]||'/home/claude/out'; const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8')
  .replace(/<script src="https:\/\/cdnjs[^"]*"><\/script>/,'');
const errors=[],logs=[]; const vc=new VirtualConsole();
vc.on('jsdomError',e=>errors.push('jsdomError: '+(e.detail&&e.detail.stack||e.message).split('\n').slice(0,3).join(' | ')));
vc.on('error',(...a)=>errors.push('console.error: '+a.map(x=>String(x&&x.stack||x)).join(' ').slice(0,300)));
vc.on('warn',(...a)=>logs.push('warn: '+a.join(' ').slice(0,200)));
const protocols={}; const mapCalls=[];
const mk=(name)=>new Proxy(function(){},{get:(t,k)=>{ if(k==='then')return undefined; if(k===Symbol.toPrimitive)return()=>name; if(k==='getCenter')return()=>({lng:172.66,lat:-43.54}); if(k==='getZoom')return()=>11; if(k==='getBounds')return()=>({getWest:()=>172.5,getEast:()=>172.8,getSouth:()=>-43.6,getNorth:()=>-43.45,toArray:()=>[[172.5,-43.6],[172.8,-43.45]]}); if(k==='loaded'||k==='isStyleLoaded')return()=>true; if(k==='getCanvas')return()=>({style:{},width:800,height:600,addEventListener(){}, getContext(){return null}}); if(k==='getContainer')return()=>({clientWidth:800,clientHeight:600}); if(k==='queryRenderedFeatures')return()=>[]; if(k==='getLayer'||k==='getSource')return()=>mk('x'); if(k==='getPitch'||k==='getBearing')return()=>0; if(k==='project')return()=>({x:0,y:0}); return mk(name+'.'+String(k)); },apply:()=>mk(name+'()'),construct:()=>mk('new '+name)});
const maplibre=new Proxy({},{get:(t,k)=>{ if(k==='addProtocol')return (n,fn)=>{protocols[n]=fn;}; if(k==='Map')return function(opts){ mapCalls.push(opts); const m=mk('map'); setTimeout(()=>{},0); return m; }; return mk('maplibregl.'+String(k)); }});
class FakeWorker{
  constructor(){ const src=global.__workerSrc; const self_={}; this.main=null; const sb={console,performance,setTimeout,clearTimeout,Math,TextDecoder,TextEncoder,postMessage:(m,tr)=>{ setImmediate(()=>{ if(this.onmessage)this.onmessage({data:m}); }); }}; sb.self=sb; vm.createContext(sb); vm.runInContext(src,sb); this.sb=sb; }
  postMessage(m,tr){ setImmediate(()=>this.sb.self.onmessage({data:m})); }
  terminate(){}
}
const dom=new JSDOM(html,{runScripts:'dangerously',pretendToBeVisual:true,url:'https://claude.ai/artifact/test',virtualConsole:vc,beforeParse(w){
  global.__workerSrc=html.match(/id="worker-src">\n([\s\S]*?)<\/script>/)[1];
  w.maplibregl=maplibre; w.Worker=FakeWorker; w.Blob=Blob; w.Response=Response; w.DecompressionStream=DecompressionStream; w.ImageData=class{constructor(a,b,c){ if(typeof a==='number'){this.width=a;this.height=b;this.data=new Uint8ClampedArray(a*b*4);} else {this.data=a;this.width=b;this.height=c;} }};
  w.createImageBitmap=async(x)=>({width:x.width,height:x.height}); w.URL.createObjectURL=()=>'blob:test'; w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){},addListener(){},removeListener(){}});
  w.ResizeObserver=class{observe(){}unobserve(){}disconnect(){}}; w.IntersectionObserver=w.ResizeObserver; w.scrollTo=()=>{};
  w.HTMLCanvasElement.prototype.getContext=function(){return new Proxy({},{get:(t,k)=>k==='canvas'?this:(k==='measureText'?()=>({width:10}):()=>({}))});};
  w.fetch=async(p)=>{ const f=path.join(ROOT,String(p)); if(!fs.existsSync(f)) return {ok:false,status:404}; const buf=fs.readFileSync(f); return {ok:true,status:200,blob:async()=>new Blob([buf]),body:null}; };
}});
const w=dom.window; const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
  const t0=Date.now(); let ok=false;
  while(Date.now()-t0<60000){ const l=w.document.getElementById('loading'); if(l&&l.hidden){ok=true;break;} await sleep(250); }
  console.log('boot finished:',ok,'in',((Date.now()-t0)/1000).toFixed(1)+'s');
  console.log('start field:',JSON.stringify(w.document.getElementById('in-start')&&w.document.getElementById('in-start').value));
  console.log('loadmsg:',w.document.getElementById('loadmsg').textContent);
  await sleep(4000);
  const cards=w.document.getElementById('cards'); console.log('cards html length',cards?cards.innerHTML.length:'n/a');
  if(cards){ const txt=cards.textContent.replace(/\s+/g,' ').trim(); console.log('cards text:',txt.slice(0,600)); }
  console.log('title:',w.document.title); console.log('maplibre Map options:',JSON.stringify(mapCalls[0]&&{center:mapCalls[0].center,zoom:mapCalls[0].zoom,maxBounds:mapCalls[0].maxBounds}));
  // tile protocol checks through the app's own handler
  if(protocols.fog){
    const t=async(u)=>{try{const r=await protocols.fog({url:u}); return r.data.byteLength!==undefined?r.data.byteLength:(r.data.width?'bitmap '+r.data.width+'x'+r.data.height:'?');}catch(e){return 'ERR '+e.message}};
    console.log('tile z10 (Christchurch) bytes:',await t('fog://t/10/1003/649')); const tl=(lon,lat,z)=>{const n=2**z;return [Math.floor((lon+180)/360*n),Math.floor((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*n)]}; const [cx,cy]=tl(172.6366,-43.5311,13); console.log('tile z13 city',cx,cy,'bytes:',await t(`fog://t/13/${cx}/${cy}`)); const [dx,dy]=tl(172.6366,-43.5311,11); console.log('tile z13 outside coverage:',await t('fog://t/13/1000/1000'));
    console.log('dem tile z11:',await t(`fog://dem/11/${dx}/${dy}`)); console.log('glyph:',await t('fog://g/Barlow%20Regular/0-255'));
  }

  const $=(q)=>w.document.querySelector(q), $$=(q)=>[...w.document.querySelectorAll(q)];
  const click=async(el)=>{ if(!el){console.log('  (missing element)');return;} el.dispatchEvent(new w.MouseEvent('click',{bubbles:true})); await sleep(300); };
  const txt=(el)=>el?el.textContent.replace(/\s+/g,' ').trim():'(none)';
  console.log('--- FLOW: settings panel');
  await click($('#sum-filters')); console.log('filters panel:',txt($('#prefs-filters')).slice(0,420));
  console.log('chips:',txt($('.fchips')));
  await click($('#sum-rider')); console.log('rider panel:',txt($('#prefs-rider')).slice(0,300));
  console.log('--- FLOW: search suggestions');
  const inp=$('#in-start'); inp.value='Sumner'; inp.dispatchEvent(new w.Event('input',{bubbles:true})); await sleep(500);
  console.log('suggestions for "Sumner":',$$('#sugg button').slice(0,5).map(b=>txt(b)).join(' || '));
  inp.value='Gebbies'; inp.dispatchEvent(new w.Event('input',{bubbles:true})); await sleep(500);
  console.log('suggestions for "Gebbies":',$$('#sugg button').slice(0,4).map(b=>txt(b)).join(' || '));
  inp.value='Diamond'; inp.dispatchEvent(new w.Event('input',{bubbles:true})); await sleep(500);
  console.log('suggestions for "Diamond":',$$('#sugg button').slice(0,4).map(b=>txt(b)).join(' || '));
  console.log('--- FLOW: classics');
  await click($('#open-saved')); await click($('[data-tab="classics"]'));
  console.log('classics list:',$$('[data-classic]').map(b=>txt(b).slice(0,110)).join('\n   '));
  await click($('[data-classic="2"]')); await sleep(3500);
  console.log('after opening classic #2 -> cards:',txt($('#cards')).slice(0,300));
  console.log('start field now:',JSON.stringify($('#in-start')&&$('#in-start').value));

  console.log('ERRORS ('+errors.length+'):'); errors.slice(0,12).forEach(e=>console.log('  -',e.slice(0,400)));
  process.exit(0);
})();
