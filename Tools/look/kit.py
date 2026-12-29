"""Shared pieces for building Last Tide's new art: meshes from plain numbers, and painted materials."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
def wipe():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def link(o, c='Scene'): coll(c).objects.link(o); return o
def mesh_obj(name, bm, mat=None, c='Scene', smooth=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); link(o, c)
    if mat: 
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(m)
    if smooth is not None:
        for p in me.polygons: p.use_smooth = smooth
    return o
def lin(h):
    h = h.lstrip('#'); f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)
# ---- blocks: every stone is its own chunky lump, chipped and never quite square
def block(bm, size, at, rot=None, chip=.05, rnd=random, slot=0, tone=None, cuts=1, taper=0):
    x, y, z = [s / 2 for s in size]; layer = bm.loops.layers.color.get('tone') or bm.loops.layers.color.new('tone')
    t = tone if tone is not None else rnd.random(); M = Matrix.Translation(Vector(at)) @ (rot.to_4x4() if rot else Matrix())
    tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1)
    for v in tmp.verts:
        k = 1 - taper * (v.co.z + .5); v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2]))
    w = min(size) * .16
    if chip:
        for v in tmp.verts: v.co += Vector([rnd.uniform(-1, 1) * min(chip, s * .12) for s in size])
    bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=min(w, .07 + chip * .5), segments=2, profile=.6, affect='EDGES')
    if chip > .02:
        for v in tmp.verts: n = noise.noise_vector(v.co * 3.1 + Vector((t * 50, t * 31, 7))); v.co += n * chip * .55
    old = {v: bm.verts.new(M @ v.co) for v in tmp.verts}
    for f in tmp.faces:
        try: nf = bm.faces.new([old[v] for v in f.verts])
        except ValueError: continue
        nf.material_index = slot; nf.smooth = True
        for l in nf.loops: l[layer] = (t, rnd.random() * 0 + t, 0, 1)
    tmp.free()
def prism(bm, pts, z0, z1, slot=0, tone=.5, bevel=.05, chip=.02, rnd=random, M=None):
    """A flat shape (points going round) made solid."""
    layer = bm.loops.layers.color.get('tone') or bm.loops.layers.color.new('tone'); tmp = bmesh.new()
    a = [tmp.verts.new((x, y, z0)) for x, y in pts]; b = [tmp.verts.new((x, y, z1)) for x, y in pts]; n = len(pts)
    tmp.faces.new(b); tmp.faces.new(a[::-1])
    for i in range(n): tmp.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    if bevel: bmesh.ops.bevel(tmp, geom=[e for e in tmp.edges], offset=bevel, segments=2, profile=.6, affect='EDGES', clamp_overlap=True)
    if chip:
        for v in tmp.verts: v.co += noise.noise_vector(v.co * 2.3 + Vector((tone * 40, 3, 9))) * chip
    old = {v: bm.verts.new((M @ v.co) if M else v.co) for v in tmp.verts}
    for f in tmp.faces:
        try: nf = bm.faces.new([old[v] for v in f.verts])
        except ValueError: continue
        nf.material_index = slot; nf.smooth = True
        for l in nf.loops: l[layer] = (tone, tone, 0, 1)
    tmp.free()
def tube(bm, path, radii, sides=8, slot=0, tone=.5, cap=True):
    layer = bm.loops.layers.color.get('tone') or bm.loops.layers.color.new('tone'); P = [Vector(p) for p in path]; rings = []; up = Vector((0, 0, 1))
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); s = d.cross(up if abs(d.z) < .95 else Vector((1, 0, 0))).normalized(); u = s.cross(d).normalized(); r = radii[i] if isinstance(radii, (list, tuple)) else radii
        if i and s.dot(rings[-1][1]) < 0: s, u = -s, -u
        rings.append(([bm.verts.new(p + (s * math.cos(a) + u * math.sin(a)) * r) for a in [k / sides * math.tau for k in range(sides)]], s))
    fs = []
    for (a, _), (b, _) in zip(rings, rings[1:]):
        for k in range(sides): fs.append(bm.faces.new((b[k], b[(k + 1) % sides], a[(k + 1) % sides], a[k])))
    if cap: fs.append(bm.faces.new(rings[0][0])); fs.append(bm.faces.new(rings[-1][0][::-1]))
    for f in fs:
        f.material_index = slot; f.smooth = True
        for l in f.loops: l[layer] = (tone, tone, 0, 1)
def lathe(bm, prof, at=(0, 0, 0), sides=16, slot=0, tone=.5, wob=0):
    if sum((b[1] - a[1]) * (a[0] + b[0]) for a, b in zip(prof, prof[1:])) < 0: prof = prof[::-1] # faces look outwards whichever way it was written
    layer = bm.loops.layers.color.get('tone') or bm.loops.layers.color.new('tone'); rings = []
    for r, z in prof: rings.append([bm.verts.new((at[0] + math.cos(k / sides * math.tau) * max(r, .001) * (1 + wob * math.sin(k * 2.7 + z * 5)), at[1] + math.sin(k / sides * math.tau) * max(r, .001), at[2] + z)) for k in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            f = bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k])); f.material_index = slot; f.smooth = True
            for l in f.loops: l[layer] = (tone, tone, 0, 1)
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(ring[::-1] if flip else ring); f.material_index = slot
        for l in f.loops: l[layer] = (tone, tone, 0, 1)

# ---- painted materials
class G:
    """A short way to write node graphs."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s, kind, ins={}, **props):
        x = s.t.nodes.new('ShaderNode' + kind)
        for k, v in props.items(): setattr(x, k, v)
        for k, v in ins.items(): s.put(x.inputs[k], v)
        return x
    def put(s, sock, v):
        if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        else:
            if isinstance(v, str): v = lin(v)
            try: sock.default_value = v
            except Exception: sock.default_value = v[:3]
    def math(s, op, a, b=0, c=0, clamp=False): return s.n('Math', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def mix(s, a, b, f, mode='MIX'): x = s.n('MixRGB', {0: f, 1: a, 2: b}, blend_type=mode); return x.outputs[0]
    def step(s, v, lo, hi, a=0, b=1): return s.n('MapRange', {0: v, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type='SMOOTHSTEP').outputs[0]
    def ramp(s, v, stops, how='LINEAR'):
        x = s.n('ValToRGB', {0: v}); r = x.color_ramp; r.interpolation = how
        while len(r.elements) < len(stops): r.elements.new(.5)
        for e, (p, c) in zip(r.elements, stops): e.position = p; e.color = lin(c) if isinstance(c, str) else c
        return x.outputs[0]
    def noise(s, scale, detail=3, co=None, stretch=None, rough=.55, w=None):
        co = co or s.n('NewGeometry').outputs['Position']
        if stretch: co = s.n('Mapping', {0: co, 3: stretch}).outputs[0]
        return s.n('TexNoise', {'Vector': co, 'Scale': scale, 'Detail': detail, 'Roughness': rough}).outputs[0]
def painted(name, dark, mid, light, edge, ink='0a0c18', grown=None, grown_k=.0, wet=0., metal=0., rough=.8, base=None, base_h=1.6, bump=.25, stroke=5., edge_k=1., glow=None):
    """What a painter does to a surface, in order: a tone for each piece, broken brush colour, ink in the hollows, a dark foot, light caught on every edge."""
    g = G(name); geo = g.n('NewGeometry'); pos = geo.outputs['Position']; nrm = g.n('SeparateXYZ', {0: geo.outputs['Normal']}); tone = g.n('Attribute', attribute_name='tone').outputs['Fac']
    br = g.noise(stroke, 4, pos, (1, 1, .45)); br2 = g.noise(stroke * .23, 2, pos)
    v = g.math('ADD', g.math('MULTIPLY', tone, .42), g.math('ADD', g.math('MULTIPLY', br, .62), g.math('MULTIPLY', br2, .38)))
    c = g.ramp(g.math('SUBTRACT', v, .20), [(.18, dark), (.42, mid), (.60, mid), (.86, light)], 'EASE')
    up = g.step(nrm.outputs[2], .2, .9); c = g.mix(c, light, g.math('MULTIPLY', up, .28))
    ao = g.n('AmbientOcclusion', {'Distance': .55}, samples=6).outputs['AO']; aos = g.n('AmbientOcclusion', {'Distance': .10}, samples=4, ).outputs['AO']
    hole = g.math('MULTIPLY', g.step(ao, .15, .80), g.step(aos, .25, .78)); c = g.mix(ink, c, g.math('ADD', g.math('MULTIPLY', hole, .92), .08))
    # edges: where a rounded normal and the real one part company
    bv = g.n('Bevel', {'Radius': .055}, samples=6); d = g.n('VectorMath', {0: bv.outputs[0], 1: geo.outputs['Normal']}, operation='DOT_PRODUCT').outputs['Value']
    worn = g.math('MULTIPLY', g.step(d, .995, .955), g.step(g.noise(2.6, 3, pos), .36, .56)); worn = g.math('MULTIPLY', worn, g.step(aos, .55, .95)); c = g.mix(c, edge, g.math('MULTIPLY', worn, edge_k, clamp=True))
    if grown: gk = g.math('MULTIPLY', g.step(nrm.outputs[2], .25, .8), g.step(g.noise(1.1, 4, pos), .62 - grown_k * .3, .68 - grown_k * .3)); c = g.mix(c, g.mix(grown[0], grown[1], g.step(br, .45, .6)), gk)
    if base: z = g.n('SeparateXYZ', {0: pos}).outputs[2]; c = g.mix(g.mix(c, base, .82), c, g.step(g.math('ADD', z, g.math('MULTIPLY', br2, .8)), .2, base_h + .4))
    keep = g.n('Emission', {0: c, 1: 1.}); keep.name = 'PAINT' # what baking reads
    bm_ = g.n('Bump', {'Strength': bump, 'Distance': .06, 'Height': g.math('ADD', br, g.math('MULTIPLY', g.noise(stroke * 3.2, 3, pos), .35))}).outputs[0]
    p = g.n('BsdfPrincipled', {'Base Color': c, 'Roughness': rough if not wet else g.math('SUBTRACT', rough, g.math('MULTIPLY', g.step(br2, .42, .62), wet)), 'Metallic': metal, 'Normal': bm_, 'Specular IOR Level': .35})
    if glow: g.put(p.inputs['Emission Color'], glow[0]); p.inputs['Emission Strength'].default_value = glow[1]
    g.put(g.out.inputs[0], p); return g.m
def glowing(name, col, k, core=None):
    g = G(name); lw = g.n('LayerWeight', {0: .35}).outputs['Facing']; c = g.mix(core or col, col, lw); lp = g.n('LightPath').outputs['Is Shadow Ray']; g.put(g.out.inputs[0], g.n('MixShader', {0: lp, 1: g.n('Emission', {0: c, 1: k}), 2: g.n('BsdfTransparent')})); return g.m
