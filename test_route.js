const fs=require('fs'),zlib=require('zlib');
const W=require('./worker_src.js');
const gz=fs.readFileSync(process.argv[2]||'/home/claude/out/d/graph.wasm'); const b=zlib.gunzipSync(gz);
const info=W.loadGraph(b.buffer.slice(b.byteOffset,b.byteOffset+b.length)); console.log('loaded',JSON.stringify(info));
W.setProfile(Object.assign({},W.DEFAULT_PROFILE,{bike:'road',flatKmh:24,ferries:false,bridges:[0]}));
const P={cathedral:[172.6366,-43.5311],sumner:[172.7527,-43.5714],lyttelton:[172.7218,-43.6055],heathcote:[172.7025,-43.5740],halswell:[172.5560,-43.5900],airport:[172.5320,-43.4890],diamond:[172.7368,-43.6235],lytt_town:[172.7236,-43.6033],evans:[172.7486,-43.5940]};
const S=(k)=>{const s=W.snap(P[k][0],P[k][1],2500); if(!s) throw new Error('no snap '+k); return s.v;};
async function run(name,req){
  const out=[]; if(req.end===undefined)req.end=-1; req.count=3; await W.plan(Object.assign({id:1},req),(m)=>out.push(m));
  const tops=out.filter(m=>m.t==='top'); const d=out.find(m=>m.t==='done');
  const c=tops.length?tops[tops.length-1].routes.map(r=>({route:r})):out.filter(m=>m.t==='cand');
  if(!c.length){console.log(name,'-> NO ROUTE',JSON.stringify(d));return;}
  const s=c[0].route.stats;
  console.log(name.padEnd(34),'cands',c.length,'| %s km  %s min  +%s m  maxgrade %s pct  ferry %s min'.replace('%s',(s.dist/1000).toFixed(1)).replace('%s',(s.time/60).toFixed(0)).replace('%s',Math.round(s.asc)).replace('%s',(s.maxGrade*100).toFixed(0)).replace('%s',Math.round(s.ferryTime/60)),'| kind m',s.kind.map(x=>Math.round(x/1000*10)/10).join('/'));
  return c[0].route;
}
(async()=>{
  for (const k of Object.keys(P)) { const s=W.snap(P[k][0],P[k][1],2500); console.log('snap',k,s?('ok '+(Math.hypot((s.lon-P[k][0])*81000,(s.lat-P[k][1])*111000)).toFixed(0)+' m away'):'FAIL'); }
  await run('Cathedral Sq -> Sumner',{shape:'oneway',start:S('cathedral'),end:S('sumner'),target:15000,targetType:'distance'});
  await run('Cathedral Sq -> Lyttelton town',{shape:'oneway',start:S('cathedral'),end:S('lytt_town'),target:20000,targetType:'distance'});
  await run('Cathedral Sq -> Evans Pass',{shape:'oneway',start:S('cathedral'),end:S('evans'),target:20000,targetType:'distance'});
  await run('Cathedral Sq -> Lyttelton jetty',{shape:'oneway',start:S('cathedral'),end:S('lyttelton'),target:20000,targetType:'distance'});
  await run('Cathedral Sq -> Halswell',{shape:'oneway',start:S('cathedral'),end:S('halswell'),target:10000,targetType:'distance'});
  await run('Cathedral Sq -> Airport',{shape:'oneway',start:S('cathedral'),end:S('airport'),target:10000,targetType:'distance'});
  await run('Loop 40 km from Cathedral Sq',{shape:'loop',start:S('cathedral'),target:40000,targetType:'distance'});
  await run('Loop 60 min from Heathcote',{shape:'loop',start:S('heathcote'),target:3600,targetType:'time'});
  W.setProfile(Object.assign({},W.DEFAULT_PROFILE,{bike:'road',flatKmh:24,ferries:true,bridges:[0],ferryDay:null}));
  await run('Lyttelton -> Diamond Harbour (ferry)',{shape:'oneway',start:S('lyttelton'),end:S('diamond'),target:12000,targetType:'distance'});
})().catch(e=>{console.error('ERR',e.stack);process.exit(1)});
