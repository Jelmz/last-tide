"""Downloads the scanned surfaces from Poly Haven (CC0) at 2K into Import/scans. Anything already there is kept.
"C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/ThirdParty/Python3/Win64/python.exe" Tools/unreal/fetch.py"""
import concurrent.futures, json, os, sys, urllib.request
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Import', 'scans'); os.makedirs(OUT, exist_ok=True)
HEAD = {'User-Agent': 'game-asset-fetch/1.0'}
# our name: their name, or [their model, which part of it]
TILES = dict(cobble='cobblestone_floor_08', mud='brown_mud_03', turf='coast_sand_rocks_02', shore='low_tide_rocks', stone='stone_brick_wall_001', rock='rock_pitted_mossy', trim='monastery_stone_floor', slate='grey_roof_tiles_02', wood='weathered_planks',
    bark='bark_willow', iron='metal_plate_02', rust='rusty_metal_04', linen='hessian_230', leather='fabric_leather_02', hide='brown_leather', velvet='velour_velvet', fur='curly_teddy_natural', grass='forrest_ground_01')
PROPS = {k: [k, ''] for k in ('cannon_01', 'coast_land_rocks_03', 'coastal_cliff_02', 'dead_tree_trunk_02', 'dry_branches_medium_01', 'gothic_statue', 'large_castle_door', 'large_iron_gate', 'rock_moss_set_02', 'root_cluster_02', 'street_lamp_01', 'treasure_chest', 'wooden_crate_02')}
PROPS['boulder_03'] = ['namaqualand_boulder_03', '']
for p in ('hull', 'rigging', 'sails'): PROPS['dutch_ship_medium_' + p] = ['dutch_ship_medium', p + '_']
for p in ('01', '02', '03', 'candles'): PROPS['brass_candleholders_' + p] = ['brass_candleholders', p + '_']
for p in ('barrel01', 'barrel02', 'pieces'): PROPS['wooden_barrels_01_' + p] = ['wooden_barrels_01', p + '_']
HEIGHT = ('cobble', 'mud', 'turf', 'shore', 'trim', 'stone', 'grass')

def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers=HEAD), timeout=90).read()
def one(job):
    name, src, part = job; done = []
    d = json.loads(get('https://api.polyhaven.com/files/' + src))
    want = {'d': (part + 'diff') if part else 'Diffuse', 'n': part + 'nor_dx', 'a': part + 'arm'}
    if name in HEIGHT: want['h'] = 'Displacement'
    if part == 'sails_': want['o'] = 'sails_alpha'
    for k, key in want.items():
        if key not in d: done.append('no ' + key); continue
        ext = 'png' if k in 'ho' else 'jpg'; f = os.path.join(OUT, '%s_%s.%s' % (name, k, ext))
        if os.path.exists(f): continue
        data = get(d[key]['2k'][ext]['url']); open(f + '.part', 'wb').write(data); os.replace(f + '.part', f); done.append(k)
    return name + ': ' + (' '.join(done) or 'have it')
jobs = [(k, v, '') for k, v in TILES.items()] + [(k, v[0], v[1]) for k, v in PROPS.items()]
with concurrent.futures.ThreadPoolExecutor(6) as ex:
    futures = {ex.submit(one, j): j for j in jobs}
    for f in concurrent.futures.as_completed(futures):
        try: print(f.result(), flush=True)
        except Exception as e: print('FAILED', futures[f][0], e, flush=True)
print(len(os.listdir(OUT)), 'files,', round(sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) / 1e6), 'MB')
