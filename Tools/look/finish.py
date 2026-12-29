import sys, numpy as np, bpy
from PIL import Image
im = bpy.data.images.load(sys.argv[1]); w, h = im.size; a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3].copy(); K = float(sys.argv[3]) if len(sys.argv) > 3 else 1.
from scipy.ndimage import gaussian_filter as gf
a = np.clip(a * K, 0, 60); br = np.clip(a - 1.0, 0, 6); s = h / 1080
for r, k in ((4, .20), (14, .16), (46, .14)): a += k * np.stack([gf(br[..., i], r * s) for i in range(3)], -1)
f = lambda x: (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); a = np.clip(f(a * .80), 0, 1); a = a ** (1 / 2.2); l = a @ np.array([.3, .59, .11]); a = np.clip(l[..., None] + (a - l[..., None]) * 1.12, 0, 1)
y, x = np.mgrid[0:h, 0:w]; v = np.hypot((x / w - .5) * 1.15, (y / h - .5)) * 1.55; a *= (1 - .42 * np.clip(v - .42, 0, 1) ** 1.4)[..., None]; Image.fromarray((a * 255 + .5).astype(np.uint8)).save(sys.argv[2])
