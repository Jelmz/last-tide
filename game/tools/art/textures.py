# Collects every texture the game uses into art/tex as NAME_d (colour), NAME_n (normal), NAME_a (occlusion, roughness, metal),
# with import settings that compress them for the graphics card. python textures.py SRC OUT
import sys, os, glob, json, urllib.request, numpy as np
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
IMPORT = '''[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://art/tex/%s"

[params]

compress/mode=2
compress/high_quality=%s
compress/lossy_quality=0.7
compress/normal_map=%d
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=0
process/fix_alpha_border=true
process/size_limit=0
detect_3d/compress_to=0
'''
def put(im, name, normal=0, hq='false'):
    f = name + ('.webp' if im.mode == 'RGBA' else '.jpg'); im.save(f'{OUT}/{f}', quality=90, **({} if im.mode == 'RGBA' else dict(subsampling=0)))
    open(f'{OUT}/{f}.import', 'w').write(IMPORT % (f, hq, normal))
def fetch(n, *keys):
    d = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + n, headers={'User-Agent': 'game-asset-fetch/1.0'}), timeout=30).read()); p = f'{SRC}/x/{n}'; os.makedirs(p, exist_ok=True); r = []
    for k in keys:
        q = d[k]['1k']; e = 'png' if 'png' in q else 'jpg'; f = f'{p}/{k}.{e}'
        if not os.path.exists(f): open(f, 'wb').write(urllib.request.urlopen(urllib.request.Request(q[e]['url'], headers={'User-Agent': 'game-asset-fetch/1.0'}), timeout=60).read())
        im = Image.open(f); im = Image.fromarray((np.asarray(im) >> 8).astype(np.uint8)) if im.mode.startswith('I') else im; r.append(im)
    return r
used = set()
for g in glob.glob(f'{OUT}/../models/*.glb'):
    b = open(g, 'rb').read(); n = int.from_bytes(b[12:16], 'little'); used |= {m['name'] for m in json.loads(b[20:20 + n])['materials']}
ALPHA = dict(fern_02=('Diffuse', 'Alpha'), grass_medium_01=('dry_diff', 'Alpha'), grass_medium_02=('dry_diff', 'Alpha'), nettle_plant=('dry_diff', 'Alpha'), dutch_ship_medium_sails=('sails_diff', 'sails_alpha'))
for m in sorted(used):
    fs = {os.path.basename(f): f for f in glob.glob(f'{SRC}/m/*/textures/{m}_*')}; g = lambda k: next((f for b, f in fs.items() if b.startswith(f'{m}_{k}_')), None)
    if m == 'boulder_03': fs = {b.replace('namaqualand_', ''): f for f in glob.glob(f'{SRC}/m/namaqualand_boulder_03/textures/*') for b in [os.path.basename(f)]}
    if not g('diff'): print('no scan for', m); continue
    if m in ALPHA: d, a = fetch(m.replace('_sails', ''), *ALPHA[m]); d = d.convert('RGB'); d.putalpha(a.convert('L').resize(d.size)); put(d, m + '_d')
    else: put(Image.open(g('diff')).convert('RGB'), m + '_d')
    if g('nor_gl'): put(Image.open(g('nor_gl')).convert('RGB'), m + '_n', 1)
    if g('arm'): put(Image.open(g('arm')).convert('RGB'), m + '_a')
# Tiling surfaces. Ground sets keep their height in the colour's alpha, so stones stand proud of the mud between them.
TILE = dict(cobble='cobblestone_floor_08', mud='brown_mud_03', turf='coast_sand_rocks_02', shore='low_tide_rocks', stone='stone_brick_wall_001', rock='rock_pitted_mossy', trim='monastery_stone_floor', slate='grey_roof_tiles_02', wood='weathered_planks', bark='bark_willow', iron='metal_plate_02', rust='rusty_metal_04', linen='hessian_230', leather='fabric_leather_02', hide='brown_leather', velvet='velour_velvet', fur='curly_teddy_natural', boulder='dark_rock')
for k, n in TILE.items():
    p = f'{SRC}/t/{n}/'; g = lambda s: Image.open(glob.glob(p + s + '.*')[0])
    d = g('diff').convert('RGB')
    if k in ('cobble', 'mud', 'turf', 'shore'):
        h = g('disp'); h = np.asarray(h).astype(float); h = h if h.ndim == 2 else h[..., 0]; lo, hi = np.percentile(h, (1, 99)); d.putalpha(Image.fromarray((np.clip((h - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)).resize(d.size))
    put(d, k + '_d'); put(g('nor').convert('RGB'), k + '_n', 1); put(g('arm').convert('RGB'), k + '_a')
RB = sys.argv[3] if len(sys.argv) > 3 else None
if RB:
    for g, n, f in (('m', 'Sports_Male_01', 'm021'), ('f', 'Sports_Female_01', 'f021')):
        for k in ('body', 'head'):
            q = f'{RB}/Assets/Avatars/Professions/{n}/Textures/{f}_{k}_'; put(Image.open(q + 'color.tga').convert('RGB'), f'{g}_{k}_d'); put(Image.open(q + 'normal.tga').convert('RGB'), f'{g}_{k}_n', 1); sp = np.asarray(Image.open(q + 'specular.tga').convert('L').resize((1024, 1024))).astype(float) / 255
            put(Image.fromarray(np.stack([np.full_like(sp, 255), np.clip(.72 - sp * .5, .25, 1) * 255, sp * 0], -1).astype(np.uint8)), f'{g}_{k}_a')
def from_height(name, h, ao, ro, me=0.0):
    gy, gx = np.gradient(np.pad(h, 1, mode='wrap')); gx, gy = gx[1:-1, 1:-1], gy[1:-1, 1:-1]; n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); put(Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)), name + '_n', 1); put(Image.fromarray((np.stack([ao, ro, np.full_like(h, me)], -1) * 255).astype(np.uint8)), name + '_a')
n = 1024; c = 16; y, x = np.mgrid[0:n, 0:n] / n * c; h = np.zeros((n, n)) # rings linked in rows, each leaning over the next
for row in range(2):
    for ox in (0, .5):
        u = (x + ox + row * .25) % 1 - .5; v = (y * 1 + ox + row * .5) % 1 - .5; r = np.hypot(u, v * 1.15); ring = np.sqrt(np.clip(1 - ((r - .36) / .085) ** 2, 0, 1)); h = np.maximum(h, ring * (.75 + .5 * u * (1 if row else -1)))
from_height('mail', h * 12, np.clip(.15 + h, 0, 1), .75 - .35 * np.clip(h, 0, 1), 1.0)
c = 12; y, x = np.mgrid[0:n, 0:n] / n * c; h = np.zeros((n, n)); top = np.full((n, n), -1.)
for k in (2, 1, 0): # overlapping rows
    yy = y + k * .5; row = np.floor(yy); u = (x + .5 * (row % 2)) % 1 - .5; v = yy - row + k * 0; 
    pass
for dy in (0, 1):
    yy = y * 2; row = np.floor(yy) + dy; u = (x + .5 * (row % 2)) % 1 - .5; v = (yy - row) + 0.; r = np.hypot(u * 2, np.maximum(v, 0) * .95); m = (r < 1) & (v > -1); hh = np.where(m, .4 + .5 * (1 - np.clip(r, 0, 1) ** 6) * (.6 + .4 * np.clip(v, 0, 1)) + .06 * np.cos(u * 40), 0); h = np.where(m & (dy == 0), hh + .3, np.maximum(h, hh * .8)) if dy == 0 else np.where(h > 0, h, hh * .8)
from_height('scales', h * 14, np.clip(.25 + h * .8, 0, 1), .55 - .25 * np.clip(h, 0, 1))
print(len(os.listdir(OUT)) // 2, 'textures')
