"""cloth.py -- what every part of a fighter is made of, painted: folds, piping and embroidery, worn metal, stitched leather, strands of hair, drawn faces."""
import bpy, math; from kit import *; from heroes import WEAR, GLOW, SUN, KEY
from mathutils import Vector
CREST = dict(mill=[('team', 1, 0, .70, .46)], lamp=[('violet', 1, 0, .72, .44)], sea=[('pearl', -1, 0, .52, .20), ('team', 1, 0, .72, .40)], fossil=[('team', 1, 0, .62, .52)]) # cloth, which side (1 = back), where, how big
KIND = {'gold': 'metal', 'iron': 'metal', 'steel': 'metal', 'skin': 'skin', 'face': 'face', 'fur': 'fur', 'leather': 'leather', 'black': 'leather', 'wood': 'wood', 'coral': 'bone', 'bone': 'bone', 'sail': 'sail', 'hide': 'hide', 'spine': 'bone', 'gum': 'gum', 'fin': 'leather', 'straw': 'fur'}
WEAR.update(hide=('1f8f86', '0a3044'), spine=('d2d2d2', '5c5c5c'), gum=('a8384a', '3c0c26'), fin=('1a5a58', '071c30'), straw=('d8a850', '6a3c3a'))
CREST.update(levi=[], trap=[], dummy=[]); TEAM = ('team', 'spine')
LOOK = { # pattern woven in, thread colour, how strong
 'navy': ('weave', '6d86c8', .30), 'night': ('stars', 'ffd27a', .9), 'night_s': ('stars', 'ffd27a', .9), 'coat': ('weave', '8a6a94', .35), 'violet': ('stars', 'b9a2ff', .55), 'violet_in': ('weave', 'b27ae0', .3), 'lining': ('weave', 'ffdc9a', .35), 'team': ('damask', 'ffffff', .22), 'cream': ('weave', 'fffaf0', .3), 'deep': ('scales', '3fd0d0', .5), 'teal': ('scales', '9cfff0', .32), 'pearl': ('scales', 'ffffff', .35), 'foam': ('weave', 'ffffff', .35), 'plum': ('damask', 'd88a4a', .5), 'cope': ('damask', 'ffb45a', .45), 'amber': ('weave', 'ffe6a0', .4)}
def kind(m): return 'hair' if m.startswith('hair') else KIND.get(m, 'cloth')
def paint(name, cls, crew=None):
    """Returns the graph with lit colour, shade colour and hollow (0 = deep) left ready to use."""
    K = kind(name); L, S = WEAR['skin_' + cls] if name in ('skin', 'face') else ('d2d2d2', '5c5c5c') if name in TEAM else WEAR.get(name, WEAR['leather']); g = G('p_' + name + (crew or '')); L, S = lin(L), lin(S)
    geo = g.n('NewGeometry'); P = g.n('TexCoord').outputs['Object']; N = g.n('SeparateXYZ', {0: g.n('TexCoord').outputs['Normal']}); pz = g.n('SeparateXYZ', {0: P}); at = lambda a: g.n('Attribute', attribute_name=a).outputs; uv = at('uv0')['Vector']; su = g.n('SeparateXYZ', {0: uv}); tone = at('tone')['Fac']; add = lambda a, b: g.math('ADD', a, b); mul = lambda a, b: g.math('MULTIPLY', a, b)
    lum = lambda c, k: tuple(min(1.2, v * k) for v in c[:3]) + (1,); mid = lambda a, b, t: tuple(x * (1 - t) + y * t for x, y in zip(a, b))
    ao = g.n('AmbientOcclusion', {'Distance': .16}, samples=5).outputs['AO']; aos = g.n('AmbientOcclusion', {'Distance': .035}, samples=4).outputs['AO']; hole = mul(g.step(ao, .12, .72), g.step(aos, .20, .70))
    br = g.noise(16, 4, P, (1, 1, .5)); wash = g.noise(4.2, 2, P); bv = g.n('Bevel', {'Radius': .010}, samples=5); edge = g.step(g.n('VectorMath', {0: bv.outputs[0], 1: geo.outputs['Normal']}, operation='DOT_PRODUCT').outputs['Value'], .985, .93); edge = mul(edge, g.step(aos, .5, .9))
    up = N.outputs[2]; ink = lum(S, .30)
    if K in ('cloth', 'sail'):
        fold = g.noise(1, 3, g.n('CombineXYZ', {0: mul(su.outputs[0], 9), 1: mul(su.outputs[1], .7), 2: 3.}).outputs[0]); drape = g.noise(20, 2, P, (1, 1, .12)); f = add(mul(fold, .55), mul(drape, .45))
        v = add(mul(f, .95), add(mul(br, .35), mul(wash, .25))); v = add(v, mul(up, .16)); c = g.ramp(g.math('SUBTRACT', v, .27), [(.24, mid(L, S, .85)), (.40, mid(L, S, .42)), (.56, L), (.78, lum(mid(L, lin('fff0d8'), .18), 1.25))], 'EASE'); s = g.ramp(g.math('SUBTRACT', v, .27), [(.25, lum(S, .55)), (.5, S), (.8, mid(S, L, .22))], 'EASE')
        pat, th, k = LOOK.get(name, ('weave', 'ffffff', .2)); T = lin(th)
        if pat == 'weave': p = mul(g.step(g.n('TexWave', {'Vector': P, 'Scale': 60., 'Distortion': 1.5}, bands_direction='DIAGONAL').outputs[1], .5, .8), g.step(br, .42, .60))
        elif pat == 'stars': q = g.n('TexVoronoi', {'Vector': P, 'Scale': 15.}); r = g.n('SeparateColor', {0: q.outputs['Color']}).outputs[0]; p = mul(g.step(q.outputs['Distance'], add(.10, mul(r, .12)), add(.06, mul(r, .06))), g.step(r, .35, .45))
        elif pat == 'scales':
            q = g.n('Mapping', {0: g.n('CombineXYZ', {0: g.math('ARCTAN2', pz.outputs[0], pz.outputs[1]), 1: pz.outputs[2], 2: 0.}).outputs[0], 3: (11, 30, 1)}).outputs[0]; q = g.n('SeparateXYZ', {0: q}); row = g.math('FLOOR', q.outputs[1]); x = g.math('SUBTRACT', g.math('FRACT', add(q.outputs[0], mul(row, .5))), .5); y = g.math('FRACT', q.outputs[1]); r = g.math('SQRT', add(mul(mul(x, x), 3.2), mul(y, y))); p = mul(mul(g.step(r, .66, .78), g.step(r, .98, .86)), g.step(wash, .40, .58))
        else: q = g.n('TexVoronoi', {'Vector': P, 'Scale': 13.}, distance='MINKOWSKI'); g.put(q.inputs['Exponent'], .62); d = q.outputs['Distance']; p = add(mul(g.step(d, .34, .42), g.step(d, .62, .52)), g.step(d, .20, .12)); p = g.math('MINIMUM', p, 1)
        c = g.mix(c, T, mul(p, k)); s = g.mix(s, mid(S, T, .30), mul(p, k * .8))
        # tailoring: a line of thread beside every gold edge, then a row of small embroidered lozenges
        t = at('trim')['Fac']; gold = lin('f6c25c' if name not in ('team',) else 'ffffff'); line = mul(g.step(t, .012, .015), g.step(t, .021, .018)); q = g.n('TexVoronoi', {'Vector': P, 'Scale': 46.}, distance='MANHATTAN').outputs['Distance']; row = mul(mul(g.step(t, .024, .028), g.step(t, .046, .040)), g.step(q, .52, .40)); tr = g.math('MAXIMUM', line, mul(row, .85)) if name != 'cope' else 0.; c = g.mix(c, gold, mul(tr, .85)); s = g.mix(s, lin('8a4a28') if name != 'team' else lin('8c8c8c'), mul(tr, .8))
        if K == 'sail': r = mul(g.step(g.noise(3.1, 4, P), .50, .62), .7); c = g.mix(c, lin('b98a62'), r)
        crest = None
        for (mt, fc, cx, cz, sz) in CREST[cls]:
            if mt != name: continue
            im = bpy.data.images.load(__import__('os').path.abspath('hero/crest_%s.png' % cls), check_existing=True); im.colorspace_settings.name = 'Non-Color'; q = g.n('CombineXYZ', {0: add(mul(g.math('SUBTRACT', pz.outputs[0], cx), -fc / sz), .5), 1: add(mul(g.math('SUBTRACT', pz.outputs[2], cz), 1 / sz), .5), 2: 0.}).outputs[0]; m = mul(g.n('SeparateColor', {0: g.n('TexImage', {0: q}, image=im, extension='CLIP').outputs[0]}).outputs[0], g.step(mul(N.outputs[1], fc), .05, .25)); m = mul(m, g.step(br, .26, .40)); crest = m if crest is None else g.math('MAXIMUM', crest, m)
        if crest is not None: g.crest = crest; c = g.mix(c, g.mix(lin('c07a2c'), lin('ffd88a'), g.step(v, .45, .85)), crest); s = g.mix(s, lin('6a3420'), crest)
        c = g.mix(c, lum(mid(L, (1, .93, .8, 1), .35), 1.15), mul(edge, .7)); foot = g.step(pz.outputs[2], .05, .95); c = g.mix(g.mix(c, mid(S, lin('120c26') if name != 'team' else lin('202020'), .6), .74), c, add(mul(foot, .80), mul(br, .34)))
        dirt = mul(g.step(g.noise(6, 4, P), .50, .66), g.step(pz.outputs[2], .55, .10)); c = g.mix(c, lin('4a3a34') if name != 'team' else lin('6a6a6a'), mul(dirt, .6))
    elif K == 'hide': # a serpent: plated belly in front, scales everywhere else
        q = g.n('TexVoronoi', {'Vector': P, 'Scale': 15.}, feature='SMOOTH_F1').outputs['Distance']; ed = g.n('TexVoronoi', {'Vector': P, 'Scale': 15.}, feature='DISTANCE_TO_EDGE').outputs['Distance']; q2 = g.n('TexVoronoi', {'Vector': P, 'Scale': 15.}); r = g.n('SeparateColor', {0: q2.outputs['Color']}).outputs[0]
        v = add(add(mul(g.math('SUBTRACT', .75, q), .55), mul(r, .30)), add(mul(up, .14), mul(wash, .22))); hot = lin('8ff0d0'); c = g.ramp(v, [(.34, S), (.50, mid(L, S, .45)), (.64, L), (.86, mid(L, hot, .55))], 'EASE'); s = g.ramp(v, [(.35, lum(S, .5)), (.62, S), (.9, mid(S, L, .3))], 'EASE'); c = g.mix(c, lum(S, .5), mul(g.step(ed, .055, .02), .85))
        bel = g.step(add(mul(N.outputs[1], -1.), mul(g.math('SUBTRACT', br, .5), .25)), .42, .58); ln = g.math('FRACT', add(mul(pz.outputs[2], 5.2), mul(g.math('ABSOLUTE', pz.outputs[0]), -1.1))); bc = g.ramp(add(ln, mul(g.math('SUBTRACT', br, .5), .3)), [(.05, lin('5a4a4e')), (.20, lin('b89a7c')), (.60, lin('ead8b0')), (.96, lin('fff2d0'))], 'EASE'); bs = g.ramp(ln, [(.1, lin('241a30')), (.6, lin('5a4860')), (.95, lin('7a647a'))], 'EASE'); c = g.mix(c, bc, bel); s = g.mix(s, bs, bel)
    elif K == 'gum': c = g.ramp(add(mul(br, .6), mul(up, .3)), [(.2, S), (.45, L), (.7, lum(mid(L, (1, .8, .8, 1), .4), 1.1))], 'EASE'); s = g.mix(S, lum(S, .5), g.step(br, .5, .6))
    elif K == 'metal':
        d = add(add(mul(up, .34), .46), add(mul(g.math('SUBTRACT', br, .5), .55), mul(g.math('SUBTRACT', wash, .5), .5))); hot = lin('fff2c4' if name == 'gold' else 'f4fbff'); warm = lin('c8641e') if name == 'gold' else lin('54648c')
        c = g.ramp(d, [(.18, lum(S, .8)), (.34, mid(S, warm, .7)), (.50, L), (.66, mid(L, hot, .35)), (.80, hot)], 'EASE'); s = g.ramp(d, [(.2, lum(S, .4)), (.5, S), (.8, mid(S, L, .35))], 'EASE')
        scr = mul(g.step(g.noise(60, 2, P, (1, .06, .5)), .62, .70), .7); c = g.mix(c, hot, mul(scr, .5)); c = g.mix(c, mid(S, lin('2a1a20'), .5), mul(g.step(g.noise(9, 5, P), .56, .68), .55 if name != 'steel' else .3)); c = g.mix(c, hot, edge)
        if name == 'iron': q = g.n('TexVoronoi', {'Vector': P, 'Scale': 34.}, feature='SMOOTH_F1').outputs['Distance']; c = g.mix(c, lum(S, .9), mul(g.step(q, .42, .62), .55))
    elif K in ('leather', 'wood', 'bone'):
        q = g.n('TexVoronoi', {'Vector': P, 'Scale': 70.}, feature='DISTANCE_TO_EDGE').outputs['Distance']; grain = g.noise(26, 4, P, (1, 1, .10) if K != 'leather' else (1, 1, 1)); v = add(add(mul(grain, .5), mul(wash, .5)), mul(up, .2)); tan = lin('c98a54') if name == 'leather' else lin('7d7690') if name == 'black' else lum(mid(L, (1, 1, 1, 1), .4), 1.1)
        c = g.ramp(v, [(.28, mid(L, S, .7)), (.48, L), (.72, lum(mid(L, tan, .35), 1.15))], 'EASE'); s = g.ramp(v, [(.3, lum(S, .6)), (.7, mid(S, L, .15))], 'EASE')
        if K == 'leather': c = g.mix(c, mid(L, S, .8), mul(g.step(q, .06, .02), .45))
        if K == 'bone': c = g.mix(c, S, mul(g.step(pz.outputs[2], 99, 98), 0)); c = g.mix(c, mid(L, S, .55), mul(g.step(grain, .56, .64), .55))
        c = g.mix(c, tan, mul(edge, g.step(br, .35, .5))); c = g.mix(c, tan, mul(mul(g.step(g.noise(48, 2, P, (1, .10, 1)), .64, .70), .5), .7))
    elif K in ('hair', 'fur'):
        x, y = su.outputs[0], su.outputs[1]; st = g.noise(1, 3, g.n('CombineXYZ', {0: mul(x, 13), 1: mul(y, 1.1), 2: mul(tone, 40)}).outputs[0], rough=.65); fine = g.noise(1, 2, g.n('CombineXYZ', {0: mul(x, 42), 1: mul(y, 2.2), 2: mul(tone, 90)}).outputs[0])
        v = add(add(mul(st, .80), mul(fine, .30)), add(mul(tone, .22), mul(up, .14))); deep = mid(L, S, .85); hi = lum(mid(L, (1, 1, 1, 1), .30), 1.12)
        c = g.ramp(g.math('SUBTRACT', v, .20), [(.26, deep), (.40, mid(L, S, .30)), (.54, L), (.74, hi)], 'EASE'); s = g.ramp(g.math('SUBTRACT', v, .20), [(.28, lum(S, .5)), (.5, S), (.75, mid(S, L, .30))], 'EASE')
        root = g.step(y, .0, .34); c = g.mix(mid(S, L, .25), c, add(mul(root, .72), .28)); c = g.mix(c, hi, mul(g.step(y, .80, 1.), .4)); s = g.mix(lum(S, .6), s, add(mul(root, .7), .3)); c = g.mix(c, hi, mul(edge, .5))
    elif K == 'skin': c = g.mix(L, mid(L, S, .30), g.step(wash, .50, .70)); c = g.mix(c, lum(mid(L, (1, .9, .78, 1), .35), 1.1), mul(g.step(up, .3, .9), .35)); s = g.mix(S, lum(S, .75), g.step(br, .5, .65))
    else: # the face, drawn
        im = bpy.data.images.load('//hero/face_%s.png' % cls if bpy.data.filepath else __import__('os').path.abspath('hero/face_%s.png' % cls), check_existing=True); im.alpha_mode = 'STRAIGHT'; fl = g.n('CombineXYZ', {0: su.outputs[0], 1: g.math('SUBTRACT', 1., su.outputs[1]), 2: 0.}).outputs[0]; t = g.n('TexImage', {0: fl}, image=im, extension='EXTEND'); a = mul(t.outputs[1], g.step(up, 9, 8) if 0 else g.step(N.outputs[1], .25, .0)); c = g.mix(L, t.outputs[0], a); s = g.mix(S, g.mix(t.outputs[0], lin('8a6aa0'), 1, 'MULTIPLY'), a)
    soft = K in ('skin', 'face'); red = mid(S, lin('7a1c24'), .45) if soft else ink
    c = g.mix(red, c, add(mul(hole, .62 if soft else .86), .38 if soft else .14)); s = g.mix(lum(S, .5) if soft else lum(S, .25), s, add(mul(hole, .7), .3)); return g, c, s, hole, K
def mats(cls, mode, crew='2f86ff'):
    """mode: view (lit, to look at) or bake (PAINT, SHADE, MASK left for bake.py)."""
    seen = {}
    def make(n):
        if n in seen: return seen[n]
        if n in GLOW: seen[n] = glowing('g_' + n, GLOW[n][0], 1.6, core='f4ffff'); return seen[n]
        g, c, s, hole, K = paint(n, cls, crew); team = n in TEAM
        if mode == 'view':
            if team: C = lin(crew); C = g.mix(C, (1, 1, 1, 1), getattr(g, 'crest', 0.)); D = lin({'2f86ff': '10225e'}.get(crew, '5a0a26')); c = g.mix(c, C, 1, 'MULTIPLY'); c = g.mix(c, c, 1); s = g.mix(g.n('MixRGB', {0: 1., 1: s, 2: (4.2, 4.2, 4.2, 1)}, blend_type='MULTIPLY').outputs[0], D, 1, 'MULTIPLY')
            light(g, c, s, hole, K)
        else:
            for nm, col in (('PAINT', c), ('SHADE', s), ('MASK', {'metal': (1, 0, 0, 1), 'hair': (0, 0, .5, 1), 'face': (0, 0, 1, 1), 'skin': (0, 0, 1, 1)}.get(K, g.n('CombineXYZ', {0: 0., 1: g.math('SUBTRACT', 1., getattr(g, 'crest', 0.)) if team else 0., 2: 0.}).outputs[0]))): e = g.n('Emission', {0: col, 1: 1.}); e.name = nm
            g.put(g.out.inputs[0], g.t.nodes['PAINT'])
        seen[n] = g.m; return g.m
    return make
def light(g, B, S, ao, K, level=1.):
    """The same light the game uses (LtHero in LtNight.ush): ink-dark shade shapes, a warm key, a hot rim from the low sun."""
    face, metal, hair = K in ('face', 'skin'), K == 'metal', K == 'hair'
    if not isinstance(K, str): face, metal, hair = K
    f_ = lambda a, b: g.n('MapRange', {0: face, 3: b, 4: a}).outputs[0] if not isinstance(face, bool) else (a if face else b)
    geo = g.n('NewGeometry'); N = geo.outputs['Normal']; pos = geo.outputs['Position']; dot = lambda v: g.n('VectorMath', {0: N, 1: tuple(v)}, operation='DOT_PRODUCT').outputs['Value']; mul = lambda a, b: g.math('MULTIPLY', a, b); add = lambda a, b: g.math('ADD', a, b)
    br = g.noise(7, 3, pos, (1, 1, .5)); d = add(mul(dot(KEY), .5), .5); d = add(d, mul(g.math('SUBTRACT', ao, 1), f_(.05, .20))); d = add(d, mul(g.math('SUBTRACT', br, .5), f_(.03, .14))); x = lambda c, k, o: g.n('MixRGB', {0: 1., 1: g.n('MixRGB', {0: 1., 1: c, 2: (k, k, k, 1)}, blend_type='MULTIPLY').outputs[0], 2: o}, blend_type='ADD').outputs[0]
    I = g.mix(x(S, .34, tuple(v * .66 for v in lin('07060f')[:3]) + (1,)), S, f_(1., 0.)); Lg = g.mix(x(B, 1.22, (.02, .02, .02, 1)), B, f_(1., 0.)); c = g.mix(S, B, g.step(d, f_(.36, .50), f_(.42, .57))); c = g.mix(I, c, g.step(d, .24, .32)); c = g.mix(c, Lg, g.step(d, .80, .90)); wash = g.noise(1.7, 2, pos); c = g.mix(c, S, mul(g.step(wash, .50, .70), f_(0., .18)))
    if metal is not False or hair is not False:
        h = g.n('VectorMath', {0: g.n('VectorMath', {0: geo.outputs['Incoming'], 1: tuple(KEY)}, operation='ADD').outputs[0]}, operation='NORMALIZE').outputs[0]; sp = g.n('VectorMath', {0: N, 1: h}, operation='DOT_PRODUCT').outputs['Value']
        if metal is not False: c = g.mix(c, lin('fff2d0'), mul(g.step(sp, .955, .975), .85 if metal is True else mul(metal, .85)))
        if hair is not False: c = g.mix(c, Lg, mul(g.step(sp, .90, .93), .6 if hair is True else mul(hair, .6)))
    f = g.n('LayerWeight', {0: .5}).outputs['Facing']; rim = mul(mul(g.step(f, .52, .64), g.step(dot(SUN), .10, .34)), g.step(ao, .3, .7)); cold = mul(g.step(f, .60, .74), g.step(dot(Vector((.8, -.1, .2)).normalized()), .25, .5))
    e = g.n('Emission', {0: c, 1: level}); r = g.n('Emission', {0: g.mix(lin('ff9a4c'), B, .25), 1: mul(rim, f_(.5, 1.5))}); q = g.n('Emission', {0: lin('2ec8d8'), 1: mul(cold, f_(.1, .34))}); g.put(g.out.inputs[0], g.n('AddShader', {0: g.n('AddShader', {0: e, 1: r}), 1: q})); return g.m
