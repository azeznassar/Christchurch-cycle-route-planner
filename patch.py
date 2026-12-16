import re,json,os
p='/home/claude/out/index.html'; s=open(p,encoding='utf8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old); assert n==count, f'expected {count} got {n} for: {old[:80]!r}'
    s=s.replace(old,new)
# ---- head / header / copy
rep('<title>Fogline - Bay Area Cycle Planner (Copy)</title>','<title>Fogline - Christchurch Cycle Planner</title>\n<meta name="claude:search" content="Fogline is an interactive cycle route planner for Christchurch and Banks Peninsula in New Zealand. Plan loop, out-and-back or one-way rides by distance or time, choose bike type, hills, traffic and surface, and see the elevation profile, turn cues, a 3D flyover and GPX export. Covers the Port Hills, Lyttelton Harbour and the Diamond Harbour ferry. Similar to Komoot or RideWithGPS route planners.">')
rep('<p>Bay Area ride planner</p>','<p>Christchurch ride planner</p>')
rep('placeholder="Describe a ride: “flat 40 miles from Palo Alto”"','placeholder="Describe a ride: “flat 60 km from Riccarton”"')
rep('Fetching 73,000 km of Bay Area roads, paths and ferry lines.','Fetching 5,000 km of Christchurch roads and paths.')
rep("elevation from USGS / SRTM via Mapzen terrain tiles; basemap tiles by","elevation from the LINZ Canterbury, Banks Peninsula and Selwyn LiDAR DEMs (<a href=\"https://creativecommons.org/licenses/by/4.0/\" target=\"_blank\" rel=\"noopener\">CC BY 4.0</a>, sourced from Land Information New Zealand); basemap tiles by")
rep("Timetables from the operators' published feeds: <span id=\"schednote\"></span>. Boats and trains can be cancelled or full, so confirm on the day. Ride times are estimates.","The Diamond Harbour ferry has no timetable in this planner, so crossing times are estimates: check the operator (Black Cat) on the day. Ride times are estimates.")
rep('About the map data and timetables','About the map data')
# ---- manifest + schedule
l=[ln for ln in s.split('\n') if ln.startswith('window.FOG_MANIFEST = ')][0]
m=json.loads(l[len('window.FOG_MANIFEST = '):].rstrip(';'))
D='/home/claude/out/d'
m['sizes']={f'd/{n}.wasm':os.path.getsize(f'{D}/{n}.wasm') for n in ('graph','dem','pois','base')}
m['chunks']=json.load(open('/home/claude/pipe/chunks.json')); m['bbox']=[172.4,-43.7,172.9,-43.4]; m['built']='December 2026'
s=s.replace(l,'window.FOG_MANIFEST = '+json.dumps(m,separators=(',',':'))+';')
l=[ln for ln in s.split('\n') if ln.startswith('window.FOG_SCHED = ')][0]
s=s.replace(l,'window.FOG_SCHED = {"feeds":[],"svc":[],"edges":{},"off":[]};')
# ---- bridges / defaults
i=s.index('const BRIDGES = ['); j=s.index('];',i)+2; s=s[:i]+'const BRIDGES = [null];'+s[j:]
rep("v: 3, units: 'mi', shape: 'loop', targetType: 'distance', dist: 30 * MI,","v: 4, units: 'km', shape: 'loop', targetType: 'distance', dist: 50000,")
rep("bridgesOn: true, bridges: [0, 1, 1, 1, 1, 1, 1, 1], ferries: false","bridgesOn: false, bridges: [0, 0, 0, 0, 0, 0, 0, 0], ferries: false")
# ---- map
rep("center: [-122.42, 37.80], zoom: 10.4,","center: [172.66, -43.54], zoom: 10.6,")
# ---- starts
i=s.index('const STARTS = ['); j=s.index('];',i)+2
s=s[:i]+"const STARTS = [['Cathedral Square, Christchurch', null, 172.6366, -43.5311], ['Hagley Park', 'park'], ['Riccarton', 'place'], ['Sumner', 'place'], ['Lyttelton', 'place'], ['Diamond Harbour', 'place'], ['Governors Bay', 'place'], ['Halswell', 'place'], ['Lincoln', 'place'], ['Prebbleton', 'place'], ['New Brighton', 'place'], ['Heathcote Valley', 'place']];"+s[j:]
# ---- boot
rep("Wiring up 585,000 junctions for routing.","Wiring up 48,000 junctions for routing.")
rep("const s = await snapTo(-122.3937, 37.7955, 2500); state.start = { v: s.v, lon: s.lon, lat: s.lat, label: 'Ferry Building, San Francisco' };","const s = await snapTo(172.6366, -43.5311, 2500); state.start = { v: s.v, lon: s.lon, lat: s.lat, label: 'Cathedral Square, Christchurch' };")
# ---- setup panel: drop bridge + train controls
lines=s.split('\n'); out=[]
for ln in lines:
    t=ln.strip()
    if t.startswith("fc('bridge', state.bridgesOn") or t.startswith("fc('train', state.trains"): continue
    if t.startswith('<div class="pref"><span class="k">${ic(\'bridge\')}Bridges</span>') or t.startswith('${bridgesOpen ? `<div class="sub">') or t.startswith('<div class="pref"><span class="k">${ic(\'train\')}Trains</span>'): continue
    out.append(ln)
assert len(lines)-len(out)==5, len(lines)-len(out)
s='\n'.join(out)
rep("${state.ferries ? `${day === 'today' ? \"Today's\" : DOW[rideDay().dow] + \"'s\"} sailings` : 'Ride the whole way'}","${state.ferries ? 'Lyttelton to Diamond Harbour' : 'Ride the whole way'}")
rep("'Gravel and fire roads where they make sense', 'Seek out fire roads and bike-legal singletrack'","'Gravel and farm or forestry tracks where they make sense', 'Seek out gravel tracks and bike-legal singletrack'")
rep("'Gravel & fire road'","'Gravel & 4WD track'")
rep("5 gravel or fire road,","5 gravel or 4WD track,")
# ---- time zone
rep("const PT = 'America/Los_Angeles';","const PT = 'Pacific/Auckland';")
rep("Date.UTC(r.y, r.m - 1, r.d, hh + 8, mm)","Date.UTC(r.y, r.m - 1, r.d, hh - 12, mm)")
rep("in Pacific time;","in Christchurch time;")
rep("(state.start ? state.start.lat : 37.8)","(state.start ? state.start.lat : -43.53)")
rep("(state.start ? state.start.lon : -122.4)","(state.start ? state.start.lon : 172.64)")
# ---- classics
c=json.load(open('/home/claude/pipe/classics.json'))
i=s.index('const CLASSICS = ['); j=s.index('];',i)+2
s=s[:i]+'const CLASSICS = '+json.dumps(c,ensure_ascii=False,separators=(',',':'))+';'+s[j:]
rep('Bay Area classics · ${CLASSICS.length}','Christchurch classics · ${CLASSICS.length}')
# ---- ask Claude
rep("distance_miles: Math.round(state.dist / MI), hills: state.hills - 2, traffic: state.traffic, surface: ['paved', 'mixed', 'dirt'][state.surface], bridges: state.bridgesOn, ferries: state.ferries, trains: state.trains, bike: state.bike, speed_mph: state.speed };",
    "distance_km: Math.round(state.dist / 1000), hills: state.hills - 2, traffic: state.traffic, surface: ['paved', 'mixed', 'dirt'][state.surface], ferries: state.ferries, bike: state.bike, speed_kmh: Math.round(state.speed * 1.609) };")
rep("settings for a San Francisco Bay Area ride planner.","settings for a Christchurch, New Zealand ride planner covering the city, the Canterbury Plains and Banks Peninsula.")
rep('"start": name of a Bay Area town, neighborhood, landmark, transit station or road to start from','"start": name of a Christchurch-area town, suburb, landmark or road to start from')
rep('"distance_miles": number\n','"distance_km": number\n')
rep('use this instead of distance_miles when','use this instead of distance_km when')
rep('"mixed" (gravel and fire roads allowed)','"mixed" (gravel and farm or forestry tracks allowed)')
rep('"bridges": true or false, "ferries": true or false, "trains": true or false (BART, Caltrain, SMART legs)','"ferries": true or false (the Lyttelton to Diamond Harbour ferry)')
rep('"speed_mph": cruising speed on flat ground','"speed_kmh": cruising speed on flat ground')
rep("else if (+a.distance_miles > 0) { state.targetType = 'distance'; state.dist = clamp(+a.distance_miles, 3, 150) * MI; }","else if (+a.distance_km > 0) { state.targetType = 'distance'; state.dist = clamp(+a.distance_km, 5, 250) * 1000; }")
rep("if (+a.speed_mph > 0) state.speed = clamp(Math.round(+a.speed_mph), 8, 26);","if (+a.speed_kmh > 0) state.speed = clamp(Math.round(+a.speed_kmh / 1.609), 8, 26);")
open(p,'w',encoding='utf8').write(s); print('patched; size',len(s))
