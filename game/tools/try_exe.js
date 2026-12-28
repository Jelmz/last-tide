// Runs the built launcher the way a player would, against a pretend release page: node try_exe.js DIST [EXE]
// Fresh install, damaged update, repaired update, no internet, and (on Windows) the exe replacing itself.
const fs = require('fs'), path = require('path'), os = require('os'), http = require('http'), { spawn } = require('child_process'), crypto = require('crypto');
const dist = path.resolve(process.argv[2]), win = process.platform === 'win32';
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'lt-')), exe = path.join(home, 'LastTide.exe');
fs.copyFileSync(process.argv[3] || path.join(dist, 'LastTide.exe'), exe); fs.chmodSync(exe, 0o755);
const real = JSON.parse(fs.readFileSync(path.join(dist, 'manifest.json'))), sha = b => crypto.createHash('sha256').update(b).digest('hex');
let manifest = real, spoil = {}, asked = [];
const server = http.createServer((q, r) => {
  const n = q.url.slice(1).split('?')[0]; asked.push(n);
  if (n === 'manifest.json') return r.end(JSON.stringify(manifest));
  const b = spoil[n] || fs.readFileSync(path.join(dist, n)); r.writeHead(200, { 'content-length': b.length }); r.end(b);
  if (n === 'LastTide.exe') manifest = real; // the restarted exe finds itself up to date
});
const env = { ...process.env, APPDATA: home, LOCALAPPDATA: home, XDG_DATA_HOME: home, HOME: home };
const log = () => { let s = ''; const walk = d => { for (const f of fs.readdirSync(d, { withFileTypes: true })) f.isDirectory() ? walk(path.join(d, f.name)) : f.name.endsWith('.log') && (s += fs.readFileSync(path.join(d, f.name), 'utf8')); }; walk(home); return s; };
const wipe = () => { const walk = d => { for (const f of fs.readdirSync(d, { withFileTypes: true })) f.isDirectory() ? walk(path.join(d, f.name)) : f.name.endsWith('.log') && fs.rmSync(path.join(d, f.name), { force: true }); }; walk(home); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function go(name, want, port, not) {
  wipe(); asked = []; const c = spawn(exe, ['--headless', '--', `--feed=http://127.0.0.1:${port}/`, '--play'], { env, cwd: home, stdio: 'ignore' });
  let s = ''; for (let i = 0; i < 60 && !want.every(w => s.includes(w)); i++) { await sleep(500); s = log(); }
  await sleep(1500); s = log(); c.kill();
  if (win) await new Promise(r => spawn('taskkill', ['/f', '/im', 'LastTide.exe'], { stdio: 'ignore' }).on('exit', r)); await sleep(700);
  const bad = !want.every(w => s.includes(w)) || (not && s.includes(not)) || /SCRIPT ERROR/.test(s);
  console.log(bad ? 'FAILED' : 'ok', '-', name, '- downloaded:', asked.filter(a => a !== 'manifest.json').join(', ') || 'nothing');
  if (bad) { console.log(s.slice(-4000)); process.exitCode = 1; }
}
server.listen(0, '127.0.0.1', async () => {
  const p = server.address().port, played = 'Last Tide, build ' + real.build;
  await go('fresh install, then the game starts', ['Up to date', played], p);
  await go('nothing new: starts without downloading', ['Up to date', played], p); if (asked.some(a => a !== 'manifest.json')) { console.log('FAILED: downloaded again'); process.exitCode = 1; }
  const g = Buffer.concat([fs.readFileSync(path.join(dist, 'game.pck')), Buffer.alloc(8)]), hurt = Buffer.from(g); hurt[500] ^= 255;
  manifest = { ...real, build: real.build + '-next', files: real.files.map(f => f.name === 'game.pck' ? { ...f, size: g.length, sha256: sha(g) } : f) };
  spoil = { 'game.pck': hurt }; await go('a damaged update is refused', ['The download was damaged'], p, 'Last Tide, build');
  spoil = { 'game.pck': fs.readFileSync(path.join(dist, 'game.pck')) }; manifest = { ...real, build: real.build + '-more' }; await go('the next good update starts', [played + '-more'], p); spoil = {};
  await go('no internet: refuses to start', ['Could not check for updates'], 1, 'Last Tide, build');
  if (win) {
    const was = fs.statSync(exe).birthtimeMs; manifest = { ...real, launcher: 999 };
    await go('the exe replaces itself and restarts', ['Up to date', played], p);
    if (!asked.includes('LastTide.exe') || sha(fs.readFileSync(exe)) !== real.exe.sha256) { console.log('FAILED: exe not replaced', was); process.exitCode = 1; }
  }
  server.close(); process.exit();
});
