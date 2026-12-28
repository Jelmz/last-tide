// Everything you see in the world, in real 3D: textures, buildings, characters, water, light and blood.
// All of it is generated here at load. There are no image or model files.
import * as THREE from './three.module.min.js';
const Sim = globalThis.Sim, { F } = Sim, TAU = Math.PI * 2;

// The camera angle is fixed, so ground positions map to the screen with simple arithmetic.
// The 2D overlay (names, numbers, mouse picking) uses these and always lines up with the 3D view.
export const TW = 32, TH = 16, PX = 32 * Math.SQRT2, TEAM = ['#d8a13a', '#c22f48'];
export const iso = (x, y) => [(x - y) * TW, (x + y) * TH];
export const uniso = (sx, sy) => [(sx / TW + sy / TH) / 2, (sy / TH - sx / TW) / 2];
const CAM = new THREE.Vector3(Math.cos(Math.PI / 6) * Math.SQRT1_2, 0.5, Math.cos(Math.PI / 6) * Math.SQRT1_2);
const teamCol = TEAM.map(c => new THREE.Color(c)), rnd = Sim.seeded(5151), rr = (a, b) => a + Math.random() * (b - a);

// ---------- Textures ----------
const LAT = Float32Array.from({ length: 4096 }, rnd);
const lat = (x, y, s) => LAT[(Math.imul(x, 73) ^ Math.imul(y, 151) ^ Math.imul(s, 419) ^ (Math.imul(x + 7, y + 13) & 1023)) & 4095];
function vnoise(u, v, p, s) { // tiles every p cells
  const x = u * p, y = v * p, xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi, a = fx * fx * (3 - 2 * fx), b = fy * fy * (3 - 2 * fy), m = k => ((k % p) + p) % p;
  const p0 = lat(m(xi), m(yi), s), p1 = lat(m(xi + 1), m(yi), s), p2 = lat(m(xi), m(yi + 1), s), p3 = lat(m(xi + 1), m(yi + 1), s);
  return p0 + (p1 - p0) * a + (p2 - p0) * b + (p0 - p1 - p2 + p3) * a * b;
}
const fbm = (u, v, p, s, o = 5) => { let t = 0, a = 0.5; for (let i = 0; i < o; i++) { t += vnoise(u, v, p << i, s + i) * a; a *= 0.5; } return t; };
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, k) => a + (b - a) * k, sstep = (a, b, v) => { v = clamp((v - a) / (b - a)); return v * v * (3 - 2 * v); };
function dataTex(data, n, srgb) { const t = new THREE.DataTexture(data, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; }
// fn(u, v) gives [height, r, g, b, roughness]; colour and roughness 0..1. The normal map comes from the height.
function surface(n, bump, fn) {
  const H = new Float32Array(n * n), col = new Uint8Array(n * n * 4), nor = new Uint8Array(n * n * 4), rough = new Uint8Array(n * n * 4);
  for (let y = 0, i = 0; y < n; y++) for (let x = 0; x < n; x++, i++) { const [h, r, g, b, q] = fn(x / n, y / n), j = i * 4; H[i] = h; col[j] = clamp(r) * 255; col[j + 1] = clamp(g) * 255; col[j + 2] = clamp(b) * 255; col[j + 3] = clamp(h) * 255; rough[j] = rough[j + 1] = rough[j + 2] = clamp(q) * 255; rough[j + 3] = 255; }
  for (let y = 0, i = 0; y < n; y++) for (let x = 0; x < n; x++, i++) { const dx = (H[y * n + (x + 1) % n] - H[y * n + (x + n - 1) % n]) * bump, dy = (H[((y + 1) % n) * n + x] - H[((y + n - 1) % n) * n + x]) * bump, l = Math.hypot(dx, dy, 1), j = i * 4; nor[j] = (-dx / l * .5 + .5) * 255; nor[j + 1] = (-dy / l * .5 + .5) * 255; nor[j + 2] = (1 / l * .5 + .5) * 255; nor[j + 3] = 255; }
  return { map: dataTex(col, n, true), normalMap: dataTex(nor, n), roughnessMap: dataTex(rough, n) };
}
// Irregular stones: distance to the nearest and second nearest point of a jittered grid.
function cells(u, v, p, s) {
  const x = u * p, y = v * p, xi = Math.floor(x), yi = Math.floor(y); let a = 9, b = 9, id = 0;
  for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) { const cx = ((xi + i) % p + p) % p, cy = ((yi + j) % p + p) % p, d = Math.hypot(xi + i + .15 + lat(cx, cy, s) * .7 - x, yi + j + .15 + lat(cx, cy, s + 9) * .7 - y); if (d < a) { b = a; a = d; id = lat(cx, cy, s + 3); } else if (d < b) b = d; }
  return [b - a, id];
}
const S = {
  mud: surface(512, 9, (u, v) => { const a = fbm(u, v, 5, 1), b = fbm(u, v, 24, 9, 3), crack = Math.abs(fbm(u, v, 7, 20, 4) - .47), h = a * .6 + b * .4 - sstep(.02, 0, crack) * .25, k = .55 + h * .75, wet = sstep(.42, .3, a); return [h, .235 * k, .2 * k, .17 * k, mix(.95, .3, wet)]; }),
  cobble: surface(512, 14, (u, v) => { const [e, id] = cells(u, v, 9, 30), s = sstep(.03, .22, e), g = fbm(u, v, 18, 40, 4), moss = sstep(.52, .7, fbm(u, v, 4, 60, 4)), h = s * (.62 + id * .2) + g * .2, k = (.28 + id * .2) * (.55 + g * .8) * mix(.3, 1, s); return [h, k * mix(1, .62, moss), k * mix(1.02, .82, moss), k * mix(1.08, .55, moss), mix(.55, .9, g)]; }),
  stone: surface(256, 8, (u, v) => { const row = Math.floor(v * 6), uu = (u * 4 + (row % 2) * .5) % 4, c = Math.floor(uu), ex = Math.min(uu - c, 1 - uu + c) * .5, vv = v * 6 - row, ey = Math.min(vv, 1 - vv) * .5, e = sstep(.015, .07, Math.min(ex, ey)), id = lat(c, row, 70), g = fbm(u, v, 8, 71), h = e * (.6 + id * .15) + g * .35, k = (.3 + id * .12) * (.5 + g) * mix(.45, 1, e); return [h, k * 1.02, k, k * .98, .92]; }),
  wood: surface(256, 7, (u, v) => { const n = Math.floor(v * 6), f = v * 6 - n, e = sstep(0, .07, Math.min(f, 1 - f)), g = fbm(u * 1, v * 1, 4, 80 + n, 3), line = .5 + .5 * Math.sin((v * 90 + g * 14 + vnoise(u, v, 8, 90) * 5)), h = e * .6 + line * .16 + g * .2, k = (.5 + lat(n, 3, 91) * .35) * (.6 + line * .25 + g * .4) * mix(.25, 1, e); return [h, .4 * k, .33 * k, .27 * k, .85]; }),
  slate: surface(256, 10, (u, v) => { const row = Math.floor(v * 10), f = v * 10 - row, uu = u * 8 + (row % 2) * .5, c = Math.floor(uu) % 8, ex = uu - Math.floor(uu), e = sstep(.0, .08, Math.min(ex, 1 - ex)), id = lat(c, row, 100), g = fbm(u, v, 8, 101), k = (.17 + id * .13) * (.6 + g * .8) * mix(.4, 1, e) * mix(1, .5, sstep(.85, 1, f)); return [f * .7 * e + g * .2, k * .95, k, k * 1.15, .6]; }),
  bark: surface(256, 12, (u, v) => { const g = fbm(u, v, 4, 110), l = Math.abs(Math.sin(u * TAU * 7 + g * 9)), h = l * .6 + g * .4, k = .35 + h * .7; return [h, .2 * k, .17 * k, .15 * k, .95]; }),
  cloth: surface(256, 5, (u, v) => { const g = fbm(u, v, 5, 120), w = .5 + .25 * Math.sin(u * TAU * 64) + .25 * Math.sin(v * TAU * 64), h = g * .7 + w * .2, k = .55 + g * .8; return [h, k, k, k, .95]; }),
  metal: surface(256, 4, (u, v) => { const g = fbm(u, v, 6, 130), rust = sstep(.5, .72, fbm(u, v, 9, 140)), k = .55 + g * .7; return [g, k * mix(1, 1.05, rust), k * mix(1, .6, rust), k * mix(1.05, .42, rust), mix(.38, .85, rust)]; }),
  flesh: surface(256, 6, (u, v) => { const g = fbm(u, v, 6, 150), k = .55 + g * .8; return [g, k, k * .92, k * .9, .6]; }),
};
const noiseTex = dataTex((() => { const n = 256, d = new Uint8Array(n * n * 4); for (let y = 0, i = 0; y < n; y++) for (let x = 0; x < n; x++, i += 4) { d[i] = clamp((fbm(x / n, y / n, 6, 200) - .2) * 1.6) * 255; d[i + 1] = clamp((fbm(x / n, y / n, 12, 210) - .2) * 1.6) * 255; d[i + 2] = vnoise(x / n, y / n, 32, 220) * 255; d[i + 3] = 255; } return d; })(), 256);
function paint(n, fn) { const c = document.createElement('canvas'); c.width = c.height = n; fn(c.getContext('2d'), n); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
const glowTex = paint(128, (c, n) => { const g = c.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.25, 'rgba(255,255,255,.45)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, n, n); });
const mistTex = paint(256, (c, n) => { const im = c.createImageData(n, n); for (let y = 0, i = 0; y < n; y++) for (let x = 0; x < n; x++, i += 4) { const d = Math.hypot(x / n - .5, y / n - .5) * 2; im.data[i] = im.data[i + 1] = im.data[i + 2] = 255; im.data[i + 3] = clamp((fbm(x / n, y / n, 4, 230) - .3) * 2.2) * sstep(1, .2, d) * 255; } c.putImageData(im, 0, 0); });
const bloodTex = [0, 1, 2].map(k => paint(256, (c, n) => {
  c.translate(n / 2, n / 2); c.fillStyle = '#fff'; const blob = (x, y, r) => { c.beginPath(); for (let i = 0; i <= 22; i++) { const a = i / 22 * TAU, q = r * (.72 + rnd() * .4); c.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q); } c.fill(); };
  blob(0, 0, n * (.17 + k * .05)); for (let i = 0; i < 34; i++) { const a = rnd() * TAU, d = n * (.12 + rnd() * .34), r = n * .035 * (1.3 - d / n * 2) * (rnd() + .3) + 1; blob(Math.cos(a) * d, Math.sin(a) * d, r); if (rnd() < .35) { c.lineWidth = r * .7; c.strokeStyle = '#fff'; c.beginPath(); c.moveTo(0, 0); c.lineTo(Math.cos(a) * d, Math.sin(a) * d); c.stroke(); } }
}));

// ---------- Materials ----------
const std = (s, color = 0xffffff, o = {}) => { const { bump = 1, ...rest } = o; return new THREE.MeshStandardMaterial({ ...s, color, roughness: 1, metalness: 0, normalScale: new THREE.Vector2(bump, bump), ...rest }); };
const M = {
  stone: std(S.stone, 0xd5d3da), dark: std(S.stone, 0x8a8894), slate: std(S.slate, 0xffffff), wood: std(S.wood, 0xffffff, { side: 2, emissive: 0x15110d }), beam: std(S.wood, 0xb5a598), bark: std(S.bark, 0xd8d0cc), rope: std(S.cloth, 0x5a4a38),
  sail: std(S.cloth, 0x6f6759, { side: 2 }), iron: std(S.metal, 0x8d929c, { metalness: .55 }), black: std(S.metal, 0x34363d, { metalness: .5 }), steel: std(S.metal, 0xdfe5ee, { metalness: .6, roughness: .7 }), brass: std(S.metal, 0xb58a45, { metalness: .6 }),
  leather: std(S.cloth, 0x4a3326), hide: std(S.cloth, 0x2c211b), skin: std(S.flesh, 0x9c7360), pale: std(S.flesh, 0x9a9088), bone: std(S.flesh, 0xcfc3a4), gore: std(S.flesh, 0x7d0d12, { roughness: .45 }), void: new THREE.MeshBasicMaterial({ color: 0x050507 }),
  robeP: std(S.cloth, 0x2b2338, { side: 2 }), robeG: std(S.cloth, 0x22323a, { side: 2 }), robeR: std(S.cloth, 0x35232b, { side: 2 }),
  team: ['#a8742a', '#94182c'].map(c => std(S.cloth, c, { side: 2, emissive: c, emissiveIntensity: .1, bump: 1.6 })),
  candle: new THREE.MeshBasicMaterial({ color: 0xffa04a }), window: new THREE.MeshBasicMaterial({ color: 0xc9651f, side: 2 }), storm: new THREE.MeshBasicMaterial({ color: 0x9fe4ff }), ember: new THREE.MeshBasicMaterial({ color: 0xff3a2a }),
};

// ---------- Model building: pieces that share a material are merged into one mesh ----------
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(), _v = new THREE.Vector3(), _s = new THREE.Vector3(), _c = new THREE.Color();
class Kit {
  constructor(uv = .35) { this.parts = new Map(); this.uv = uv; }
  add(mat, geo, p = [0, 0, 0], r = [0, 0, 0], s = [1, 1, 1]) {
    _m.compose(_v.set(...p), _q.setFromEuler(_e.set(...r)), _s.set(...(Array.isArray(s) ? s : [s, s, s])));
    const g = (geo.index ? geo.toNonIndexed() : geo.clone()).applyMatrix4(_m); if (!this.parts.has(mat)) this.parts.set(mat, []); this.parts.get(mat).push(g); return this;
  }
  build(shadow = true) {
    const out = new THREE.Group();
    for (const [mat, list] of this.parts) {
      const n = list.reduce((a, g) => a + g.attributes.position.count, 0), P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Float32Array(n * 2); let o = 0;
      for (const g of list) { P.set(g.attributes.position.array, o * 3); N.set(g.attributes.normal.array, o * 3); o += g.attributes.position.count; }
      for (let i = 0; i < n; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], a = Math.abs(N[i * 3]), b = Math.abs(N[i * 3 + 1]), c = Math.abs(N[i * 3 + 2]); const [u, v] = b > a && b > c ? [x, z] : a > c ? [z, y] : [x, y]; U[i * 2] = u * this.uv; U[i * 2 + 1] = v * this.uv; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2));
      const m = new THREE.Mesh(g, mat); m.castShadow = shadow && !mat.isMeshBasicMaterial; m.receiveShadow = !mat.isMeshBasicMaterial; out.add(m);
    }
    return out;
  }
}
const box = (x, y, z) => new THREE.BoxGeometry(x, y, z), cyl = (a, b, h, n = 10, open = false) => new THREE.CylinderGeometry(a, b, h, n, 1, open), cap = (r, l) => new THREE.CapsuleGeometry(r, l, 4, 10), ball = (r, a = 14, b = 10) => new THREE.SphereGeometry(r, a, b);
const prism = (half, rise, len) => { const s = new THREE.Shape(); s.moveTo(-half, 0); s.lineTo(half, 0); s.lineTo(0, rise); s.closePath(); return new THREE.ExtrudeGeometry(s, { depth: len, bevelEnabled: false }).translate(0, 0, -len / 2).rotateY(Math.PI / 2); };
const arch = (w, h) => { const s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(w / 2, h * .6); s.quadraticCurveTo(w * .42, h * .85, 0, h); s.quadraticCurveTo(-w * .42, h * .85, -w / 2, h * .6); s.closePath(); return new THREE.ShapeGeometry(s, 5); };
function gable(k, x, len, half, y, rise, over = .35, mat = M.slate, wall = M.stone) {
  const th = Math.atan2(rise, half), L = Math.hypot(half, rise) + over; k.add(wall, prism(half - .05, rise - .06, len - .2), [x, y, 0]);
  for (const s of [1, -1]) k.add(mat, box(len + over * 2, .16, L), [x, y + rise - Math.sin(th) * L / 2 + .06, s * Math.cos(th) * L / 2], [s * th, 0, 0]);
  k.add(M.black, box(len + over * 2, .14, .22), [x, y + rise + .1, 0]);
}
// Windows on both long sides, so a building looks right whichever way it was turned.
const win = (k, x, y, z, w, h, lit) => { for (const s of [1, -1]) { k.add(M.dark, arch(w + .26, h + .22), [x, y - .1, s * (z + .02)], [0, s > 0 ? 0 : Math.PI, 0]); k.add(lit ? M.window : M.void, arch(w, h), [x, y, s * (z + .05)], [0, s > 0 ? 0 : Math.PI, 0]); k.add(M.black, box(.05, h * .9, .04), [x, y + h * .45, s * (z + .07)]); k.add(M.black, box(w, .05, .04), [x, y + h * .4, s * (z + .07)]); } };
const endWin = (k, x, y, w, h, lit) => { for (const s of [1, -1]) { const X = s > 0 ? x[0] : x[1]; k.add(M.dark, arch(w + .26, h + .22), [X + s * .02, y - .1, 0], [0, s * Math.PI / 2, 0]); k.add(lit ? M.window : M.void, arch(w, h), [X + s * .05, y, 0], [0, s * Math.PI / 2, 0]); } };
const rubble = (k, r, n, mat = M.dark) => { for (let i = 0; i < n; i++) { const a = rnd() * TAU, q = r * (.85 + rnd() * .35), z = .15 + rnd() * .35; k.add(mat, box(z, z * .7, z * 1.2), [Math.cos(a) * q, z * .25, Math.sin(a) * q * .75], [rnd(), rnd() * 3, rnd()]); } };

const BUILD = {
  chapel(o, L) {
    const k = new Kit();
    k.add(M.dark, box(11, .4, 7), [0, .2, 0]).add(M.stone, box(7.3, 3.5, 5.6), [1.7, 1.75, 0]); gable(k, 1.7, 7.3, 2.95, 3.5, 2.7);
    for (const x of [-1.2, .7, 2.6, 4.5]) for (const s of [1, -1]) k.add(M.dark, box(.5, 3, .8), [x, 1.5, s * 3.05]).add(M.dark, box(.5, .6, .7), [x, 3.1, s * 2.9], [s * .7, 0, 0]);
    for (const x of [-.25, 1.65, 3.55]) win(k, x, 1.05, 2.8, .75, 2, true); endWin(k, [5.35, -9], 1.2, 1.6, 2.7, true);
    k.add(M.stone, box(3.2, 7.4, 3.2), [-3.7, 3.7, 0]).add(M.dark, box(3.6, .3, 3.6), [-3.7, 5.2, 0]).add(M.dark, box(3.7, .35, 3.7), [-3.7, 7.5, 0]).add(M.slate, new THREE.ConeGeometry(2.35, 5, 4), [-3.7, 10.1, 0], [0, Math.PI / 4, 0]).add(M.black, box(.08, 1.4, .08), [-3.7, 13, 0]).add(M.black, box(.6, .08, .08), [-3.7, 13.2, 0], [0, Math.PI / 4, 0]);
    for (const a of [-1, 1]) for (const b of [-1, 1]) k.add(M.dark, new THREE.ConeGeometry(.28, 1.5, 4), [-3.7 + a * 1.6, 8.3, b * 1.6]);
    win(k, -3.7, 5.55, 1.6, .9, 1.6, false); win(k, -3.7, 2.2, 1.6, .6, 1.8, true); endWin(k, [-9, -5.3], .4, 1.3, 2.6, false); rubble(k, 6, 16);
    L.push([1.7, 1.8, 4.6, 0xff8a3c, 26], [1.7, 1.8, -4.6, 0xff8a3c, 26], [6.7, 1.8, 0, 0xff8a3c, 22]); return k.build();
  },
  house(o, L) {
    const k = new Kit(), lit = rnd() < .7;
    k.add(M.stone, box(6.6, 1.1, 5.2), [0, .55, 0]).add(M.wood, box(6.4, 1.6, 5), [0, 1.8, 0]).add(M.beam, box(7, .22, 5.7), [0, 2.65, 0]).add(M.wood, box(6.8, 1.5, 5.5), [0, 3.45, 0]); gable(k, 0, 6.8, 2.85, 4.2, 2.9, .4, M.slate, M.wood);
    for (const x of [-3.35, -1.1, 1.1, 3.35]) for (const s of [1, -1]) k.add(M.beam, box(.2, 1.6, .16), [x, 3.45, s * 2.8]).add(M.beam, box(.2, 1.7, .16), [x * .95, 1.8, s * 2.55]);
    for (const s of [1, -1]) for (const x of [-2.2, 2.2]) k.add(M.beam, box(.16, 2.2, .14), [x, 3.45, s * 2.8], [0, 0, x > 0 ? .85 : -.85]);
    win(k, 0, 2.95, 2.78, .8, 1, lit); win(k, 2.1, 1.3, 2.52, .7, 1, lit); endWin(k, [3.42, -3.42], 2.95, .9, 1.1, lit); for (const s of [1, -1]) k.add(M.void, arch(1.1, 2.1), [-1.5, .1, s * 2.63], [0, s > 0 ? 0 : Math.PI, 0]);
    k.add(M.dark, box(.9, 4.4, .9), [2, 5.6, -.9]).add(M.dark, box(1.1, .25, 1.1), [2, 7.8, -.9]); rubble(k, 3.9, 9);
    if (lit) L.push([1, 1.8, 3.9, 0xff8a3c, 20], [1, 1.8, -3.9, 0xff8a3c, 20]); return k.build();
  },
  crypt(o, L) {
    const k = new Kit(); k.add(M.dark, box(5.4, .35, 4.6), [0, .17, 0]).add(M.dark, box(5, .3, 4.2), [0, .45, 0]).add(M.stone, box(3.9, 2.3, 3.2), [0, 1.7, 0]).add(M.dark, box(4.9, .35, 4.1), [0, 3, 0]); gable(k, 0, 4.7, 1.95, 3.15, 1.1, .15, M.dark, M.stone);
    for (const x of [-2.1, -.75, .75, 2.1]) for (const s of [1, -1]) k.add(M.stone, cyl(.17, .21, 2.3, 10), [x, 1.7, s * 1.8]).add(M.dark, box(.5, .16, .5), [x, 2.8, s * 1.8]).add(M.dark, box(.5, .16, .5), [x, .65, s * 1.8]);
    for (const s of [1, -1]) { k.add(M.void, arch(1, 2), [0, .6, s * 1.62], [0, s > 0 ? 0 : Math.PI, 0]); for (let i = -2; i <= 2; i++) k.add(M.black, box(.05, 1.75, .05), [i * .2, 1.45, s * 1.66]); for (const x of [-1.5, 1.5]) k.add(M.bone, cyl(.06, .07, .26, 6), [x, .73, s * 2.15]).add(M.candle, ball(.05, 6, 5), [x, .92, s * 2.15]); }
    k.add(M.black, box(.1, 1, .1), [0, 4.7, 0]).add(M.black, box(.1, .1, .6), [0, 4.85, 0]); rubble(k, 3.1, 8); L.push([0, 1.1, 2.9, 0xffa050, 14], [0, 1.1, -2.9, 0xffa050, 14]); return k.build();
  },
  tower(o, L) {
    const k = new Kit(); k.add(M.dark, cyl(2.75, 3, .8, 18), [0, .4, 0]).add(M.stone, cyl(2.15, 2.55, 7.4, 18), [0, 3.9, 0]).add(M.dark, cyl(2.75, 2.2, .7, 18), [0, 7.7, 0]).add(M.dark, cyl(2.75, 2.75, .3, 18), [0, 8.1, 0]);
    for (let i = 0; i < 12; i++) { if (i === 4 || i === 5 || i === 9) continue; const a = i / 12 * TAU; k.add(M.stone, box(.5, .9, .8), [Math.cos(a) * 2.45, 8.6, Math.sin(a) * 2.45], [0, -a, 0]); }
    for (let i = 0; i < 4; i++) { const a = i * TAU / 4 + Math.PI / 4; for (const [y, h, r] of [[4.8, 1.5, 2.3], [1.6, 1.7, 2.5]]) k.add(i % 2 ? M.window : M.void, arch(.55, h), [Math.cos(a) * r, y, Math.sin(a) * r], [0, Math.PI / 2 - a, 0]); }
    k.add(M.black, cyl(.7, .4, .5, 10), [0, 8.5, 0]).add(M.ember, ball(.5, 10, 6), [0, 8.75, 0], [0, 0, 0], [1, .5, 1]); rubble(k, 3.2, 14); L.push([0, 9.4, 0, 0xff5a28, 40], [2.6, 2, 2.6, 0xff8a3c, 16]); return k.build();
  },
  ship(o, L) {
    const k = new Kit(.45), W = s => 2.1 * Math.pow(1 - Math.pow(Math.abs(s), 2.6), .6) + .06, sheer = s => 2.5 + 1.5 * s * s, N = 26, R = 9;
    const pt = (s, r) => { const a = r / R * Math.PI, w = W(s), h = sheer(s); return [s * 6.8, h * (1 - Math.pow(Math.sin(a), .7)), -Math.cos(a) * w]; }, P = [];
    for (let i = 0; i < N; i++) for (let j = 0; j < R; j++) { const hole = lat(i, j, 300) > .8 && j !== 4; if (hole) continue; const a = pt(i / N * 2 - 1, j), b = pt((i + 1) / N * 2 - 1, j), c = pt((i + 1) / N * 2 - 1, j + 1), d = pt(i / N * 2 - 1, j + 1); P.push(...a, ...b, ...c, ...a, ...c, ...d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.computeVertexNormals(); k.add(M.wood, g);
    for (let i = 1; i < 12; i++) { const s = i / 6 - 1; for (let j = 0; j < R; j++) { const a = new THREE.Vector3(...pt(s, j)), b = new THREE.Vector3(...pt(s, j + 1)), m = a.clone().add(b).multiplyScalar(.5), d = b.clone().sub(a); _q.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()); const e = new THREE.Euler().setFromQuaternion(_q); k.add(M.beam, box(.2, d.length() + .1, .2), [m.x, m.y + .02, m.z * 1.02], [e.x, e.y, e.z]); } if (i > 6 || i % 2) k.add(M.beam, box(.18, .18, W(s) * 2), [s * 6.8, sheer(s) - .5, 0]); }
    for (let i = 0; i < 9; i++) if (i !== 3 && i !== 4) k.add(M.wood, box(.62, .1, W((i - 4) / 4.6) * 1.9), [(i - 4) * 1.45, sheer((i - 4) / 4.6) - .4, 0]);
    k.add(M.beam, cyl(.17, .26, 9.5, 9), [-1.2, 5.4, .5], [.13, 0, .16]).add(M.beam, cyl(.09, .12, 5.4, 7), [-2, 7.4, 1], [Math.PI / 2 + .13, 0, .1]).add(M.beam, cyl(.16, .2, 3, 8), [3.4, 3.4, 0], [0, 0, -.35]).add(M.beam, cyl(.1, .18, 3.8, 8), [7.9, 4.7, 0], [0, 0, -1.05]);
    const sail = new THREE.PlaneGeometry(4.6, 3.6, 12, 10), sp = [], src = sail.toNonIndexed().attributes.position; for (let i = 0; i < src.count; i += 3) { const cx = (src.getX(i) + src.getX(i + 1)) / 2, cy = src.getY(i); if (cy < -.2 && lat(Math.round(cx * 2 + 20), Math.round(cy * 1.2 + 9), 310) > .42 || lat(Math.round(cx * 3 + 20), Math.round(cy * 3 + 20), 311) > .9) continue; for (let j = 0; j < 3; j++) { const x = src.getX(i + j), y = src.getY(i + j); sp.push(Math.sin(x * 1.3 + y) * .3 + (1.8 - y) * .12, y, x); } }
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(sp, 3)); sg.computeVertexNormals(); k.add(M.sail, sg, [-2, 5.5, 1], [.13, 0, .1]);
    for (const [x, z] of [[3, 0], [5, .6], [-5, -.5]]) k.add(M.rope, cyl(.025, .025, 6, 4), [x * .5 - .8, 5, z], [0, 0, x > 0 ? .75 : -.7]);
    rubble(k, 5.5, 14, M.beam); k.add(M.black, box(.2, .3, .2), [6.6, 4.3, .5]).add(M.candle, ball(.09, 8, 6), [6.6, 4.3, .6]); L.push([6.6, 4.4, .9, 0x6fd6a0, 18]);
    const out = k.build(); out.rotation.z = .035; out.position.y = -.35; const w = new THREE.Group(); w.add(out); return w;
  },
  tree(o, L) {
    const k = new Kit(.6), up = new THREE.Vector3(0, 1, 0);
    const grow = (p, d, len, r, n) => { const q = p.clone().addScaledVector(d, len); _q.setFromUnitVectors(up, d); const e = new THREE.Euler().setFromQuaternion(_q), m = p.clone().add(q).multiplyScalar(.5); k.add(M.bark, cyl(r * .68, r, len * 1.06, n > 3 ? 10 : 6), m.toArray(), [e.x, e.y, e.z]); if (n <= 0) return; const c = n > 3 ? 3 : 2 + (rnd() > .6 ? 1 : 0); for (let i = 0; i < c; i++) grow(q, d.clone().add(new THREE.Vector3(rnd() * 2 - 1, rnd() * .75 - .12, rnd() * 2 - 1).multiplyScalar(.85)).normalize(), len * (.66 + rnd() * .16), r * .62, n - 1); };
    grow(new THREE.Vector3(0, -.1, 0), new THREE.Vector3(.08, 1, .05).normalize(), 3.1, .72, 5); for (let i = 0; i < 7; i++) { const a = i / 7 * TAU + rnd(); k.add(M.bark, new THREE.ConeGeometry(.3, 2, 6), [Math.cos(a) * .85, .12, Math.sin(a) * .85], [Math.sin(a) * 1.35, 0, -Math.cos(a) * 1.35]); }
    k.add(M.rope, cyl(.02, .02, 1.6, 4), [1.7, 4, 1.4]).add(M.black, box(.3, .42, .3), [1.7, 3.1, 1.4]).add(M.candle, box(.18, .26, .31), [1.7, 3.1, 1.4]).add(M.candle, box(.31, .26, .18), [1.7, 3.1, 1.4]); L.push([1.7, 2.9, 1.6, 0xffa050, 20]); return k.build();
  },
};

// ---------- Characters: jointed figures facing +x, scaled up a little so they read from above ----------
function robe(top, bot, h, folds = 7) { const g = new THREE.CylinderGeometry(top, bot, h, 28, 5, true), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), a = Math.atan2(z, x), k = 1 + Math.sin(a * folds) * .1 * (.5 - p.getY(i) / h); p.setXYZ(i, x * k, p.getY(i) + (p.getY(i) < -h * .45 ? (lat(Math.round(a * 5 + 20), 3, 320) - .4) * .16 : 0), z * k); } g.computeVertexNormals(); return g; }
function person(cls, team) {
  const root = new THREE.Group(), body = new THREE.Group(); root.add(body); body.scale.setScalar(1.3);
  const T = M.team[team], J = (y, z = 0, x = 0, parent = body) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); return g; };
  const legL = J(.92, .13), legR = J(.92, -.13), torso = J(.95), big = cls === 'mill', head = J(big ? .7 : .64, 0, .02, torso), armL = J(.52, big ? .33 : .25, 0, torso), armR = J(.52, big ? -.33 : -.25, 0, torso), K = () => new Kit(1.4);
  for (const l of [legL, legR]) l.add(K().add(big ? M.hide : M.leather, cap(big ? .115 : .085, .34), [0, -.22, 0]).add(M.hide, cap(big ? .1 : .075, .34), [.01, -.6, 0]).add(M.black, box(.27, .1, .13), [.06, -.86, 0]).add(big ? M.iron : M.hide, cap(.1, .1), [.03, -.45, 0]).build());
  const ex = { cape: null, glow: null, tick: null };
  if (cls === 'mill') {
    torso.add(K().add(M.skin, cap(.25, .24), [0, .32, 0], [0, 0, 0], [.85, 1, 1.18]).add(M.hide, cap(.235, .2), [.03, .2, 0], [0, 0, 0], [.9, 1, 1.1]).add(M.leather, box(.06, .9, .42), [.23, -.02, 0], [0, 0, .06]).add(M.gore, box(.02, .34, .26), [.265, .1, .03], [0, 0, .06]).add(M.iron, cyl(.27, .27, .1, 14), [0, 0, 0], [0, 0, 0], [.9, 1, 1.1]).add(T, box(.05, .6, .16), [-.24, -.22, 0]).add(T, box(.03, .1, .52), [.23, .36, 0], [.5, 0, 0]).add(M.iron, ball(.17), [0, .55, .33], [0, 0, 0], [1, .8, 1]).add(M.black, new THREE.ConeGeometry(.05, .2, 6), [0, .72, .36]).add(M.black, new THREE.ConeGeometry(.045, .17, 6), [.1, .69, .36]).add(M.rope, cyl(.03, .03, .75, 6), [.12, .35, 0], [.9, 0, 0]).build());
    head.add(K().add(M.iron, cyl(.125, .15, .29, 12), [0, .1, 0]).add(M.iron, ball(.126), [0, .24, 0], [0, 0, 0], [1, .6, 1]).add(M.void, box(.05, .035, .2), [.125, .14, 0]).add(M.black, box(.04, .32, .05), [.135, .08, 0]).add(M.black, cyl(.012, .012, .1, 4), [.14, .02, .05]).build());
    for (const a of [armL, armR]) a.add(K().add(M.skin, cap(.095, .2), [0, -.14, 0]).add(M.skin, cap(.08, .2), [.05, -.42, 0], [0, 0, .25]).add(M.leather, cyl(.095, .085, .22, 9), [.06, -.44, 0], [0, 0, .25]).add(M.skin, ball(.08), [.11, -.6, 0]).build());
    const w = J(-.6, 0, .11, armR), b = new THREE.Shape(); b.moveTo(0, -.1); b.lineTo(1.7, -.2); b.lineTo(1.95, .06); b.lineTo(1.5, .16); b.lineTo(1.42, .1); b.lineTo(1.0, .14); b.lineTo(.96, .09); b.lineTo(0, .1);
    w.add(K().add(M.leather, cyl(.035, .035, .55, 7), [-.05, 0, 0], [0, 0, Math.PI / 2]).add(M.brass, box(.08, .34, .1), [.24, 0, 0]).add(M.steel, new THREE.ExtrudeGeometry(b, { depth: .035, bevelEnabled: true, bevelThickness: .012, bevelSize: .015, bevelSegments: 1 }), [.27, 0, -.018]).add(M.gore, box(.5, .16, .066), [1.6, -.05, 0]).build()); w.rotation.z = .7; ex.weapon = w;
  } else {
    const robeM = { lamp: M.robeP, kite: M.robeG, fossil: M.robeR }[cls];
    const t = K().add(robeM, cap(.18, .3), [0, .3, 0], [0, 0, 0], [.85, 1, 1.15]).add(robeM, robe(.19, cls === 'lamp' ? .34 : .4, .95), [0, -.38, 0]).add(M.leather, cyl(.2, .2, .08, 12), [0, .06, 0], [0, 0, 0], [.92, 1, 1.12]).add(T, box(.03, .75, .15), [.2, -.32, 0], [0, 0, .17]).add(T, cyl(.2, .24, .13, 12, true), [0, .54, 0], [0, 0, 0], [.95, 1, 1.25]);
    for (const a of [armL, armR]) a.add(K().add(robeM, cyl(.07, .1, .34, 9), [0, -.14, 0]).add(robeM, cyl(.08, .13, .3, 9), [.05, -.42, 0], [0, 0, .25]).add(M.pale, ball(.055), [.11, -.6, 0]).build());
    if (cls === 'lamp') {
      for (const z of [-.12, 0, .12]) t.add(M.black, cyl(.035, .035, .15, 7), [.19, .0, z]).add(M.storm, cyl(.026, .026, .1, 7), [.2, 0, z]);
      head.add(K().add(M.hide, ball(.14), [0, .1, 0]).add(M.leather, new THREE.ConeGeometry(.075, .34, 8), [.2, .05, 0], [0, 0, -Math.PI / 2 - .35]).add(M.brass, cyl(.04, .04, .04, 8), [.11, .14, .06], [0, .4, Math.PI / 2]).add(M.brass, cyl(.04, .04, .04, 8), [.11, .14, -.06], [0, -.4, Math.PI / 2]).add(M.storm, ball(.026, 6, 5), [.135, .14, .067]).add(M.storm, ball(.026, 6, 5), [.135, .14, -.067]).add(M.black, cyl(.33, .34, .025, 20), [0, .2, 0], [0, 0, .06]).add(M.black, cyl(.12, .16, .24, 12), [0, .32, 0]).add(T, cyl(.163, .165, .05, 12), [0, .235, 0]).build());
      const w = J(-.6, 0, .11, armR); w.add(K().add(M.beam, cyl(.022, .028, 1.9, 7), [0, .1, 0]).add(M.black, new THREE.TorusGeometry(.13, .018, 5, 12, Math.PI * 1.2), [.1, 1.08, 0]).add(M.black, cyl(.09, .1, .03, 8), [.2, .72, 0]).add(M.black, new THREE.ConeGeometry(.11, .1, 8), [.2, 1.0, 0]).add(M.storm, cyl(.06, .06, .22, 8), [.2, .84, 0]).build()); ex.weapon = w; ex.staff = 1; ex.glow = [0x86d4ff, w, .2, .84];
    } else if (cls === 'kite') {
      head.add(K().add(robeM, new THREE.SphereGeometry(.19, 14, 10, 0, TAU, 0, 2.1), [-.02, .1, 0], [0, 0, .35], [1.05, 1.15, 1]).add(M.void, ball(.135), [.055, .08, 0]).add(M.pale, ball(.1), [.07, .05, 0], [0, 0, 0], [.75, 1, .85]).add(M.storm, ball(.017, 6, 5), [.145, .085, .035]).add(M.storm, ball(.017, 6, 5), [.145, .085, -.035]).build());
      const w = J(-.6, 0, .11, armR); w.add(K().add(M.beam, cyl(.03, .03, .4, 7), [0, 0, 0], [Math.PI / 2, 0, 0]).add(M.rope, cyl(.06, .06, .16, 9), [0, 0, 0], [Math.PI / 2, 0, 0]).build()); ex.weapon = w;
      // The kite: a flayed black wing on a tether
      const kite = new THREE.Group(), s = new THREE.Shape(); s.moveTo(.75, 0); s.lineTo(.1, .55); s.lineTo(-.05, .4); s.lineTo(-.3, .5); s.lineTo(-.35, .25); s.lineTo(-.8, .1); s.lineTo(-.65, 0); s.lineTo(-.8, -.1); s.lineTo(-.35, -.25); s.lineTo(-.3, -.5); s.lineTo(-.05, -.4); s.lineTo(.1, -.55); s.closePath();
      kite.add(K().add(robeM, new THREE.ShapeGeometry(s), [0, 0, 0], [Math.PI / 2, 0, 0]).add(T, box(.5, .012, .05), [.3, .02, 0]).add(M.bone, cyl(.022, .022, 1.55, 6), [0, .02, 0], [0, 0, Math.PI / 2]).add(M.bone, cyl(.02, .02, 1.1, 6), [.1, .02, 0], [Math.PI / 2, 0, 0]).add(M.bone, ball(.09), [.75, .03, 0], [0, 0, 0], [1.2, .8, .8]).build()); root.add(kite);
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]), new THREE.LineBasicMaterial({ color: 0x9a958a, transparent: true, opacity: .6 })); line.frustumCulled = false; root.add(line);
      ex.tick = t => { kite.position.set(-.9 + Math.sin(t * .9) * .25, 4.1 + Math.sin(t * 1.7) * .18, Math.sin(t * .7) * .5); kite.rotation.set(Math.sin(t * 1.9) * .35, Math.sin(t * .8) * .3, .3 + Math.sin(t * 1.3) * .12); const p = line.geometry.attributes.position; p.setXYZ(0, .2, 1.1, -.3); p.setXYZ(1, kite.position.x, kite.position.y, kite.position.z); p.needsUpdate = true; };
    } else {
      const horn = s => { const pts = []; for (let i = 0; i <= 14; i++) { const a = i / 14 * 4.6, q = .17 * (1 - i / 22); pts.push(new THREE.Vector3(-.03 - Math.sin(a) * q, .14 + Math.cos(a) * q - .05, s * (.1 + i * .012))); } return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 18, .032, 6); };
      head.add(K().add(robeM, new THREE.SphereGeometry(.17, 14, 10, 0, TAU, 0, 2.1), [-.04, .08, 0], [0, 0, .3], [1.05, 1.1, 1]).add(M.bone, ball(.115), [.04, .14, 0], [0, 0, 0], [1.1, .85, .9]).add(M.bone, cyl(.045, .08, .24, 8), [.17, .07, 0], [0, 0, 1.15]).add(M.void, ball(.034, 7, 6), [.12, .15, .06]).add(M.void, ball(.034, 7, 6), [.12, .15, -.06]).add(M.ember, ball(.014, 5, 4), [.142, .152, .066]).add(M.ember, ball(.014, 5, 4), [.142, .152, -.066]).add(M.bone, horn(1)).add(M.bone, horn(-1)).build());
      for (let i = 0; i < 5; i++) t.add(M.bone, new THREE.ConeGeometry(.032, .3 - i * .03, 6), [-.2, .52 - i * .11, 0], [0, 0, 1.25]); for (let i = 0; i < 3; i++) for (const s of [1, -1]) t.add(M.bone, new THREE.TorusGeometry(.13, .016, 5, 9, 2), [.06, .42 - i * .085, s * .05], [0, s > 0 ? -1.2 : 1.9, .3]);
      const w = J(-.6, 0, .11, armR), c = new THREE.CatmullRomCurve3([new THREE.Vector3(0, -.8, 0), new THREE.Vector3(.05, 0, 0), new THREE.Vector3(.02, .7, 0), new THREE.Vector3(.2, 1.25, 0)]); w.add(K().add(M.bone, new THREE.TubeGeometry(c, 14, .034, 7)).add(M.bone, new THREE.ConeGeometry(.036, .32, 7), [.26, 1.39, 0], [0, 0, -.35]).add(M.rope, cyl(.05, .05, .26, 8), [.05, 0, 0]).add(T, box(.02, .3, .09), [.06, .82, .03]).build()); ex.weapon = w; ex.staff = 1;
    }
    torso.add(t.build());
  }
  { // Cape in crew colours, moved every frame
    const g = new THREE.PlaneGeometry(big ? .5 : .62, big ? .85 : 1.12, 5, 7), m = new THREE.Mesh(g, T); g.rotateY(-Math.PI / 2); g.translate(0, -.5 * (big ? .85 : 1.12), 0); m.position.set(big ? -.24 : -.2, .55, 0); m.castShadow = true; torso.add(m); ex.cape = { m, base: g.attributes.position.array.slice() };
  }
  return { root, body, torso, head, armL, armR, legL, legR, ...ex, phase: Math.random() * 9 };
}
function pose(r, o) {
  const { t, move, swing, spin, vault, stun } = o, w = t * 10 + r.phase, s = move ? Math.sin(w) : 0, br = Math.sin(t * 1.8 + r.phase) * .02;
  r.legL.rotation.z = vault ? .9 : s * .75; r.legR.rotation.z = vault ? -.4 : -s * .75; r.body.position.y = (move ? Math.abs(Math.cos(w)) * .06 : 0) + (vault ? Math.sin(vault * Math.PI) * 2.6 : 0); r.torso.rotation.set(0, move ? s * .12 : 0, (move ? -.16 : -.04) + br + (stun ? -.35 : 0)); r.head.rotation.set(0, 0, stun ? -.5 + Math.sin(t * 9) * .1 : .04);
  r.armL.rotation.set(0, 0, move ? -s * .6 : .12 + br); r.armR.rotation.set(0, 0, r.staff ? .55 + (move ? s * .12 : 0) : move ? s * .35 : .25 + br); if (r.staff) r.weapon.rotation.z = -.55 - (move ? s * .12 : 0) + (move ? .1 : 0);
  if (!r.staff && r.weapon && !o.mill) r.weapon.rotation.z = 0;
  if (swing > 0) { const a = Math.sin(Math.min(1, swing * 1.15) * Math.PI); if (o.mill) { const q = swing < .4 ? swing / .4 : 1, d = swing < .4 ? 0 : Math.min(1, (swing - .4) / .22); r.armR.rotation.z = mix(.25, 2.9, q) - d * 2.6; r.armL.rotation.z = r.armR.rotation.z * .9; r.torso.rotation.y = mix(0, -.7, q) + d * 1.4; r.torso.rotation.z = -.04 + q * .15 - d * .6; r.weapon.rotation.z = mix(.7, .3, q); } else { r.armR.rotation.z = .55 + a * 1.1; r.armL.rotation.z = .12 + a * 1.7; r.torso.rotation.z -= a * .14; if (r.staff) r.weapon.rotation.z = -.55 - a * 1.4; } }
  if (vault) { r.armR.rotation.z = r.armL.rotation.z = 2.6; }
  if (spin) { r.armR.rotation.set(-1.45, 0, 0); r.armL.rotation.set(1.45, 0, 0); r.torso.rotation.set(0, 0, -.1); r.weapon.rotation.set(0, Math.PI / 2, -Math.PI / 2); } else if (o.mill) { r.weapon.rotation.x = r.weapon.rotation.y = 0; if (!(swing > 0)) r.weapon.rotation.z = .7; }
  if (r.cape) { const p = r.cape.m.geometry.attributes.position, b = r.cape.base, k = spin ? 1.1 : vault ? .9 : move ? .55 : .12; for (let i = 0; i < p.count; i++) { const y = -b[i * 3 + 1], z = b[i * 3 + 2]; p.setXYZ(i, -y * k - Math.sin(t * (move ? 9 : 2.4) + y * 4 + z * 3) * .07 * y, -y * (1 - k * .3), z * (1 + y * .35)); } p.needsUpdate = true; r.cape.m.geometry.computeVertexNormals(); }
  r.tick?.(t);
}

// ---------- Particles ----------
class Particles {
  constructor(n, add) {
    this.n = n; this.i = 0; const mk = k => new Float32Array(n * k); this.p = mk(3); this.v = mk(3); this.c = mk(4); this.s = mk(1); this.life = mk(1); this.max = mk(1); this.g = mk(1); this.a = mk(1); this.blood = new Uint8Array(n);
    const g = this.geo = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(this.p, 3)); g.setAttribute('col', new THREE.BufferAttribute(this.c, 4)); g.setAttribute('size', new THREE.BufferAttribute(this.s, 1));
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, uniforms: { map: { value: glowTex }, k: { value: 1 }, hard: { value: add ? 0 : 1 } }, vertexShader: 'attribute vec4 col;attribute float size;varying vec4 c;uniform float k;void main(){c=col;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_PointSize=size*k;}', fragmentShader: 'uniform sampler2D map;uniform float hard;varying vec4 c;void main(){float a=texture2D(map,gl_PointCoord).a;a=mix(a,smoothstep(.15,.5,a),hard*step(.9,c.a));gl_FragColor=vec4(c.rgb,min(1.,c.a)*a);\n#include <colorspace_fragment>\n}' });
    this.mesh = new THREE.Points(g, this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = add ? 6 : 5;
  }
  add(x, y, z, vx, vy, vz, col, size, life, grav = 0, alpha = 1, blood = 0) { const i = this.i = (this.i + 1) % this.n, j = i * 3; this.p[j] = x; this.p[j + 1] = y; this.p[j + 2] = z; this.v[j] = vx; this.v[j + 1] = vy; this.v[j + 2] = vz; _c.set(col); this.c[i * 4] = _c.r; this.c[i * 4 + 1] = _c.g; this.c[i * 4 + 2] = _c.b; this.a[i] = alpha; this.s[i] = size; this.life[i] = this.max[i] = life; this.g[i] = grav; this.blood[i] = blood; }
  step(dt, land) {
    for (let i = 0; i < this.n; i++) { if (this.life[i] <= 0) { this.c[i * 4 + 3] = 0; continue; } const j = i * 3; this.life[i] -= dt; this.v[j + 1] -= this.g[i] * dt; for (let k = 0; k < 3; k++) this.p[j + k] += this.v[j + k] * dt; this.c[i * 4 + 3] = this.life[i] <= 0 ? 0 : this.blood[i] ? 1 : this.a[i] * Math.min(.89, this.life[i] / this.max[i] * 1.6); if (this.blood[i] && this.p[j + 1] < .04) { land(this.p[j], this.p[j + 2], this.s[i]); this.life[i] = 0; this.c[i * 4 + 3] = 0; } }
    this.geo.attributes.position.needsUpdate = this.geo.attributes.col.needsUpdate = this.geo.attributes.size.needsUpdate = true;
  }
}

// ---------- The scene ----------
export function createScene(canvas) {
  const gl = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.35; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; gl.setClearColor(0x04070a);
  const scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 260), time = { value: 0 }, uR = { value: Sim.ARENA };
  const moon = new THREE.DirectionalLight(0xa9bfe0, 2.1); moon.castShadow = true; Object.assign(moon.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 110 }); moon.shadow.bias = -.0006; moon.shadow.normalBias = .04; moon.shadow.mapSize.set(2048, 2048);
  const own = new THREE.PointLight(0xffb27a, 26, 15, 1.7), pool = Array.from({ length: 7 }, () => new THREE.PointLight(0xffffff, 0, 13, 1.8)); scene.add(moon, moon.target, new THREE.HemisphereLight(0x5a6c88, 0x1c1614, 1.25), own, ...pool);

  // Ground: mud and old paving blended by a per-vertex mask, with large-scale stains so no two places look alike
  const PLAZAS = [[0, 0, 9], [Sim.SPAWN, -Sim.SPAWN, 7], [-Sim.SPAWN, Sim.SPAWN, 7], [48, 48, 7], [-48, -48, 7]];
  {
    const g = new THREE.PlaneGeometry(224, 224, 224, 224).rotateX(-Math.PI / 2), p = g.attributes.position, a = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getZ(i); let k = 0; for (const q of PLAZAS) k = Math.max(k, sstep(q[2] + 2, q[2] - 2, Math.hypot(x - q[0], y - q[1]))); for (const o of Sim.SOLIDS) if (o.kind !== 'tree' && o.kind !== 'ship') k = Math.max(k, sstep(3.4, .6, Sim.gap(o, x, y).d) * .85);
      const road = Math.abs(Math.sin(x * .045 + Math.sin(y * .03) * 1.4) * 14 - y * .35 + x * .35); k = Math.max(k, sstep(3, 1.4, road) * .72); a[i * 3] = k; a[i * 3 + 1] = .62 + fbm(x / 224 + .5, y / 224 + .5, 9, 400, 4) * .85; a[i * 3 + 2] = sstep(.42, .62, fbm(x / 224 + .5, y / 224 + .5, 14, 420, 4)); p.setY(i, (fbm(x / 224 + .5, y / 224 + .5, 40, 440, 2) - .4) * .12);
    }
    g.computeVertexNormals(); g.setAttribute('aMix', new THREE.BufferAttribute(a, 3)); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, p.getX(i) / 5.5, p.getZ(i) / 5.5);
    const mat = std(S.mud, 0xffffff, { bump: 1.1 }); mat.onBeforeCompile = s => {
      s.uniforms.tC = { value: S.cobble.map }; s.uniforms.tN = { value: S.cobble.normalMap }; s.vertexShader = 'attribute vec3 aMix;varying vec3 vMx;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvMx=aMix;');
      s.fragmentShader = 'uniform sampler2D tC,tN;varying vec3 vMx;\n' + s.fragmentShader.replace('#include <map_fragment>', 'vec4 mA=texture2D(map,vMapUv),mB=texture2D(tC,vMapUv*1.15);float mk=smoothstep(.38,.6,vMx.x+(mB.a-.55)*.55);vec3 grass=mA.rgb*vec3(.86,1.06,.72);diffuseColor.rgb*=mix(mix(mA.rgb,grass,vMx.z),mB.rgb*.9,mk)*vMx.y*1.35;')
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,mix(.42,.85,mB.a),mk);').replace('#include <normal_fragment_maps>', 'vec3 mapN=mix(texture2D(normalMap,vNormalMapUv).xyz,texture2D(tN,vNormalMapUv*1.15).xyz,mk)*2.-1.;mapN.xy*=normalScale;normal=normalize(tbn*mapN);');
    };
    const m = new THREE.Mesh(g, mat); m.receiveShadow = true; scene.add(m);
  }
  // The tide: black water with a hole where the island is still dry
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(420, 420).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: time, R: uR, n: { value: noiseTex } }, vertexShader: 'varying vec2 w;void main(){w=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'varying vec2 w;uniform float t,R;uniform sampler2D n;void main(){float a=texture2D(n,w*.045+vec2(t*.012,t*.008)).r,b=texture2D(n,w*.11-vec2(t*.02,t*.013)).g,c=texture2D(n,w*.31+vec2(-t*.03,t*.02)).r;float d=length(w)-R+(a-.5)*2.2+sin(t*.8+a*6.)*.18;if(d<0.)discard;float wv=a*.5+b*.35+c*.15;vec3 col=mix(vec3(.004,.012,.016),vec3(.025,.06,.066),smoothstep(.35,.75,wv));col+=vec3(.35,.45,.5)*pow(smoothstep(.56,.8,b*.6+c*.45),3.)*.55;float f=smoothstep(.55,0.,d)+smoothstep(.28,0.,abs(d-1.3-a))*.45;col+=vec3(.42,.47,.46)*f*(.35+c*.8);gl_FragColor=vec4(col,max(f*.8,mix(.62,.985,smoothstep(0.,7.,d))));\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); sea.position.y = .1; sea.renderOrder = 2; scene.add(sea);

  // Big things
  const emit = [], solids = Sim.SOLIDS.map(o => { const L = [], g = BUILD[o.kind](o, L); g.position.set(o.x, 0, o.y); g.rotation.y = -o.a; scene.add(g); g.updateMatrixWorld(true); for (const [x, y, z, c, i] of L) { const v = new THREE.Vector3(x, y, z).applyMatrix4(g.matrixWorld); emit.push({ x: v.x, y: v.y, z: v.z, c, i, f: rnd() * 9 }); } return { o, g, fade: 1 }; });
  const free = (x, y, d) => Math.hypot(x, y) < Sim.ARENA - 1 && !Sim.SOLIDS.some(o => Math.hypot(o.x - x, o.y - y) < o.b + d + 1 && Sim.gap(o, x, y).d < d);
  // Small things that do not block: graves, bones, dead grass
  const scatter = (geo, mat, n, d, fn, shadow) => { const m = new THREE.InstancedMesh(geo, mat, n); let i = 0; for (let k = 0; k < n * 12 && i < n; k++) { const a = rnd() * TAU, q = Math.sqrt(rnd()) * (Sim.ARENA - 2), x = Math.cos(a) * q, y = Math.sin(a) * q; if (!free(x, y, d)) continue; const r = fn(x, y); if (!r) continue; _m.compose(_v.set(x, r[0], y), _q.setFromEuler(_e.set(r[1], r[2], r[3])), _s.setScalar(r[4])); m.setMatrixAt(i++, _m); } m.count = i; m.castShadow = !!shadow; m.receiveShadow = true; m.frustumCulled = false; scene.add(m); };
  const one = (k, mat) => k.build().children.find(c => c.material === mat).geometry;
  const yard = (x, y) => fbm(x / 210 + .5, y / 210 + .5, 11, 460, 2) > .47;
  { const s = arch(.75, 1.05), g = new THREE.ExtrudeGeometry(new THREE.Shape(s.parameters.shapes.getPoints(5)), { depth: .16, bevelEnabled: true, bevelSize: .03, bevelThickness: .03, bevelSegments: 1 }); scatter(one(new Kit(.8).add(M.dark, g, [0, 0, -.08]).add(M.dark, box(1, .16, .4), [0, .05, 0]), M.dark), M.dark, 230, 1.2, (x, y) => yard(x, y) && [-.03, (rnd() - .5) * .3, Math.PI / 4 + (rnd() - .5) * .5 + (rnd() > .5 ? Math.PI / 2 : 0), (rnd() - .5) * .3, .8 + rnd() * .35], true); }
  { const g = new Kit(1).add(M.black, box(.07, 1.3, .07), [0, .6, 0]).add(M.black, box(.6, .07, .07), [0, .9, 0]); scatter(one(g, M.black), M.black, 90, 1, (x, y) => yard(x, y) && [0, (rnd() - .5) * .3, rnd() * 3, (rnd() - .5) * .4, .9], true); }
  { const g = new Kit(1).add(M.bone, ball(.12, 8, 6), [0, .09, 0], [0, 0, 0], [1.2, .9, .9]).add(M.bone, box(.1, .05, .12), [.12, .03, 0]).add(M.bone, cyl(.022, .022, .5, 5), [.1, .03, .3], [Math.PI / 2, 0, .8]).add(M.bone, cyl(.022, .022, .42, 5), [-.2, .03, .2], [Math.PI / 2, 0, -.5]); for (let i = 0; i < 4; i++) g.add(M.bone, new THREE.TorusGeometry(.14, .014, 4, 7, 2.4), [-.3 - i * .08, .02, -.1], [0, 1.57, 0]); scatter(one(g, M.bone), M.bone, 260, .6, () => [.01, 0, rnd() * TAU, 0, .8 + rnd() * .5]); }
  { const P = []; for (let i = 0; i < 9; i++) { const a = rnd() * TAU, q = rnd() * .22, x = Math.cos(a) * q, z = Math.sin(a) * q, h = .25 + rnd() * .4, lx = (rnd() - .5) * .4, lz = (rnd() - .5) * .4, w = .025; P.push(x - w, 0, z, x + w, 0, z + w, x + lx, h, z + lz); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); scatter(g, new THREE.MeshStandardMaterial({ color: 0x4a4a34, roughness: 1, side: 2 }), 5200, .3, (x, y) => fbm(x / 210 + .5, y / 210 + .5, 16, 470, 3) > .42 && [0, 0, rnd() * TAU, 0, .7 + rnd() * .9]); }
  for (const [px, py, r] of PLAZAS) for (let i = 0; i < 4; i++) { const a = i * TAU / 4 + Math.PI / 4, x = px + Math.cos(a) * r, y = py + Math.sin(a) * r; if (!free(x, y, .5)) continue; const g = new Kit(1).add(M.black, cyl(.05, .07, 1.3, 6), [0, .6, 0]).add(M.black, cyl(.36, .2, .3, 9), [0, 1.35, 0]).add(M.ember, ball(.27, 9, 6), [0, 1.5, 0], [0, 0, 0], [1, .45, 1]); for (let j = 0; j < 3; j++) g.add(M.black, box(.5, .05, .05), [Math.cos(j * 2.1) * .2, .1, Math.sin(j * 2.1) * .2], [0, -j * 2.1, .4]); const b = g.build(); b.position.set(x, 0, y); scene.add(b); emit.push({ x, y: 2, z: y, c: 0xff7a30, i: 26, f: rnd() * 9, fire: 1 }); }

  // Drifting mist
  const mist = Array.from({ length: 16 }, (_, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(17, 17).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: mistTex, transparent: true, opacity: .11, depthWrite: false, color: 0x8496ac })); m.position.set(rr(-25, 25), .7 + i * .05, rr(-25, 25)); m.rotation.y = i; m.renderOrder = 4; scene.add(m); return m; });

  const glow = new Particles(2600, true), dust = new Particles(2600, false); scene.add(glow.mesh, dust.mesh);
  // Blood on the ground stays for the whole match
  const stains = bloodTex.map((tex, k) => { const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x5a0508, map: tex, transparent: true, roughness: .28, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }), 260); m.count = 0; m.n = 0; m.frustumCulled = false; m.renderOrder = 1; m.receiveShadow = true; scene.add(m); return m; });
  function stain(x, z, size) { const m = stains[Math.floor(Math.random() * 3)], i = m.n++ % 260; _m.compose(_v.set(x, .075 + Math.random() * .012, z), _q.setFromEuler(_e.set(0, Math.random() * TAU, 0)), _s.set(size, 1, size)); m.setMatrixAt(i, _m); m.count = Math.min(260, m.n); m.instanceMatrix.needsUpdate = true; }
  function bleed(x, y, z, n, force, dx = 0, dz = 0) { for (let i = 0; i < n; i++) { const a = Math.random() * TAU, f = Math.random() * force; dust.add(x, y, z, Math.cos(a) * f + dx * rr(.4, 1.4), rr(.5, 1) * force * .9, Math.sin(a) * f + dz * rr(.4, 1.4), Math.random() < .5 ? 0x5c0407 : 0x7a070b, rr(3, 9), 3, 14, 1, 1); } }
  // Body parts
  const gibKit = [new Kit(2).add(M.pale, cap(.085, .3)).add(M.gore, ball(.1), [0, .22, 0]).add(M.bone, cyl(.03, .03, .14, 6), [0, .33, 0]), new Kit(2).add(M.gore, ball(.17), [0, 0, 0], [0, 0, 0], [1.2, .7, 1]).add(M.bone, new THREE.TorusGeometry(.13, .02, 5, 8, 2.6), [.03, .05, 0]).add(M.bone, new THREE.TorusGeometry(.12, .02, 5, 8, 2.6), [.03, .05, .09]), new Kit(2).add(M.pale, ball(.15), [0, 0, 0], [0, 0, 0], [.9, 1.1, .85]).add(M.gore, ball(.09), [0, -.14, 0]).add(M.void, box(.02, .03, .13), [.13, .03, 0])];
  let gibs = []; const splat = (x, z, s) => { if (Math.random() < .55) stain(x, z, s * rr(.05, .13)); };
  function butcher(x, z, team, dx, dz) {
    stain(x, z, 3.6); stain(x + rr(-.8, .8), z + rr(-.8, .8), 2.6); bleed(x, 1.3, z, 150, 6, dx * 3, dz * 3);
    for (const k of [0, 0, 0, 0, 1, 1, 1, 2]) { const m = gibKit[k].build(); m.scale.setScalar(1.35); m.position.set(x, rr(.7, 1.9), z); scene.add(m); gibs.push({ m, vx: rr(-3.6, 3.6) + dx * 3, vy: rr(3, 8), vz: rr(-3.6, 3.6) + dz * 3, r: [rr(-9, 9), rr(-9, 9), rr(-9, 9)], still: false }); }
    const b = new THREE.Mesh(new THREE.PlaneGeometry(.9, 1.2, 3, 3).rotateX(-Math.PI / 2), M.team[team]); const p = b.geometry.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, Math.random() * .16); b.geometry.computeVertexNormals(); b.position.set(x + rr(-.6, .6), .1, z + rr(-.6, .6)); b.rotation.y = Math.random() * 6; scene.add(b); gibs.push({ m: b, still: true });
  }

  // Swirling water, shared by the waterspout and the drowning ring
  const vortex = (col, k, tw, spd, op, soft = 0) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: 2, uniforms: { t: time, n: { value: noiseTex }, c: { value: new THREE.Color(col) }, op: { value: op } }, vertexShader: 'varying vec2 u;varying float e;void main(){u=uv;vec3 N=normalize(normalMatrix*normal);e=abs(N.z);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `varying vec2 u;varying float e;uniform float t,op;uniform sampler2D n;uniform vec3 c;void main(){float a=texture2D(n,vec2(u.x*${k.toFixed(1)}-t*${spd.toFixed(2)}+u.y*${tw.toFixed(2)},u.y*.9-t*.25)).r,b=texture2D(n,vec2(u.x*${(k * 2).toFixed(1)}-t*${(spd * 1.7).toFixed(2)}+u.y*${tw.toFixed(2)},u.y*2.)).g;float w=a*.65+b*.45;float al=smoothstep(.3,.75,w)*smoothstep(0.,.12,u.y)*smoothstep(1.,${soft ? '.35' : '.8'},u.y)*op;vec3 k=mix(c*.22,c*1.5,smoothstep(.45,.85,w));gl_FragColor=vec4(k,al);\n#include <colorspace_fragment>\n}` });
  const vA = vortex(0x7fb6c4, 2, 1.1, .9, .95), vB = vortex(0x35606c, 3, 1.6, 1.3, .8), vC = vortex(0x8fc4d2, 3, .5, .45, .85, 1), vD = vortex(0x3b6b78, 4, .8, .7, .7, 1);
  const funnel = k => new THREE.LatheGeometry([[.3, 0], [.34, .4], [.42, 1], [.6, 1.8], [.85, 2.6], [1.25, 3.4], [1.6, 3.9]].map(([r, y]) => new THREE.Vector2(r * k, y)), 26);
  const sprite = (col, s, op = 1) => { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: col, blending: THREE.AdditiveBlending, transparent: true, opacity: op, depthWrite: false })); m.scale.setScalar(s); m.renderOrder = 6; return m; };
  const ringGeo = new THREE.RingGeometry(.86, 1, 40).rotateX(-Math.PI / 2), discGeo = new THREE.CircleGeometry(1, 36).rotateX(-Math.PI / 2), flat = (geo, col, op) => { const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: op, depthWrite: false })); m.position.y = .13; m.renderOrder = 3; return m; };
  const tuskK = new Kit(1).add(M.bone, new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[-1.3, 0, 0], [-.3, .12, 0], [.6, .08, 0], [1, 0, 0]].map(a => new THREE.Vector3(...a))), 12, .085, 8)).add(M.bone, new THREE.ConeGeometry(.088, .75, 8), [1.36, -.03, 0], [0, 0, -Math.PI / 2 - .06]).add(M.gore, cyl(.09, .09, .25, 8), [.75, .06, 0], [0, 0, 1.5]);
  const shellGeo = (() => { const p = []; for (let i = 0; i <= 60; i++) { const a = i / 60 * TAU * 2.6, r = .62 * Math.exp(-a * .12); p.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, i * .002)); } const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p), 90, .19, 9), q = g.attributes.position; for (let i = 0; i < q.count; i++) { const ring = Math.floor(i / 10), k = (1 - ring / 118) * (1 + (ring % 4 === 0 ? .14 : 0)), c = p[Math.min(60, Math.round(ring / 90 * 60))]; q.setXYZ(i, c.x + (q.getX(i) - c.x) * k, c.y + (q.getY(i) - c.y) * k, c.z + (q.getZ(i) - c.z) * k); } g.computeVertexNormals(); return g; })();
  const shardGeo = one(new Kit(2).add(M.bone, new THREE.ConeGeometry(.12, 1.15, 5), [.2, 0, 0], [0, 0, -Math.PI / 2]).add(M.bone, new THREE.ConeGeometry(.08, .6, 4), [-.05, .1, .18], [0, .3, -Math.PI / 2]).add(M.bone, new THREE.ConeGeometry(.07, .5, 4), [-.1, -.05, -.18], [0, -.3, -Math.PI / 2]), M.bone);
  const make = {
    tusk: s => { const g = new THREE.Group(), m = tuskK.build(); m.position.y = 1.35; const t = sprite(0xd8c9a0, 1.6, .35); t.position.set(-.6, 1.35, 0); g.add(m, t); return g; },
    ammo: s => { const g = new THREE.Group(), m = new THREE.Mesh(shellGeo, M.bone); m.castShadow = true; m.scale.setScalar(1.15); m.position.y = 1.05; const a = sprite(0xff2a1c, 3.4, .5); a.position.y = 1.05; g.add(m, a); g.spin = m; g.light = [0xff3a20, 16]; return g; },
    spout: s => { const g = new THREE.Group(), a = new THREE.Mesh(funnel(1), vA), b = new THREE.Mesh(funnel(.68), vB), d = flat(ringGeo, TEAM[s.team], .7); a.renderOrder = b.renderOrder = 5; d.scale.setScalar(.95); g.add(b, a, d); g.light = [0x5fb4cc, 8]; return g; },
    wave: s => { const m = new THREE.InstancedMesh(shardGeo, M.bone, 100); m.castShadow = true; m.frustumCulled = false; m.count = 0; const g = new THREE.Group(); g.add(m); g.inst = m; return g; },
  };
  const lampK = new Kit(1).add(M.black, cyl(.05, .09, 1.1, 7), [0, .55, 0]).add(M.black, cyl(.26, .3, .07, 8), [0, .04, 0]).add(M.black, cyl(.2, .2, .06, 8), [0, 1.12, 0]).add(M.black, new THREE.ConeGeometry(.27, .26, 8), [0, 1.83, 0]).add(M.black, new THREE.TorusGeometry(.08, .02, 5, 10), [0, 2.02, 0]).add(M.storm, cyl(.11, .14, .5, 8), [0, 1.42, 0]); for (let i = 0; i < 6; i++) lampK.add(M.black, box(.03, .6, .03), [Math.cos(i * TAU / 6) * .19, 1.42, Math.sin(i * TAU / 6) * .19]);
  const mkLamp = team => { const g = lampK.build(); g.scale.setScalar(1.15); const s = sprite(0x7fd0ff, 2.2, .5); s.position.y = 1.45; const r = flat(ringGeo, TEAM[team], .75); r.scale.setScalar(.55); g.add(s, r); g.light = [0x7fd0ff, 14]; return g; };
  const mkPuddle = team => { const g = new THREE.Group(), a = flat(discGeo, 0x2f8fb0, .55), b = flat(discGeo, 0xc8f4ff, .5), r = flat(ringGeo, TEAM[team], .95); b.scale.setScalar(.55); g.add(a, b, r); g.light = [0x7fd8ff, 22]; return g; };

  const live = new Map(); let people = [], fx = [], lastRoster = null, fadeMats = new Map(), quality = 2, W = 1, H = 1;
  const kill = o => { scene.remove(o); o.traverse(m => { if (m.isInstancedMesh) m.dispose(); }); };
  function sync(list, kind, mk) { const seen = new Set(); for (const s of list) { const id = kind + s.id; seen.add(id); let o = live.get(id); if (!o) { o = mk(s); live.set(id, o); scene.add(o); } o.data = s; } for (const [id, o] of live) if (id[0] === kind && !seen.has(id)) { kill(o); live.delete(id); } }
  function flash(x, y, z, col, size, d, light = 0) { const s = sprite(col, size); s.position.set(x, y, z); scene.add(s); fx.push({ o: s, t: 0, d, up(k) { s.material.opacity = 1 - k; s.scale.setScalar(size * (.6 + k * .7)); }, light: light && [col, light], }); }
  function ringFx(x, z, r, col, d) { const m = flat(ringGeo, col, 1); m.position.set(x, .16, z); scene.add(m); fx.push({ o: m, t: 0, d, up(k) { m.scale.setScalar(.2 + r * Math.sqrt(k)); m.material.opacity = (1 - k) * .9; } }); }

  const api = {
    setQuality(q) { quality = q; pool.forEach((p, i) => { p.visible = i < [3, 5, 7][q]; }); gl.shadowMap.enabled = q > 0; moon.castShadow = q > 0; const n = q > 1 ? 2048 : 1024; if (moon.shadow.mapSize.x !== n) { moon.shadow.mapSize.set(n, n); moon.shadow.map?.dispose(); moon.shadow.map = null; } api.resize(W, H); },
    resize(w, h) { W = w; H = h; const d = globalThis.devicePixelRatio || 1; gl.setPixelRatio(quality > 1 ? Math.min(d, 1.75) : quality ? Math.min(d, 1) : .65); gl.setSize(w, h, false); },
    reset(roster) {
      for (const p of people) scene.remove(p.root); for (const g of gibs) scene.remove(g.m); for (const [, o] of live) kill(o); for (const f of fx) scene.remove(f.o); live.clear(); gibs = []; fx = []; for (const m of stains) { m.count = m.n = 0; }
      people = roster.map(r => { const p = person(r.cls, r.team); const base = flat(ringGeo, TEAM[r.team], .8); base.scale.setScalar(.72); p.root.add(base); p.base = base; p.mark = flat(new THREE.RingGeometry(.9, 1.02, 5, 1, 0, TAU * .8).rotateX(-Math.PI / 2), 0xffffff, .9); p.mark.visible = false; p.root.add(p.mark); if (r.cls === 'kite') { p.ring = new THREE.Group(); const a = new THREE.Mesh(new THREE.CylinderGeometry(Sim.STORM_R, Sim.STORM_R - .6, 2.1, 44, 1, true), vC), b = new THREE.Mesh(new THREE.CylinderGeometry(Sim.STORM_R - .5, Sim.STORM_R - 1.4, 1.3, 40, 1, true), vD); a.position.y = 1.05; b.position.y = .65; a.renderOrder = b.renderOrder = 5; p.ring.add(b, a); p.root.add(p.ring); } if (p.glow) { const s = sprite(p.glow[0], 1.3, .7); s.position.set(p.glow[2], p.glow[3], 0); p.glow[1].add(s); } p.x = p.y = 0; scene.add(p.root); return p; });
      lastRoster = roster;
    },
    event(e, s) {
      if (!lastRoster) return; const u = i => s.u[i];
      if (e[0] === 'hit') { const [, x, y, amt, , by] = e, b = u(by), dx = b ? x - b[0] : 0, dz = b ? y - b[1] : 0, l = Math.hypot(dx, dz) || 1; bleed(x, 1.5, y, Math.min(80, 16 + amt / 4), 2.8, dx / l * 3.5, dz / l * 3.5); if (amt > 35) stain(x + dx / l * .8, y + dz / l * .8, rr(.9, 2)); }
      else if (e[0] === 'kill') { const [, by, who, x, y] = e, b = u(by), dx = b ? x - b[0] : 0, dz = b ? y - b[1] : 0, l = Math.hypot(dx, dz) || 1; butcher(x, y, lastRoster[who].team, dx / l, dz / l); }
      else if (e[0] === 'tele') { for (const [x, y, k] of [[e[1], e[2], .7], [e[3], e[4], 1]]) { flash(x, 1.3, y, 0x8fb8ff, 4.2 * k, .35, 30 * k); ringFx(x, y, 1.4, 0x9fc4ff, .35); for (let i = 0; i < 22; i++) { const a = Math.random() * TAU; dust.add(x + Math.cos(a) * .4, rr(0, 2.3), y + Math.sin(a) * .4, Math.cos(a) * 1.5, rr(.4, 2), Math.sin(a) * 1.5, 0x12141c, rr(16, 40), rr(.4, .8), -1, .6); glow.add(x, rr(.2, 2.4), y, Math.cos(a) * 2, rr(1, 4), Math.sin(a) * 2, 0x9fc4ff, rr(3, 9), .4); } } }
      else if (e[0] === 'boom') { const [, , x, y, r] = e; ringFx(x, y, r, 0xcdbb98, .4); for (let i = 0; i < 34; i++) { const a = Math.random() * TAU, f = rr(1, 6); dust.add(x, .2, y, Math.cos(a) * f, rr(.6, 4), Math.sin(a) * f, 0x2a2420, rr(18, 48), rr(.5, 1), 4, .7); } }
      else if (e[0] === 'zap') { flash(e[1], 1.65, e[2], 0xa8e6ff, 3, .16, 26); flash(e[3], 1.4, e[4], 0xa8e6ff, 2.2, .16); for (let i = 0; i < 9; i++) glow.add(e[3], 1.4, e[4], rr(-4, 4), rr(0, 5), rr(-4, 4), 0xbfeeff, rr(3, 7), .35, 9); }
      else if (e[0] === 'puff') for (let i = 0; i < 12; i++) dust.add(e[1], 1.1, e[2], rr(-2, 2), rr(0, 2.4), rr(-2, 2), 0x3a3632, rr(10, 28), .55, 2, .7);
      else if (e[0] === 'cast' && u(e[1])) { const p = u(e[1]), id = Sim.CLASSES[lastRoster[e[1]].cls].skills[e[2]].id; if (id === 'slice') { const m = new THREE.Mesh(new THREE.RingGeometry(1, 2.75, 30, 1, -.95, 1.9).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xe8dcc8, transparent: true, opacity: 0, side: 2, depthWrite: false, blending: THREE.AdditiveBlending })); m.position.set(p[0], 1.25, p[1]); m.rotation.y = -p[3]; m.renderOrder = 5; scene.add(m); fx.push({ o: m, t: 0, d: .6, up(k) { m.material.opacity = k < .45 ? 0 : (1 - k) * 1.1; } }); } else if (id !== 'tele' && id !== 'whirl') flash(p[0] + Math.cos(p[3]) * .7, 1.7, p[1] + Math.sin(p[3]) * .7, { tusk: 0xd8c9a0, wave: 0xd8c9a0, ammo: 0xff3a20 }[id] || 0x8fd4ff, 1.8, .25, 10); }
    },
    render(v) {
      const { t, dt } = v, z = v.zoom * PX; time.value = t; uR.value = v.R;
      const [gx, gy] = uniso(v.cx, v.cy); _v.set(gx, 0, gy); cam.position.copy(_v).addScaledVector(CAM, 110); cam.lookAt(_v); Object.assign(cam, { left: -W / 2 / z, right: W / 2 / z, top: H / 2 / z, bottom: -H / 2 / z }); cam.updateProjectionMatrix(); glow.mat.uniforms.k.value = dust.mat.uniforms.k.value = v.zoom * gl.getPixelRatio();
      const sx = Math.round(gx * 4) / 4, sy = Math.round(gy * 4) / 4; moon.target.position.set(sx, 0, sy); moon.position.set(sx - 22, 46, sy + 14);
      const near = (x, y, m = 26) => Math.abs((x - gx) - (y - gy)) * TW < W / v.zoom / 2 + m * 20 && Math.abs((x - gx) + (y - gy)) * TH < H / v.zoom / 2 + m * 16, lights = [];
      // Buildings turn ghostly only while you yourself are behind them
      for (const q of solids) { const { o, g } = q; g.visible = near(o.x, o.y, 30); const goal = v.behind === o ? .3 : 1; if (Math.abs(q.fade - goal) > .01) q.fade += (goal - q.fade) * Math.min(1, dt * 12); else q.fade = goal; const ghost = q.fade < .99; if (ghost || q.ghost) g.traverse(m => { if (!m.isMesh) return; m.userData.m ??= m.material; if (!ghost) { m.material = m.userData.m; return; } let c = fadeMats.get(m.userData.m); if (!c) { c = m.userData.m.clone(); c.transparent = true; fadeMats.set(m.userData.m, c); } c.opacity = q.fade; m.material = c; }); q.ghost = ghost; }
      for (const e of emit) if (near(e.x, e.z, 14)) { const f = .82 + Math.sin(t * 9 + e.f) * .09 + Math.sin(t * 23 + e.f * 3) * .09; lights.push([e.x, e.y, e.z, e.c, e.i * f, 0]); if (e.fire && Math.random() < dt * 26) glow.add(e.x + rr(-.15, .15), e.y - .4, e.z + rr(-.15, .15), rr(-.2, .2), rr(1, 2.2), rr(-.2, .2), Math.random() < .5 ? 0xff6a20 : 0xff9a3a, rr(9, 22), rr(.3, .7), 0, .7); }

      people.forEach((p, i) => {
        const u = v.units[i]; if (!u) { p.root.visible = false; return; } const on = p.root.visible = !!(u.fl & F.ALIVE) && near(u.x, u.y, 8); const sp = Math.hypot(u.x - p.x, u.y - p.y); p.x = u.x; p.y = u.y; p.move = (p.move || 0) * .8 + (sp > .01 && sp < 1.5 ? .2 : 0); if (!on) return;
        const spin = !!(u.fl & F.SPIN), mill = lastRoster[i].cls === 'mill'; p.root.position.set(u.x, u.fl & F.WET ? -.45 : 0, u.y); let a = -u.face; if (p.ang === undefined) p.ang = a; p.ang += Math.atan2(Math.sin(a - p.ang), Math.cos(a - p.ang)) * Math.min(1, dt * 18); p.body.rotation.y = spin ? t * 22 : p.ang; const stun = !!(u.fl & F.STUN);
        pose(p, { t, move: p.move > .3 && !stun, swing: v.swing(i, mill), spin, vault: u.fl & F.VAULT ? Math.max(.01, u.vt) : 0, stun, mill });
        p.base.material.color.set(i === v.me ? 0xf4ead2 : TEAM[lastRoster[i].team]); p.mark.visible = i === v.lock || i === v.hover; if (p.mark.visible) { p.mark.scale.setScalar(i === v.lock ? 1.15 : .95); p.mark.rotation.y = i === v.lock ? t * 3 : 0; p.mark.material.color.set(i === v.lock ? 0xff3b30 : 0xffffff); }
        if (p.ring) { const s = u.fl & F.STORM; p.ring.visible = !!s; if (s) { p.ring.rotation.y = -t * 1.6; const low = u.st < 4 ? .55 + .45 * Math.sin(t * 14) : 1; p.ring.scale.set(1, low, 1); lights.push([u.x, 1.5, u.y, 0x4fa4c0, 14, 1]); for (let k = 0; k < 3; k++) { const q = Math.random() * TAU; glow.add(u.x + Math.cos(q) * 3.8, rr(.1, 1.9), u.y + Math.sin(q) * 3.8, -Math.sin(q) * 7, rr(-.5, 1.5), Math.cos(q) * 7, 0x6fb4c8, rr(3, 9), .35, 3, .7); } } }
        if (spin) { const q = -t * 22; for (let k = 0; k < 3; k++) { const b = q + k * 2.1; dust.add(u.x + Math.cos(b) * 1.6, .15, u.y + Math.sin(b) * 1.6, Math.cos(b) * 2, rr(.4, 1.6), Math.sin(b) * 2, 0x2c2621, rr(14, 34), .5, 1, .55); } if (!p.trail) { p.trail = new THREE.Mesh(new THREE.RingGeometry(1.2, 2.5, 40, 1, 0, 4.4).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xcfd6e0, transparent: true, opacity: .22, side: 2, depthWrite: false, blending: THREE.AdditiveBlending })); p.trail.renderOrder = 5; p.root.add(p.trail); } p.trail.position.y = 1.5; p.trail.rotation.y = t * 22; } if (p.trail) p.trail.visible = spin;
        if (stun) for (let k = 0; k < 2; k++) glow.add(u.x + rr(-.5, .5), rr(.2, 2.3), u.y + rr(-.5, .5), rr(-1, 1), rr(0, 2), rr(-1, 1), 0xa8ecff, rr(3, 8), .2);
        if (u.hp < u.max * .35 && Math.random() < dt * 5) dust.add(u.x, 1.2, u.y, rr(-.4, .4), 0, rr(-.4, .4), 0x6a060a, rr(4, 8), 2, 12, 1, 1);
        if (p.glow) lights.push([u.x + Math.cos(u.face) * .5, 1.8, u.y + Math.sin(u.face) * .5, p.glow[0], 9, 0]);
      });
      const f = v.focus; own.visible = !!f; if (f) own.position.set(f.x + .6, 3.6, f.y + .6);

      sync(v.shots, 's', s => make[s.k](s)); sync(v.lamps, 'l', s => mkLamp(s.team)); sync(v.puddles, 'p', s => mkPuddle(s.team));
      for (const [id, o] of live) {
        const s = o.data; if (s.k === 'wave') { const n = Math.min(100, Math.ceil(s.rr * 1.1 / .85) + 1); let k = 0; for (let i = 0; i < n; i++) { const a = s.a - .55 + 1.1 * i / Math.max(1, n - 1), x = s.x + Math.cos(a) * s.rr, y = s.y + Math.sin(a) * s.rr; if (!near(x, y, 4) || Sim.blocked(s.x, s.y, x, y)) continue; _m.compose(_v.set(x, .75 + Math.sin(i * 2.4 + t * 16) * .22, y), _q.setFromEuler(_e.set(t * 13 + i, -a, 0, 'YXZ')), _s.setScalar(.95 + (i * 7 % 5) * .13)); o.inst.setMatrixAt(k++, _m); if (Math.random() < .12) dust.add(x, .3, y, 0, rr(.3, 1), 0, 0x6d6455, rr(8, 22), .5, 0, .45); } _e.order = 'XYZ'; o.inst.count = k; o.inst.instanceMatrix.needsUpdate = true; continue; }
        o.visible = near(s.x, s.y, 6); if (!o.visible) continue; o.position.set(s.x, 0, s.y);
        if (s.k === 'spout') { o.rotation.y = -t * 5; for (let k = 0; k < 2; k++) { const a = Math.random() * TAU, q = rr(.4, 1.2); glow.add(s.x + Math.cos(a) * q, .15, s.y + Math.sin(a) * q, -Math.sin(a) * 3, rr(1, 5), Math.cos(a) * 3, 0x5f9fb0, rr(3, 9), .4, 6, .7); } }
        else if (s.k) { o.rotation.y = -s.a; if (o.spin) { o.spin.rotation.z = -t * 7; dust.add(s.x + rr(-.2, .2), rr(.7, 1.3), s.y + rr(-.2, .2), 0, rr(.2, .8), 0, 0x1a0a0a, rr(16, 34), .7, 0, .6); if (Math.random() < .5) glow.add(s.x, 1, s.y, rr(-1, 1), rr(0, 2), rr(-1, 1), 0xff4a24, rr(3, 7), .4); } }
        else if (id[0] === 'p') { const k = Math.min(1, s.t / .15) * Math.min(1, (1.8 - s.t) * 4) * Sim.PUDDLE_R; o.scale.set(Math.max(.01, k), 1, Math.max(.01, k)); o.children[1].material.opacity = .3 + Math.random() * .4; if (Math.random() < .7) glow.add(s.x + rr(-1, 1), .1, s.y + rr(-1, 1), 0, rr(1, 4), 0, 0xbff2ff, rr(3, 8), .25); }
        else if (id[0] === 'l') o.children.at(-2).material.opacity = .4 + Math.sin(t * 13 + s.id) * .1 + Math.random() * .1;
        if (o.light) lights.push([s.x, 1.5, s.y, o.light[0], o.light[1], 1]);
      }
      fx = fx.filter(q => { q.t += dt; const k = q.t / q.d; if (k >= 1) { scene.remove(q.o); return false; } q.up(k); if (q.light) lights.push([q.o.position.x, 1.8, q.o.position.z, q.light[0], q.light[1] * (1 - k), 2]); return true; });
      for (const g of gibs) if (!g.still) { g.vy -= 15 * dt; const p = g.m.position; p.x += g.vx * dt; p.y += g.vy * dt; p.z += g.vz * dt; g.m.rotation.x += g.r[0] * dt; g.m.rotation.y += g.r[1] * dt; g.m.rotation.z += g.r[2] * dt; if (Math.random() < dt * 26) dust.add(p.x, p.y, p.z, rr(-.5, .5), 0, rr(-.5, .5), 0x62050a, rr(4, 8), 2, 12, 1, 1); if (p.y < .17) { p.y = .17; if (Math.abs(g.vy) > 3) { stain(p.x, p.z, rr(.5, 1.1)); g.vy *= -.32; g.vx *= .5; g.vz *= .5; } else g.still = true; } }
      // Only a fixed handful of real lights: give them to whatever is closest and brightest
      lights.sort((a, b) => (b[5] - a[5]) * 60 + Math.hypot(a[0] - gx, a[2] - gy) - Math.hypot(b[0] - gx, b[2] - gy)); pool.forEach((p, i) => { const l = lights[i]; p.intensity = l ? l[4] * 1.5 : 0; if (l) { p.position.set(l[0], l[1], l[2]); p.color.set(l[3]); } });
      mist.forEach((m, i) => { m.position.x += dt * (.35 + i * .03); m.position.z += dt * .2; for (const [k, c] of [['x', gx], ['z', gy]]) { if (m.position[k] - c > 27) m.position[k] -= 54; if (m.position[k] - c < -27) m.position[k] += 54; } m.rotation.y += dt * .02; });
      glow.step(dt, () => {}); dust.step(dt, splat); gl.render(scene, cam);
    },
    // Pictures of every fighter for the menu and the crew list, taken once with a throwaway renderer
    portraits() {
      const c = document.createElement('canvas'), g = new THREE.WebGLRenderer({ canvas: c, antialias: true, alpha: true, preserveDrawingBuffer: true }), out = {}; g.toneMapping = THREE.ACESFilmicToneMapping; g.toneMappingExposure = 1.5; g.setPixelRatio(1);
      const s = new THREE.Scene(), a = new THREE.DirectionalLight(0xffc89a, 3.4), b = new THREE.DirectionalLight(0x7fa4e0, 4), k = new THREE.OrthographicCamera(); a.position.set(3, 3, 3); b.position.set(-3, 3, -2); s.add(a, b, new THREE.HemisphereLight(0x8090a8, 0x302420, 1.3));
      for (const cls of Sim.CLASS_IDS) for (const team of [0, 1]) { const p = person(cls, team); pose(p, { t: 1, move: false, swing: 0, spin: false, vault: 0, stun: false, mill: cls === 'mill' }); p.root.rotation.y = -.55; s.add(p.root); for (const bust of [0, 1]) { if (!bust && team) continue; const w = bust ? 128 : 440, h = bust ? 104 : 360, hh = bust ? .43 : 1.3, y = bust ? 2.2 : 1.42; g.setSize(w, h, false); Object.assign(k, { left: -hh * w / h, right: hh * w / h, top: hh, bottom: -hh, near: .1, far: 30 }); k.position.set(9, y + 1.2, 1.5); k.lookAt(0, y, 0); k.updateProjectionMatrix(); g.render(s, k); const o = document.createElement('canvas'); o.width = w; o.height = h; o.getContext('2d').drawImage(c, 0, 0); out[cls + team + (bust ? 'b' : '')] = o; } s.remove(p.root); }
      g.dispose(); g.forceContextLoss(); return out;
    },
  };
  return api;
}
