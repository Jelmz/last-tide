const { chromium } = require('playwright'), fs = require('fs'), http = require('http'), G = process.argv[2];
(async () => {
  let done; const end = new Promise(r => done = r);
  const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.slice(1)); if (u === 'done') { const c = []; q.on('data', d => c.push(d)); return q.on('end', () => { fs.writeFileSync('out/hdr.bin', Buffer.concat(c)); r.end('ok'); done(); }); } if (u === '') { r.setHeader('content-type', 'text/html'); return r.end('<script src="/run.js"></script>'); } const f = fs.existsSync(u) ? u : G + u; if (!fs.existsSync(f) || u.includes('..')) { r.statusCode = 404; if (u !== 'favicon.ico') console.log('no file ' + u); return r.end(); } fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1');
  await new Promise(r => srv.on('listening', r)); const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-proxy-server'] }), p = await b.newPage();
  p.on('console', m => m.text().includes('GPU stall') || console.log(m.text().slice(0, 900))); p.on('pageerror', e => { console.log('ERR ' + e.message); done(); }); await p.goto('http://127.0.0.1:' + srv.address().port + '/'); const to = setTimeout(() => { console.log('TIMED OUT'); done(); }, 90000); await end; clearTimeout(to); await b.close(); process.exit(0);
})();
