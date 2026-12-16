const fs=require('fs'),zlib=require('zlib'); const W=require('./worker_src.js');
const b=zlib.gunzipSync(fs.readFileSync('/home/claude/out/d/graph.wasm')); W.loadGraph(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));
const C=[
 {name:'Sumner and the Estuary',blurb:'Out through Woolston and Ferrymead, along the Heathcote estuary to Sumner beach, then home by Redcliffs and Opawa.',label:'Cathedral Square',ferries:0,pts:[[172.6364,-43.5310],[172.7022,-43.5574],[172.7614,-43.5711],[172.7369,-43.5610],[172.6632,-43.5537],[172.6364,-43.5310]]},
 {name:'Port Hills Summit Road',blurb:'Up Dyers Pass Road from Cashmere, then the ridge past Sugarloaf and Castle Rock before dropping to Heathcote Valley.',label:'Cathedral Square',ferries:0,pts:[[172.6364,-43.5310],[172.6403,-43.5885],[172.6495,-43.6037],[172.6706,-43.5924],[172.6987,-43.5877],[172.7117,-43.5761],[172.6364,-43.5310]]},
 {name:'Lyttelton Harbour Loop',blurb:'Over Evans Pass to Lyttelton, round the harbour edge to Governors Bay, then back over Dyers Pass.',label:'Cathedral Square',ferries:0,pts:[[172.6364,-43.5310],[172.7614,-43.5711],[172.7494,-43.5909],[172.7206,-43.6025],[172.6870,-43.6065],[172.6480,-43.6248],[172.6494,-43.6111],[172.6310,-43.5716],[172.6364,-43.5310]]},
 {name:'Diamond Harbour by Ferry',blurb:'Take the ferry from Lyttelton to Diamond Harbour, ride round the bays to Governors Bay and return along the harbour road.',label:'Lyttelton',ferries:1,pts:[[172.7206,-43.6025],[172.7399,-43.6272],[172.7083,-43.6488],[172.6480,-43.6248],[172.6870,-43.6065],[172.7206,-43.6025]]},
 {name:'Lincoln and Prebbleton',blurb:'A flat run across the Canterbury Plains to Lincoln and back by Prebbleton and Halswell.',label:'Cathedral Square',ferries:0,pts:[[172.6364,-43.5310],[172.5706,-43.5856],[172.4860,-43.6396],[172.5141,-43.5801],[172.6364,-43.5310]]},
 {name:'Spencer Park and the Coast',blurb:'North past Travis Wetland to Spencer Park, then back down the coast through Waimairi Beach and New Brighton.',label:'Cathedral Square',ferries:0,pts:[[172.6364,-43.5310],[172.6938,-43.4864],[172.7080,-43.4322],[172.7246,-43.4896],[172.7263,-43.5069],[172.7386,-43.5279],[172.6364,-43.5310]]},
 {name:'Hagley Park and Riccarton',blurb:'A short city circuit round Hagley Park with a loop out to Riccarton and back via St Albans.',label:'Cathedral Square',ferries:0,pts:[[172.6364,-43.5310],[172.6191,-43.5345],[172.6018,-43.5298],[172.6203,-43.5274],[172.6309,-43.5089],[172.6364,-43.5310]]},
 {name:'Gebbies Pass and Governors Bay',blurb:'Out through Halswell and Tai Tapu to Gebbies Pass, down to Teddington and Governors Bay, then home over Dyers Pass.',label:'Cathedral Square',ferries:0,pts:[[172.6364,-43.5310],[172.5706,-43.5856],[172.5510,-43.6556],[172.6450,-43.6840],[172.6599,-43.6658],[172.6480,-43.6248],[172.6494,-43.6111],[172.6310,-43.5716],[172.6364,-43.5310]]},
];
const out=[];
for(const c of C){
  W.setProfile(Object.assign({},W.DEFAULT_PROFILE,{bike:'road',flatKmh:25.7,ferries:!!c.ferries,bridges:[0],ferryDay:null}));
  const vs=c.pts.map(p=>{const s=W.snap(p[0],p[1],1500); return s;});
  const bad=vs.map((s,i)=>s?Math.round(s.dist):null);
  if(vs.some(s=>!s)){console.log(c.name,'SNAP FAIL',bad);continue;}
  const r=W.reroute({ctrl:vs.map(s=>s.v),meta:{shape:'custom'}});
  if(!r){console.log(c.name,'NO ROUTE',bad);continue;}
  const s=r.stats; const km=s.dist/1000;
  console.log(c.name.padEnd(32),km.toFixed(1)+' km','+'+Math.round(s.asc)+' m','max '+Math.round(s.maxGrade*100)+'%','ferry '+Math.round(s.ferryTime/60)+' min','snap m',bad.join('/'));
  out.push({name:c.name,blurb:c.blurb,label:c.label,ferries:c.ferries,mi:Math.round(s.dist/1609.344*10)/10,ft:Math.round(s.asc*3.28084),pts:c.pts});
}
fs.writeFileSync('classics.json',JSON.stringify(out));
