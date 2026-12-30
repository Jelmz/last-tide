"""Makes what the launcher needs to take players from one build to the next: a small update file, and the list that says which build is the newest.
python Tools/package/release.py OLD_GAME NEW_GAME UPLOAD_FOLDER TAG NOTE [LAST_MANIFEST]
  OLD_GAME, NEW_GAME   the two "Last Tide" folders, as pack.py made them
  UPLOAD_FOLDER        gets the files for the GitHub release (the update, and the launcher), and manifest.json, which goes to the unreal-live branch once the release is up
  TAG                  the tag the release will have, e.g. unreal-build-2
  NOTE                 what is new, for the launcher; | starts a new line
  LAST_MANIFEST        the manifest.json players have now. Leave it out only for the very first one
Build the launcher first (Tools/launcher/build.bat)."""
import hashlib, json, os, re, shutil, subprocess, sys
OLD, NEW, UP, TAG, NOTE = sys.argv[1:6]; LAST = sys.argv[6] if len(sys.argv) > 6 else ''; ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../..'); BIN = ROOT + '/Intermediate/launcher/'; SHELF = 'https://github.com/Jelmz/last-tide/releases/download/'
def build(d): p = os.path.join(d, 'build.json'); return json.load(open(p))['build'] if os.path.exists(p) else 1 # the first test had no mark
def parcel(path, name, **more): h = hashlib.sha256(); [h.update(b) for b in iter(lambda f=open(path, 'rb'): f.read(1 << 20), b'')]; return dict(more, url=SHELF + TAG + '/' + name, size=os.path.getsize(path), sha256=h.hexdigest())
a, b = build(OLD), build(NEW); assert b > a, 'build %d does not come after build %d' % (b, a); assert re.fullmatch(r'[a-z0-9-]+', TAG); os.makedirs(UP, exist_ok=True)
m = json.load(open(LAST, encoding='utf-8')) if LAST else {'game': 'last-tide-unreal', 'patches': [], 'full': {'build': 1, 'url': SHELF + 'unreal-test-1/Last.Tide.Unreal.test.1.zip', 'size': 770316183, 'sha256': 'dbf36bb2743631dc88a78f4cb9c25f2eea9ea067e88a252b9e9718e0f68446f6'}}
name = 'update-%d-to-%d.ltp' % (a, b); subprocess.run([BIN + 'Make.exe', 'patch', OLD, NEW, str(a), str(b), os.path.join(UP, name)], check=True)
m['patches'] = [p for p in m['patches'] if (p['from'], p['to']) != (a, b)] + [parcel(os.path.join(UP, name), name, **{'from': a, 'to': b})]
lt = int(re.search(r'const int Version = (\d+);', open(ROOT + '/Tools/launcher/Core.cs', encoding='utf-8').read())[1])
if m.get('launcher', {}).get('version', 0) < lt: shutil.copyfile(BIN + 'LastTideLauncher.exe', os.path.join(UP, 'LastTideLauncher.exe')); m['launcher'] = parcel(os.path.join(UP, 'LastTideLauncher.exe'), 'LastTideLauncher.exe', version=lt)
t = os.path.join(UP, 'files.tmp'); subprocess.run([BIN + 'Make.exe', 'files', NEW, t], check=True); m['files'] = json.load(open(t, encoding='utf-8')); os.remove(t); m['build'] = b; m['note'] = NOTE.replace('|', '\n')
open(os.path.join(UP, 'manifest.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(m, indent=1, ensure_ascii=False) + '\n')
print('build', b, '|', name, round(m['patches'][-1]['size'] / 1e6, 1), 'MB | a new player fetches', round((m['full']['size'] + sum(p['size'] for p in m['patches'])) / 1e6), 'MB | launcher', m['launcher']['version'])
