"""The icon of the .exe and the picture Windows shows while the game starts, made from the menu's own art. Needs nothing but Python.
python Tools/package/art.py PROJECT [SCREENSHOT_OF_THE_MENU]      writes Build/Windows/Application.ico, Content/Splash/Splash.bmp"""
import os, struct, sys, zlib
ROOT = sys.argv[1] if len(sys.argv) > 1 else 'C:/Lasttideunreal/LastTide'; SHOT = sys.argv[2] if len(sys.argv) > 2 else ROOT + '/Saved/Film/p1_01_main.png'

def read(path): # (width, height, rows of bytes, four a pixel)
    d = open(path, 'rb').read(); at = 8; z = b''
    while at < len(d):
        n, k = struct.unpack('>I4s', d[at:at + 8]); b = d[at + 8:at + 8 + n]; at += 12 + n
        if k == b'IHDR': w, h, bit, kind, _, _, lace = struct.unpack('>IIBBBBB', b); assert bit == 8 and not lace and kind in (2, 6), path
        elif k == b'IDAT': z += b
    raw = zlib.decompress(z); s = 4 if kind == 6 else 3; line = w * s; old = bytearray(line); rows = []
    for y in range(h):
        f = raw[y * (line + 1)]; r = bytearray(raw[y * (line + 1) + 1:(y + 1) * (line + 1)])
        if f == 1:
            for i in range(s, line): r[i] = (r[i] + r[i - s]) & 255
        elif f == 2:
            for i in range(line): r[i] = (r[i] + old[i]) & 255
        elif f == 3:
            for i in range(line): r[i] = (r[i] + ((r[i - s] if i >= s else 0) + old[i]) // 2) & 255
        elif f == 4:
            for i in range(line):
                a = r[i - s] if i >= s else 0; b = old[i]; c = old[i - s] if i >= s else 0; p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                r[i] = (r[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        old = r; rows.append(bytes(r) if s == 4 else b''.join(bytes(r[i:i + 3]) + b'\xff' for i in range(0, line, 3)))
    return w, h, rows
def cut(im, x0, y0, x1, y1, W, H): # that part of it at another size, as lists of (r, g, b, a) from 0 to 1, colour times cover
    w, h, rows = im; out = []
    for Y in range(H):
        ya, yb = y0 + (y1 - y0) * Y / H, y0 + (y1 - y0) * (Y + 1) / H; ys = [(y, min(yb, y + 1) - max(ya, y)) for y in range(int(ya), min(h, int(yb - 1e-9) + 1)) if y >= 0]; line = []
        for X in range(W):
            xa, xb = x0 + (x1 - x0) * X / W, x0 + (x1 - x0) * (X + 1) / W; r = g = b = a = n = 0.
            for y, v in ys:
                q = rows[y]
                for x in range(max(0, int(xa)), min(w, int(xb - 1e-9) + 1)): k = v * (min(xb, x + 1) - max(xa, x)); c = q[x * 4 + 3] / 255 * k; r += q[x * 4] / 255 * c; g += q[x * 4 + 1] / 255 * c; b += q[x * 4 + 2] / 255 * c; a += c; n += k
            line.append((r / n, g / n, b / n, a / n) if n else (0, 0, 0, 0))
        out.append(line)
    return out
def over(top, under, k=1): return tuple(top[i] * k + under[i] * (1 - top[3] * k) for i in range(4))
def mix(a, b, k): k = min(1, max(0, k)); return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))

menu = ROOT + '/Import/night/menu/'; dry, wet, foam = read(menu + 'logo.png'), read(menu + 'logo_wet.png'), read(menu + 'logo_foam.png')
# ---- The icon: the T of the name against the low sun, up to its waist in the tide ----
BOX = (140, 336, 372, 648)
def alone(im, tone): # only the T: the next letter leans into it, so what is right of this line goes, and the T gets an edge of its own back
    w, h, rows = im; edge = ((336, 362), (396, 362), (418, 350), (424, 332), (556, 332), (562, 353), (648, 353)); out = [bytearray(r) for r in rows]; core = set()
    for y in range(BOX[1] - 4, BOX[3] + 4):
        a, b = next(((p, q) for p, q in zip(edge, edge[1:]) if p[0] <= y <= q[0]), (edge[0], edge[0]) if y < 336 else (edge[-1], edge[-1])); x1 = a[1] + (b[1] - a[1]) * (y - a[0]) / max(1, b[0] - a[0])
        for x in range(BOX[0] - 4, BOX[2] + 8):
            i = x * 4; c = out[y][i:i + 4]
            if x > x1: out[y][i:i + 4] = b'\0\0\0\0'
            elif c[3] > 200 and max(c[:3]) > 70: core.add((x, y))
    ring = [q for q in core if any((q[0] + i, q[1] + j) not in core for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]; near = {}
    for x, y in ring:
        for j in range(-8, 9):
            for i in range(-8, 9):
                q = (x + i, y + j); d = i * i + j * j
                if d <= 64 and q not in core and d < near.get(q, 99): near[q] = d
    for (x, y), d in near.items():
        k = min(1, max(0, 7.5 - d ** .5)); i = x * 4
        if y < h and out[y][i + 3] < 255 * k: out[y][i:i + 4] = bytes(tone + (round(255 * k),))
    return w, h, out
dry, wet = alone(dry, (2, 0, 8)), alone(wet, (2, 0, 8)); full = read(menu + 'logo.png'), read(menu + 'logo_wet.png')
def icon(Z):
    import math
    n = 4; pad = .04 if Z > 40 else 0; tall = .88 if Z > 40 else .98; H = max(1, round(Z * tall)); W = max(1, round(H * (BOX[2] - BOX[0]) / (BOX[3] - BOX[1]))); at = ((Z - W) // 2, (Z - H) // 2)
    gold, blue, white = (cut(q, *BOX, W, H) for q in (dry, wet, foam)); out = []
    white = [[tuple(c * (1 if (x + .5) / W < .72 else 0) for c in p) for x, p in enumerate(r)] for r in white] # the next letter's foam
    for y in range(Z):
        line = []
        for x in range(Z):
            c = [0, 0, 0]; cover = 0
            for j in range(n):
                for i in range(n):
                    u, v = (x + (i + .5) / n) / Z, (y + (j + .5) / n) / Z; r = .2; dx, dy = max(0, abs(u - .5) - (.5 - pad - r)), max(0, abs(v - .5) - (.5 - pad - r)); d = math.hypot(dx, dy)
                    if d > r: continue
                    line_ = .60 + .012 * math.sin(u * 17); q = mix((.045, .035, .12), (.62, .16, .13), v / line_ * 1.1) if v < line_ else mix((.02, .30, .38), (.01, .05, .13), (v - line_) / .34); s = math.hypot(u - .5, v - .47)
                    if v < line_ and s < .335: q = mix((1, .86, .52), (.98, .52, .20), (v - .14) / .5)
                    if abs(v - line_) < .012: q = (.86, 1, .97)
                    if d > r - .035: q = mix(q, (.95, .74, .36), .85)
                    c = [c[k] + q[k] for k in range(3)]; cover += 1
            t = n * n; p = (c[0] / t, c[1] / t, c[2] / t, cover / t); X, Y = x - at[0], y - at[1]
            if 0 <= X < W and 0 <= Y < H:
                deep = (Y + .5) / H > .56 + .02 * math.sin((X + .5) / W * 7); p = over((blue if deep else gold)[Y][X], p)
                if abs((Y + .5) / H - .56 - .02 * math.sin((X + .5) / W * 7)) < max(.014, .5 / H): p = over(white[Y][X], p)
            line.append(p)
        out.append(line)
    return out
def px(p): a = p[3]; return tuple(min(255, max(0, round(p[i] / a * 255))) if a > 0 else 0 for i in range(3)) + (min(255, round(a * 255)),)
def png(im): z = b''.join(b'\0' + b''.join(bytes(px(p)) for p in r) for r in im); f = lambda k, b: struct.pack('>I', len(b)) + k + b + struct.pack('>I', zlib.crc32(k + b)); return b'\x89PNG\r\n\x1a\n' + f(b'IHDR', struct.pack('>IIBBBBB', len(im[0]), len(im), 8, 6, 0, 0, 0)) + f(b'IDAT', zlib.compress(z, 9)) + f(b'IEND', b'')
def dib(im): Z = len(im); q = [[px(p) for p in r] for r in im]; mask = ((Z + 31) // 32) * 4; return struct.pack('<IiiHHIIiiII', 40, Z, Z * 2, 1, 32, 0, Z * Z * 4 + mask * Z, 0, 0, 0, 0) + b''.join(bytes((c[2], c[1], c[0], c[3])) for r in reversed(q) for c in r) + b'\0' * mask * Z
sizes = (16, 24, 32, 48, 64, 128, 256); parts = [png(icon(Z)) if Z == 256 else dib(icon(Z)) for Z in sizes]; at = 6 + 16 * len(sizes); head = struct.pack('<HHH', 0, 1, len(sizes))
for Z, p in zip(sizes, parts): head += struct.pack('<BBBBHHII', Z % 256, Z % 256, 0, 0, 1, 32, len(p), at); at += len(p)
os.makedirs(ROOT + '/Build/Windows', exist_ok=True); open(ROOT + '/Build/Windows/Application.ico', 'wb').write(head + b''.join(parts)); print('icon', len(head) + sum(map(len, parts)))
# ---- The start-up picture: the shore at dusk with the name on it ----
if os.path.exists(SHOT):
    shot = read(SHOT); k = shot[0] / 1920; W, H = 760, 428; back = cut(shot, 500 * k, 135 * k, 1262 * k, 564 * k, W, H); lw, lh = 250, 189; name = cut(full[0], 0, 0, 980, 740, lw, lh); sea = cut(full[1], 0, 0, 980, 740, lw, lh); X0, Y0 = 18, 222; body = b''
    rows = []
    for y in range(H):
        r = []
        for x in range(W):
            p = back[y][x]; d = max(0, 1 - ((x - 130) / 260) ** 2 - ((y - 330) / 210) ** 2) * .55; p = (p[0] * (1 - d), p[1] * (1 - d), p[2] * (1 - d), 1)
            if X0 <= x < X0 + lw and Y0 <= y < Y0 + lh: p = over((sea if y - Y0 > lh * .74 else name)[y - Y0][x - X0], p)
            if min(x, y, W - 1 - x, H - 1 - y) < 2: p = (.80, .62, .32, 1)
            r.append(px(p))
        rows.append(r)
    line = (W * 3 + 3) & ~3; body = b''.join(b''.join(bytes((c[2], c[1], c[0])) for c in r).ljust(line, b'\0') for r in reversed(rows)); os.makedirs(ROOT + '/Content/Splash', exist_ok=True)
    open(ROOT + '/Content/Splash/Splash.bmp', 'wb').write(struct.pack('<2sIHHI', b'BM', 54 + len(body), 0, 0, 54) + struct.pack('<IiiHHIIiiII', 40, W, H, 1, 24, 0, len(body), 2835, 2835, 0, 0) + body); print('start-up picture', W, H)
