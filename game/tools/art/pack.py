# Packs the scanned surfaces into one picture each: normal in R and G, roughness in B, shade in the creases in A.
# The scans themselves left the project with the anime look, so they are read from its history: python pack.py
import io, os, subprocess, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../art/pbr'); REV = '43d9c08'
BIG = 'mud turf shore'.split()
TILES = 'rock stone trim slate wood bark rust iron leather linen velvet hide scales fur'.split()
PROPS = '''boulder_03 cannon_01 coast_land_rocks_03 coastal_cliff_02 dead_tree_trunk_02 dry_branches_medium_01 dutch_ship_medium_hull dutch_ship_medium_rigging dutch_ship_medium_sails
gothic_statue large_castle_door large_iron_gate rock_moss_set_02 root_cluster_02 street_lamp_01 treasure_chest wooden_barrels_01_barrel01 wooden_barrels_01_barrel02 wooden_barrels_01_pieces wooden_crate_02'''.split()
IMPORT = '''[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://art/pbr/%s.webp"

[params]

compress/mode=2
compress/high_quality=true
compress/normal_map=2
mipmaps/generate=true
process/fix_alpha_border=false
detect_3d/compress_to=0
'''
def get(n, k):
    r = subprocess.run(['git', 'show', '%s:game/art/tex/%s_%s.jpg' % (REV, n, k)], capture_output=True, cwd=HERE)
    return Image.open(io.BytesIO(r.stdout)).convert('RGB') if r.returncode == 0 else None
os.makedirs(OUT, exist_ok=True)
for n in BIG + TILES + PROPS:
    z = 1024 if n in BIG else 512; nm = get(n, 'n').resize((z, z), Image.BOX); a = get(n, 'a')
    a = np.asarray(a.resize((z, z), Image.BOX)) if a else np.full((z, z, 3), (255, 215, 0), np.uint8); m = np.asarray(nm)
    Image.fromarray(np.dstack([m[..., 0], m[..., 1], a[..., 1], np.maximum(a[..., 0], 8)]), 'RGBA').save('%s/%s.webp' % (OUT, n), quality=88, method=6, exact=True, alpha_quality=80)
    if not os.path.exists('%s/%s.webp.import' % (OUT, n)): open('%s/%s.webp.import' % (OUT, n), 'w').write(IMPORT % n)
