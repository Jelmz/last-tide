// Runs the real server on this computer and plays all four fighters on it through a slow, uneven connection.
// node Tools/online.js GODOT_REPO CLIENT_BINARY [seconds] [one-way ms] [jitter ms]
const path = require('path'), { spawn } = require('child_process'), rl = require('readline');
const repo = path.resolve(process.argv[2]), { createServer } = require(path.join(repo, 'server.js')), WebSocket = require(path.join(repo, 'node_modules/ws'));
const secs = +(process.argv[4] || 40), lag = +(process.argv[5] || 55), jit = +(process.argv[6] || 20), server = createServer({ goWait: 0.2 });
server.listen(0, async () => {
  const url = `ws://127.0.0.1:${server.address().port}`, now = () => performance.now() / 1000;
  await Promise.all(['mill', 'lamp', 'sea', 'fossil'].map(cls => new Promise(done => {
    const ws = new WebSocket(url), p = spawn(process.argv[3], [cls], { stdio: ['pipe', 'pipe', 'inherit'] }); let inAt = 0, outAt = 0, last = 0, timer;
    p.stdin.on('error', () => {}); // the last words of the server may come after it has left
    const later = (at, f) => { const t = Math.max(at, now() + (lag + Math.random() * jit) / 1000); setTimeout(f, (t - now()) * 1000); return t; }; // slow, but never out of order
    ws.on('message', d => { inAt = later(inAt, () => p.stdin.write(`M ${now()} ${d}\n`)); });
    ws.on('open', () => {
      rl.createInterface({ input: p.stdout }).on('line', l => { if (l.startsWith('S ')) outAt = later(outAt, () => ws.readyState === 1 && ws.send(l.slice(2))); });
      last = now(); timer = setInterval(() => { const t = now(); if (t > last) p.stdin.write(`F ${t} ${t - last}\n`); last = t; }, 8);
    });
    setTimeout(() => { clearInterval(timer); p.stdin.write('E 0 \n'); p.on('exit', () => { ws.close(); done(); }); }, secs * 1000);
  })));
  process.exit(0);
});
