# Christchurch Cycle Route Planner

A cycle route planner for **Christchurch and Banks Peninsula, New Zealand**: loop, out-and-back or one-way rides by distance or time, with hill, traffic and surface preferences, elevation profile, turn cues, 3D flyover and GPX/TCX export. It started life as a Bay Area planner called Fogline and has been re-targeted at Canterbury. It runs entirely in the browser as a single HTML file: the routing engine runs in a Web Worker, the map is MapLibre GL, and all map, elevation and road data is embedded in the page.

![The Lyttelton Harbour Loop with everything on the map switched on: hill shading, bike paths and lanes, cafés, water fountains, restrooms, bike shops and peaks](docs/lyttelton-loop.png)

*The Lyttelton Harbour Loop (47.0 km, 708 m of climbing) with everything switched on under Show on map: hill shading, bike paths and lanes, cafés, water fountains, restrooms, bike shops, and peaks.*

![Central Christchurch close up, showing named cafés, the bike path and lane network, Hagley Park and the Hagley Park and Riccarton route](docs/city.png)

*Central Christchurch up close: named cafés, the network of bike paths (green) and lanes (blue), and Hagley Park.*

![The same planner in dark mode, with bright green routes over a dark map](docs/dark.png)

*Dark mode, chosen under Appearance in the Show on map menu (or set it to follow your device).*

<img src="docs/planner.png" alt="The default view: three 50 km loop options from Cathedral Square with an elevation profile" width="720">

*The default view: three 50 km loops from Cathedral Square.*

![The planner on a phone in light mode: plan a ride, fine-tune the route, pick a classic ride, elevation and stats, and cafés, water and bike paths on the map](docs/phone-gallery.png)

*On a phone, the planner is a full-screen map under a bottom sheet with three heights (peek, half, full): plan a ride, fine-tune the route, try a classic ride, see the elevation and stats, and find cafés, water and bike paths on the map. The individual screenshots are in `docs/phone/`.*

## Features

- **Plan by distance or time:** loop, out-and-back or one-way rides, with a few route options to choose from
- **Rider settings:** bike type, cruising speed, hills, traffic and surface (paved, mixed or gravel), and an optional Lyttelton to Diamond Harbour ferry leg
- **Route detail:** elevation profile (plain, by grade, by road type or by surface), climbs, turn-by-turn cues and a 3D flyover
- **Take it with you:** export to GPX or TCX for Strava or Garmin, save rides, and import your own
- **Eight classic rides** to start from, such as the Port Hills Summit Road and the Lyttelton Harbour Loop, each routed through the real engine so distance and climbing are true
- **Phone first:** a full-screen map under a bottom sheet you pull up for settings and detail; the name and Rides button scroll away so only the handle and route summary stay pinned
- **Appearance:** light by default, with Dark or System (follow your device) in the Show on map menu
- **Things on the map** you can switch on from the Show on map button: cafés, water fountains, public restrooms, bike shops and repair stands, peaks and viewpoints
- **Natural-language ride box** that only appears when the page runs somewhere that supports it (claude.ai)

## Running it

Open `index.html` in a browser, or serve it from any static host such as GitHub Pages. The page is self-contained, but it loads MapLibre GL from cdnjs, so it needs an internet connection. The interface uses your device's system font (San Francisco, Roboto or Segoe UI) It is light by default; under Appearance in the Show on map menu you can switch to Dark or have it follow your device (System), and the choice is remembered.

## Repository contents

```
index.html                  the planner, one self-contained file (about 8.4 MB, data embedded as base64)
docs/                       screenshots used in this README
land_mask.py, dem.py        elevation data
graph.py                    routing graph
pois.py                     places, amenities and road gazetteer
tiles.py                    basemap tiles
extract_worker.py           pulls the routing engine out of index.html
classics.js                 routes the classic rides through that engine
test_route.js, boot_test.js tests
patch.py, embed.py          record of how the original page was converted
restyle.py                  the green and white restyle (colours, system fonts, basemap palette)
themetoggle.py              adds the Light / Dark / System appearance setting
headerfix.py                phone header scrolls with the content instead of staying pinned
edgefix.py                  map limits and the terrain fade past the edge of the elevation data
```

## Data files

The pipeline produces these, and `embed.py` inlines them into `index.html`:

| File | Contents | Size |
|---|---|---|
| `graph.wasm` | Routing graph: 48,034 junctions, 59,239 edges, 5,036 km of road and path, with class, surface, bike infrastructure, speed, lanes, signals and one-way bits per edge | 0.78 MB |
| `dem.wasm` | 11 m elevation grid (5000 x 3000), planar-predictor + zigzag encoded | 1.76 MB |
| `pois.wasm` | Places, cafes, bike shops, water, toilets, repair stands, peaks, viewpoints, parks, road gazetteer | 75 KB |
| `base.wasm`, `c_X_Y.wasm` | Protomaps vector tiles z0-13 (7 layers), base pack plus four z10-keyed chunks | 3.1 MB |

All files are gzipped; the page decodes them with `DecompressionStream`.

## Rebuilding the data

### Inputs

All clipped to the bbox `172.40,-43.70,172.90,-43.40`:

- `christchurch_osm.pbf` - OpenStreetMap extract
- `base.pmtiles` - Protomaps basemap extract
- `dem_full3.tif` - LINZ 1 m LiDAR DEMs mosaicked and reprojected to EPSG:4326 at 0.0001 degrees (`christchurch_2024-2025` on top, `banks-peninsula_2023` and `selwyn_2023` filling gaps)

### Requirements

Python 3.12 with `numpy scipy rasterio osmium pmtiles mapbox-vector-tile shapely pyproj`, and Node 22 (for the tests; `npm i jsdom` for the boot test).

### Pipeline

Run in this order. Paths are hard-coded near the top of each script (`/mnt/user-data/uploads`, `/home/claude/...`); edit them for your machine. `graph.py` and `pois.py` expect `christchurch_osm.pbf` in the working directory.

1. `land_mask.py` - rasterises the Protomaps land polygon onto the DEM grid -> `land.npy`
2. `dem.py` - sea nodata -> 0, land gaps filled by distance-weighted interpolation (set `LAND=land.npy`); writes `dem.wasm` and `dem_int.npy`
3. `graph.py` - OSM -> routing graph. Keeps the largest connected component, interpolates elevation along bridges and tunnels, snaps ferry ends to the road network; writes `graph.wasm` and the named-edge dump used by `pois.py`
4. `pois.py` - writes `pois.wasm` (road gazetteer is built from the graph's named edges)
5. `tiles.py` - filters Protomaps tiles at protobuf level (no re-encoding) and splits them into `base.wasm` + chunks
6. `extract_worker.py index.html` - extracts the routing engine to `worker_src.js`
7. `classics.js` - routes the eight classic rides through the real engine to get true distance and climbing
8. `patch.py`, `embed.py` - one-off scripts that re-targeted the original Bay Area page (copy, defaults, start point, time zone, ride classics) and embedded the data. They assume the original page, so treat them as a record of the conversion rather than a reusable step.

## Tests

- `node test_route.js` - loads the graph in the real routing engine and plans sample routes (Sumner, Lyttelton over Evans Pass, Halswell, loops, the Diamond Harbour ferry)
- `node boot_test.js <dir containing index.html>` - boots the page in jsdom with a stubbed map and a Node-backed worker, then checks start-up, first plan, settings, search, classics and the tile/DEM/glyph handlers

The screenshots in `docs/` were captured with headless Chromium (SwiftShader WebGL) against the published page.

## Modelling choices and known limits

- **Included:** roads except motorways; cycleways; paths and tracks unless tagged `bicycle=no`; footways only when bicycles are allowed. **Excluded:** plain sidewalks, private driveways, steps tagged no-bike.
- **Ferries:** only the Diamond Harbour ferry (12 min, from OSM). Quail Island is skipped because its jetty is about 1 km from any rideable road; Ripapa Island is tagged no bikes. There is no timetable data, so the app tells riders to check the operator.
- **No bridge or train features:** the Bay Area bridge rules and rail timetables were removed.
- **Elevation gaps:** a 64 km2 strip on the north edge (lon 172.40-172.66, lat -43.44 to -43.40) and a 0.5 km2 speck are interpolated, not measured. The sea is set to 0.
- **Map area:** panning and zooming out are limited to the area the data covers (Christchurch to Banks Peninsula) plus a small margin, because there is no road, basemap or elevation data beyond it. Past the edge of the elevation data the terrain shading fades to flat.
- **Elevation accuracy:** against 16 OSM peaks with an `ele` tag, median error -3.5 m, mean absolute error 5.7 m.
- Elevation is bare-earth, so bridges and tunnels are interpolated between their ends.

## Data licences and attribution

- Map data (c) [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL.
- Elevation: sourced from Land Information New Zealand (LINZ), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Basemap tiles by [Protomaps](https://protomaps.com), built from OpenStreetMap data.
