"""Finds the settings of Unreal's own film curve that come closest to the approved picture's colours."""
import numpy as np, sys
from scipy.optimize import minimize
M = np.array([[.6131324224, .3395380158, .0474166960], [.0701243808, .9163940113, .0134515240], [.0205876575, .1095745716, .8697854040]]); Mi = np.linalg.inv(M); Y = np.array([.2722287168, .6740817658, .0536895174])
AP1_0 = np.array([[.6954522414, .1406786965, .1638690622], [.0447945634, .8596711185, .0955343182], [-.0055258826, .0040252103, 1.0015006723]]); AP0_1 = np.linalg.inv(AP1_0)
def film(c, slope, toe, sh, bc, wc):
    ap0 = c @ AP1_0.T; mx = ap0.max(-1); mn = ap0.min(-1); sat = (np.maximum(mx, 1e-10) - np.maximum(mn, 1e-10)) / np.maximum(mx, 1e-2); r, g, b = ap0[..., 0], ap0[..., 1], ap0[..., 2]
    ch = np.sqrt(np.maximum(b * (b - g) + g * (g - r) + r * (r - b), 0)); yc = (r + g + b + 1.75 * ch) / 3; x = (sat - .4) / .2; t = np.maximum(1 - abs(x / 2), 0); s = (1 + np.sign(x) * (1 - t * t)) / 2; gg = .05 * s; gm = .08; glow = np.where(yc <= 2 / 3 * gm, gg, np.where(yc >= 2 * gm, 0, gg * (gm / np.maximum(yc, 1e-9) - .5))); ap0 = ap0 * (1 + glow)[..., None]
    r, g, b = ap0[..., 0], ap0[..., 1], ap0[..., 2]; hue = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)); hue = np.where((r == g) & (g == b), 0, hue); hw = np.clip(1 - abs(2 * hue / 135), 0, 1); hw = (hw * hw * (3 - 2 * hw)) ** 2; ap0 = ap0.copy(); ap0[..., 0] = r + hw * sat * (.03 - r) * (1 - .82)
    w = np.maximum(ap0 @ AP0_1.T, 0); l = (w @ Y)[..., None]; w = l + (w - l) * .96
    ts = 1 + bc - toe; ss = 1 + wc - sh; im = om = .18
    if toe > .8: tm = (1 - toe - om) / slope + np.log10(im)
    else: bt = (om + bc) / ts - 1; tm = np.log10(im) - .5 * np.log((1 + bt) / (1 - bt)) * (ts / slope)
    st = (1 - toe) / slope - tm; sm = sh / slope - st; L = np.log10(np.maximum(w, 1e-10)); S = slope * (L + st)
    T = -bc + 2 * ts / (1 + np.exp(np.clip(-2 * slope / ts * (L - tm), -60, 60))); H = 1 + wc - 2 * ss / (1 + np.exp(np.clip(2 * slope / ss * (L - sm), -60, 60))); T = np.where(L < tm, T, S); H = np.where(L > sm, H, S); t = np.clip((L - tm) / (sm - tm), 0, 1); t = 1 - t if sm < tm else t; t = (3 - 2 * t) * t * t; o = T + (H - T) * t; l = (o @ Y)[..., None]; return np.maximum(l + (o - l) * .93, 0)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
def ue(c, p):
    ev, slope, toe, sh, wc, sat, con, gam, amt = p; a = c * 2 ** ev @ M.T; l = (a @ Y)[..., None]; a = np.maximum(l + (a - l) * sat, 0); a = (a / .18) ** con * .18; a = a ** (1 / gam); o = film(a, slope, toe, sh, 0, wc); o = a + (o - a) * amt; return srgb(np.clip(o @ Mi.T, 0, 1))
def want(c):
    x = c * .80; a = np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2); l = (a @ [.3, .59, .11])[..., None]; return np.clip(l + (a - l) * 1.12, 0, 1)
if __name__ == '__main__':
    r = np.random.default_rng(1); h = r.random((6000, 3)); v = 10 ** r.uniform(-3, .9, (6000, 1)); s = r.random((6000, 1)) ** 1.2; c = v * (1 - s + s * h / h.max(1, keepdims=True)); tg = want(c)
    lo = np.array([-2, .4, 0, 0, 0, .6, .6, .7, .5]); hi = np.array([2, 1.4, .95, .6, .2, 1.7, 1.7, 1.4, 1.]); f = lambda p: float(np.mean((ue(c, np.clip(p, lo, hi)) - tg) ** 2)) + 1e-3 * float(np.sum(np.maximum(0, lo - p) + np.maximum(0, p - hi))); best = None
    for p0 in ([0, .88, .55, .26, .04, 1, 1, 1, 1], [.4, .8, .3, .24, .02, 1.14, 1.1, 1, .65], [.3, .7, .4, .3, .05, 1.2, 1.2, 1., .9]):
        q = minimize(f, p0, method='Nelder-Mead', options=dict(maxiter=1500, maxfev=1500, xatol=1e-3, fatol=1e-8, adaptive=True)); print(round(q.fun ** .5, 4), np.clip(q.x, lo, hi).round(3).tolist(), flush=True)
        if best is None or q.fun < best.fun: best = q
    p = np.clip(best.x, lo, hi); e = abs(ue(c, p) - tg); print('mean error', e.mean().round(4), '95%', np.percentile(e, 95).round(3)); g = np.array([[x] * 3 for x in (.01, .03, .1, .3, 1, 3)]); print('grey want', want(g)[:, 0].round(3), 'unreal', ue(g, p)[:, 0].round(3))
