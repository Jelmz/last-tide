"""card.py who out.png [size] [samples] -- a fighter's portrait, from the finished model, in the same night as the skill pictures."""
import sys; sys.path.insert(0, '.'); from posed import *
from PIL import Image
from scipy.ndimage import gaussian_filter
#        pose, frame, turn, centre (x, z), width, back light, back dark, cloth, rim
CARD = dict(mill=('idle', 8, .55, (.02, 2.34), 1.28, 'd0501c', '1a0610', 'c23a1e'), lamp=('idle', 8, -.42, (-.02, 2.36), 1.34, '6a48c8', '0b0626', '3a7ae0'), sea=('idle', 8, -.50, (.0, 2.36), 1.28, '1fa69a', '03121e', '1f8f8a'), fossil=('idle', 8, -.36, (.0, 2.42), 1.36, '8a4ac0', '10061e', '9a2a5a'))
def back(size, light, dark, seed): # broad strokes turning round the head, brightest behind it
    r = np.random.default_rng(seed); y, x = np.mgrid[0:size, 0:size] / size * 2 - 1; y = y + .10; rad = np.hypot(x, y); ang = np.arctan2(y, x); n = 0
    for k in range(5): f = 3 + k * 4; n = n + np.sin(ang * int(r.integers(1, 5)) + rad * f + r.uniform(0, 6)) * np.sin(rad * f * 1.7 + ang * int(r.integers(1, 4)) + r.uniform(0, 6)) / (1 + k * .5)
    n = n / 2; g = np.clip(1.10 - rad * 1.05 + n * .20, 0, 1) ** 1.6; g = np.floor(g * 7) / 7 * .55 + g * .45; a, b = np.array(lin(dark)[:3]), np.array(lin(light)[:3]); return a + (b - a) * g[..., None]
if __name__ == '__main__':
    A = sys.argv[1:] + [None] * 3; cls = A[0]; size = int(A[2] or 512); p, f, yaw, at, w, li, dk, cloth_ = CARD[cls]; wipe(); o = stand(cls, p, f, (0, 0, 0), yaw, cloth_, line=.008); co = np.array([o.matrix_world @ v.co for v in o.data.vertices]); print('TOP', co[:, 2].max().round(2)); sc = bpy.context.scene; tmp = os.path.abspath('out/card_%s.png' % cls); sc.render.film_transparent = True; camera((at[0], 0, at[1]), (0, -1, .10), w, size * 2, size * 2, tmp, int(A[3] or 12))
    im = np.asarray(Image.open(tmp).convert('RGBA'), float) / 255; un = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); sr = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); al = im[..., 3:]; bg = back(size * 2, li, dk, 3 + len(cls)); c = un(im[..., :3]); blur = lambda q, s: np.stack([gaussian_filter(q[..., i], s) for i in range(q.shape[2])], 2)
    halo = blur(al, size * .06); bg = bg * (1 + halo * .5); y = np.linspace(0, 1, size * 2)[:, None, None]; c = c * (1 - .55 * np.clip((y - .62) / .38, 0, 1) ** 1.3); q = bg * (1 - al) + c * al; hot = np.maximum(q - .80, 0); q = q + blur(hot, size * .02) * .7 + blur(hot, size * .06) * .4
    yy, xx = np.mgrid[0:size * 2, 0:size * 2] / size - 1; q = q * (1 - .42 * np.clip(np.hypot(xx, yy) - .55, 0, 1))[..., None]; Image.fromarray((np.clip(sr(q), 0, 1) * 255 + .5).astype('u1')).resize((size, size), Image.LANCZOS).save(A[1])
