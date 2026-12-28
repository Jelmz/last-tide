# Every sound but the menu song, made from noise and resonances. python sounds.py OUT_DIR (needs ffmpeg)
import sys, os, subprocess, numpy as np
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); SR = 44100; R = np.random.default_rng(8)
T = lambda s: np.arange(int(s * SR)) / SR
def filt(x, lo, hi, res=0): # band-pass in the frequency domain; lo and hi may be lists swept over time
    if np.ndim(lo) == 0 and np.ndim(hi) == 0: F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(F / np.sqrt(1 + (f / hi) ** 6) * np.sqrt(1 / (1 + (lo / np.maximum(f, 1)) ** 6)), len(x))
    n = 2048; h = n // 4; w = np.hanning(n); y = np.zeros(len(x) + n); xp = np.pad(x, (0, n + h)); f = np.fft.rfftfreq(n, 1 / SR); k = len(x) / h
    for i in range(int(k)): u = i / k; l = np.interp(u, np.linspace(0, 1, np.size(lo)), np.atleast_1d(lo)); g = np.interp(u, np.linspace(0, 1, np.size(hi)), np.atleast_1d(hi)); s = xp[i * h:i * h + n] * w; y[i * h:i * h + n] += np.fft.irfft(np.fft.rfft(s) / np.sqrt(1 + (f / g) ** 6) * np.sqrt(1 / (1 + (l / np.maximum(f, 1)) ** 6)), n) * w / 1.5
    return y[:len(x)]
nz = lambda s: R.standard_normal(int(s * SR)); env = lambda t, a, d: np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)
def sweep(t, f0, f1, k=1.0): u = t / t[-1]; return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (u ** k)) / SR)
def ring(t, fs, d, det=.0): return sum(np.sin(2 * np.pi * f * (1 + det * R.normal()) * t + R.random() * 6) * np.exp(-t / (d * (400 / f) ** .5)) * a for f, a in fs)
def verb(x, s=.9, wet=.25, dark=2600): n = nz(s) * np.exp(-T(s) / (s / 5)); n = filt(n, 150, dark); y = np.fft.irfft(np.fft.rfft(x, len(x) + len(n)) * np.fft.rfft(n, len(x) + len(n)), len(x) + len(n)); y /= np.abs(y).max() + 1e-9; return np.pad(x, (0, len(n))) + y * wet * np.abs(x).max()
def put(name, x, gain=.8, q=4, loop=False):
    x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.4) / np.tanh(1.4) * gain
    if not loop: n = min(len(x) // 4, 900); x[-n:] *= np.linspace(1, 0, n)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libvorbis', '-q:a', str(q), f'{OUT}/{name}.ogg'], input=x.astype(np.float32).tobytes(), check=True)
def wet(s, n, f=(300, 1600)): # squelch: many little resonant pops
    x = np.zeros(int(s * SR)); 
    for _ in range(n): i = int(R.random() ** 1.6 * (s - .06) * SR); t = T(.05); g = R.uniform(*f); x[i:i + len(t)] += np.sin(2 * np.pi * g * t * (1 + 6 * t)) * np.exp(-t / .009) * R.uniform(.3, 1)
    return x
t = T(.55); x = filt(nz(.55), [500, 2600, 7000], [2200, 7000, 12000]) * env(t, .015, .12) * .8 + wet(.55, 60, (500, 2600)) * .9 + sweep(t, 700, 180, .5) * env(t, .004, .05) * .7; k = int(.08 * SR); x[k:] += (sweep(t, 150, 420, .6) * env(t, .01, .06) * 1.2)[:-k]; put('tele', verb(x, .35, .22, 3500)) # a hiss of steam, then a drop landing
t = T(.36); [put(f'swing_{i}', filt(nz(.36), [200, 500 + 200 * i, 150], [900, 3600 + 600 * i, 700]) * np.exp(-((t - .13) / .06) ** 2), .7) for i in range(3)]
t = T(.8); put('slice', verb(filt(nz(.8), [120, 350, 90], [600, 4200, 500]) * np.exp(-((t - .34) / .1) ** 2) + ring(t, [(730, .4), (1170, .3), (2210, .2)], .16) * (t > .34) * np.exp(-np.maximum(0, t - .34) * 9) * .4, .6, .3))
t = T(.7); put('boom', verb(sweep(t, 110, 32, .4) * env(t, .003, .16) * 1.6 + filt(nz(.7), 60, 900) * env(t, .002, .1) * 1.6 + filt(nz(.7), 900, 5000) * env(t, .002, .05) * .4, 1.0, .3, 1200))
t = T(.4); put('vault', filt(nz(.4), [150, 900], [800, 3500]) * env(t, .1, .08), .6)
for i in range(3): t = T(.32); put(f'hit_{i}', filt(nz(.32), 90, 900) * env(t, .001, .035) * 2.2 + sweep(t, 190 - 20 * i, 60, .3) * env(t, .001, .05) * 1.5 + wet(.32, 26) * .55 + filt(nz(.32), 2000, 7000) * env(t, .001, .012) * .7)
t = T(1.4); put('kill', verb(filt(nz(1.4), 60, 700) * env(t, .002, .09) * 2.5 + wet(1.4, 130, (160, 1100)) * .9 + sweep(t, 140, 30, .4) * env(t, .002, .25) * 1.4 + filt(nz(1.4), [600, 200], [1800, 500]) * env(t, .05, .25) * .5, 1.2, .3, 1500))
t = T(.75); put('tusk', verb(filt(nz(.75), [350, 1500, 450], [1800, 5200, 1300]) * env(t, .015, .13) * 1.2 + sweep(t, 210, 55, .5) * env(t, .008, .1) * .9 + wet(.75, 70, (350, 1500)) * .8, .6, .3, 2400)) # a hard jet
t = T(1.7); put('wave', verb(filt(nz(1.7), [90, 260, 500, 250], [500, 1900, 3600, 1200]) * env(t, .32, .4) * 1.3 + sweep(t, 75, 42) * env(t, .15, .4) * .8 + np.roll(wet(1.7, 150, (250, 1300)), int(.2 * SR)) * .55, .9, .3, 2200)) # a breaker rolling out
t = T(1.2); put('ammo', verb(sum(np.roll(sweep(T(1.2), 95 + 40 * j, 210 + 70 * j, .7) * env(T(1.2), .02, .07), int(j * .13 * SR)) for j in range(5)) * .8 + filt(nz(1.2), [100, 350, 120], [500, 1500, 500]) * env(t, .1, .3) + wet(1.2, 60, (150, 650)) * .8, .9, .35, 1700)) # a deep, bubbling gulp
t = T(.6); put('plop', verb(sweep(t, 160, 60, .5) * env(t, .004, .07) + filt(nz(.6), [300, 900, 300], [1500, 4000, 1200]) * env(t, .006, .1) * .8 + wet(.6, 55, (250, 1200)) * .8, .5, .25, 2400), .7)
t = T(1.1); w = filt(nz(1.1), [250, 700, 300], [1200, 3800, 1100]); put('spout', verb(w * env(t, .12, .32) * (1 + .5 * np.sin(2 * np.pi * 9 * t)), .6, .25)); t = T(1.6); w = filt(nz(1.6), [120, 400, 150], [700, 2600, 900]); put('storm', verb(w * env(t, .3, .45) * (1 + .4 * np.sin(2 * np.pi * 6 * t)) + sweep(t, 60, 110) * env(t, .3, .4) * .5, 1, .3))
t = T(2.2); g = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .1 * np.sin(2 * np.pi * 5.5 * t) + .3 * np.exp(-t * 2))) / SR) / (i + 1) for i, f in enumerate((52, 78, 105, 161, 213))); put('levi', verb(np.tanh(g * 2.5) * env(t, .15, .55) + filt(nz(2.2), 200, 1500) * env(t, .1, .4) * .7, 1.6, .5, 1300)); t = T(.4); put('bomb', filt(nz(.4), [200, 700], [900, 2600]) * env(t, .06, .1) + wet(.4, 30, (200, 700)) * .6)
t = T(1.3); put('geyser', verb(filt(nz(1.3), [60, 220, 120], [500, 4200, 900]) * env(t, .05, .38) * 1.4 + sweep(t, 70, 38) * env(t, .03, .3) + wet(1.3, 90, (200, 900)) * .4, .9, .3, 2200)); t = T(1.0); put('splash', verb(sweep(t, 120, 36, .4) * env(t, .003, .14) * 1.5 + filt(nz(1.), [200, 500, 300], [2500, 6000, 1500]) * env(t, .004, .2) * 1.3 + wet(1., 90, (250, 1300)) * .7, .8, .3, 2400))
t = T(.22); put('bite', ring(t, [(900, .5), (1700, .5), (2600, .3)], .012) + filt(nz(.22), 400, 3000) * env(t, .001, .02) + wet(.22, 12) * .5, .7)
t = T(.5); put('lamp', verb(ring(t, [(520, .6), (1290, .5), (2470, .3), (3350, .2)], .07) + filt(nz(.5), 80, 500) * env(t, .002, .04) * 2, .6, .3))
def crackle(s, n): x = np.zeros(int(s * SR)); [x.__setitem__(slice(i, i + 220), x[i:i + 220] + R.standard_normal(220) * np.exp(-np.arange(220) / R.uniform(12, 60)) * R.uniform(.3, 1)) for i in (R.random(n) ** 1.4 * (s - .02) * SR).astype(int)]; return x
for i in range(2): t = T(.35); put(f'zap_{i}', verb(filt(crackle(.35, 90), 500, 9000) * np.exp(-t * 7) * 1.3 + np.sign(np.sin(2 * np.pi * 100 * t)) * filt(nz(.35), 800, 5000) * env(t, .002, .07) * .6, .5, .2))
t = T(.8); put('puddle', verb(wet(.8, 70, (180, 900)) + filt(crackle(.8, 90), 700, 8000) * .5, .6, .25)); t = T(.6); put('stun', verb(ring(t, [(1250, .5), (1890, .5), (2510, .4)], .1, .01) * .6 + filt(crackle(.6, 60), 600, 6000) * .6, .5, .3))
t = T(.4); put('block', ring(t, [(610, .5), (1480, .6), (2650, .4), (4100, .2)], .05) + filt(nz(.4), 200, 2500) * env(t, .001, .03)); t = T(.5); put('puff', filt(nz(.5), [600, 150], [2500, 500]) * env(t, .01, .1), .5)
t = T(.07); put('select', ring(t, [(700, .5), (1500, .3)], .012) + filt(nz(.07), 1000, 5000) * env(t, .001, .006) * .4, .4)
for i in range(3): s = 5.; t = T(s); put(f'thunder_{i}', verb(filt(nz(s), 25, [1400, 260, 120]) * (np.exp(-t / .9) * (1 + .8 * filt(nz(s), .5, 6) * 40).clip(.1, 3)) * np.minimum(1, t / (.02 + .15 * i)), 2., .5, 500), .9)
t = T(4.5); put('bell', verb(ring(t, [(98, 1.), (196, .7), (233, .6), (294, .5), (392, .45), (523, .3), (784, .2)], 1.3) , 2.2, .45, 1800))
t = T(3.5); put('win', verb(sum(ring(t, [(f, .5), (f * 2, .25), (f * 3, .12)], .8) * (t > d) * np.minimum(1, np.maximum(0, t - d) * 60) for f, d in ((147, 0), (220, .22), (294, .44), (349, .66))), 2, .5)); put('lose', verb(sum(ring(t, [(f, .5), (f * 2.01, .3), (f * 2.98, .15)], .9) * (t > d) for f, d in ((147, 0), (139, .5), (98, 1.))), 2, .5))
# loops: sea under wind; the mill blade turning. Faded across their own seam.
def loopy(x, f): n = int(f * SR); a, b = x[:-n], x[-n:]; k = np.linspace(0, 1, n); a[:n] = a[:n] * np.sqrt(k) + b * np.sqrt(1 - k); return a
s = 26.; t = T(s); sw = .5 + .5 * np.sin(2 * np.pi * t / 8.7 + 1.5 * np.sin(t * .31)); put('ambience', loopy(filt(nz(s), 90, 420) * (.3 + .9 * sw ** 2) + filt(nz(s), [300, 420, 280, 500, 300], [420, 640, 400, 720, 420]) * .5 * (.4 + .6 * np.sin(t * .53) ** 2), 2.5), .37, 3, True)
s = 1.145 * 2; t = T(s); f = 22 / (2 * np.pi); put('whirl', filt(nz(s), 180, 1400) * (.2 + .8 * np.maximum(0, np.sin(2 * np.pi * f * t)) ** 3) * 1. + filt(nz(s), 1500, 6000) * np.maximum(0, np.sin(2 * np.pi * f * t)) ** 6 * .5, .6, 4, True)
print(len(os.listdir(OUT)), 'sounds')
