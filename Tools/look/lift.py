"""The ship scans are near black once painted. Brings their middle tones up so a wreck can be read at night. Run once, after props.py."""
import glob, numpy as np; from PIL import Image
for f in glob.glob('game/ship_*.jpg'):
    a = np.asarray(Image.open(f).convert('RGB'), 'f4') / 255
    if a.mean() > .24: print('already', f, a.mean()); continue
    b = np.clip(a ** .62 * np.array([1.02, .98, .96], 'f4'), 0, 1); Image.fromarray((b * 255 + .5).astype('u1')).save(f, quality=92); print(f, a.mean(), b.mean())
