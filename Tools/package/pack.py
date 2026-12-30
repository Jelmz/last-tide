"""Turns Unreal's packaged folder into the one a friend gets, and zips it if you name a zip. Needs nothing but Python.
python Tools/package/pack.py PACKAGED_FOLDER DESTINATION [NAME_OF_THE_ZIP]      e.g. C:/.../Package/Windows "C:/.../Releases/build 2" "Last Tide (Unreal build 2)" """
import os, re, shutil, sys, zipfile
SRC, DST = sys.argv[1:3]; NAME = sys.argv[3] if len(sys.argv) > 3 else ''; HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(DST, 'Last Tide'); files = []
for d, _, fs in os.walk(SRC):
    for f in fs:
        rel = os.path.relpath(os.path.join(d, f), SRC)
        if f.startswith('Manifest_') or f.lower() in ('d3d12sdklayers.dll',) or f.lower().endswith('.pdb'): continue # notes for the packager, and a tool for developers that may not be passed on
        files.append((os.path.join(d, f), 'Last Tide.exe' if rel == 'LastTide.exe' else rel))
files += [(os.path.join(HERE, n), n) for n in ('How to play.txt', 'Credits.txt')]
assert any(r == 'Last Tide.exe' for _, r in files), 'no LastTide.exe in ' + SRC
assert not os.path.exists(GAME), GAME + ' is already there. Each build gets a folder of its own, because the next update is made from it'
BUILD = int(re.search(r'int Number = (\d+);', open(HERE + '/../../Source/LastTide/Game/LtBuild.h', encoding='utf-8').read())[1])
for a, r in files: b = os.path.join(GAME, r); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copyfile(a, b)
for n in ('How to play.txt', 'Credits.txt'): b = os.path.join(GAME, n); s = open(b, encoding='utf-8').read() + ('\n' + open(HERE + '/../../Import/fonts/LICENSE.txt', encoding='utf-8').read() if n == 'Credits.txt' else ''); open(b, 'w', encoding='utf-8', newline='\r\n').write(s) # so that even an old Notepad shows the lines
open(os.path.join(GAME, 'build.json'), 'w', encoding='utf-8', newline='').write('{"build":%d}' % BUILD); files.append(('', 'build.json')) # by this the launcher knows what is here
if not NAME: print('build', BUILD, '|', len(files), 'files,', round(sum(os.path.getsize(os.path.join(GAME, r)) for _, r in files) / 1e6), 'MB'); sys.exit()
out = os.path.join(DST, NAME + '.zip')
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for _, r in sorted(files, key=lambda q: q[1]): big = r.endswith('.ucas'); z.write(os.path.join(GAME, r), 'Last Tide/' + r.replace(os.sep, '/'), zipfile.ZIP_STORED if big else zipfile.ZIP_DEFLATED) # the art is packed tight already
with zipfile.ZipFile(out) as z: bad = z.testzip(); n = len(z.namelist())
print('damaged:' if bad else 'whole:', bad or out, '|', n, 'files,', round(sum(os.path.getsize(os.path.join(GAME, r)) for _, r in files) / 1e6), 'MB unpacked,', round(os.path.getsize(out) / 1e6), 'MB zipped')
