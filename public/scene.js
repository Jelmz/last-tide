// Everything you see in the world, in real 3D: textures, buildings, characters, water, light and blood.
// All of it is generated here at load. There are no image or model files.
import * as THREE from './three.module.min.js';
const Sim = globalThis.Sim, { F } = Sim, TAU = Math.PI * 2;

// The camera angle is fixed, so ground positions map to the screen with simple arithmetic.
// The 2D overlay (names, numbers, mouse picking) uses these and always lines up with the 3D view.
export const TW = 32, TH = 16, PX = 32 * Math.SQRT2, TEAM = ['#4d9fe8', '#e0382c']; // your side, the enemy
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
function dataTex(data, n, srgb) { const t = new THREE.DataTexture(data, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 16; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; }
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
  skin: surface(512, 5, (u, v) => { const g = fbm(u, v, 5, 151), p = vnoise(u, v, 128, 152), vein = sstep(.03, 0, Math.abs(fbm(u, v, 6, 160, 3) - .45)), dirt = sstep(.5, .75, fbm(u, v, 4, 170)), k = .72 + g * .45 + p * .1; return [g * .5 + p * .25 + vein * .2, k * mix(1, .55, dirt), k * mix(.94, .5, dirt) - vein * .08, k * mix(.9, .5, dirt) - vein * .04, mix(.62, .95, dirt)]; }),
  leather: surface(512, 9, (u, v) => { const [e, id] = cells(u, v, 40, 180), g = fbm(u, v, 5, 181), wear = sstep(.5, .72, fbm(u, v, 9, 185)), k = (.5 + g * .7) * mix(.72, 1, sstep(0, .25, e)) * mix(1, 1.55, wear); return [sstep(0, .3, e) * .35 + g * .6, k, k * .97, k * .93, mix(.62, .9, wear)]; }),
  weave: surface(512, 6, (u, v) => { const g = fbm(u, v, 4, 190), a = Math.sin(u * TAU * 96), b = Math.sin(v * TAU * 96), w = (Math.sin((u + v) * TAU * 48) > 0 ? a : b) * .5 + .5, stain = sstep(.48, .75, fbm(u, v, 6, 195)), fray = sstep(.02, 0, Math.abs(fbm(u, v, 12, 197, 3) - .44)), k = (.6 + g * .75) * (.72 + w * .4) * mix(1, .45, stain) + fray * .22; return [g * .6 + w * .22 - fray * .3, k, k, k, .94]; }),
  plate: surface(512, 6, (u, v) => { const g = fbm(u, v, 8, 135), dent = cells(u, v, 14, 136)[0], scr = sstep(.012, 0, Math.abs(Math.sin((u * 3 + v * 7 + g * .2) * TAU * 3)) * .1) * sstep(.45, .6, fbm(u, v, 10, 138)), rust = sstep(.55, .75, fbm(u, v, 7, 145)), k = .6 + g * .55 + scr * .5; return [g * .4 + sstep(0, .5, dent) * .35 - scr * .3 - rust * .15, k * mix(1, .72, rust), k * mix(1, .42, rust), k * mix(1.04, .28, rust), mix(.34, .9, rust)]; }),
  scales: surface(512, 14, (u, v) => { const row = Math.floor(v * 16), f = v * 16 - row, uu = u * 14 + (row % 2) * .5, x = uu - Math.floor(uu) - .5, d = Math.hypot(x * 1.1, (f - .1) * .9), e = sstep(.62, .25, d), id = lat(Math.floor(uu) % 14, row, 330), g = fbm(u, v, 5, 331), k = (.35 + id * .35 + g * .4) * mix(.3, 1, e); return [e * (.6 + (1 - f) * .4) + g * .2, k * .9, k * 1.05, k * 1.1, mix(.7, .28, e)]; }),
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
  sail: std(S.cloth, 0x6f6759, { side: 2 }), iron: std(S.metal, 0x8d929c, { metalness: .55 }), black: std(S.metal, 0x34363d, { metalness: .5 }), steel: std(S.plate, 0xe6ebf2, { metalness: .65, roughness: .75 }), brass: std(S.metal, 0xb58a45, { metalness: .6 }),
  leather: std(S.leather, 0x7a4f33), hide: std(S.leather, 0x3a2a20), strap: std(S.leather, 0x291b13), felt: std(S.weave, 0x24211f, { side: 2 }), coat: std(S.leather, 0x3d2f3c, { side: 2 }), shroud: std(S.weave, 0x37505a, { side: 2, bump: 1.4 }), net: std(S.weave, 0x59604e, { side: 2, bump: 2 }), kelp: std(S.weave, 0x35502c, { side: 2 }), wing: std(S.leather, 0x2a2226, { side: 2 }), fur: std(S.cloth, 0x6e5a45), furD: std(S.cloth, 0x3b2d24), plate: std(S.plate, 0xb9bec8, { metalness: .6 }), copper: std(S.metal, 0xb86a3c, { metalness: .6 }), glass: std(S.flesh, 0x6fa39a, { roughness: .12, metalness: .2, emissive: 0x0a1c1c }), horn: std(S.bark, 0xb7a184), scale: std(S.scales, 0x5c8086, { roughness: .8 }), belly: std(S.scales, 0xb9ae93), fin: std(S.leather, 0x7a3a3a, { side: 2 }), glow: [new THREE.MeshBasicMaterial({ color: 0x4aa6ff }), new THREE.MeshBasicMaterial({ color: 0xff2408 })], skin: std(S.skin, 0xb07c62, { bump: .9 }), scar: std(S.skin, 0x6e2f2a), pale: std(S.skin, 0xa39c92), bone: std(S.flesh, 0xcfc3a4), gore: std(S.flesh, 0x7d0d12, { roughness: .45 }), void: new THREE.MeshBasicMaterial({ color: 0x050507 }),
   robeR: std(S.weave, 0x5a3038, { side: 2, bump: 1.4 }),
  team: ['#2f74c9', '#c01a14'].map(c => std(S.weave, c, { side: 2, emissive: c, emissiveIntensity: .16, bump: 1.6 })),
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

const GLOW = M.glow[0]; // stands for the glow of whichever side a model is on

// ---------- Jointed models ----------
// Each kind of model is sculpted once, then every copy shares that geometry. All pieces with the same material are
// one skinned mesh, so a figure made of hundreds of parts costs only a handful of draw calls.
class Rig {
  constructor(uv = 1.5) { this.uv = uv; this.names = []; this.up = []; this.at = []; this.parts = new Map(); }
  joint(name, parent, x, y, z) { this.names.push(name); this.up.push(parent ? this.names.indexOf(parent) : -1); this.at.push([x, y, z]); return this; }
  on(name) { const j = this.names.indexOf(name), me = this, k = { add(mat, geo, p, r, s) { const t = new Kit(me.uv).add(mat, geo, p, r, s).parts.get(mat)[0]; if (!me.parts.has(mat)) me.parts.set(mat, []); me.parts.get(mat).push([t, j]); return k; } }; return k; }
  bake() {
    this.geos = [...this.parts].map(([mat, list]) => {
      const k = new Kit(this.uv); k.parts.set(mat, list.map(l => l[0])); const g = k.build().children[0].geometry, n = g.attributes.position.count, idx = new Uint16Array(n * 4), w = new Float32Array(n * 4); let o = 0;
      for (const [t, j] of list) for (let i = 0; i < t.attributes.position.count; i++, o++) { idx[o * 4] = j; w[o * 4] = 1; }
      g.setAttribute('skinIndex', new THREE.BufferAttribute(idx, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(w, 4)); return [mat, g];
    }); this.parts = null; return this;
  }
}
const RIM = [0x3f9dff, 0xff2a1a], LIGHT = [0x4fa8ff, 0xff3a22];
// Adds to a normal material: an edge light in the crew's colour, a flash, and a burning-away effect for teleports.
function alive(base, U, spook) {
  if (base.isMeshBasicMaterial) return base.userData.own ??= base.clone();
  const m = base.clone(); m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U, { tNoise: { value: noiseTex } });
    s.fragmentShader = 'uniform vec3 uRim;uniform float uFlash,uGone;uniform sampler2D tNoise;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>', `float edge=pow(1.-abs(normalize(vNormal).z),3.2);totalEmissiveRadiance+=uRim*(edge*${spook ? '2.6' : '.45'}+uFlash);if(uGone>.001){float d=texture2D(tNoise,vViewPosition.xy*.21).r*.75+texture2D(tNoise,vViewPosition.xy*.6).b*.25-uGone;if(d<0.)discard;totalEmissiveRadiance+=mix(uRim,vec3(1.),.45)*smoothstep(.16,0.,d)*3.;}`);
  }; m.customProgramCacheKey = () => 'alive' + !!spook; return m;
}
const newU = side => ({ uRim: { value: new THREE.Color(RIM[side]) }, uFlash: { value: 0 }, uGone: { value: 0 } });
function skin(def, bones, matOf) { const sk = new THREE.Skeleton(bones, bones.map(() => new THREE.Matrix4())), id = new THREE.Matrix4(); return def.geos.map(([mat, g]) => { const m = new THREE.SkinnedMesh(g, matOf(mat)); m.bind(sk, id); m.frustumCulled = false; m.castShadow = !mat.isMeshBasicMaterial; m.receiveShadow = m.castShadow; return m; }); }
function spawn(def, side, parent) {
  const U = newU(side), J = {}, bones = def.names.map((n, i) => { const b = new THREE.Bone(); b.position.set(...def.at[i]); J[n] = b; return b; }), mats = new Map(); bones.forEach((b, i) => (def.up[i] < 0 ? parent : bones[def.up[i]]).add(b));
  const matOf = mat => { if (!mats.has(mat)) mats.set(mat, alive(mat === M.team[0] ? M.team[side] : mat === GLOW ? M.glow[side] : mat, U)); return mats.get(mat); };
  for (const m of skin(def, bones, matOf)) parent.add(m); return { J, bones, U, matOf };
}

// ---- Sculpting helpers ----
const V3 = a => new THREE.Vector3(...a);
const turned = (pts, seg = 24, n = 5) => new THREE.LatheGeometry(new THREE.SplineCurve(pts.map(p => new THREE.Vector2(...p))).getPoints(pts.length * n).map(p => new THREE.Vector2(Math.max(0, p.x), p.y)), seg); // smooth round form from a side profile
function shape(geo, fn) { const p = geo.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); fn(v); p.setXYZ(i, v.x, v.y, v.z); } geo.computeVertexNormals(); return geo; }
function horn(pts, r0, r1, seg = 22, rad = 9, ridge = 0) { const c = new THREE.CatmullRomCurve3(pts.map(V3)), g = new THREE.TubeGeometry(c, seg, 1, rad), p = g.attributes.position, q = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { const k = Math.floor(i / (rad + 1)) / seg, o = c.getPointAt(Math.min(1, k)), r = mix(r0, r1, k) * (1 + (ridge && Math.floor(i / (rad + 1)) % 2 ? ridge : 0)); q.fromBufferAttribute(p, i).sub(o).multiplyScalar(r).add(o); p.setXYZ(i, q.x, q.y, q.z); } g.computeVertexNormals(); return g; }
const bump = (v, x, y, z, r, h) => { const d = ((v.x - x) ** 2 + (v.y - y) ** 2 + (v.z - z) ** 2) / (r * r); return h * Math.exp(-d * 2); };
const band = (r, h, sx = 1, sz = 1) => new THREE.CylinderGeometry(r, r, h, 28, 1, true).scale(sx, 1, sz);
const stud = r => new THREE.SphereGeometry(r, 7, 5);
const strip = (w, h, d) => shape(new THREE.BoxGeometry(w, h, d, 3, 4, 1), v => { if (v.y < -h * .45 && Math.abs(v.x) < w * .3) v.y -= w * .3; });
function skirt(top, bot, h, folds, open = 0, rag = .12, sx = .92) {
  const g = new THREE.CylinderGeometry(top, bot, h, 72, 12, true, Math.PI / 2 + open / 2, TAU - open); // open at the front
  return shape(g, v => { const k = .5 - v.y / h, a = Math.atan2(v.z, v.x), f = 1 + (Math.sin(a * folds) * .09 + Math.sin(a * (folds * 2 + 1) + 1) * .045 + Math.sin(a * 3 + k * 4) * .03) * k; v.x *= f * sx; v.z *= f; if (k > .9) v.y += (lat(Math.round(a * 9 + 40), 7, 321) - .35) * rag; });
}
function fur(k, r, y, n, len, sx = 1, sz = 1, mat = M.fur) { for (let i = 0; i < n; i++) { const a = i / n * TAU + rnd() * .3, l = len * (.7 + rnd() * .6), o = rnd() * .05; k.add(mat, new THREE.ConeGeometry(.032 + rnd() * .018, l, 4), [Math.cos(a) * (r + o) * sx, y + rnd() * .06, Math.sin(a) * (r + o) * sz], [Math.sin(a) * (1.9 + rnd() * .5), 0, -Math.cos(a) * (1.9 + rnd() * .5)]); } }
function hand(k, mat, s = 1, y = -.36, side = 1) {
  k.add(mat, ball(.058 * s, 10, 8), [0, y, 0], [0, 0, 0], [.75, 1.1, .95]);
  for (let i = 0; i < 4; i++) k.add(mat, cap(.0165 * s, .045 * s), [.03 * s, y - .035 * s - (i % 3 ? .008 : 0), (i - 1.5) * .031 * s], [0, 0, 1.0]).add(mat, cap(.015 * s, .035 * s), [.052 * s, y - .005 * s, (i - 1.5) * .031 * s], [0, 0, 2.5]);
  k.add(mat, cap(.019 * s, .05 * s), [.03 * s, y + .01, .055 * s * side], [.5 * side, 0, .5]);
}
const skeleton = (r, wide, headY) => r.joint('hips', null, 0, .97, 0).joint('torso', 'hips', 0, .02, 0).joint('head', 'torso', .02, headY, 0)
  .joint('armL', 'torso', 0, .5, wide).joint('foreL', 'armL', 0, -.3, .02).joint('armR', 'torso', 0, .5, -wide).joint('foreR', 'armR', 0, -.3, -.02).joint('weapon', 'foreR', .03, -.36, 0)
  .joint('legL', 'hips', 0, -.04, .125).joint('shinL', 'legL', 0, -.44, 0).joint('legR', 'hips', 0, -.04, -.125).joint('shinR', 'legR', 0, -.44, 0);
function boots(r, leg, trim, metal) {
  for (const s of ['L', 'R']) {
    r.on('leg' + s).add(leg, turned([[0, .06], [.115, .03], [.125, -.08], [.1, -.28], [.075, -.42], [0, -.47]], 16));
    const k = r.on('shin' + s); k.add(trim, turned([[0, .05], [.078, .02], [.092, -.1], [.075, -.28], [.062, -.38], [.07, -.44], [0, -.45]], 16)).add(trim, shape(new THREE.SphereGeometry(.09, 16, 10), v => { v.y = Math.max(v.y, -.05); v.x *= 1.65; v.z *= .8; v.x += .05; if (v.x > .1) v.y *= .75; }), [0, -.43, 0]).add(M.hide, box(.27, .028, .13), [.045, -.485, 0]);
    for (const y of [-.12, -.24, -.35]) k.add(M.strap, band(.092 - (y + .12) * -.09, .028), [0, y, 0]).add(metal, box(.022, .036, .03), [.088 + (y + .12) * .08, y, .02]);
    k.add(trim, band(.105, .05), [0, .0, 0]).add(metal, shape(new THREE.SphereGeometry(.085, 14, 8, 0, TAU, 0, 1.5), v => { v.y *= .7; }), [.05, .01, 0], [0, 0, -Math.PI / 2]).add(metal, new THREE.ConeGeometry(.02, .06, 6), [.125, .01, 0], [0, 0, -Math.PI / 2]);
  }
}

const DEF = {
  mill() {
    const r = skeleton(new Rig(1.3), .31, .67); boots(r, M.hide, M.leather, M.plate);
    const t = r.on('torso'), h = r.on('hips');
    // A heavy, scarred body
    t.add(M.skin, shape(new THREE.SphereGeometry(1, 48, 40), v => {
      const y = v.y, w = y > 0 ? mix(1, .72, y * y) : mix(1, .8, -y); v.set(v.x * .205 * w, .29 + y * .36, v.z * .3 * w);
      if (v.x > 0) { v.x += bump(v, .16, .45, .1, .13, .05) + bump(v, .16, .45, -.1, .13, .05); for (const yy of [.29, .2, .11]) for (const z of [.045, -.045]) v.x += bump(v, .19, yy, z, .052, .022); v.x -= bump(v, .2, .3, 0, .03, .012) + bump(v, .18, .2, 0, .03, .012); } else for (const z of [.12, -.12]) v.x -= bump(v, -.16, .43, z, .14, .045);
    })).add(M.skin, turned([[.13, 0], [.1, .08], [.09, .16]], 16), [0, .55, 0]);
    for (const [x, y, z, a, l] of [[.225, .34, .09, .7, .14], [.21, .2, -.1, -.5, .1], [-.2, .42, .05, .5, .16]]) t.add(M.scar, cap(.008, l), [x, y, z], [a, 0, 0]);
    // Harness, fur collar, layered shoulder plates
    for (const s of [1, -1]) for (let i = 0; i < 9; i++) { const k = i / 8, z = mix(-.19, .2, k) * s, y = mix(.12, .55, k); t.add(M.strap, box(.022, .075, .075), [.2 + Math.sin(k * 3) * .045, y, z], [s * -.72, 0, -.1]); if (i % 2) t.add(M.brass, stud(.011), [.222 + Math.sin(k * 3) * .045, y, z]); t.add(M.strap, box(.022, .075, .075), [-.2 - Math.sin(k * 3) * .03, y, z], [s * -.72, 0, .1]); }
    t.add(M.plate, cyl(.075, .075, .03, 18), [.255, .335, 0], [0, 0, Math.PI / 2]).add(M.brass, new THREE.TorusGeometry(.075, .012, 6, 20), [.268, .335, 0], [0, Math.PI / 2, 0]).add(TC, cyl(.045, .045, .035, 14), [.262, .335, 0], [0, 0, Math.PI / 2]);
    fur(t, .17, .53, 54, .17, 1, 1.45); fur(t, .13, .57, 34, .13, 1, 1.3);
    for (const [n, s, big] of [['armL', 1, 1], ['armR', -1, .8]]) {
      const a = r.on(n), f = r.on(n === 'armL' ? 'foreL' : 'foreR'); a.add(M.skin, turned([[0, .09], [.095, .06], [.112, -.04], [.088, -.13], [.096, -.2], [.066, -.31], [0, -.34]], 18));
      for (let i = 0; i < 3; i++) { const q = (.17 - i * .012) * big; a.add(M.plate, shape(new THREE.SphereGeometry(q, 24, 12, 0, TAU, 0, 1.25), v => { v.x *= 1.05; }), [0, .05 - i * .062, s * (.025 + i * .03)], [s * .55 + s * i * .2, 0, 0]).add(M.brass, new THREE.TorusGeometry(q * .95, .008, 5, 26), [0, .05 - i * .062 + q * .27, s * (.025 + i * .03) - s * q * -.16], [Math.PI / 2 + s * (.55 + i * .2), 0, 0]); }
      if (big === 1) for (const [x, y, z, q] of [[0, .22, .1, 0], [.09, .18, .1, .5], [-.09, .18, .1, -.5]]) a.add(M.bone, horn([[x, y, z], [x * 1.3, y + .1, z + .05], [x * 1.3, y + .19, z + .02]], .028, .003, 10, 7));
      f.add(M.skin, turned([[0, .04], [.07, .02], [.084, -.07], [.066, -.2], [.05, -.31], [0, -.34]], 16)).add(M.leather, turned([[.082, -.04], [.094, -.08], [.076, -.22], [.066, -.28]], 16)).add(M.plate, shape(new THREE.CylinderGeometry(.092, .07, .22, 14, 1, true, -.9, 1.8), () => {}), [.004, -.16, 0], [0, Math.PI / 2, 0]); for (const y of [-.07, -.16, -.25]) f.add(M.strap, band(.092 - (-.07 - y) * .13, .022), [0, y, 0]).add(M.brass, stud(.01), [.09 - (-.07 - y) * .1, y, .03]);
      hand(f, M.leather, 1.25, -.37, s);
    }
    // Belt, war-kilt of studded straps, crew sash
    h.add(M.leather, band(.225, .12, .92, 1.12), [0, .02, 0]).add(M.strap, band(.232, .03, .92, 1.12), [0, .06, 0]).add(M.strap, band(.232, .03, .92, 1.12), [0, -.02, 0]).add(M.brass, new THREE.TorusGeometry(.055, .014, 6, 4), [.225, .02, 0], [0, Math.PI / 2, 0]).add(M.bone, ball(.05, 12, 9), [.23, .02, .16], [0, 0, 0], [.8, 1, .9]);
    for (let i = 0; i < 16; i++) { const a = i / 16 * TAU, c = Math.cos(a), z = Math.sin(a), l = .34 + (i % 2) * .05; h.add(i % 2 ? M.leather : M.hide, strip(.095, l, .018), [c * .235, -.2, z * .28], [0, Math.PI / 2 - a, 0]); for (const y of [-.1, -.2, -.3]) if (i % 2) h.add(M.brass, stud(.011), [c * .25, y, z * .296]); }
    h.add(TC, strip(.17, .56, .02), [.262, -.27, 0], [0, Math.PI / 2, 0]).add(TC, strip(.17, .56, .02), [-.262, -.27, 0], [0, -Math.PI / 2, 0]);
    // Helm
    const e = r.on('head'); e.add(M.plate, turned([[.105, -.06], [.128, 0], [.135, .1], [.128, .2], [.085, .27], [0, .295]], 28)).add(M.brass, new THREE.TorusGeometry(.13, .011, 6, 30), [0, .125, 0], [Math.PI / 2, 0, 0]).add(M.void, box(.03, .026, .17), [.122, .125, 0]).add(M.plate, box(.02, .3, .035), [.137, .08, 0], [0, 0, -.05]).add(M.plate, horn([[-.12, .16, 0], [0, .315, 0], [.13, .2, 0]], .016, .016, 14, 6));
    for (let i = 0; i < 3; i++) for (const z of [.035, .06, .085]) for (const s of [1, -1]) e.add(M.void, stud(.0085), [.127 - z * .25, .06 - i * .03, z * s]);
    for (const s of [1, -1]) { e.add(M.bone, horn([[0, .17, s * .12], [-.02, .2, s * .22], [.05, .3, s * .27], [.12, .38, s * .24]], .042, .004, 18, 9, .12)).add(M.brass, new THREE.TorusGeometry(.042, .012, 6, 14), [0, .17, s * .13]).add(M.ember, stud(.009), [.135, .125, s * .045]); }
    // The blade off the mill
    const b = new THREE.Shape(); b.moveTo(0, -.1); b.lineTo(1.6, -.21); b.lineTo(1.98, .08); b.lineTo(1.5, .17); b.lineTo(1.43, .1); b.lineTo(1.02, .15); b.lineTo(.96, .085); b.lineTo(.55, .12); b.lineTo(.5, .08); b.lineTo(0, .1); for (const x of [.3, .62, .94, 1.26]) { const q = new THREE.Path(); q.absellipse(x, -.02, .07, .035, 0, TAU); b.holes.push(q); }
    const w = r.on('weapon'); w.add(M.strap, cyl(.03, .034, .52, 10), [-.08, 0, 0], [0, 0, Math.PI / 2]).add(M.brass, ball(.05, 12, 8), [-.36, 0, 0]).add(M.plate, box(.09, .36, .1), [.2, 0, 0]).add(M.brass, box(.03, .4, .12), [.25, 0, 0]).add(M.steel, new THREE.ExtrudeGeometry(b, { depth: .03, bevelEnabled: true, bevelThickness: .016, bevelSize: .03, bevelSegments: 2, curveSegments: 10 }), [.27, 0, -.015]).add(M.gore, shape(new THREE.BoxGeometry(.6, .13, .068, 8, 2, 1), v => { v.y += Math.sin(v.x * 23) * .025; }), [1.62, -.08, 0], [0, 0, -.06]);
    for (let i = 0; i < 8; i++) w.add(M.leather, new THREE.TorusGeometry(.034, .008, 5, 10), [-.3 + i * .055, 0, 0], [0, Math.PI / 2, .3]); for (const y of [.11, -.11]) w.add(M.brass, stud(.02), [.2, y, .052]).add(M.brass, stud(.02), [.2, y, -.052]);
    return r.bake();
  },
  lamp() {
    const r = skeleton(new Rig(1.7), .235, .63); boots(r, M.hide, M.leather, M.brass); const t = r.on('torso'), h = r.on('hips'), C = M.coat;
    // Long oilskin coat, shoulder cape, waistcoat
    t.add(C, shape(turned([[.17, -.02], [.185, .12], [.215, .3], [.21, .44], [.14, .56], [.08, .6]], 40), v => { v.z *= 1.16; v.x *= .86; const a = Math.atan2(v.z, v.x); v.x *= 1 + Math.sin(a * 9 + v.y * 14) * .012; })).add(M.leather, shape(new THREE.CylinderGeometry(.2, .176, .5, 18, 6, true, Math.PI / 2 - .5, 1), v => { v.x *= .93; v.z *= 1.1; }), [.012, .22, 0]);
    for (const s of [1, -1]) { t.add(C, shape(new THREE.BoxGeometry(.02, .42, .09, 1, 6, 2), v => { v.z += (v.y + .2) * .12 * s; }), [.19, .28, s * .095], [0, s * -.35, 0]).add(TC, box(.024, .42, .012), [.2, .28, s * .047], [s * -.12, 0, 0]); } for (let i = 0; i < 5; i++) t.add(M.brass, stud(.013), [.198, .06 + i * .085, 0]);
    t.add(C, skirt(.12, .325, .3, 8, .9, .09, .85), [0, .43, 0]).add(TC, skirt(.125, .34, .06, 8, .95, .03, .85), [0, .3, 0]).add(TC, shape(new THREE.TorusGeometry(.115, .042, 10, 24), v => { v.z += Math.sin(Math.atan2(v.y, v.x) * 5) * .012; }), [.01, .58, 0], [Math.PI / 2, .12, 0]).add(TC, strip(.09, .34, .022), [.2, .43, .07], [0, Math.PI / 2, .1]);
    // Bandolier of charged vials, storage coil on the back
    for (let i = 0; i < 8; i++) { const k = i / 7, y = mix(.02, .46, k), z = mix(.16, -.17, k), x = .205 + Math.sin(k * 3.1) * .03; t.add(M.strap, box(.02, .075, .08), [x - .012, y, z], [.65, 0, 0]); if (i > 0 && i < 7) t.add(M.glass, cyl(.017, .017, .07, 9), [x + .014, y, z], [.65, 0, 0]).add(GLOW, cyl(.01, .01, .055, 6), [x + .02, y, z], [.65, 0, 0]).add(M.brass, cyl(.02, .02, .014, 9), [x + .014, y + .032, z - .024], [.65, 0, 0]); }
    t.add(M.black, cyl(.085, .1, .42, 16), [-.26, .3, 0]).add(M.brass, cyl(.1, .1, .03, 16), [-.26, .51, 0]).add(M.brass, cyl(.11, .11, .03, 16), [-.26, .09, 0]).add(M.glass, ball(.06, 12, 8), [-.26, .57, 0]).add(GLOW, ball(.035, 8, 6), [-.26, .57, 0]); for (let i = 0; i < 9; i++) t.add(M.copper, new THREE.TorusGeometry(.099, .009, 6, 20), [-.26, .14 + i * .04, 0], [Math.PI / 2, 0, 0]); t.add(M.copper, horn([[-.24, .5, .08], [-.12, .6, .2], [.02, .5, .26]], .013, .013, 14, 6));
    h.add(C, skirt(.19, .4, .86, 7, .75, .1), [-.01, -.38, 0]).add(M.hide, skirt(.175, .33, .8, 6, .6, .05), [0, -.36, 0]).add(TC, skirt(.383, .405, .05, 7, .78, .02), [-.012, -.75, 0]).add(M.strap, band(.198, .06, .92, 1.12), [0, .03, 0]).add(M.brass, new THREE.TorusGeometry(.035, .009, 6, 4), [.19, .03, 0], [0, Math.PI / 2, 0]);
    for (const [a, w] of [[1.1, .09], [-1.2, .1], [2.2, .08], [-2.3, .09]]) h.add(M.leather, box(w, .11, .06), [Math.cos(a) * .2, -.03, Math.sin(a) * .245], [0, Math.PI / 2 - a, 0]).add(M.strap, box(w * 1.05, .045, .066), [Math.cos(a) * .203, .008, Math.sin(a) * .248], [0, Math.PI / 2 - a, 0]).add(M.brass, stud(.011), [Math.cos(a) * .235, -.01, Math.sin(a) * .285]);
    for (const [n, f, s] of [['armL', 'foreL', 1], ['armR', 'foreR', -1]]) { r.on(n).add(C, shape(turned([[0, .08], [.085, .05], [.092, -.06], [.078, -.2], [.08, -.32], [0, -.34]], 18), v => { v.x += Math.sin(v.y * 45) * .005; })); const k = r.on(f); k.add(C, turned([[.08, .04], [.082, -.06], [.09, -.18], [.105, -.24], [.095, -.25]], 18)).add(TC, band(.107, .03), [0, -.23, 0]).add(M.leather, turned([[.062, -.2], [.066, -.28], [.05, -.33]], 14)); hand(k, M.leather, 1.05, -.37, s); }
    // Beaked mask, goggles, tall hat
    const e = r.on('head'); e.add(M.leather, shape(new THREE.SphereGeometry(.125, 24, 18), v => { v.y *= 1.18; if (v.x < 0) v.x *= 1.08; }), [0, .09, 0]).add(M.leather, horn([[.08, .075, 0], [.2, .07, 0], [.31, .02, 0], [.38, -.06, 0]], .078, .008, 18, 12)).add(M.black, horn([[.36, -.035, 0], [.4, -.09, 0]], .02, .004, 5, 8)); for (let i = 0; i < 9; i++) e.add(M.strap, box(.012, .008, .034), [.13 + i * .024, .148 - i * i * .0012 - i * .003, 0], [0, 0, -.1 - i * .05]); for (const s of [1, -1]) { e.add(M.brass, cyl(.043, .047, .045, 18), [.1, .125, s * .062], [0, s * -.5, Math.PI / 2]).add(M.brass, new THREE.TorusGeometry(.041, .009, 6, 18), [.121, .125, s * .074], [0, Math.PI / 2 - s * .5, 0]).add(GLOW, cyl(.032, .032, .012, 14), [.121, .125, s * .074], [0, s * -.5, Math.PI / 2]); for (let i = 0; i < 3; i++) e.add(M.black, stud(.007), [.17 + i * .03, .055 - i * .012, s * (.05 - i * .008)]); } e.add(M.strap, band(.13, .028), [-.004, .125, 0]);
    e.add(M.felt, shape(new THREE.CylinderGeometry(.33, .335, .018, 48, 1), v => { const a = Math.atan2(v.z, v.x), q = Math.hypot(v.x, v.z); v.y += Math.sin(a * 2 + .6) * .035 * q * 3 - q * .05; }), [0, .215, 0], [0, 0, .05]).add(M.felt, shape(turned([[.14, 0], [.13, .06], [.118, .2], [.135, .31], [.125, .33], [0, .325]], 28), v => { v.x += v.y * v.y * -.35; v.z += Math.sin(v.y * 16) * .008; }), [0, .21, 0]).add(TC, band(.139, .055), [-.002, .245, 0]).add(M.brass, box(.012, .06, .05), [.14, .245, 0]).add(M.black, horn([[-.05, .25, .13], [-.16, .4, .17], [-.24, .47, .14]], .012, .002, 10, 5));
    // Staff with a caged storm
    const w = r.on('weapon'); w.add(M.beam, horn([[0, -.86, 0], [.012, -.3, .008], [-.01, .3, 0], [.01, .98, 0]], .026, .021, 30, 9)).add(M.brass, cyl(.032, .02, .1, 10), [0, -.86, 0]).add(M.black, horn([[.01, .96, 0], [.03, 1.14, 0], [.14, 1.2, 0], [.23, 1.12, 0], [.21, 1.05, 0]], .02, .009, 20, 7)).add(M.black, cyl(.1, .115, .03, 8), [.21, .7, 0]).add(M.black, new THREE.ConeGeometry(.125, .1, 8), [.21, 1.0, 0]).add(M.brass, stud(.02), [.21, 1.06, 0]).add(GLOW, turned([[0, 0], [.05, .03], [.062, .1], [.045, .18], [0, .21]], 14), [.21, .725, 0]); for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; w.add(M.black, horn([[.21 + Math.cos(a) * .1, .7, Math.sin(a) * .1], [.21 + Math.cos(a) * .118, .83, Math.sin(a) * .118], [.21 + Math.cos(a) * .1, .96, Math.sin(a) * .1]], .008, .008, 6, 5)); } for (const y of [-.12, -.06, 0, .06, .12, .7, .76]) w.add(M.strap, new THREE.TorusGeometry(.028, .009, 5, 12), [0, y, 0], [Math.PI / 2, .2, 0]); w.add(TC, strip(.07, .34, .012), [-.01, .5, .035], [0, .3, 0]);
    return r.bake();
  },
  kite() {
    const r = skeleton(new Rig(1.7), .235, .62); boots(r, M.hide, M.leather, M.black); const t = r.on('torso'), h = r.on('hips'), C = M.shroud;
    t.add(C, shape(turned([[.17, -.02], [.18, .14], [.205, .3], [.2, .44], [.13, .56], [.08, .6]], 40), v => { v.z *= 1.18; v.x *= .88; const a = Math.atan2(v.z, v.x); v.x *= 1 + Math.sin(a * 7 + v.y * 20) * .02; })).add(C, skirt(.13, .37, .46, 9, .3, .16, .86), [0, .36, 0]).add(M.net, skirt(.14, .385, .3, 7, .2, .12, .86), [0, .42, 0]).add(TC, skirt(.1, .23, .17, 6, 0, .05, .9), [0, .53, 0]);
    // Rope, floats and hooks
    for (let i = 0; i < 6; i++) t.add(M.rope, shape(new THREE.TorusGeometry(.2, .019, 7, 40), v => { const a = Math.atan2(v.y, v.x); v.multiplyScalar(1 + Math.sin(a * 40) * .006); }), [.005, .05 + i * .036, 0], [Math.PI / 2 + Math.sin(i * 2) * .07, Math.cos(i * 2.4) * .06, 0], [.93, 1.1, 1]); for (const [x, y, z] of [[.2, .0, .13], [.16, -.06, .2], [.22, -.05, -.08]]) t.add(M.glass, ball(.045, 14, 10), [x, y, z]).add(M.rope, new THREE.TorusGeometry(.046, .007, 5, 14), [x, y, z]).add(M.rope, new THREE.TorusGeometry(.046, .007, 5, 14), [x, y, z], [Math.PI / 2, 0, 0]);
    t.add(M.black, new THREE.TorusGeometry(.05, .012, 6, 16, 4.2), [.225, .34, .02], [0, Math.PI / 2, .6]).add(M.black, cyl(.012, .012, .13, 6), [.225, .42, .02]);
    h.add(C, skirt(.19, .43, .9, 9, .5, .2), [0, -.4, 0]).add(M.net, skirt(.2, .4, .5, 8, .9, .22), [0, -.19, 0]).add(M.hide, skirt(.17, .34, .84, 6, .4, .1), [0, -.38, 0]); for (let i = 0; i < 13; i++) { const a = i / 13 * TAU + .2, l = .35 + rnd() * .35; h.add(i % 3 ? M.kelp : TC, shape(new THREE.PlaneGeometry(.055, l, 1, 6), v => { v.x += Math.sin(v.y * 14 + i) * .02; v.z += (v.y - l / 2) * -.12; }), [Math.cos(a) * .24, -.08 - l / 2, Math.sin(a) * .27], [0, Math.PI / 2 - a, 0]); }
    for (const [n, f, s] of [['armL', 'foreL', 1], ['armR', 'foreR', -1]]) { r.on(n).add(C, shape(turned([[0, .08], [.09, .05], [.1, -.08], [.092, -.2], [.1, -.33], [0, -.35]], 18), v => { v.z += Math.sin(v.y * 40) * .006; })); const k = r.on(f); k.add(C, skirt(.09, .15, .3, 5, 0, .1, 1), [0, -.12, 0]).add(M.pale, turned([[.05, -.1], [.048, -.22], [.04, -.33]], 12)); for (let i = 0; i < 6; i++) k.add(M.rope, new THREE.TorusGeometry(.049 - i * .001, .008, 5, 14), [0, -.22 - i * .02, 0], [Math.PI / 2 + (i % 2) * .2, 0, 0]); hand(k, M.pale, 1, -.37, s); }
    // Deep hood over a drowned face
    const e = r.on('head'); const hood = new THREE.SphereGeometry(.19, 36, 24, .62, TAU - 1.24, 0, 2.35); hood.rotateY(Math.PI); e.add(C, shape(hood, v => { v.y *= 1.12; v.x *= 1.05; if (v.x > .05) { v.x += .05 * (1 + v.y * 3); } if (v.x < -.05) v.y -= (-.05 - v.x) * .55; const a = Math.atan2(v.z, v.y); v.multiplyScalar(1 + Math.sin(a * 6 + v.x * 14) * .012); }), [-.02, .11, 0]).add(TC, horn([[.1, -.04, .125], [.165, .1, .135], [.15, .24, .08], [.14, .275, 0], [.15, .24, -.08], [.165, .1, -.135], [.1, -.04, -.125]], .014, .014, 30, 6)).add(M.void, ball(.15, 18, 12), [-.02, .1, 0], [0, 0, 0], [.95, 1.05, .95]);
    e.add(M.pale, shape(new THREE.SphereGeometry(.105, 30, 24), v => { v.y *= 1.25; v.z *= .84; if (v.x > 0) { v.x += bump(v, .1, -.01, 0, .035, .035) + bump(v, .1, -.09, 0, .04, .014) + bump(v, .1, .06, 0, .09, .01); for (const z of [.036, -.036]) v.x -= bump(v, .095, .028, z, .036, .036); for (const z of [.055, -.055]) v.x -= bump(v, .08, -.05, z, .04, .014); v.x -= bump(v, .1, -.062, 0, .024, .012); } }), [.045, .085, 0]).add(M.void, box(.012, .007, .045), [.146, .018, 0]); for (const s of [1, -1]) e.add(GLOW, stud(.0135), [.122, .115, s * .032]).add(M.kelp, horn([[.1, .2, s * .07], [.12, .08, s * .1], [.1, -.06, s * .085], [.12, -.16, s * .1]], .011, .003, 14, 5));
    const w = r.on('weapon'); w.add(M.beam, cyl(.022, .022, .34, 9), [0, 0, 0], [Math.PI / 2, 0, 0]).add(M.brass, cyl(.075, .075, .02, 18), [0, 0, .09], [Math.PI / 2, 0, 0]).add(M.brass, cyl(.075, .075, .02, 18), [0, 0, -.09], [Math.PI / 2, 0, 0]).add(M.black, cyl(.01, .01, .1, 6), [.05, 0, .13], [Math.PI / 2, 0, 0]); for (let i = 0; i < 9; i++) w.add(M.rope, new THREE.TorusGeometry(.055, .011, 6, 16), [0, 0, -.076 + i * .019]);
    return r.bake();
  },
  fossil() {
    const r = skeleton(new Rig(1.7), .235, .62); boots(r, M.hide, M.leather, M.bone); const t = r.on('torso'), h = r.on('hips'), C = M.robeR;
    t.add(C, shape(turned([[.165, -.02], [.17, .14], [.2, .3], [.195, .44], [.13, .56], [.08, .6]], 40), v => { v.z *= 1.18; v.x *= .86; }));
    // Worn over the robe: a whole rib cage and spine
    for (let i = 0; i < 6; i++) { const y = .47 - i * .066, q = [.165, .195, .205, .2, .185, .16][i]; for (const s of [1, -1]) t.add(M.bone, horn([[-q * .95, y + .05, s * .03], [-q * .7, y + .045, s * q * 1.0], [.02, y + .01, s * q * 1.32], [q * .78, y - .03, s * q * .95], [q * 1.08, y - .035, s * .03 + (i > 4 ? s * .06 : 0)]], .017, .012, 18, 7)); t.add(M.bone, shape(new THREE.SphereGeometry(.03, 10, 8), v => { v.z *= 1.3; }), [-.19, y + .05, 0]).add(M.bone, new THREE.ConeGeometry(.02, .13 - i * .008, 6), [-.25, y + .07, 0], [0, 0, 1.1]); } t.add(M.bone, shape(new THREE.BoxGeometry(.022, .3, .05, 1, 5, 1), v => { v.z *= 1 - v.y * 1.2; }), [.2, .31, 0], [0, 0, .06]);
    fur(t, .16, .53, 60, .2, 1, 1.45); fur(t, .2, .47, 50, .17, 1, 1.4, M.furD); for (let i = 0; i < 9; i++) { const a = (i - 4) * .26; t.add(M.bone, new THREE.ConeGeometry(.013, .07, 6), [.2 + Math.cos(a) * .025, .47 - Math.cos(a) * .07, Math.sin(a) * .17], [0, 0, Math.PI]); }
    h.add(C, skirt(.185, .42, .9, 8, .55, .1), [0, -.4, 0]).add(M.hide, skirt(.17, .36, .86, 6, .3, .05), [0, -.39, 0]).add(TC, strip(.17, .74, .016), [.265, -.36, 0], [.0, Math.PI / 2, .13]).add(TC, skirt(.402, .425, .05, 8, .58, .02), [0, -.79, 0]).add(M.strap, band(.198, .07, .92, 1.12), [0, .03, 0]).add(M.bone, shape(new THREE.SphereGeometry(.055, 16, 12), v => { v.y *= 1.1; if (v.x > 0) for (const z of [.02, -.02]) v.x -= bump(v, .05, .01, z, .02, .025); if (v.y < -.02) v.z *= .7; }), [.2, .025, 0]);
    for (let i = 0; i < 11; i++) { const a = (i + .5) / 11 * TAU, l = .12 + rnd() * .16; h.add(M.rope, cyl(.005, .005, l, 4), [Math.cos(a) * .21, -l / 2, Math.sin(a) * .25]).add(M.bone, i % 3 ? new THREE.ConeGeometry(.014, .08, 6) : new THREE.TorusGeometry(.022, .009, 6, 12), [Math.cos(a) * .215, -l - .03, Math.sin(a) * .255], [i % 3 ? Math.PI : 0, 0, 0]); }
    for (const [n, f, s] of [['armL', 'foreL', 1], ['armR', 'foreR', -1]]) { const a = r.on(n), k = r.on(f); a.add(C, turned([[0, .08], [.085, .05], [.09, -.08], [.085, -.2], [.09, -.33], [0, -.35]], 18)).add(M.bone, shape(new THREE.SphereGeometry(.11, 18, 10, 0, TAU, 0, 1.3), v => { v.x *= 1.1; }), [0, .03, s * .03], [s * .7, 0, 0]); for (let i = 0; i < 3; i++) a.add(M.bone, new THREE.ConeGeometry(.018, .1, 6), [(i - 1) * .06, .12, s * .09], [s * .7, 0, -(i - 1) * .4]); k.add(C, skirt(.088, .14, .3, 5, 0, .06, 1), [0, -.12, 0]).add(M.pale, turned([[.045, -.1], [.044, -.22], [.036, -.33]], 12)).add(M.bone, cap(.014, .2), [.048, -.2, .012]).add(M.bone, cap(.014, .2), [.046, -.2, -.02]); for (const y of [-.12, -.28]) k.add(M.strap, band(.056, .016), [0, y, 0]); hand(k, M.pale, 1, -.37, s); }
    // Great horned skull
    const e = r.on('head'); e.add(C, shape(new THREE.SphereGeometry(.165, 26, 18, 0, TAU, 0, 2.3), v => { v.x -= .03; }), [-.035, .09, 0]).add(M.bone, shape(new THREE.SphereGeometry(.13, 40, 30), v => { v.y *= .92; v.z *= .88; if (v.x > 0) { const k = v.x / .13; v.x += k * k * .2; v.y -= k * k * .085; v.z *= 1 - k * .42; v.y *= 1 - k * .22; } for (const s of [1, -1]) { v.multiplyScalar(1 - bump(v, .1, .035, s * .085, .05, .3)); v.y += bump(v, .08, .085, s * .075, .05, .022); } }), [0, .13, 0]);
    for (const s of [1, -1]) { e.add(M.void, ball(.034, 12, 9), [.098, .152, s * .068]).add(GLOW, stud(.014), [.122, .155, s * .079]).add(M.void, ball(.016, 8, 6), [.31, .055, s * .02], [0, 0, 0], [1.4, 1, .7]); for (let i = 0; i < 6; i++) e.add(M.bone, new THREE.ConeGeometry(.0085, .036, 5), [.17 + i * .026, .012 - i * .006, s * (.06 - i * .006)], [Math.PI, 0, 0]); const pts = []; for (let i = 0; i <= 16; i++) { const a = i / 16 * 5.4 + .4, q = .17 * (1 - i / 24); pts.push([-.05 - Math.sin(a) * q * .95, .16 + Math.cos(a) * q - .08, s * (.095 + i * .0125)]); } e.add(M.horn, horn(pts, .05, .006, 64, 10, .16)); } e.add(M.bone, shape(new THREE.BoxGeometry(.2, .03, .075, 5, 1, 2), v => { v.z *= 1 - v.x * 2; }), [.2, -.035, 0], [0, 0, -.32]).add(M.gore, box(.05, .012, .012), [.13, .235, 0], [0, 0, -.3]);
    // Spine staff with an ember-lit fossil
    const w = r.on('weapon'); w.add(M.beam, horn([[0, -.86, 0], [.03, -.3, 0], [0, .3, 0], [.03, .9, 0]], .022, .018, 26, 8)); for (let i = 0; i < 15; i++) { const y = .14 + i * .055; w.add(M.bone, shape(new THREE.SphereGeometry(.031, 10, 8), v => { v.y *= .75; }), [.01 + Math.sin(y * 3) * .02, y, 0]).add(M.bone, new THREE.ConeGeometry(.012, .075, 5), [-.035, y, 0], [0, 0, 1.2]).add(M.bone, cap(.009, .06), [.01, y, 0], [Math.PI / 2, 0, 0]); } const sp = []; for (let i = 0; i <= 26; i++) { const a = i / 26 * TAU * 2.1, q = .17 * Math.exp(-a * .11); sp.push([.05 + Math.cos(a) * q, 1.12 + Math.sin(a) * q, 0]); } w.add(M.horn, horn(sp, .055, .012, 70, 9, .18)).add(GLOW, ball(.03, 9, 7), [.05, 1.12, .015]).add(M.bone, horn([[.18, 1.2, 0], [.26, 1.36, 0], [.2, 1.5, 0]], .022, .003, 12, 7)).add(TC, strip(.075, .36, .012), [.02, .78, .04], [0, .3, 0]); for (const y of [-.1, -.04, .02, .08]) w.add(M.strap, new THREE.TorusGeometry(.027, .009, 5, 12), [.02, y, 0], [Math.PI / 2, .2, 0]);
    return r.bake();
  },
  // Rises twice a fighter's height out of its own black pool
  levi() {
    const r = new Rig(.75), N = 11, R = i => mix(.6, .34, i / N); for (let i = 0; i < N; i++) r.joint('b' + i, i ? 'b' + (i - 1) : null, 0, i ? .47 : -.35, 0); r.joint('head', 'b10', 0, .42, 0).joint('jaw', 'head', .02, .06, 0);
    for (let i = 0; i < N; i++) { const k = r.on('b' + i), q = R(i); k.add(M.scale, turned([[q * .86, -.06], [q * 1.04, .1], [q, .3], [q * .84, .52], [q * .5, .56]], 26)).add(M.belly, shape(new THREE.CylinderGeometry(q * .9, q * 1.02, .4, 12, 3, true, Math.PI / 2 - .75, 1.5), v => { v.multiplyScalar(1.035); }), [.012, .22, 0]); for (const s of [1, -1]) k.add(M.scale, new THREE.ConeGeometry(.09, .34, 6), [-q * .6, .28, s * q * .72], [s * 1.0, 0, .9]); k.add(M.fin, shape(new THREE.ConeGeometry(.26, .72, 5, 3), v => { v.z *= .12; }), [-q * .98, .3, 0], [0, 0, 1.15]); for (let n = 0; n < 4; n++) { const a = 1.2 + rnd() * 3.9; k.add(M.bone, cyl(.025, .055, .06, 7), [Math.cos(a) * q * .99, .1 + rnd() * .35, Math.sin(a) * q * .99], [Math.sin(a) * 1.5, 0, -Math.cos(a) * 1.5]); } }
    const e = r.on('head'), j = r.on('jaw'); e.add(M.scale, shape(new THREE.SphereGeometry(.44, 40, 28), v => { v.y *= .72; v.z *= .86; if (v.x > 0) { const k = v.x / .44; v.x += k * .5; v.z *= 1 - k * .35; v.y = Math.max(v.y * (1 - k * .3), -.06); } for (const s of [1, -1]) v.y += bump(v, .16, .2, s * .24, .16, .1); }), [.04, .24, 0]).add(M.gore, shape(new THREE.SphereGeometry(.34, 18, 12), v => { v.y *= .18; v.x *= 1.7; }), [.3, .17, 0]);
    j.add(M.scale, shape(new THREE.SphereGeometry(.4, 30, 18), v => { v.y = Math.min(v.y * .42, .02); v.z *= .8; if (v.x > 0) { const k = v.x / .4; v.x += k * .46; v.z *= 1 - k * .35; } }), [.04, .04, 0]).add(M.gore, horn([[.1, .07, 0], [.45, .12, 0], [.72, .05, 0]], .09, .03, 12, 8));
    for (const s of [1, -1]) { for (let i = 0; i < 9; i++) { const x = .2 + i * .085, z = s * (.31 - i * .021), l = .12 + (i % 3 === 1 ? .1 : 0); e.add(M.bone, new THREE.ConeGeometry(.026, l, 6), [x + .06, .16 - l / 2, z], [Math.PI, 0, 0]); j.add(M.bone, new THREE.ConeGeometry(.024, l, 6), [x, .06 + l / 2, z * .95]); } for (const [x, y, z, q] of [[.26, .36, .29, .055], [.12, .4, .34, .04], [.4, .32, .23, .035]]) e.add(M.void, ball(q * 1.35, 10, 8), [x, y, s * z]).add(GLOW, ball(q, 10, 8), [x + .02, y + .012, s * (z + .025)]); for (let i = 0; i < 3; i++) e.add(M.fin, shape(new THREE.ConeGeometry(.2, .8 - i * .12, 5, 4), v => { v.x *= .14; }), [-.2 - i * .04, .3 - i * .14, s * .42], [s * (1.0 + i * .35), s * -.5, .5]); e.add(M.horn, horn([[-.05, .46, s * .2], [-.3, .68, s * .28], [-.62, .7, s * .24]], .075, .008, 20, 8, .12)); j.add(M.kelp, horn([[.6, -.06, s * .15], [.7, -.3, s * .22], [.62, -.6, s * .2]], .025, .005, 14, 6)); }
    return r.bake();
  },
};
const TC = M.team[0], defs = {}, defOf = k => (defs[k] ??= DEF[k]());

function person(cls, side) {
  const root = new THREE.Group(), body = new THREE.Group(); root.add(body); body.scale.setScalar(SIZE);
  const def = defOf(cls), { J, bones, U, matOf } = spawn(def, side, body), big = cls === 'mill', p = { root, body, ...J, bones, U, def, mill: big, staff: cls === 'lamp' || cls === 'fossil', phase: Math.random() * 9 };
  if (cls === 'lamp') p.glow = [LIGHT[side], .21, .83]; if (cls === 'fossil') p.glow = [LIGHT[side], .05, 1.12];
  if (cls === 'kite') { // The kite: a flayed black wing on a tether
    const kite = new THREE.Group(), k = new Kit(1.2), web = new THREE.Shape(); web.moveTo(.8, 0); web.quadraticCurveTo(.5, .25, .12, .75); web.quadraticCurveTo(.05, .5, -.12, .62); web.quadraticCurveTo(-.15, .38, -.42, .42); web.quadraticCurveTo(-.4, .2, -.9, 0);
    for (const s of [1, -1]) { k.add(M.wing, new THREE.ShapeGeometry(web, 8), [0, 0, 0], [Math.PI / 2, 0, 0], [1, s, 1]); for (const [x, z] of [[.12, .75], [-.12, .62], [-.42, .42]]) k.add(M.bone, horn([[.5, .03, 0], [mix(.5, x, .5), .07, s * z * .55], [x, .02, s * z]], .02, .005, 12, 6)); } k.add(M.bone, horn([[.85, .02, 0], [0, .06, 0], [-.95, .02, 0]], .028, .008, 16, 7)).add(M.bone, shape(new THREE.SphereGeometry(.1, 16, 12), v => { v.y *= .75; v.z *= .75; if (v.x > 0) v.x *= 1.7; }), [.84, .03, 0]).add(TC, box(.5, .012, .06), [.25, .075, 0]); for (let i = 0; i < 6; i++) k.add(i % 2 ? TC : M.wing, box(.12, .01, .1 - i * .01), [-1.02 - i * .16, 0, Math.sin(i) * .05], [0, i * .3, 0]);
    const g = k.build(); g.traverse(m => { if (m.isMesh) m.material = matOf([...k.parts.keys()][g.children.indexOf(m)]); }); kite.add(g); root.add(kite);
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]), new THREE.LineBasicMaterial({ color: 0x9a958a, transparent: true, opacity: .6 })); line.frustumCulled = false; root.add(line);
    p.tick = t => { kite.position.set(-.9 + Math.sin(t * .9) * .25, 4.6 + Math.sin(t * 1.7) * .18, Math.sin(t * .7) * .5); kite.rotation.set(Math.sin(t * 1.9) * .35, Math.sin(t * .8) * .3, .3 + Math.sin(t * 1.3) * .12); const q = line.geometry.attributes.position; q.setXYZ(0, .2, 1.3, -.35); q.setXYZ(1, kite.position.x, kite.position.y, kite.position.z); q.needsUpdate = true; };
  }
  { // Cape in your side's colour, moved every frame
    const h = big ? .85 : 1.08, g = new THREE.PlaneGeometry(big ? .52 : .46, h, 8, 12), m = new THREE.Mesh(g, matOf(TC)); g.rotateY(-Math.PI / 2); g.translate(0, -.5 * h, 0); m.position.set(big ? -.24 : -.21, .5, 0); if (cls === 'lamp') m.position.set(-.37, .5, 0); m.castShadow = true; m.frustumCulled = false; J.torso.add(m); p.cape = { m, base: g.attributes.position.array.slice() };
  }
  return p;
}
const SIZE = 1.42, ease = (o, k, v, q) => { o[k] += (v - o[k]) * q; };
// Every joint eases toward its pose, so one action always flows into the next.
function pose(r, o) {
  const { t, move, swing, spin, vault, stun, dt } = o, q = dt === undefined ? 1 : Math.min(1, dt * 22), w = t * 16 + r.phase, s = Math.sin(w), c = Math.cos(w), br = Math.sin(t * 1.8 + r.phase) * .02, run = move && !vault && !spin;
  let lz = [.12, -.1], kn = [-.14, -.1], tz = -.05 + br, ty = 0, tx = 0, al = [0, .15 + br], fl = .3, ar = [0, .3 + br], fr = .45, W = r.mill ? .95 : 0, hy = .97, hz = .04;
  if (run) { lz = [s * 1.0 + .15, -s * 1.0 + .15]; kn = [-.25 - Math.max(0, c) * 1.35, -.25 - Math.max(0, -c) * 1.35]; tz = -.34; ty = s * .16; al = [0, -s * .85 + .1]; fl = 1.1; ar = [0, r.staff ? .35 + s * .15 : s * .7 - .1]; fr = r.staff ? .7 : r.mill ? .5 : 1; W = r.mill ? 2.5 : -.3; hy = .93 + Math.abs(c) * .07; hz = .22; }
  if (stun) { tz = -.5; hz = -.4 + Math.sin(t * 9) * .1; al = [.3, -.1]; ar = [-.3, 0]; hy = .9; kn = [-.5, -.45]; lz = [.35, .2]; }
  if (swing > 0) {
    if (r.mill) { const up = Math.min(1, swing / .4), d = swing < .4 ? 0 : Math.min(1, (swing - .4) / .16); ar = [0, mix(.3, 2.9, up) - d * 2.9]; fr = mix(.45, .9, up) - d * .7; al = [0, mix(.15, 2.3, up) - d * 2.2]; fl = .7; W = mix(.95, 2.9, up) - d * 3.7; ty = -.75 * up + d * 1.5; tz = .1 * up - d * .75; lz = [.5 * d + .15, -.35]; kn = [-.3 - d * .4, -.2]; hy = .97 - d * .12; } else { const a = Math.sin(Math.min(1, swing * 1.1) * Math.PI); ar = [0, .3 + a * 1.35]; fr = .45 - a * .2; al = [0, .15 + a * 1.75]; fl = .3; tz = -.05 - a * .22; ty = a * .3; W = r.staff ? -a * .85 : 0; lz = [.12 + a * .3, -.1 - a * .25]; }
  }
  if (vault) { lz = [1.25, .3]; kn = [-1.6, -1.2]; ar = al = [0, 2.7]; fr = fl = .4; W = 2.6 - vault * 3; tz = .15 - vault * .7; }
  if (spin) { tz = -.12; ar = [1.42, 0]; al = [-1.42, 0]; fr = fl = 0; lz = [.35, -.35]; kn = [-.5, -.35]; hy = .88; }
  const k = spin || vault || swing > 0 ? Math.min(1, q * 1.7) : q;
  r.hips.position.y = r.hips.position.y + (hy - r.hips.position.y) * k; r.body.position.y = vault ? Math.sin(vault * Math.PI) * 2.6 : 0;
  ease(r.legL.rotation, 'z', lz[0], k); ease(r.legR.rotation, 'z', lz[1], k); ease(r.shinL.rotation, 'z', kn[0], k); ease(r.shinR.rotation, 'z', kn[1], k); ease(r.legL.rotation, 'x', spin ? -.3 : 0, k); ease(r.legR.rotation, 'x', spin ? .3 : 0, k);
  ease(r.torso.rotation, 'z', tz, k); ease(r.torso.rotation, 'y', ty, k); ease(r.head.rotation, 'z', hz, k); ease(r.head.rotation, 'y', -ty * .6, k);
  ease(r.armL.rotation, 'x', al[0] - .12, k); ease(r.armL.rotation, 'z', al[1], k); ease(r.foreL.rotation, 'z', fl, k); ease(r.armR.rotation, 'x', ar[0] + .12, k); ease(r.armR.rotation, 'z', ar[1], k); ease(r.foreR.rotation, 'z', fr, k);
  ease(r.weapon.rotation, 'z', spin ? -Math.PI / 2 : W - r.torso.rotation.z - r.armR.rotation.z - r.foreR.rotation.z, k);
  if (r.cape) { const p = r.cape.m.geometry.attributes.position, b = r.cape.base; r.blow = (r.blow ?? .12) + ((spin ? 1.1 : vault ? .9 : move ? .95 : .12) - (r.blow ?? .12)) * Math.min(1, q * .5); const f = r.blow; for (let i = 0; i < p.count; i++) { const y = -b[i * 3 + 1], z = b[i * 3 + 2]; p.setXYZ(i, -y * f - Math.sin(t * (move ? 15 : 2.4) - y * 6 + z * 3) * .06 * y - Math.cos(z * 22) * .018 * (1 + y), -y * (1 - f * .34), z * (1 + y * .45)); } p.needsUpdate = true; if (!o.cheap) r.cape.m.geometry.computeVertexNormals(); }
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

// ---------- Finishing pass ----------
// The world is drawn in high dynamic range with multisampling, then: contact shadows (High), bloom, sharpening, grade, tone map.
function finisher(gl, cam) {
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(), qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false; qs.add(quad);
  const vert = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}', U = o => Object.fromEntries(Object.entries(o).map(([k, value]) => [k, { value }]));
  const mat = (uniforms, body, o = {}) => new THREE.ShaderMaterial({ uniforms: U(uniforms), vertexShader: vert, fragmentShader: 'varying vec2 v;\n' + body, depthTest: false, depthWrite: false, ...o });
  const V2 = () => new THREE.Vector2(), NLEV = 5;
  const down = mat({ t: null, px: V2(), first: 0 }, `uniform sampler2D t;uniform vec2 px;uniform float first;
vec3 s(vec2 o){vec3 c=min(texture2D(t,v+o*px).rgb,vec3(12.));if(first>.5){float l=max(c.r,max(c.g,c.b));c*=smoothstep(.75,1.9,l)/(1.+l*.12);}return c;}
void main(){gl_FragColor=vec4(s(vec2(0))*.25+(s(vec2(1,1))+s(vec2(-1,1))+s(vec2(1,-1))+s(vec2(-1,-1)))*.1875,1.);}`);
  const up = mat({ t: null, px: V2(), k: 1 }, `uniform sampler2D t;uniform vec2 px;uniform float k;
void main(){vec3 c=texture2D(t,v).rgb*4.;c+=(texture2D(t,v+vec2(px.x,0)).rgb+texture2D(t,v-vec2(px.x,0)).rgb+texture2D(t,v+vec2(0,px.y)).rgb+texture2D(t,v-vec2(0,px.y)).rgb)*2.;c+=texture2D(t,v+px).rgb+texture2D(t,v-px).rgb+texture2D(t,v+vec2(px.x,-px.y)).rgb+texture2D(t,v+vec2(-px.x,px.y)).rgb;gl_FragColor=vec4(c/16.*k,1.);}`, { blending: THREE.AdditiveBlending, transparent: true });
  // Contact shadows: how much of the hemisphere above each point is covered by nearby surfaces
  const ao = mat({ d: null, size: V2(), px: V2(), range: 1 }, `uniform sampler2D d;uniform vec2 size,px;uniform float range;
vec3 P(vec2 u){return vec3((u-.5)*size,-texture2D(d,u).r*range);}
void main(){vec3 p=P(v),a=P(v+vec2(px.x,0))-p,b=p-P(v-vec2(px.x,0)),c=P(v+vec2(0,px.y))-p,e=p-P(v-vec2(0,px.y));vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(e.z)?c:e));
float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),o=0.;
for(int i=0;i<12;i++){float f=(float(i)+.5)/12.,g=(float(i)+j)*2.39996;vec3 q=P(v+vec2(cos(g),sin(g))*sqrt(f)*.85/size)-p;float l=dot(q,q);o+=max(0.,dot(n,q)-.04)/(l+.06)*smoothstep(1.4,.2,l);}
gl_FragColor=vec4(vec3(clamp(1.-o*.17,0.,1.)),1.);}`);
  const end = mat({ t: null, b: null, a: null, px: V2(), apx: V2(), bloom: .5, useAO: 0, sharp: .5 }, `uniform sampler2D t,b,a;uniform vec2 px,apx;uniform float bloom,useAO,sharp;
vec3 T(vec2 o){vec3 c=texture2D(t,v+o*px).rgb;return c/(1.+max(c.r,max(c.g,c.b)));}
void main(){vec3 c=T(vec2(0)),n=T(vec2(0,1)),s=T(vec2(0,-1)),e=T(vec2(1,0)),w=T(vec2(-1,0));
vec3 lo=min(c,min(min(n,s),min(e,w))),hi=max(c,max(max(n,s),max(e,w)));c=clamp(c+(c*4.-n-s-e-w)*sharp*.25,lo*.85,hi*1.12);c/=max(.02,1.-max(c.r,max(c.g,c.b)));
if(useAO>.5){float o=0.;for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)o+=texture2D(a,v+vec2(x,y)*apx).r;o/=9.;c*=mix(o,1.,smoothstep(.6,3.,max(c.r,max(c.g,c.b))));}
c+=texture2D(b,v).rgb*bloom;
float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.1);c*=mix(vec3(.93,.99,1.09),vec3(1.05,1.,.95),smoothstep(.02,.5,l));c=max(vec3(0.),.18*pow(c/.18,vec3(1.07)));
gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
gl_FragColor.rgb+=(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5)/255.;}`);
  let main = null, aoT = null, lev = [], level = -1, W = 0, H = 0;
  const rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(Math.max(2, w | 0), Math.max(2, h | 0), { type: THREE.HalfFloatType, depthBuffer: false, ...o });
  const free = () => { main?.depthTexture?.dispose(); main?.dispose(); aoT?.dispose(); lev.forEach(l => l.dispose()); main = aoT = null; lev = []; };
  const pass = (m, to) => { quad.material = m; gl.setRenderTarget(to); gl.render(qs, qc); };
  return {
    setup(q, w, h) {
      if (q === level && w === W && h === H) return; level = q; W = w; H = h; free(); if (!q) return;
      main = rt(w, h, { samples: q > 1 ? 4 : 2, depthBuffer: true }); if (q > 1) { main.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); aoT = rt(w / 2, h / 2, { type: THREE.UnsignedByteType }); }
      for (let i = 1; i <= NLEV; i++) lev.push(rt(w >> i, h >> i));
    },
    draw(scene) {
      if (!level) { gl.setRenderTarget(null); gl.render(scene, cam); return; }
      gl.setRenderTarget(main); gl.render(scene, cam); const auto = gl.autoClear, sh = gl.shadowMap.autoUpdate; gl.shadowMap.autoUpdate = false; gl.autoClear = false;
      if (aoT) { const u = ao.uniforms; u.d.value = main.depthTexture; u.size.value.set(cam.right - cam.left, cam.top - cam.bottom); u.px.value.set(1 / W, 1 / H); u.range.value = cam.far - cam.near; pass(ao, aoT); }
      lev.forEach((l, i) => { const s = i ? lev[i - 1] : main; down.uniforms.t.value = s.texture; down.uniforms.px.value.set(1 / s.width, 1 / s.height); down.uniforms.first.value = i ? 0 : 1; pass(down, l); });
      for (let i = NLEV - 1; i > 0; i--) { up.uniforms.t.value = lev[i].texture; up.uniforms.px.value.set(1 / lev[i].width, 1 / lev[i].height); pass(up, lev[i - 1]); }
      const u = end.uniforms; u.t.value = main.texture; u.b.value = lev[0].texture; u.a.value = aoT?.texture || null; u.useAO.value = aoT ? 1 : 0; u.px.value.set(1 / W, 1 / H); if (aoT) u.apx.value.set(1 / aoT.width, 1 / aoT.height); u.bloom.value = .2; pass(end, null);
      gl.autoClear = auto; gl.shadowMap.autoUpdate = sh;
    },
  };
}
// Something for metal and wet stone to reflect: a cold night sky, a low moon and a few distant fires
function nightSky(gl) {
  const s = new THREE.Scene(), pm = new THREE.PMREMGenerator(gl), ball = (c, k, r, p) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: r > 20 ? 1 : 0 })); if (p) m.position.set(...p); s.add(m); };
  s.add(new THREE.Mesh(new THREE.SphereGeometry(40, 32, 16), new THREE.ShaderMaterial({ side: 1, vertexShader: 'varying float h;void main(){h=normalize(position).y;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying float h;void main(){gl_FragColor=vec4(mix(vec3(.05,.042,.04),mix(vec3(.2,.25,.34),vec3(.06,.08,.14),smoothstep(0.,.8,h)),smoothstep(-.12,.08,h)),1.);}' })));
  ball(0xbcd0f0, 14, 3.2, [-14, 24, 9]); for (const [x, z] of [[20, 6], [-8, -22], [-20, 12]]) ball(0xff7a30, 5, 1.6, [x, 2.5, z]);
  const t = pm.fromScene(s, .03).texture; pm.dispose(); return t;
}

// ---------- The scene ----------
export function createScene(canvas) {
  const gl = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.35; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; gl.setClearColor(0x04070a);
  const scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 260), post = finisher(gl, cam); const sky = scene.environment = nightSky(gl); scene.environmentIntensity = .55; const time = { value: 0 }, uR = { value: Sim.ARENA };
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
      s.uniforms.tC = { value: S.cobble.map }; s.uniforms.tN = { value: S.cobble.normalMap }; s.uniforms.tF = { value: noiseTex }; s.vertexShader = 'attribute vec3 aMix;varying vec3 vMx;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvMx=aMix;');
      s.fragmentShader = 'uniform sampler2D tC,tN,tF;varying vec3 vMx;\n' + s.fragmentShader.replace('#include <map_fragment>', 'vec4 mA=texture2D(map,vMapUv),mB=texture2D(tC,vMapUv*1.15);float mk=smoothstep(.38,.6,vMx.x+(mB.a-.55)*.55);vec3 fine=texture2D(tF,vMapUv*3.7).rgb;float grit=(fine.g*.6+texture2D(tF,vMapUv*9.3).b*.4)-.5;vec3 grass=mA.rgb*vec3(.86,1.06,.72);diffuseColor.rgb*=mix(mix(mA.rgb,grass,vMx.z),mB.rgb*.9,mk)*vMx.y*1.35*(1.+grit*.6);')
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,mix(.42,.85,mB.a),mk);').replace('#include <normal_fragment_maps>', 'vec3 mapN=mix(texture2D(normalMap,vNormalMapUv).xyz,texture2D(tN,vNormalMapUv*1.15).xyz,mk)*2.-1.;mapN.xy+=vec2(dFdx(grit),dFdy(grit))*-1.6;mapN.xy*=normalScale;normal=normalize(tbn*mapN);');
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
  const vA = [0x74b4e8, 0xd8503c].map(c => vortex(c, 2, 1.1, .9, .95)), vB = [0x2c5a86, 0x6a1c18].map(c => vortex(c, 3, 1.6, 1.3, .8)), vC = [0x7fbdf0, 0xe2604a].map(c => vortex(c, 3, .5, .45, .85, 1)), vD = [0x32608c, 0x74241c].map(c => vortex(c, 4, .8, .7, .7, 1));
  const funnel = k => new THREE.LatheGeometry([[.3, 0], [.34, .4], [.42, 1], [.6, 1.8], [.85, 2.6], [1.25, 3.4], [1.6, 3.9]].map(([r, y]) => new THREE.Vector2(r * k, y)), 26), tall = funnel(1), thin = funnel(.68);
  const sprite = (col, s, op = 1) => { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: col, blending: THREE.AdditiveBlending, transparent: true, opacity: op, depthWrite: false })); m.scale.setScalar(s); m.renderOrder = 6; return m; };
  const ringGeo = new THREE.RingGeometry(.86, 1, 40).rotateX(-Math.PI / 2), discGeo = new THREE.CircleGeometry(1, 36).rotateX(-Math.PI / 2), flat = (geo, col, op) => { const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: op, depthWrite: false })); m.position.y = .13; m.renderOrder = 3; return m; };
  const tuskK = new Kit(1).add(M.bone, new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[-1.3, 0, 0], [-.3, .12, 0], [.6, .08, 0], [1, 0, 0]].map(a => new THREE.Vector3(...a))), 12, .085, 8)).add(M.bone, new THREE.ConeGeometry(.088, .75, 8), [1.36, -.03, 0], [0, 0, -Math.PI / 2 - .06]).add(M.gore, cyl(.09, .09, .25, 8), [.75, .06, 0], [0, 0, 1.5]);
  const shellGeo = (() => { const p = []; for (let i = 0; i <= 60; i++) { const a = i / 60 * TAU * 2.6, r = .62 * Math.exp(-a * .12); p.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, i * .002)); } const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p), 90, .19, 9), q = g.attributes.position; for (let i = 0; i < q.count; i++) { const ring = Math.floor(i / 10), k = (1 - ring / 118) * (1 + (ring % 4 === 0 ? .14 : 0)), c = p[Math.min(60, Math.round(ring / 90 * 60))]; q.setXYZ(i, c.x + (q.getX(i) - c.x) * k, c.y + (q.getY(i) - c.y) * k, c.z + (q.getZ(i) - c.z) * k); } g.computeVertexNormals(); return g; })();
  const shardGeo = one(new Kit(2).add(M.bone, new THREE.ConeGeometry(.12, 1.15, 5), [.2, 0, 0], [0, 0, -Math.PI / 2]).add(M.bone, new THREE.ConeGeometry(.08, .6, 4), [-.05, .1, .18], [0, .3, -Math.PI / 2]).add(M.bone, new THREE.ConeGeometry(.07, .5, 4), [-.1, -.05, -.18], [0, -.3, -Math.PI / 2]), M.bone);
  const boneTint = [0x16324f, 0x5a120c].map(c => { const m = M.bone.clone(); m.emissive = new THREE.Color(c); return m; });
  const make = {
    tusk: s => { const g = new THREE.Group(), m = tuskK.build(); m.position.y = 1.35; const t = sprite(LIGHT[s.team], 2.4, .55); t.position.set(-.5, 1.35, 0); g.add(m, t); return g; },
    ammo: s => { const g = new THREE.Group(), m = new THREE.Mesh(shellGeo, M.bone); m.castShadow = true; m.scale.setScalar(1.15); m.position.y = 1.05; const a = sprite(LIGHT[s.team], 3.8, .6); a.position.y = 1.05; g.add(m, a); g.spin = m; g.light = [LIGHT[s.team], 16]; return g; },
    spout: s => { const g = new THREE.Group(), a = new THREE.Mesh(tall, vA[s.team]), b = new THREE.Mesh(thin, vB[s.team]), d = flat(ringGeo, TEAM[s.team], .7); a.renderOrder = b.renderOrder = 5; d.scale.setScalar(.95); g.add(b, a, d); g.light = [LIGHT[s.team], 9]; return g; },
    wave: s => { const m = new THREE.InstancedMesh(shardGeo, boneTint[s.team], 100); m.castShadow = true; m.frustumCulled = false; m.count = 0; const g = new THREE.Group(); g.add(m); g.inst = m; return g; },
  };
  const lampK = new Kit(1).add(M.black, cyl(.05, .09, 1.1, 7), [0, .55, 0]).add(M.black, cyl(.26, .3, .07, 8), [0, .04, 0]).add(M.black, cyl(.2, .2, .06, 8), [0, 1.12, 0]).add(M.black, new THREE.ConeGeometry(.27, .26, 8), [0, 1.83, 0]).add(M.black, new THREE.TorusGeometry(.08, .02, 5, 10), [0, 2.02, 0]); for (let i = 0; i < 6; i++) lampK.add(M.black, box(.03, .6, .03), [Math.cos(i * TAU / 6) * .19, 1.42, Math.sin(i * TAU / 6) * .19]);
  const lampBody = lampK.build(), lampCore = cyl(.14, .17, .58, 10), flagGeo = new THREE.PlaneGeometry(.55, .3, 6, 1).translate(.28, .2, 0);
  const mkLamp = team => { const g = new THREE.Group(), body = lampBody.clone(), core = new THREE.Mesh(lampCore, M.glow[team]), s = sprite(LIGHT[team], 3, .75), r = flat(ringGeo, TEAM[team], .95), d = flat(discGeo, TEAM[team], .28); body.scale.setScalar(1.15); core.position.y = 1.62; s.position.y = 1.65; r.scale.setScalar(.8); d.scale.setScalar(.8); const f = new THREE.Mesh(flagGeo, M.team[team]); f.position.set(0, 2.1, 0); g.add(body, core, d, r, f, s); g.glow = s; g.flag = f; g.light = [LIGHT[team], 7]; return g; };
  const mkPuddle = team => { const g = new THREE.Group(), a = flat(discGeo, [0x1f6fb8, 0xa31d12][team], .6), b = flat(discGeo, [0xbfe4ff, 0xffb29a][team], .5), r = flat(ringGeo, TEAM[team], .95); b.scale.setScalar(.55); g.add(a, b, r); g.light = [LIGHT[team], 11]; return g; };
  // Sea creatures
  const anglerK = side => { const k = new Kit(2.2); k.add(M.scale, shape(new THREE.SphereGeometry(.3, 26, 18), v => { v.z *= .72; if (v.x < 0) { v.y *= 1 + v.x * 1.5; v.z *= 1 + v.x * 1.6; } if (v.x > .12 && Math.abs(v.y) < .13) v.x -= .1; })).add(M.gore, ball(.17, 12, 8), [.1, -.01, 0], [0, 0, 0], [1, .6, .9]); for (const s of [1, -1]) { for (let i = 0; i < 5; i++) { const z = s * (.03 + i * .036), x = .27 - i * i * .011; k.add(M.bone, new THREE.ConeGeometry(.013, .13, 5), [x, .06, z], [Math.PI, 0, 0]).add(M.bone, new THREE.ConeGeometry(.013, .15, 5), [x + .01, -.075, z]); } k.add(M.void, ball(.045, 8, 6), [.16, .15, s * .12]).add(M.glow[side], ball(.03, 8, 6), [.18, .16, s * .135]).add(M.fin, shape(new THREE.ConeGeometry(.12, .3, 4, 2), v => { v.x *= .15; }), [-.04, -.03, s * .28], [s * 1.6, .5, 0]); } k.add(M.fin, shape(new THREE.ConeGeometry(.16, .34, 5, 2), v => { v.z *= .1; }), [-.08, .3, 0], [0, 0, .6]).add(M.black, horn([[.08, .26, 0], [.2, .5, 0], [.42, .48, 0], [.48, .36, 0]], .018, .008, 18, 6)).add(M.glow[side], ball(.05, 10, 7), [.48, .34, 0]); const t = new Kit(2.2).add(M.fin, shape(new THREE.ConeGeometry(.17, .4, 5, 2), v => { v.z *= .1; }), [-.18, 0, 0], [0, 0, -Math.PI / 2]).add(M.scale, horn([[.06, 0, 0], [-.12, 0, 0]], .09, .03, 4, 8)); return [k.build(), t.build()]; };
  const anglers = [null, null];
  const mkPet = p => {
    const g = new THREE.Group(); if (p.k) { const body = new THREE.Group(); body.scale.setScalar(1.3); const a = spawn(defOf('levi'), p.team, body), d = flat(discGeo, 0x02070a, .9), f = flat(ringGeo, TEAM[p.team], .9); g.add(body, d, f); d.scale.setScalar(1.15); f.scale.setScalar(1.22); Object.assign(g, { J: a.J, U: a.U, body, born: 0, bite: 9, light: [LIGHT[p.team], 5] }); return g; }
    anglers[p.team] ??= anglerK(p.team); const b = new THREE.Group(), [h, t] = anglers[p.team].map(q => q.clone()), s = sprite(LIGHT[p.team], .9, .8); t.position.x = -.26; s.position.set(.48, .34, 0); b.add(h, t, s); b.scale.setScalar(1.15); g.add(b); const f = flat(ringGeo, TEAM[p.team], .8); f.scale.setScalar(.3); g.add(f); Object.assign(g, { fish: b, tail: t, born: 0, bite: 9 }); return g;
  };
  function movePet(o, p, t, dt, own) {
    const dx = p.x - o.position.x, dz = p.y - o.position.z, d = Math.hypot(dx, dz); if (d > 3 && o.born > .05) o.born = .12; o.born += dt; o.bite += dt; o.position.set(p.x, 0, p.y);
    if (p.k ? own : d > .004 && d < 3) { const a = p.k ? -own.face : Math.atan2(-dz, dx); o.a = (o.a ?? a) + Math.atan2(Math.sin(a - (o.a ?? a)), Math.cos(a - (o.a ?? a))) * Math.min(1, dt * 7); } const rise = Math.min(1, o.born / .35), e = 1 - (1 - rise) ** 3, b = Math.max(0, 1 - o.bite / .4), snap = Math.sin(b * Math.PI);
    if (p.k) { o.rotation.y = o.a || 0; o.body.position.y = (e - 1) * 6; const A = [.3, .2, .1, 0, -.04, -.08, -.13, -.18, -.26, -.32, -.34]; for (let i = 0; i < 11; i++) { o.J['b' + i].rotation.z = A[i] + Math.sin(t * 2.2 - i * .55) * .055 - snap * .1; o.J['b' + i].rotation.x = Math.sin(t * 1.7 - i * .6) * .07; } o.J.head.rotation.z = .55 + Math.sin(t * 2.2) * .08 + snap * .5; o.J.jaw.rotation.z = -.22 - Math.sin(t * 1.3) * .08 - snap * .5; o.U.uFlash.value = p.hp < .3 ? .06 + Math.sin(t * 12) * .06 : 0; if (Math.random() < dt * 14) { const a = Math.random() * TAU; dust.add(p.x + Math.cos(a), .15, p.y + Math.sin(a), Math.cos(a), rr(1, 3), Math.sin(a), 0x37525c, rr(5, 12), .5, 7, .7); } }
    else { o.fish.position.y = .95 + Math.sin(t * 4 + p.id) * .12 - (1 - e) * .8; o.fish.position.x = snap * .5; o.rotation.y = o.a || 0; o.fish.rotation.z = snap * .3; o.tail.rotation.y = Math.sin(t * 15 + p.id) * .55; }
  }

  // Teleport: the old body burns away where it stood, a streak of light joins the two places, and the new one burns in.
  function husk(p) {
    if (!p.husk) { const U = newU(p.side), mat = alive(M.black, U, true); mat.side = 0; const bones = p.bones.map(() => { const b = new THREE.Bone(); b.matrixAutoUpdate = b.matrixWorldAutoUpdate = false; return b; }); p.husk = { U, bones, meshes: skin(p.def, bones, () => mat) }; for (const m of p.husk.meshes) { m.castShadow = false; scene.add(m); } }
    p.bones.forEach((b, i) => p.husk.bones[i].matrixWorld.copy(b.matrixWorld)); p.husk.t = 0; for (const m of p.husk.meshes) m.visible = true;
  }
  const streakGeo = new THREE.PlaneGeometry(1, 1); { const c = new Float32Array(16), u = streakGeo.attributes.uv; for (let i = 0; i < 4; i++) { const k = u.getX(i); c.set([k, k, k, k], i * 4); } streakGeo.setAttribute('color', new THREE.BufferAttribute(c, 4)); }
  function blink(p, x0, z0, x1, z1) {
    husk(p); p.tp = 0; const col = p.side ? 0xff6a4a : 0x7cc4ff, L = Math.hypot(x1 - x0, z1 - z0), a = -Math.atan2(z1 - z0, x1 - x0);
    for (const [y, h] of [[1.5, .8], [1.5, .16], [.12, .5]]) { const m = new THREE.Mesh(streakGeo, new THREE.MeshBasicMaterial({ color: h === .16 ? 0xffffff : col, vertexColors: true, transparent: true, side: 2, depthWrite: false, blending: THREE.AdditiveBlending, map: null })); m.position.set((x0 + x1) / 2, y, (z0 + z1) / 2); m.rotation.set(0, a, 0); if (y < 1) { m.rotation.set(-Math.PI / 2, 0, a); } m.scale.set(L, h, 1); m.renderOrder = 6; scene.add(m); fx.push({ o: m, t: 0, d: .24, up(k) { m.scale.y = h * (1 - k) ** 2; m.material.opacity = 1 - k; } }); }
    flash(x1, 1.4, z1, col, 4.6, .28, 34); ringFx(x1, z1, 1.7, col, .35); ringFx(x0, z0, 1.1, col, .25);
    for (let i = 0; i < 26; i++) { const q = Math.random() * TAU, k = Math.random(), f = i < 14; glow.add(f ? x1 + Math.cos(q) * 1.1 : mix(x0, x1, k), rr(.1, 2.4), f ? z1 + Math.sin(q) * 1.1 : mix(z0, z1, k), f ? -Math.cos(q) * 4 : 0, rr(.5, 2.5), f ? -Math.sin(q) * 4 : 0, col, rr(3, 9), rr(.2, .45)); }
  }

  const live = new Map(); let people = [], fx = [], lastRoster = null, fadeMats = new Map(), quality = 2, scale = 1, W = 1, H = 1;
  const kill = o => { scene.remove(o); o.traverse(m => { if (m.isInstancedMesh) m.dispose(); }); };
  function sync(list, kind, mk) { const seen = new Set(); for (const s of list) { const id = kind + s.id; seen.add(id); let o = live.get(id); if (!o) { o = mk(s); live.set(id, o); scene.add(o); } o.data = s; } for (const [id, o] of live) if (id[0] === kind && !seen.has(id)) { kill(o); live.delete(id); } }
  function flash(x, y, z, col, size, d, light = 0) { const s = sprite(col, size); s.position.set(x, y, z); scene.add(s); fx.push({ o: s, t: 0, d, up(k) { s.material.opacity = 1 - k; s.scale.setScalar(size * (.6 + k * .7)); }, light: light && [col, light], }); }
  function ringFx(x, z, r, col, d) { const m = flat(ringGeo, col, 1); m.position.set(x, .16, z); scene.add(m); fx.push({ o: m, t: 0, d, up(k) { m.scale.setScalar(.2 + r * Math.sqrt(k)); m.material.opacity = (1 - k) * .9; } }); }

  const api = {
    setQuality(q) { quality = q; scene.environment = q ? sky : null; { const a = [2, 8, 16][q]; for (const s of Object.values(S)) for (const t of Object.values(s)) if (t.anisotropy !== a) { t.anisotropy = a; t.needsUpdate = true; } } pool.forEach((p, i) => { p.visible = i < [3, 5, 7][q]; }); gl.shadowMap.enabled = q > 0; moon.castShadow = q > 0; const n = q > 1 ? 4096 : 2048; if (moon.shadow.mapSize.x !== n) { moon.shadow.mapSize.set(n, n); moon.shadow.map?.dispose(); moon.shadow.map = null; } api.resize(W, H); },
    setScale(k) { scale = k; api.resize(W, H); },
    resize(w, h) { W = w; H = h; const d = globalThis.devicePixelRatio || 1; gl.setPixelRatio((quality > 1 ? Math.min(d, 2) : quality ? Math.min(d, 1.5) : Math.min(d, 1) * .85) * scale); gl.setSize(w, h, false); post.setup(quality, canvas.width, canvas.height); },
    reset(roster) {
      for (const p of people) { scene.remove(p.root); for (const m of p.husk?.meshes || []) scene.remove(m); } for (const g of gibs) scene.remove(g.m); for (const [, o] of live) kill(o); for (const f of fx) scene.remove(f.o); live.clear(); gibs = []; fx = []; for (const m of stains) { m.count = m.n = 0; }
      people = roster.map(r => { const p = person(r.cls, r.team); p.side = r.team; const base = flat(ringGeo, TEAM[r.team], .95), pad = flat(discGeo, TEAM[r.team], .3); base.scale.setScalar(.82); pad.scale.setScalar(.8); pad.position.y = .12; p.root.add(base, pad); p.base = base; p.mark = flat(new THREE.RingGeometry(.9, 1.02, 5, 1, 0, TAU * .8).rotateX(-Math.PI / 2), 0xffffff, .9); p.mark.visible = false; p.root.add(p.mark); if (r.cls === 'kite') { p.ring = new THREE.Group(); const a = new THREE.Mesh(new THREE.CylinderGeometry(Sim.STORM_R, Sim.STORM_R - .6, 2.1, 44, 1, true), vC[r.team]), b = new THREE.Mesh(new THREE.CylinderGeometry(Sim.STORM_R - .5, Sim.STORM_R - 1.4, 1.3, 40, 1, true), vD[r.team]); a.position.y = 1.05; b.position.y = .65; a.renderOrder = b.renderOrder = 5; p.ring.add(b, a); p.root.add(p.ring); } if (p.glow) { const s = sprite(p.glow[0], 1.3, .7); s.position.set(p.glow[1], p.glow[2], 0); p.weapon.add(s); } p.x = undefined; scene.add(p.root); return p; });
      lastRoster = roster;
    },
    event(e, s) {
      if (!lastRoster) return; const u = i => s.u[i];
      if (e[0] === 'hit') { const [, x, y, amt, , by] = e, b = u(by), dx = b ? x - b[0] : 0, dz = b ? y - b[1] : 0, l = Math.hypot(dx, dz) || 1; bleed(x, 1.5, y, Math.min(80, 16 + amt / 4), 2.8, dx / l * 3.5, dz / l * 3.5); if (amt > 35) stain(x + dx / l * .8, y + dz / l * .8, rr(.9, 2)); }
      else if (e[0] === 'phit') { const [, x, y, amt, , big] = e; for (let i = 0; i < (big ? 14 : 7); i++) dust.add(x, big ? rr(.8, 3) : 1, y, rr(-3, 3), rr(.5, 4), rr(-3, 3), 0x14383c, rr(4, 9), .7, 11, .9); }
      else if (e[0] === 'kill') { const [, by, who, x, y] = e, b = u(by), dx = b ? x - b[0] : 0, dz = b ? y - b[1] : 0, l = Math.hypot(dx, dz) || 1; butcher(x, y, lastRoster[who].team, dx / l, dz / l); }
      else if (e[0] === 'tele') { const p = people[e[5]]; if (p) p.jumping = .4; }
      else if (e[0] === 'boom') { const [, , x, y, r] = e; ringFx(x, y, r, 0xcdbb98, .4); for (let i = 0; i < 34; i++) { const a = Math.random() * TAU, f = rr(1, 6); dust.add(x, .2, y, Math.cos(a) * f, rr(.6, 4), Math.sin(a) * f, 0x2a2420, rr(18, 48), rr(.5, 1), 4, .7); } }
      else if (e[0] === 'zap') { const foe = e[6], zc = foe ? 0xff6a4a : 0x8cc8ff; flash(e[1], 1.65, e[2], zc, 3, .16, 26); flash(e[3], 1.4, e[4], zc, 2.2, .16); for (let i = 0; i < 9; i++) glow.add(e[3], 1.4, e[4], rr(-4, 4), rr(0, 5), rr(-4, 4), zc, rr(3, 7), .35, 9); }
      else if (e[0] === 'bite') { const o = live.get('m' + e[1]); if (o) o.bite = 0; }
      else if (e[0] === 'pet' || e[0] === 'petdead') { const big = e[3], n = big ? 60 : 12, dead = e[0] === 'petdead'; ringFx(e[1], e[2], big ? 2.6 : .8, 0xa8c4cc, .45); for (let i = 0; i < n; i++) { const a = Math.random() * TAU, f = rr(1, big ? 6 : 2.5); dust.add(e[1], rr(.2, dead && big ? 3 : .5), e[2], Math.cos(a) * f, rr(1, big ? 8 : 3), Math.sin(a) * f, dead && i % 2 ? 0x5c0407 : 0x4f6e78, rr(4, big ? 15 : 8), 1.4, 13, .8, dead && i % 2 ? 1 : 0); } if (dead && big) stain(e[1], e[2], 3); }
      else if (e[0] === 'puff') for (let i = 0; i < 12; i++) dust.add(e[1], 1.1, e[2], rr(-2, 2), rr(0, 2.4), rr(-2, 2), 0x3a3632, rr(10, 28), .55, 2, .7);
      else if (e[0] === 'cast' && u(e[1])) { const p = u(e[1]), id = Sim.CLASSES[lastRoster[e[1]].cls].skills[e[2]].id; if (id === 'slice') { const m = new THREE.Mesh(new THREE.RingGeometry(1, 2.75, 30, 1, -.95, 1.9).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xe8dcc8, transparent: true, opacity: 0, side: 2, depthWrite: false, blending: THREE.AdditiveBlending })); m.position.set(p[0], 1.25, p[1]); m.rotation.y = -p[3]; m.renderOrder = 5; scene.add(m); fx.push({ o: m, t: 0, d: .6, up(k) { m.material.opacity = k < .45 ? 0 : (1 - k) * 1.1; } }); } else if (id !== 'tele' && id !== 'whirl' && id !== 'vault') flash(p[0] + Math.cos(p[3]) * .7, 1.7, p[1] + Math.sin(p[3]) * .7, LIGHT[lastRoster[e[1]].team], 1.8, .25, 10); }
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
        const u = v.units[i]; if (!u) { p.root.visible = false; return; } const on = p.root.visible = !!(u.fl & F.ALIVE) && near(u.x, u.y, 8); const sp = p.x === undefined ? 0 : Math.hypot(u.x - p.x, u.y - p.y), x0 = p.x, y0 = p.y; p.x = u.x; p.y = u.y; p.jumping = Math.max(0, (p.jumping || 0) - dt); if (u.fl & F.ALIVE && !(u.fl & (F.VAULT | F.SPIN)) && sp > (p.jumping ? Math.max(.7, dt * 24) : Math.max(3, dt * 45))) { p.jumping = 0; if (near(x0, y0, 6) || on) blink(p, x0, y0, u.x, u.y); }
        if (p.husk?.t !== undefined) { const h = p.husk; h.t += dt; h.U.uGone.value = Math.min(1, h.t / .32); h.U.uFlash.value = .5 * (1 - h.t / .32); if (h.t > .32) { h.t = undefined; for (const m of h.meshes) m.visible = false; } }
        p.move = clamp((p.move || 0) + (sp > dt * 2 && sp < Math.max(1.5, dt * 30) ? dt * 9 : -dt * 9)); if (!on) return;
        const spin = !!(u.fl & F.SPIN), mill = lastRoster[i].cls === 'mill'; p.root.position.set(u.x, u.fl & F.WET ? -.45 : 0, u.y); let a = -u.face; if (p.ang === undefined) p.ang = a; if (!spin) p.ang += Math.atan2(Math.sin(a - p.ang), Math.cos(a - p.ang)) * Math.min(1, dt * 26); if (spin) p.ang = (p.ang + dt * 26) % TAU; p.body.rotation.y = p.ang; p.tp = (p.tp ?? 9) + dt; const tk = Math.max(0, 1 - p.tp / .2), sq = tk * tk; p.body.scale.set(SIZE * (1 - sq * .55), SIZE * (1 + sq * .5), SIZE * (1 - sq * .55)); p.U.uGone.value = tk * .75; p.U.uFlash.value = sq * .9; const stun = !!(u.fl & F.STUN);
        pose(p, { t, dt, cheap: !quality, move: p.move > .3, swing: v.swing(i, mill), spin, vault: u.fl & F.VAULT ? Math.max(.01, u.vt) : 0, stun: stun && p.move < .3 }); { const rec = !!(u.fl & F.REC); if (rec && !p.rec) p.flinch = 1; p.rec = rec; p.flinch = Math.max(0, (p.flinch || 0) - dt * 5); if (p.flinch && !spin) { const k = Math.sin(p.flinch * Math.PI); p.torso.rotation.z += k * .22; p.torso.rotation.y += k * .2; p.head.rotation.z += k * .3; } p.U.uFlash.value = Math.max(p.U.uFlash.value, p.flinch * .22); }
        p.base.material.color.set(i === v.me ? 0xf4ead2 : TEAM[lastRoster[i].team]); p.mark.visible = i === v.lock || i === v.hover; if (p.mark.visible) { p.mark.scale.setScalar(i === v.lock ? 1.15 : .95); p.mark.rotation.y = i === v.lock ? t * 3 : 0; p.mark.material.color.set(i === v.lock ? 0xff3b30 : 0xffffff); }
        if (p.ring) { const s = u.fl & F.STORM; p.ring.visible = !!s; if (s) { p.ring.rotation.y = -t * 1.6; const low = u.st < 4 ? .55 + .45 * Math.sin(t * 14) : 1; p.ring.scale.set(1, low, 1); lights.push([u.x, 1.5, u.y, LIGHT[p.side], 7, 1]); for (let k = 0; k < 3; k++) { const q = Math.random() * TAU; glow.add(u.x + Math.cos(q) * 3.8, rr(.1, 1.9), u.y + Math.sin(q) * 3.8, -Math.sin(q) * 7, rr(-.5, 1.5), Math.cos(q) * 7, LIGHT[p.side], rr(3, 9), .35, 3, .7); } } }
        if (spin) { const q = -p.ang; for (let k = 0; k < 3; k++) { const b = q + k * 2.1; dust.add(u.x + Math.cos(b) * 1.6, .15, u.y + Math.sin(b) * 1.6, Math.cos(b) * 2, rr(.4, 1.6), Math.sin(b) * 2, 0x2c2621, rr(14, 34), .5, 1, .55); } if (!p.trail) { p.trail = new THREE.Mesh(new THREE.RingGeometry(1.2, 2.5, 40, 1, 0, 4.4).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xcfd6e0, transparent: true, opacity: .22, side: 2, depthWrite: false, blending: THREE.AdditiveBlending })); p.trail.renderOrder = 5; p.root.add(p.trail); } p.trail.position.y = 1.5; p.trail.rotation.y = p.ang; } if (p.trail) p.trail.visible = spin;
        if (stun) for (let k = 0; k < 2; k++) glow.add(u.x + rr(-.5, .5), rr(.2, 2.3), u.y + rr(-.5, .5), rr(-1, 1), rr(0, 2), rr(-1, 1), 0xa8ecff, rr(3, 8), .2);
        if (u.hp < u.max * .35 && Math.random() < dt * 5) dust.add(u.x, 1.2, u.y, rr(-.4, .4), 0, rr(-.4, .4), 0x6a060a, rr(4, 8), 2, 12, 1, 1);
        if (p.glow) lights.push([u.x + Math.cos(u.face) * .5, 1.8, u.y + Math.sin(u.face) * .5, p.glow[0], 5, 0]);
      });
      const f = v.focus; own.visible = !!f; if (f) own.position.set(f.x + .6, 3.6, f.y + .6);

      sync(v.shots, 's', s => make[s.k](s)); sync(v.lamps, 'l', s => mkLamp(s.team)); sync(v.puddles, 'p', s => mkPuddle(s.team)); sync(v.pets, 'm', mkPet);
      for (const [id, o] of live) {
        const s = o.data; if (s.k === 'wave') { const n = Math.min(100, Math.ceil(s.rr * 1.1 / .85) + 1); let k = 0; for (let i = 0; i < n; i++) { const a = s.a - .55 + 1.1 * i / Math.max(1, n - 1), x = s.x + Math.cos(a) * s.rr, y = s.y + Math.sin(a) * s.rr; if (!near(x, y, 4) || Sim.blocked(s.x, s.y, x, y)) continue; _m.compose(_v.set(x, .75 + Math.sin(i * 2.4 + t * 16) * .22, y), _q.setFromEuler(_e.set(t * 13 + i, -a, 0, 'YXZ')), _s.setScalar(.95 + (i * 7 % 5) * .13)); o.inst.setMatrixAt(k++, _m); if (Math.random() < .12) dust.add(x, .3, y, 0, rr(.3, 1), 0, 0x6d6455, rr(8, 22), .5, 0, .45); } _e.order = 'XYZ'; o.inst.count = k; o.inst.instanceMatrix.needsUpdate = true; continue; }
        if (id[0] === 'm') { o.visible = near(s.x, s.y, 9); movePet(o, s, t, dt, v.units[s.by]); { const L = v.lock === s.id + 8, on = L || v.hover === s.id + 8; if (on && !o.mark) { o.mark = flat(new THREE.RingGeometry(.9, 1.02, 5, 1, 0, TAU * .8).rotateX(-Math.PI / 2), 0xffffff, .9); o.add(o.mark); } if (o.mark) { o.mark.visible = on; o.mark.scale.setScalar(s.k ? 1.5 : .5); o.mark.rotation.y = L ? t * 3 : 0; o.mark.material.color.set(L ? 0xff3b30 : 0xffffff); } } if (o.visible && o.light) lights.push([s.x, 2.4, s.y, o.light[0], o.light[1], 1]); continue; }
        o.visible = near(s.x, s.y, 6); if (!o.visible) continue; o.position.set(s.x, 0, s.y);
        if (s.k === 'spout') { o.rotation.y = -t * 5; for (let k = 0; k < 2; k++) { const a = Math.random() * TAU, q = rr(.4, 1.2); glow.add(s.x + Math.cos(a) * q, .15, s.y + Math.sin(a) * q, -Math.sin(a) * 3, rr(1, 5), Math.cos(a) * 3, LIGHT[s.team], rr(3, 9), .4, 6, .7); } }
        else if (s.k) { o.rotation.y = -s.a; if (o.spin) { o.spin.rotation.z = -t * 7; dust.add(s.x + rr(-.2, .2), rr(.7, 1.3), s.y + rr(-.2, .2), 0, rr(.2, .8), 0, 0x1a0a0a, rr(16, 34), .7, 0, .6); if (Math.random() < .5) glow.add(s.x, 1, s.y, rr(-1, 1), rr(0, 2), rr(-1, 1), LIGHT[s.team], rr(3, 7), .4); } }
        else if (id[0] === 'p') { const k = Math.min(1, s.t / .15) * Math.min(1, (1.8 - s.t) * 4) * Sim.PUDDLE_R; o.scale.set(Math.max(.01, k), 1, Math.max(.01, k)); o.children[1].material.opacity = .3 + Math.random() * .4; if (Math.random() < .7) glow.add(s.x + rr(-1, 1), .1, s.y + rr(-1, 1), 0, rr(1, 4), 0, LIGHT[s.team], rr(3, 8), .25); }
        else if (id[0] === 'l') { o.glow.material.opacity = .65 + Math.sin(t * 13 + s.id) * .12 + Math.random() * .1; o.flag.rotation.y = -.8 + Math.sin(t * 3 + s.id) * .3; }
        if (o.light) lights.push([s.x, 1.5, s.y, o.light[0], o.light[1], 1]);
      }
      fx = fx.filter(q => { q.t += dt; const k = q.t / q.d; if (k >= 1) { scene.remove(q.o); return false; } q.up(k); if (q.light) lights.push([q.o.position.x, 1.8, q.o.position.z, q.light[0], q.light[1] * (1 - k), 2]); return true; });
      for (const g of gibs) if (!g.still) { g.vy -= 15 * dt; const p = g.m.position; p.x += g.vx * dt; p.y += g.vy * dt; p.z += g.vz * dt; g.m.rotation.x += g.r[0] * dt; g.m.rotation.y += g.r[1] * dt; g.m.rotation.z += g.r[2] * dt; if (Math.random() < dt * 26) dust.add(p.x, p.y, p.z, rr(-.5, .5), 0, rr(-.5, .5), 0x62050a, rr(4, 8), 2, 12, 1, 1); if (p.y < .17) { p.y = .17; if (Math.abs(g.vy) > 3) { stain(p.x, p.z, rr(.5, 1.1)); g.vy *= -.32; g.vx *= .5; g.vz *= .5; } else g.still = true; } }
      // Only a fixed handful of real lights: give them to whatever is closest and brightest
      lights.sort((a, b) => (b[5] - a[5]) * 60 + Math.hypot(a[0] - gx, a[2] - gy) - Math.hypot(b[0] - gx, b[2] - gy)); pool.forEach((p, i) => { const l = lights[i]; p.intensity = l ? l[4] * 1.5 : 0; if (l) { p.position.set(l[0], l[1], l[2]); p.color.set(l[3]); } });
      mist.forEach((m, i) => { m.position.x += dt * (.35 + i * .03); m.position.z += dt * .2; for (const [k, c] of [['x', gx], ['z', gy]]) { if (m.position[k] - c > 27) m.position[k] -= 54; if (m.position[k] - c < -27) m.position[k] += 54; } m.rotation.y += dt * .02; });
      glow.step(dt, () => {}); dust.step(dt, splat); post.draw(scene);
    },
    // Pictures of every fighter for the menu and the crew list, taken once with a throwaway renderer
    portraits() {
      const c = document.createElement('canvas'), g = new THREE.WebGLRenderer({ canvas: c, antialias: true, alpha: true, preserveDrawingBuffer: true }), out = {}; g.toneMapping = THREE.ACESFilmicToneMapping; g.toneMappingExposure = 1.5; g.setPixelRatio(1);
      const s = new THREE.Scene(), a = new THREE.DirectionalLight(0xffc89a, 3.4), b = new THREE.DirectionalLight(0x7fa4e0, 4), k = new THREE.OrthographicCamera(); a.position.set(3, 3, 3); b.position.set(-3, 3, -2); s.add(a, b, new THREE.HemisphereLight(0x8090a8, 0x302420, 1.3));
      for (const cls of Sim.CLASS_IDS) for (const team of [0, 1]) { const p = person(cls, team); pose(p, { t: 1, move: false, swing: 0, spin: false, vault: 0, stun: false }); p.root.rotation.y = -.55; s.add(p.root); for (const bust of [0, 1]) { if (!bust && team) continue; const w = bust ? 128 : 560, h = bust ? 104 : 460, hh = bust ? .52 : 1.5, y = bust ? 2.42 : 1.5; g.setSize(w, h, false); Object.assign(k, { left: -hh * w / h, right: hh * w / h, top: hh, bottom: -hh, near: .1, far: 30 }); k.position.set(9, y + 1.2, 1.5); k.lookAt(0, y, 0); k.updateProjectionMatrix(); g.render(s, k); const o = document.createElement('canvas'); o.width = w; o.height = h; o.getContext('2d').drawImage(c, 0, 0); out[cls + team + (bust ? 'b' : '')] = o; } s.remove(p.root); }
      g.dispose(); g.forceContextLoss(); return out;
    },
  };
  return api;
}
