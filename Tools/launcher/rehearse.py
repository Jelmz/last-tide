"""Goes through a whole release on this computer, with the real packing scripts and the real launcher program, against a web server of its own. Nothing leaves the computer and no window opens.
python Tools/launcher/rehearse.py WORK_FOLDER                                  small made-up builds: about half a minute
python Tools/launcher/rehearse.py WORK_FOLDER OLD_GAME NEW_GAME FULL_ZIP       the real ones: slow, and it needs about 6 GB for a while
Build the launcher first (Tools/launcher/build.bat). WORK_FOLDER gets a new folder, which goes again if all is well."""
import hashlib, http.server, json, os, random, shutil, subprocess, sys, threading, time, zipfile
ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../..'); W = os.path.join(os.path.abspath(sys.argv[1]), 'rehearsal %d' % time.time()); REAL = sys.argv[2:5]; R = W + '/root'; good = bad = 0; sent = {}; shelf = {}
def ok(yes, what):
    global good, bad
    if yes: good += 1
    else: bad += 1
    print('ok    ' if yes else 'FAILED', what, flush=True)
def put(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f: f.write(b)
def run(*a): r = subprocess.run([sys.executable, *a], capture_output=True, text=True); print('   ', (r.stdout + r.stderr).strip().replace('\n', '\n    ')); assert r.returncode == 0, a
def total(p):
    h = hashlib.sha256()
    with open(p, 'rb') as s:
        for b in iter(lambda: s.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def look(d): # every file of a game and its sum, without what the launcher keeps there for itself
    out = {}
    for q, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x != '.update']
        for f in fs:
            if f not in ('build.json', 'LastTideLauncher.exe'): out[os.path.relpath(os.path.join(q, f), d).replace(os.sep, '/')] = total(os.path.join(q, f))
    return out
class Shop(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        n = self.path.split('?')[0].lstrip('/'); q = shelf.get(n)
        if q is None: self.send_response(404); self.send_header('Content-Length', '0'); self.end_headers(); return
        size = len(q) if isinstance(q, bytes) else os.path.getsize(q); at = 0; r = self.headers.get('Range')
        if r: at = int(r.split('=')[1].split('-')[0])
        self.send_response(206 if r else 200); self.send_header('Content-Length', str(size - at)); self.send_header('Accept-Ranges', 'bytes')
        if r: self.send_header('Content-Range', 'bytes %d-%d/%d' % (at, size - 1, size))
        self.end_headers(); sent[n] = sent.get(n, 0) + size - at
        try:
            if isinstance(q, bytes): self.wfile.write(q[at:])
            else:
                with open(q, 'rb') as f: f.seek(at); shutil.copyfileobj(f, self.wfile, 1 << 20)
        except OSError: pass
http.server.ThreadingHTTPServer.handle_error = lambda *a: None # the launcher hanging up is no news
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Shop); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = 'http://127.0.0.1:%d/' % srv.server_port
def offer(up, full): # what release.py made, as it will be on GitHub, but from here
    m = json.load(open(up + '/manifest.json', encoding='utf-8')); assert all(p['url'].startswith('https://github.com/Jelmz/last-tide/releases/download/') for p in m['patches'] + [m['full'], m['launcher']])
    for p in m['patches'] + [m['launcher']]:
        n = p['url'].split('/')[-1]; p['url'] = URL + n
        if os.path.exists(up + '/' + n): shelf[n] = up + '/' + n
    shelf['full.zip'] = full; h = total(full)
    if REAL: ok(m['full']['sha256'] == h and m['full']['size'] == os.path.getsize(full), 'the full zip is the one that was released')
    m['full'].update(url=URL + 'full.zip', size=os.path.getsize(full), sha256=h); shelf['manifest.json'] = json.dumps(m).encode(); return m
def launch(exe, home, *more): # the launcher without its window. It may swap itself for a newer one and start again, so wait for what it writes last
    log = home + '/Launcher.log'; had = os.path.getsize(log) if os.path.exists(log) else 0; sent.clear(); t = time.time(); c = subprocess.run([os.path.normpath(exe), '--quiet', '--feed=' + URL + 'manifest.json', '--home=' + os.path.normpath(home), *more], timeout=1500).returncode; said = last = ''
    while time.time() - t < (1500 if REAL else 40):
        said = open(log, 'rb').read()[had:].decode('utf-8', 'replace') if os.path.exists(log) else ''; last = said.strip().split('\n')[-1]
        if c or ('quiet: ' in last and 'quiet: replaced' not in last): break
        time.sleep(.1)
    return last.split('quiet: ')[-1], sum(v for k, v in sent.items() if k != 'manifest.json'), time.time() - t, said
try:
    print(W, flush=True)
    for f in ('Tools/package', 'Tools/launcher', 'Import/fonts', 'Import/night/menu'): shutil.copytree(ROOT + '/' + f, R + '/' + f)
    for f in ('Source/LastTide/Game/LtBuild.h', 'Build/Windows/Application.ico'): os.makedirs(os.path.dirname(R + '/' + f), exist_ok=True); shutil.copy(ROOT + '/' + f, R + '/' + f)
    os.makedirs(R + '/Intermediate/launcher')
    for f in ('LastTideLauncher.exe', 'Make.exe'): shutil.copy(ROOT + '/Intermediate/launcher/' + f, R + '/Intermediate/launcher/' + f)
    ONE = W + '/LastTideLauncher.exe'; shutil.copy(R + '/Intermediate/launcher/LastTideLauncher.exe', ONE); head = R + '/Source/LastTide/Game/LtBuild.h'; text = open(head, encoding='utf-8').read(); i = text.index('int Number = ') + 13
    if REAL: old, new, full = REAL; v = {1: old, 2: new}
    else:
        rnd = random.Random(5); art = rnd.randbytes(9_000_000); code = bytes(rnd.choices(b'\x48\x8b\x05\xe8\x00\x90\xc3\x0f', k=1_500_000)); v = {}
        for n in (1, 2, 3):
            a, c = bytearray(art), bytearray(code)
            for k in range(1, n): # each build changes a little everywhere in the program, and a few pieces of the art
                q = random.Random(k)
                for _ in range(4000): c[q.randrange(len(c))] ^= 5
                a[k * 700_000:k * 700_000 + 60_000] = q.randbytes(75_000)
            s = W + '/packaged%d/' % n; g = s + 'LastTide/'; put(s + 'LastTide.exe', b'MZ starter'); put(g + 'Binaries/Win64/LastTide-Win64-Shipping.exe', bytes(c)); put(g + 'Content/Paks/LastTide-Windows.ucas', bytes(a)); put(g + 'Content/Paks/LastTide-Windows.pak', b'pak %d' % n * 1000); put(s + 'Manifest_NonUFSFiles_Win64.txt', b'x'); put(s + 'x.pdb', b'x')
            if n == 3: put(g + 'Content/New here.bin', b'new')
            put(head, (text[:i] + str(n) + text[text.index(';', i):]).encode()); run(R + '/Tools/package/pack.py', s, W + '/build %d' % n, *(['full'] if n == 1 else [])); v[n] = W + '/build %d/Last Tide' % n
        full = W + '/build 1/full.zip'; os.remove(v[1] + '/build.json') # the first test had no mark
        with zipfile.ZipFile(full) as z, zipfile.ZipFile(full + '.new', 'w', zipfile.ZIP_DEFLATED) as o:
            for q in z.namelist():
                if q != 'Last Tide/build.json': o.writestr(q, z.read(q))
        os.replace(full + '.new', full); ok(subprocess.run([sys.executable, R + '/Tools/package/pack.py', W + '/packaged3', W + '/build 3'], capture_output=True).returncode != 0, 'packing over an old build is refused')
    want = {n: look(d) for n, d in v.items()}; ok(not any(q.endswith('.pdb') or 'Manifest_' in q for d in want.values() for q in d), 'no developer files are passed on'); t = time.time(); run(R + '/Tools/package/release.py', v[1], v[2], W + '/up2', 'unreal-build-2', 'First line|Second line'); print('    the update file took %d s' % (time.time() - t))
    m = offer(W + '/up2', full); ok(m['build'] == 2 and m['note'] == 'First line\nSecond line' and sorted(os.listdir(W + '/up2')) == ['LastTideLauncher.exe', 'manifest.json', 'update-1-to-2.ltp'], 'the files to upload are there'); p12 = m['patches'][0]['size']
    # A friend who has the first test, with the launcher put in its folder.
    f = W + '/friend/Last Tide'; shutil.copytree(v[1], f); shutil.copy(ONE, f); s, n, t, _ = launch(f + '/LastTideLauncher.exe', W + '/friend home'); ok(s == 'build 2' and look(f) == want[2] and n == p12, 'a friend with test 1 gets build 2 for %.1f MB in %d s (%s)' % (n / 1e6, t, s))
    s, n, t, _ = launch(f + '/LastTideLauncher.exe', W + '/friend home'); ok(s == 'build 2' and n == 0, 'the next time there is nothing to fetch, in %.1f s' % t)
    # Someone new.
    s, n, t, _ = launch(ONE, W + '/new home'); ok(s == 'build 2' and look(W + '/new home/Game') == want[2] and n == p12 + os.path.getsize(full), 'someone new gets the whole game for %.1f MB in %d s (%s)' % (n / 1e6, t, s))
    if not REAL:
        # The next build, and a newer launcher with it.
        c = R + '/Tools/launcher/Core.cs'; q = open(c, encoding='utf-8').read(); assert q.count('const int Version = 1;') == 1; put(c, q.replace('const int Version = 1;', 'const int Version = 2;').encode()); b = subprocess.run([os.path.normpath(R + '/Tools/launcher/build.bat')], capture_output=True, text=True); ok('built' in b.stdout, 'a newer launcher builds')
        run(R + '/Tools/package/release.py', v[2], v[3], W + '/up3', 'unreal-build-3', 'More', W + '/up2/manifest.json'); two = shelf['manifest.json']; m = offer(W + '/up3', full); p23 = m['patches'][1]['size']; ls = m['launcher']['size']; ok(m['build'] == 3 and [(p['from'], p['to']) for p in m['patches']] == [(1, 2), (2, 3)] and m['launcher']['version'] == 2, 'the list goes on from the last one')
        s, n, t, said = launch(f + '/LastTideLauncher.exe', W + '/friend home'); ok(s == 'build 3' and look(f) == want[3] and n == p23 + ls and 'updated itself' in said, 'the launcher replaces itself and brings build 3 (%s)' % s); ok(total(f + '/LastTideLauncher.exe') == m['launcher']['sha256'], 'it is the newer launcher now')
        s, n, t, _ = launch(f + '/LastTideLauncher.exe', W + '/friend home'); ok(s == 'build 3' and n == 0 and not os.path.exists(f + '/LastTideLauncher.exe.old'), 'nothing more to fetch, and the old launcher is gone')
        g = W + '/late/Last Tide'; shutil.copytree(v[1], g); shutil.copy(ONE, W + '/late/LastTideLauncher.exe'); s, n, t, _ = launch(W + '/late/LastTideLauncher.exe', W + '/late home'); ok(s == 'build 3' and look(g) == want[3] and n == p12 + p23 + ls, 'two builds behind, with the launcher beside the folder (%s)' % s)
        shelf['manifest.json'] = two; s, n, t, _ = launch(f + '/LastTideLauncher.exe', W + '/friend home'); ok(s == 'build 2' and look(f) == want[2], 'taken back to build 2 when the old list is put back (%s)' % s)
        with open(f + '/LastTide/Content/Paks/LastTide-Windows.pak', 'ab') as q: q.write(b'!')
        s, n, t, _ = launch(f + '/LastTideLauncher.exe', W + '/friend home'); ok(s == 'build 2' and look(f) == want[2], 'a damaged file is put right (%s)' % s)
finally: srv.shutdown()
print(good, 'right,', bad, 'wrong')
if bad: sys.exit(1)
shutil.rmtree(W)
