import numpy as np
from scipy.ndimage import gaussian_filter as gf
def grade(a, K=1.):
    h, w = a.shape[:2]; a = np.clip(a * K, 0, 60).astype('f4'); br = np.clip(a - 1., 0, 6); s = h / 1080
    for r, k in ((4, .20), (14, .16), (46, .14)): a = a + k * np.stack([gf(br[..., i], r * s) for i in range(3)], -1)
    x = a * .80; a = np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2); l = a @ np.array([.3, .59, .11]); a = np.clip(l[..., None] + (a - l[..., None]) * 1.12, 0, 1); y, x = np.mgrid[0:h, 0:w]; v = np.hypot((x / w - .5) * 1.15, (y / h - .5)) * 1.55; a = a * (1 - .42 * np.clip(v - .42, 0, 1) ** 1.4)[..., None]; return (a * 255 + .5).astype('u1')
