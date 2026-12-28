# The mouse pointer: a drawn sail-blade. The tip is always at (34, 34) of 128. python cursor.py [preview.png]
import os, sys, math; from PIL import Image, ImageDraw, ImageFilter
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../ui/cursor'); Q = 8; N = 128 * Q
def pts(P): return [(x * Q, y * Q) for x, y in P]
INK = (20, 11, 40, 255); GOLD = (255, 194, 100, 255)
TIP, WING, NOTCH, TAIL = (34, 34), (109, 66), (75, 77), (64, 111)
def grown(im, r): return im.split()[3].filter(ImageFilter.MaxFilter(2 * r * Q // 2 + 1))
def finish(art):
    out = Image.new('RGBA', (N, N)); small = art.resize((512, 512), 1); a = small.split()[3].point(lambda v: 255 if v > 110 else 0)
    edge = a.filter(ImageFilter.MaxFilter(27)).filter(ImageFilter.GaussianBlur(1.5)); o = Image.new('RGBA', (512, 512)); o.paste(INK, (0, 0), edge); o.alpha_composite(small); return o.resize((128, 128), 1)
def arrow(lit, dark, ring=False):
    GEM = GOLD if lit[2] > 200 else (120, 16, 52, 255)
    im = Image.new('RGBA', (N, N)); d = ImageDraw.Draw(im)
    if ring: # a crescent and three ticks round the tip: you are locked on
        c, R = 34 * Q, 25 * Q
        for a in (100, 190, 280): d.arc((c - R, c - R, c + R, c + R), a, a + 62, (255, 246, 228, 255), 6 * Q)
    d.polygon(pts([TIP, WING, (86, 70), NOTCH]), lit); d.polygon(pts([TIP, NOTCH, (69, 87), TAIL]), dark)
    d.polygon(pts([(58, 47), WING, (86, 70), (80, 62)]), tuple(min(255, int(v * .86)) for v in lit[:3]) + (255,)) # shade under the wing
    d.line(pts([(47, 49), (72, 74)]), GEM, 4 * Q); d.polygon(pts([(76, 66), (87, 79), (76, 92), (65, 79)]), GEM); d.polygon(pts([(76, 72), (82, 79), (76, 86), (70, 79)]), (255, 245, 215, 255))
    return finish(im)
def beam():
    im = Image.new('RGBA', (N, N)); d = ImageDraw.Draw(im); c = (255, 243, 223, 255)
    d.rectangle((60 * Q, 34 * Q, 68 * Q, 94 * Q), c)
    for y, s in ((32, 1), (96, -1)): d.polygon(pts([(46, y - 4 * s), (64, y + 6 * s), (82, y - 4 * s), (76, y + 7 * s), (64, y + 14 * s), (52, y + 7 * s)]), GOLD)
    return finish(im)
L = {'arrow': arrow((255, 246, 228, 255), (150, 134, 214, 255)), 'enemy': arrow((255, 214, 84, 255), (226, 40, 78, 255)), 'locked': arrow((255, 214, 84, 255), (226, 40, 78, 255), True), 'text': beam()}
for k, v in L.items(): v.save(f'{O}/{k}.png')
if len(sys.argv) > 1:
    o = Image.new('RGB', (1000, 330), (92, 84, 118)); o.paste((214, 190, 170), (500, 0, 1000, 330)); x = 10
    for v in L.values(): b = v.resize((230, 230), 1); o.paste(b, (x, 0), b); [o.paste(v.resize((s, s), 1), (x + p, 245), v.resize((s, s), 1)) for s, p in ((40, 0), (56, 60), (80, 125))]; x += 245
    o.save(sys.argv[1])
