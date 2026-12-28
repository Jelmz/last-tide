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
  leather: surface(512, 9, (u, v) => { const [e] = cells(u, v, 96, 180), g = fbm(u, v, 5, 181), wear = sstep(.5, .72, fbm(u, v, 9, 185)), crease = sstep(.022, 0, Math.abs(fbm(u, v, 7, 183, 4) - .47)), k = (.5 + g * .7) * mix(.9, 1, sstep(0, .25, e)) * mix(1, 1.5, wear) * mix(1, .6, crease); return [sstep(0, .3, e) * .07 + g * .6 - crease * .16, k, k * .97, k * .93, mix(.62, .9, wear)]; }),
  weave: surface(512, 6, (u, v) => { const g = fbm(u, v, 4, 190), a = Math.sin(u * TAU * 96), b = Math.sin(v * TAU * 96), w = (Math.sin((u + v) * TAU * 48) > 0 ? a : b) * .5 + .5, stain = sstep(.48, .75, fbm(u, v, 6, 195)), fray = sstep(.02, 0, Math.abs(fbm(u, v, 12, 197, 3) - .44)), k = (.6 + g * .75) * (.72 + w * .4) * mix(1, .45, stain) + fray * .22; return [g * .6 + w * .22 - fray * .3, k, k, k, .94]; }),
  plate: surface(512, 6, (u, v) => { const g = fbm(u, v, 8, 135), dent = cells(u, v, 14, 136)[0], scr = sstep(.012, 0, Math.abs(Math.sin((u * 3 + v * 7 + g * .2) * TAU * 3)) * .1) * sstep(.45, .6, fbm(u, v, 10, 138)), rust = sstep(.55, .75, fbm(u, v, 7, 145)), k = .6 + g * .55 + scr * .5; return [g * .3 + sstep(0, .5, dent) * .05 - scr * .3 - rust * .15, k * mix(1, .72, rust), k * mix(1, .42, rust), k * mix(1.04, .28, rust), mix(.34, .9, rust)]; }),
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
// Shared by every surface: 0 off, 1 displacement, 2 displacement with its own moon shadows; and where the moon is.
const uPom = { value: 0 }, uMoon = { value: new THREE.Vector3(0, 1, 0) }, noiseU = { value: noiseTex };
// Displacement: walk the view ray into the height map until it meets the surface, then look back toward the moon for shadow.
const PARALLAX = `uniform float uPom;uniform vec3 uMoon;vec2 pUv,gX,gY;float pSh=1.,gL;
vec2 rawUv(){return vMapUv;}
HGT
vec2 parallax(float depth){vec2 raw=rawUv();gX=dFdx(raw);gY=dFdy(raw);gL=max(0.,log2(max(length(gX),length(gY))*float(textureSize(map,0).x)));if(uPom<.5)return raw;
vec3 P=-vViewPosition,dx=dFdx(P),dy=dFdy(P),N=normalize(vNormal);if(!gl_FrontFacing)N=-N;
vec3 a=cross(dy,N),b=cross(N,dx);float det=dot(dx,a);if(abs(det)<1e-10)return raw;vec3 gu=(a*gX.x+b*gY.x)/det,gv=(a*gX.y+b*gY.y)/det;
vec3 t=(N*N.z-vec3(0.,0.,1.))/max(N.z,.3)*depth;vec2 d=vec2(dot(t,gu),dot(t,gv));float k=0.,h=1.,pk=0.,ph=1.;
for(int i=1;i<=9;i++){k=float(i)/9.;h=hgt(raw+d*k);if(h>=1.-k)break;pk=k;ph=h;}
float e0=max(0.,1.-pk-ph),e1=max(0.,h-1.+k);k=mix(pk,k,e0/max(e0+e1,1e-4));vec2 u=raw+d*k;
float nl=dot(N,uMoon);if(uPom>1.5&&nl>.1){vec3 q=(uMoon-N*nl)/max(nl,.3)*depth;vec2 m=vec2(dot(q,gu),dot(q,gv));float o=0.;k=max(0.,1.-hgt(u)-.03);for(int i=1;i<=4;i++){float j=float(i)/4.*k;o=max(o,(hgt(u+m*j)-1.+k-j)*(1.-float(i)/6.));}pSh=1.-clamp(o*4.5,0.,1.)*.62;}
return u;}`;
// Light that enters skin, fins and shell, scatters, and comes out softer, redder and a little further round.
const SCATTER = `uniform vec3 uSSS;
void RE_Direct_Skin(const in IncidentLight directLight,const in vec3 geometryPosition,const in vec3 geometryNormal,const in vec3 geometryViewDir,const in vec3 geometryClearcoatNormal,const in PhysicalMaterial material,inout ReflectedLight reflectedLight){
RE_Direct_Physical(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);
float nl=dot(geometryNormal,directLight.direction);vec3 w=max(vec3(0.),clamp((vec3(nl)+uSSS)/(1.+uSSS),0.,1.)-clamp(nl,0.,1.));
float through=pow(clamp(dot(geometryViewDir,-normalize(directLight.direction+geometryNormal*.4)),0.,1.),3.);
reflectedLight.directDiffuse+=directLight.color*(w*.9+through*uSSS*.5)*BRDF_Lambert(material.diffuseColor);}
#undef RE_Direct
#define RE_Direct RE_Direct_Skin`;
// fine: fibres, pores and scratches too small for the main texture, so surfaces hold up close
// One broken pixel would be smeared across the screen by the glow, so nothing invalid leaves a surface.
const SAFE = 'if(any(isnan(outgoingLight))||any(isinf(outgoingLight)))outgoingLight=diffuseColor.rgb*.2;outgoingLight=clamp(outgoingLight,0.,16.);\n#include <opaque_fragment>';
const FINE = `float fA=texture2D(tNoise,rawF()*5.3).g,fB=texture2D(tNoise,rawF()*13.7).b,fine=fA*.55+fB*.45-.5;diffuseColor.rgb*=1.+fine*.5;`;
function enhance(s, m, U) {
  const { pom, sss } = m.userData, live = !!U; Object.assign(s.uniforms, { tNoise: noiseU, uPom, uMoon }, U, sss && { uSSS: { value: new THREE.Vector3(...sss) } }); let f = s.fragmentShader;
  if (pom && !live) f = f.replace('#include <normalmap_pars_fragment>', '#include <normalmap_pars_fragment>\n' + PARALLAX.replace('HGT', 'float hgt(vec2 u){return textureLod(map,u,gL).a;}')).replace('#include <map_fragment>', `pUv=parallax(${pom.toFixed(3)});diffuseColor*=textureLod(map,pUv,max(0.,gL-.6));diffuseColor.rgb*=pSh;${FINE.replaceAll('rawF()', 'vMapUv')}`).replace('#include <roughnessmap_fragment>', 'float roughnessFactor=roughness*textureLod(roughnessMap,pUv,max(0.,gL-.6)).g;').replace('#include <normal_fragment_maps>', 'vec3 mapN=textureLod(normalMap,pUv,max(0.,gL-.6)).xyz*2.-1.;mapN.xy*=normalScale;normal=normalize(tbn*mapN);');
  else f = f.replace('#include <map_fragment>', '#include <map_fragment>\n' + FINE.replaceAll('rawF()', 'vMapUv')).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n{vec2 q=vMapUv*5.3;float c=texture2D(tNoise,q).g;normal=normalize(normal+(dot(tbn[0],tbn[0])>.01?tbn:mat3(1.))*vec3(c-texture2D(tNoise,q+vec2(.006,0.)).g,c-texture2D(tNoise,q+vec2(0.,.006)).g,0.)*1.1);}');
  if (sss) f = f.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + SCATTER);
  s.fragmentShader = 'uniform sampler2D tNoise;\n' + f.replace('#include <opaque_fragment>', SAFE);
}
const std = (s, color = 0xffffff, o = {}) => {
  const { bump = 1, sss, pom, brushed, ...rest } = o, m = new (brushed ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial)({ ...s, color, roughness: 1, metalness: 0, normalScale: new THREE.Vector2(bump, bump), ...rest });
  if (brushed) { m.anisotropy = brushed; m.anisotropyRotation = .4; } // highlights stretch across the grain of the metal
  m.userData = { sss, pom }; m.onBeforeCompile = q => enhance(q, m); m.customProgramCacheKey = () => 'std' + (pom || 0) + '/' + (sss || ''); return m;
};
const M = {
  stone: std(S.stone, 0xd5d3da, { pom: .13 }), dark: std(S.stone, 0x8a8894, { pom: .1 }), slate: std(S.slate, 0xffffff, { pom: .11 }), wood: std(S.wood, 0xffffff, { pom: .06, side: 2, emissive: 0x15110d }), beam: std(S.wood, 0xb5a598), bark: std(S.bark, 0xd8d0cc), rope: std(S.cloth, 0x5a4a38),
  sail: std(S.cloth, 0x6f6759, { side: 2 }), iron: std(S.metal, 0x8d929c, { metalness: .55 }), black: std(S.metal, 0x34363d, { metalness: .5 }), steel: std(S.plate, 0xe6ebf2, { metalness: .8, roughness: .7, brushed: .85 }), brass: std(S.metal, 0xc4974c, { metalness: .8, roughness: .8, brushed: .5 }),
  leather: std(S.leather, 0x7a4f33), hide: std(S.leather, 0x3a2a20), strap: std(S.leather, 0x291b13), felt: std(S.weave, 0x24211f, { side: 2 }), coat: std(S.leather, 0x3d2f3c, { side: 2 }), shroud: std(S.weave, 0x37505a, { side: 2, bump: 1.4 }), net: std(S.weave, 0x59604e, { side: 2, bump: 2 }), kelp: std(S.weave, 0x3f5f33, { side: 2, roughness: .6, sss: [.3, .6, .2] }), wing: std(S.leather, 0x2a2226, { side: 2 }), fur: std(S.cloth, 0x6e5a45), furD: std(S.cloth, 0x3b2d24), plate: std(S.plate, 0xb9bec8, { metalness: .8, roughness: .85, brushed: .75 }), copper: std(S.metal, 0xc4713f, { metalness: .85, roughness: .7, brushed: .8 }), glass: std(S.flesh, 0x6fa39a, { roughness: .12, metalness: .2, emissive: 0x0a1c1c }), horn: std(S.skin, 0x6e5c46, { roughness: .75, bump: 1.4 }), scale: std(S.scales, 0x5c8086, { roughness: .6, bump: 1.4, sss: [.12, .2, .22] }), belly: std(S.scales, 0xb9ae93, { roughness: .8, sss: [.5, .34, .24] }), fin: std(S.leather, 0x8a4444, { side: 2, roughness: .7, sss: [1, .4, .32] }), glow: [new THREE.MeshBasicMaterial({ color: 0x4aa6ff }), new THREE.MeshBasicMaterial({ color: 0xff2408 })], eye: std(S.flesh, 0x4a4440, { roughness: .12, bump: .1 }), shell: std(S.flesh, 0x8f7c72, { roughness: .42, bump: .5, sss: [.45, .3, .28] }), pearl: std(S.flesh, 0xfff4ea, { roughness: .2, bump: .1, sss: [.4, .36, .4] }), coral: std(S.skin, 0x9c6a58, { roughness: .8, bump: 1.6, sss: [.5, .36, .32] }), hair: std(S.cloth, 0x1c2a2c, { roughness: .42, bump: 1.4 }),
  skin: std(S.skin, 0xb07c62, { bump: 1.1, sss: [.6, .24, .14] }), scar: std(S.skin, 0x6e2f2a), pale: std(S.skin, 0x8e8880, { sss: [.5, .3, .28] }), bone: std(S.flesh, 0xcfc3a4), gore: std(S.flesh, 0x7d0d12, { roughness: .45 }), void: new THREE.MeshBasicMaterial({ color: 0x050507 }),
   robeR: std(S.weave, 0x5a3038, { side: 2, bump: 1.4 }),
  team: ['#2a62ad', '#b01812'].map(c => std(S.weave, c, { side: 2, emissive: c, emissiveIntensity: .16, bump: 1.6 })),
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
// Neighbouring triangles share corners, so each is worked out once. Every figure also gets a simplified set of triangles
// over the same corners, used for its shadow, its reflection and Low quality.
function weld(raw, bone, k) {
  const P = raw.attributes.position.array, N = raw.attributes.normal.array, U = raw.attributes.uv.array, n = bone.length, p = [], m = [], u = [], b = [];
  const cluster = (step, sharp, make) => { const seen = new Map(), out = new Uint32Array(n); for (let i = 0; i < n; i++) { const j = i * 3, x = N[j], y = N[j + 1], z = N[j + 2], ax = Math.abs(x), ay = Math.abs(y), az = Math.abs(z), key = bone[i] + ',' + Math.round(P[j] / step) + ',' + Math.round(P[j + 1] / step) + ',' + Math.round(P[j + 2] / step) + ',' + (sharp ? Math.round(x * 2) + ',' + Math.round(y * 2) + ',' + Math.round(z * 2) + (ay > ax && ay > az ? 'y' : ax > az ? 'x' : 'z') : (x > 0) + ',' + (y > 0) + ',' + (z > 0)); let v = seen.get(key); if (v === undefined) { v = make(i); seen.set(key, v); } out[i] = v; } return out; };
  const tris = id => { const I = []; for (let i = 0; i < n; i += 3) { const a = id[i], c = id[i + 1], d = id[i + 2]; if (a !== c && c !== d && a !== d) I.push(a, c, d); } return new THREE.BufferAttribute(new Uint32Array(I), 1); };
  const fine = cluster(.0075 * k, true, i => { const j = i * 3; p.push(P[j], P[j + 1], P[j + 2]); m.push(N[j], N[j + 1], N[j + 2]); u.push(U[i * 2], U[i * 2 + 1]); b.push(bone[i]); return b.length - 1; }), low = cluster(.042 * k, false, i => fine[i]), g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(m, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.hi = tris(fine); g.lo = tris(low); g.bone = b; g.setIndex(g.hi); return g;
}
class Rig {
  constructor(uv = 1.5) { this.uv = uv; this.names = []; this.up = []; this.at = []; this.parts = new Map(); }
  joint(name, parent, x, y, z) { this.names.push(name); this.up.push(parent ? this.names.indexOf(parent) : -1); this.at.push([x, y, z]); return this; }
  on(name) { const j = this.names.indexOf(name), me = this, k = { add(mat, geo, p, r, s) { const t = new Kit(me.uv).add(mat, geo, p, r, s).parts.get(mat)[0]; if (!me.parts.has(mat)) me.parts.set(mat, []); me.parts.get(mat).push([t, j]); return k; } }; return k; }
  // Merge by material, then bake how sheltered every point is (under plates, inside folds, between strands) into its colour.
  bake(vox = .034) {
    const at = []; this.at.forEach((a, i) => { const u = this.up[i]; at.push(u < 0 ? a : a.map((v, k) => v + at[u][k])); }); const arm = this.names.indexOf('weapon'), all = [];
    this.geos = [...this.parts].map(([mat, list]) => {
      const k = new Kit(this.uv); k.parts.set(mat, list.map(l => l[0])); const raw = k.build().children[0].geometry, bone = new Uint16Array(raw.attributes.position.count); let o = 0;
      for (const [t, j] of list) { bone.fill(j, o, o + t.attributes.position.count); o += t.attributes.position.count; }
      const g = weld(raw, bone, vox / .034), n = g.attributes.position.count, idx = new Uint16Array(n * 4), w = new Float32Array(n * 4); for (let i = 0; i < n; i++) { idx[i * 4] = g.bone[i]; w[i * 4] = 1; }
      g.setAttribute('skinIndex', new THREE.BufferAttribute(idx, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(w, 4)); const q = new Float32Array(n * 3), p = g.attributes.position.array; for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) q[i * 3 + c] = p[i * 3 + c] + at[idx[i * 4]][c]; all.push({ g, q, idx, n }); return [mat, g];
    });
    let lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9]; for (const { q, n } of all) for (let i = 0; i < n * 3; i++) { lo[i % 3] = Math.min(lo[i % 3], q[i]); hi[i % 3] = Math.max(hi[i % 3], q[i]); }
    const D = lo.map((v, i) => Math.ceil((hi[i] - v) / vox) + 12), grid = [0, 1].map(() => new Uint8Array(D[0] * D[1] * D[2])), cell = (x, y, z) => ((((x - lo[0]) / vox + 6) | 0) * D[1] + (((y - lo[1]) / vox + 6) | 0)) * D[2] + (((z - lo[2]) / vox + 6) | 0);
    for (const { q, idx, n } of all) for (let i = 0; i < n; i++) grid[+(idx[i * 4] === arm)][cell(q[i * 3], q[i * 3 + 1], q[i * 3 + 2])] = 1;
    const dirs = Array.from({ length: 22 }, (_, i) => { const y = 1 - (i + .5) / 11, a = i * 2.39996, r = Math.sqrt(1 - y * y); return [Math.cos(a) * r, y, Math.sin(a) * r]; });
    for (const { g, q, idx, n } of all) { const N = g.attributes.normal.array, col = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const j = i * 3, G = grid[+(idx[i * 4] === arm)]; let hit = 0, tot = 0; for (const d of dirs) { const c = d[0] * N[j] + d[1] * N[j + 1] + d[2] * N[j + 2]; if (c < .25) continue; for (const [l, w] of [[1.9, 1], [3.2, .75], [5, .5]]) { tot += c * w; if (G[cell(q[j] + (d[0] + N[j] * .3) * l * vox, q[j + 1] + (d[1] + N[j + 1] * .3) * l * vox, q[j + 2] + (d[2] + N[j + 2] * .3) * l * vox)]) hit += c * w; } } const v = mix(1.16, .2, Math.pow(hit / (tot || 1), .8)) * mix(.62, 1, sstep(lo[1], lo[1] + (hi[1] - lo[1]) * .45, q[j + 1])); col[j] = v; col[j + 1] = v * .985; col[j + 2] = v * .97; } g.setAttribute('color', new THREE.BufferAttribute(col, 3)); }
    this.parts = null; return this;
  }
}
const RIM = [0x3f9dff, 0xff2a1a], LIGHT = [0x4fa8ff, 0xff3a22];
// Adds to a normal material: an edge light in the crew's colour, a flash, and a burning-away effect for teleports.
function alive(base, U, spook) {
  if (base.isMeshBasicMaterial) return base.userData.own ??= base.clone();
  const m = base.clone(); m.userData = base.userData; m.vertexColors = true; m.onBeforeCompile = s => {
    enhance(s, base, U); s.vertexShader = s.vertexShader.replace('#include <skinbase_vertex>', '#ifdef USE_SKINNING\nmat4 boneM=bindMatrixInverse*getBoneMatrix(skinIndex.x);\n#endif').replace('#include <skinnormal_vertex>', '#ifdef USE_SKINNING\nobjectNormal=mat3(boneM)*objectNormal;\n#endif').replace('#include <skinning_vertex>', '#ifdef USE_SKINNING\ntransformed=(boneM*vec4(transformed,1.)).xyz;\n#endif');
    s.fragmentShader = 'uniform vec3 uRim;uniform float uFlash,uGone;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>', `float edge=pow(1.-abs(normalize(vNormal).z),3.2);totalEmissiveRadiance+=uRim*(edge*${spook ? '2.6' : '.38'}+uFlash);if(uGone>.001){float d=texture2D(tNoise,vViewPosition.xy*.21).r*.75+texture2D(tNoise,vViewPosition.xy*.6).b*.25-uGone;if(d<0.)discard;totalEmissiveRadiance+=mix(uRim,vec3(1.),.45)*smoothstep(.16,0.,d)*3.;}`);
  }; m.customProgramCacheKey = () => 'alive' + !!spook + (base.userData.sss || ''); return m;
}
const newU = side => ({ uRim: { value: new THREE.Color(RIM[side]) }, uFlash: { value: 0 }, uGone: { value: 0 } });
function skin(def, bones, matOf) { const sk = new THREE.Skeleton(bones, bones.map(() => new THREE.Matrix4())), id = new THREE.Matrix4(); return def.geos.map(([mat, g]) => { const m = new THREE.SkinnedMesh(g, matOf(mat)); m.bind(sk, id); m.frustumCulled = false; m.castShadow = !mat.isMeshBasicMaterial; m.receiveShadow = m.castShadow; return m; }); }
function spawn(def, side, parent) {
  const U = newU(side), J = {}, bones = def.names.map((n, i) => { const b = new THREE.Bone(); b.position.set(...def.at[i]); J[n] = b; return b; }), mats = new Map(); bones.forEach((b, i) => (def.up[i] < 0 ? parent : bones[def.up[i]]).add(b));
  const matOf = mat => { if (!mats.has(mat)) mats.set(mat, alive(mat === M.team[0] ? M.team[side] : mat === GLOW ? M.glow[side] : mat, U)); return mats.get(mat); };
  for (const m of skin(def, bones, matOf)) parent.add(m); return { J, bones, U, matOf };
}

// ---- Sculpting with volumes: shapes that melt into each other like clay, then skinned with a smooth mesh ----
const sm = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; }, carve = (a, b, k) => -sm(-a, b, k);
const E = (x, y, z, cx, cy, cz, a, b, c) => { x = (x - cx) / a; y = (y - cy) / b; z = (z - cz) / c; const k = Math.hypot(x, y, z); return k < 1e-4 ? -Math.min(a, b, c) : k * (k - 1) / Math.hypot(x / a, y / b, z / c); };
const C = (x, y, z, ax, ay, az, bx, by, bz, ra, rb = ra) => { bx -= ax; by -= ay; bz -= az; x -= ax; y -= ay; z -= az; const h = clamp((x * bx + y * by + z * bz) / (bx * bx + by * by + bz * bz)); return Math.hypot(x - bx * h, y - by * h, z - bz * h) - mix(ra, rb, h); };
const COARSE = typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches ? 2 : 1.65; // phones get lighter figures
function sculpt(f, [x0, x1, y0, y1, z0, z1], s) { // surface nets
  s *= COARSE; x0 -= s; y0 -= s; z0 -= s; x1 += s; y1 += s; z1 += s;
  const nx = Math.ceil((x1 - x0) / s) + 1, ny = Math.ceil((y1 - y0) / s) + 1, nz = Math.ceil((z1 - z0) / s) + 1, V = new Float32Array(nx * ny * nz), id = new Int32Array(V.length).fill(-1), P = [], N = [], I = [], at = (i, j, k) => (i * ny + j) * nz + k;
  for (let i = 0, o = 0; i < nx; i++) for (let j = 0; j < ny; j++) for (let k = 0; k < nz; k++) V[o++] = f(x0 + i * s, y0 + j * s, z0 + k * s);
  for (let i = 0; i < nx - 1; i++) for (let j = 0; j < ny - 1; j++) for (let k = 0; k < nz - 1; k++) {
    let n = 0, X = 0, Y = 0, Z = 0; const v = (a, b, c) => V[at(i + a, j + b, k + c)], ed = (a, b, c, d, e, g) => { const p = v(a, b, c), q = v(d, e, g); if (p < 0 !== q < 0) { const t = p / (p - q); X += a + (d - a) * t; Y += b + (e - b) * t; Z += c + (g - c) * t; n++; } };
    for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) { ed(0, a, b, 1, a, b); ed(a, 0, b, a, 1, b); ed(a, b, 0, a, b, 1); } if (!n) continue;
    const x = x0 + (i + X / n) * s, y = y0 + (j + Y / n) * s, z = z0 + (k + Z / n) * s, e = s * .5, gx = f(x + e, y, z) - f(x - e, y, z), gy = f(x, y + e, z) - f(x, y - e, z), gz = f(x, y, z + e) - f(x, y, z - e), l = Math.hypot(gx, gy, gz) || 1; id[at(i, j, k)] = P.length / 3; P.push(x, y, z); N.push(gx / l, gy / l, gz / l);
  }
  const quad = (a, b, c, d, flip) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; flip ? I.push(a, c, b, a, d, c) : I.push(a, b, c, a, c, d); };
  for (let i = 1; i < nx - 1; i++) for (let j = 1; j < ny - 1; j++) for (let k = 1; k < nz - 1; k++) { const v = V[at(i, j, k)] < 0;
    if (v !== V[at(i + 1, j, k)] < 0) quad(id[at(i, j - 1, k - 1)], id[at(i, j, k - 1)], id[at(i, j, k)], id[at(i, j - 1, k)], !v);
    if (v !== V[at(i, j + 1, k)] < 0) quad(id[at(i - 1, j, k - 1)], id[at(i - 1, j, k)], id[at(i, j, k)], id[at(i, j, k - 1)], !v);
    if (v !== V[at(i, j, k + 1)] < 0) quad(id[at(i - 1, j - 1, k)], id[at(i, j - 1, k)], id[at(i, j, k)], id[at(i - 1, j, k)], !v); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setIndex(I); return g;
}
const wob = (x, y, z) => Math.sin(x * 1.7 + Math.sin(z * 2.3) * 1.3) * Math.sin(y * 1.9 + Math.sin(x * 1.1) * 1.5) * Math.sin(z * 1.3 + y * .7);

const V3 = a => new THREE.Vector3(...a);
const turned = (pts, seg = 32, n = 7) => new THREE.LatheGeometry(new THREE.SplineCurve(pts.map(p => new THREE.Vector2(...p))).getPoints(pts.length * n).map(p => new THREE.Vector2(Math.max(0, p.x), p.y)), seg); // smooth round form from a side profile
function shape(geo, fn) { const p = geo.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); fn(v); p.setXYZ(i, v.x, v.y, v.z); } geo.computeVertexNormals(); return geo; }
function horn(pts, r0, r1, seg = 22, rad = 9, ridge = 0) { if (seg > 5) { seg = Math.max(5, Math.round(seg / COARSE ** .8)); rad = Math.max(4, Math.round(rad / COARSE ** .6)); } const c = new THREE.CatmullRomCurve3(pts.map(V3)), g = new THREE.TubeGeometry(c, seg, 1, rad), p = g.attributes.position, q = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { const k = Math.floor(i / (rad + 1)) / seg, o = c.getPointAt(Math.min(1, k)), r = mix(r0, r1, k) * (1 + (ridge && Math.floor(i / (rad + 1)) % 2 ? ridge : 0)); q.fromBufferAttribute(p, i).sub(o).multiplyScalar(r).add(o); p.setXYZ(i, q.x, q.y, q.z); } g.computeVertexNormals(); return g; }
const bump = (v, x, y, z, r, h) => { const d = ((v.x - x) ** 2 + (v.y - y) ** 2 + (v.z - z) ** 2) / (r * r); return h * Math.exp(-d * 2); };
const band = (r, h, sx = 1, sz = 1) => new THREE.LatheGeometry([[r - .012, -h / 2], [r, -h / 2 + .004], [r + .003, 0], [r, h / 2 - .004], [r - .012, h / 2]].map(p => new THREE.Vector2(...p)), 32).scale(sx, 1, sz);
const stud = r => new THREE.SphereGeometry(r, 8, 6);
const strip = (w, h, d) => shape(new THREE.BoxGeometry(w, h, d, 5, 10, 1), v => { v.z += Math.sin(v.x / w * 7) * w * .05 * (.5 - v.y / h) + Math.sin(v.y / h * 5) * .008; if (v.y < -h * .45 && Math.abs(v.x) < w * .3) v.y -= w * .3; });
// Hanging cloth: deep folds that gather at the waist, open toward the hem and end in a worn edge
function skirt(top, bot, h, folds, open = 0, rag = .12, sx = .92) {
  const g = new THREE.CylinderGeometry(top, bot, h, 120, 20, true, Math.PI / 2 + open / 2, TAU - open);
  return shape(g, v => { const k = .5 - v.y / h, a = Math.atan2(v.z, v.x), w = a * folds + Math.sin(a * 3 + 1) * .9 + k * Math.sin(a * 2) * .8, f = 1 + (Math.pow(.5 + .5 * Math.sin(w), 1.7) * .26 - .09 + Math.sin(a * folds * 2.7 + k * 5) * .025) * (.12 + k * .88) + Math.sin(a * folds * 5 + 2) * .014 * (1 - k); v.x *= f * sx; v.z *= f; if (k > .93) { const n = a * 14 + 50, i = Math.floor(n), t = n - i, q = mix(lat(i, 7, 321), lat(i + 1, 7, 321), t); v.y += (q - .35) * rag; } });
}
function fur(k, r, y, n, len, sx = 1, sz = 1, mat = M.fur) { n = Math.round(n / COARSE); for (let i = 0; i < n; i++) { const a = i / n * TAU + rnd() * .3, l = len * (.65 + rnd() * .7), o = r + rnd() * .05, c = Math.cos(a) * sx, s = Math.sin(a) * sz, q = .75 + rnd() * .5, tw = (rnd() - .5) * .09; k.add(mat, horn([[c * o, y + rnd() * .05, s * o], [c * (o + l * .45) - s * tw, y + l * .02, s * (o + l * .45) + c * tw], [c * (o + l * .68) - s * tw * 2, y - l * q, s * (o + l * .68) + c * tw * 2]], (.0085 + rnd() * .006), .001, 4, 3)); } }
function hand(k, mat, s = 1, y = -.36, side = 1) {
  k.add(mat, sculpt((x, Y, z) => { Y -= y; x /= s; Y /= s; z /= s; let d = sm(E(x, Y, z, 0, -.004, 0, .026, .052, .042), C(x, Y, z, 0, .07, 0, 0, .03, 0, .03, .03), .03);
    for (let i = 0; i < 4; i++) { const q = (i - 1.5) * .0225, l = i === 3 ? .8 : i === 1 ? 1.08 : 1; d = sm(d, C(x, Y, z, .008, -.036, q, .046 * l, -.05, q, .0125, .0115), .014); d = sm(d, C(x, Y, z, .046 * l, -.05, q, .064, -.018, q * .95, .0115, .009), .005); d = sm(d, E(x, Y, z, .012, -.04, q, .015, .014, .012), .008); }
    return sm(d, sm(C(x, Y, z, .008, .015, side * .03, .04, -.004, side * .048, .016, .013), C(x, Y, z, .04, -.004, side * .048, .062, -.012, side * .024, .013, .01), .006), .018) * s; }, [-.05 * s, .09 * s, y - .08 * s, y + .1 * s, -.075 * s, .075 * s], .0075 * s));
}
const skeleton = (r, wide, headY) => r.joint('hips', null, 0, .97, 0).joint('torso', 'hips', 0, .02, 0).joint('head', 'torso', .02, headY, 0)
  .joint('armL', 'torso', 0, .5, wide).joint('foreL', 'armL', 0, -.3, .02).joint('armR', 'torso', 0, .5, -wide).joint('foreR', 'armR', 0, -.3, -.02).joint('weapon', 'foreR', .03, -.36, 0)
  .joint('legL', 'hips', 0, -.04, .125).joint('shinL', 'legL', 0, -.44, 0).joint('legR', 'hips', 0, -.04, -.125).joint('shinR', 'legR', 0, -.44, 0);
// Legs: gathered trousers, a sculpted boot, straps, a knee cop
function boots(r, leg, trim, metal, big = 1) {
  const thigh = sculpt((x, y, z) => sm(C(x, y, z, 0, .02, 0, 0, -.42, 0, .112 * big, .076 * big), E(x, y, z, .03, -.16, 0, .09 * big, .17, .095 * big), .05) + (Math.sin(y * 62 + Math.sin(Math.atan2(z, x) * 2) * 2.4) * .006 + wob(x * 30, y * 24, z * 30) * .007) * sstep(-.05, -.32, y), [-.15, .16, -.5, .12, -.15, .15], .017);
  const boot = sculpt((x, y, z) => { let d = sm(C(x, y, z, 0, .02, 0, 0, -.4, 0, .083, .056), E(x, y, z, -.022, -.13, 0, .078, .13, .074), .04); d = sm(d, C(x, y, z, -.01, -.435, 0, .12, -.462, 0, .056, .042), .05); d = sm(d, E(x, y, z, .15, -.465, 0, .05, .036, .045), .03); d += Math.sin(y * 85 + x * 30) * .0032 * sstep(-.26, -.36, y) * sstep(.06, 0, x) + wob(x * 40, y * 30, z * 40) * .0025; return Math.max(d, -(y + .492)); }, [-.12, .23, -.51, .09, -.12, .12], .0135);
  for (const s of ['L', 'R']) {
    r.on('leg' + s).add(leg, thigh); const k = r.on('shin' + s); k.add(trim, boot).add(M.hide, shape(new THREE.BoxGeometry(.28, .024, .115, 14, 1, 6), v => { v.z *= 1 - Math.max(0, v.x - .06) * 3 - Math.max(0, -v.x - .09) * 4; }), [.05, -.486, 0]).add(M.hide, box(.06, .02, .08), [-.055, -.505, 0]);
    for (const y of [-.09, -.2, -.31]) k.add(M.strap, band(.092 + (y + .09) * .1, .026), [0, y, 0]).add(metal, new THREE.TorusGeometry(.019, .0045, 6, 4), [.093 + (y + .09) * .1, y, .02], [0, Math.PI / 2, Math.PI / 4]);
    k.add(trim, band(.1, .05), [0, .02, 0]).add(metal, shape(new THREE.SphereGeometry(.088, 24, 14, 0, TAU, 0, 1.45), v => { const a = Math.atan2(v.z, v.x); v.y *= .75; v.y += Math.pow(Math.abs(Math.cos(a * 2)), 8) * .006; }), [.045, .012, 0], [0, 0, -Math.PI / 2]).add(metal, new THREE.TorusGeometry(.078, .007, 6, 26), [.055, .012, 0], [0, Math.PI / 2, 0]).add(metal, horn([[.12, .012, 0], [.155, .02, 0], [.175, .045, 0]], .018, .002, 6, 8));
  }
}
// A living head: skull, brow, cheekbones, nose, lips, ears. age hollows it out.
function face(k, mat, { age = 0, jaw = 1, y = 0 } = {}) {
  k.add(mat, sculpt((x, Y, z) => { Y -= y; const a = Math.abs(z); let d = sm(E(x, Y, z, -.008, .145, 0, .108, .108, .084), E(x, Y, z, .03, .068, 0, .072, .078, .058 * jaw), .06); d = sm(d, E(x, Y, z, .082, .012, 0, .026, .023, .027 * jaw), .035); d = sm(d, C(x, Y, z, -.01, .06, 0, -.025, -.09, 0, .052, .062), .04);
    d = sm(d, C(x, Y, a, .098, .138, .012, .076, .142, .06, .014, .011), .022); d = sm(d, E(x, Y, a, .068, .083, .05, .026, .018, .02), .025); d = carve(d, E(x, Y, a, .112, .114, .034, .022, .0125, .021), .014); d = sm(d, C(x, Y, a, .101, .127, .02, .092, .126, .05, .006, .005), .008); d = carve(d, E(x, Y, a, .075, .045, .06, .03, .03 + age * .01, .012 + age * .014), .03);
    d = sm(d, C(x, Y, z, .1, .128, 0, .13, .088, 0, .0095, .0135), .014); d = sm(d, E(x, Y, a, .114, .083, .012, .012, .009, .009), .009); d = sm(d, E(x, Y, z, .101, .05, 0, .014, .0065, .024), .009); d = sm(d, E(x, Y, z, .099, .036, 0, .013, .0075, .02), .009); d = carve(d, C(x, Y, z, .114, .0435, -.02, .114, .0435, .02, .0028), .004);
    d = sm(d, E(x, Y, a, -.012, .108, .088, .018, .03, .009), .01); return carve(d, E(x, Y, a, -.004, .11, .098, .009, .016, .008), .006) + age * Math.sin(Y * 260 + a * 60) * .0009 * sstep(.13, .16, Y); }, [-.13, .16, y - .11, y + .27, -.115, .115], .0082));
  for (const s of [1, -1]) k.add(M.eye, ball(.0145, 14, 10), [.0905, y + .116, s * .0335]).add(GLOW, ball(.0088, 10, 8), [.0985, y + .1155, s * .0345]);
}

const DEF = {
  mill() {
    const r = skeleton(new Rig(1.6), .31, .67); boots(r, M.hide, M.leather, M.plate, 1.14); const t = r.on('torso'), h = r.on('hips');
    t.add(M.skin, sculpt((x, y, z) => { const a = Math.abs(z); let d = sm(E(x, y, z, 0, .37, 0, .15, .2, .245), E(x, y, z, .008, .09, 0, .135, .22, .19), .1); d = sm(d, C(x, y, a, -.035, .5, .2, -.025, .62, .05, .062, .052), .06); d = sm(d, E(x, y, a, -.07, .3, .185, .08, .17, .065), .05); d = sm(d, C(x, y, z, 0, .5, 0, .012, .7, 0, .092, .08), .05);
      d = sm(d, E(x, y, a, .098, .415, .1, .072, .072, .108), .022); for (const [Y, q] of [[.275, 1], [.2, 1], [.122, .95]]) d = sm(d, E(x, y, a, .118, Y, .042, .03 * q, .036, .04), .014); d = sm(d, E(x, y, a, .06, .17, .13, .07, .11, .05), .03); for (const Y of [.32, .28, .24]) d = sm(d, E(x, y, a, .055, Y, .185, .04, .014, .03), .016);
      d = carve(d, C(x, y, z, -.165, .05, 0, -.155, .5, 0, .014), .04); d = sm(d, E(x, y, a, -.1, .42, .1, .06, .1, .07), .03); d = carve(d, E(x, y, a, .155, .54, .03, .02, .012, .05), .02); return d; }, [-.24, .24, -.14, .74, -.36, .36], .0165));
    for (const [x, y, z, a, l] of [[.17, .36, .1, .8, .13], [.155, .19, -.08, -.5, .1], [-.16, .42, .07, .5, .16], [.165, .44, -.13, 1.1, .08]]) t.add(M.scar, cap(.006, l), [x, y, z], [a, 0, 0]);
    // Harness of doubled straps over a fur mantle
    for (const s of [1, -1]) for (let i = 0; i < 14; i++) { const k = i / 13, z = mix(-.2, .21, k) * s, y = mix(.08, .56, k), X = .142 + Math.sin(k * 3) * .052; t.add(M.strap, box(.018, .052, .07), [X, y, z], [s * -.72, 0, -.1]); if (i % 2) t.add(M.brass, stud(.0095), [X + .012, y, z]); t.add(M.strap, box(.018, .052, .07), [-.17 - Math.sin(k * 3) * .02, y, z], [s * -.72, 0, .1]); }
    t.add(M.plate, turned([[0, .034], [.03, .032], [.055, .018], [.078, .012], [.088, 0], [0, 0]], 36), [.185, .335, 0], [0, 0, -Math.PI / 2]).add(M.brass, new THREE.TorusGeometry(.08, .009, 8, 36), [.198, .335, 0], [0, Math.PI / 2, 0]); for (let i = 0; i < 8; i++) { const a = i / 8 * TAU; t.add(M.brass, box(.012, .05, .012), [.215, .335 + Math.sin(a) * .046, Math.cos(a) * .046], [-a + Math.PI / 2, 0, 0]); } t.add(TC, ball(.027, 16, 12), [.216, .335, 0]);
    fur(t, .12, .55, 300, .17, 1, 1.75); fur(t, .09, .59, 240, .15, 1, 1.5, M.furD); fur(t, .16, .5, 220, .14, .95, 1.5, M.furD);
    for (const [n, s, big] of [['armL', 1, 1], ['armR', -1, .85]]) {
      const a = r.on(n), f = r.on(n === 'armL' ? 'foreL' : 'foreR'); a.add(M.skin, sculpt((x, y, z) => { let d = C(x, y, z, 0, .02, 0, 0, -.31, 0, .078, .056); d = sm(d, E(x, y, z, 0, .0, s * .012, .104, .115, .1), .04); d = sm(d, E(x, y, z, .034, -.165, 0, .058, .098, .056), .02); return sm(d, E(x, y, z, -.038, -.15, s * .012, .056, .115, .056), .022); }, [-.14, .14, -.39, .15, -.14, .14], .0155));
      for (let i = 0; i < 4; i++) { const q = (.178 - i * .012) * big; a.add(M.plate, shape(new THREE.SphereGeometry(q, 40, 16, 0, TAU, 0, 1.2), v => { const b = Math.atan2(v.z, v.x); v.x *= 1.06; v.y += Math.pow(Math.abs(Math.sin(b * 3)), 14) * .012 * (1 - v.y / q); }), [0, .06 - i * .052, s * (.022 + i * .028)], [s * .55 + s * i * .17, 0, 0]).add(M.brass, new THREE.TorusGeometry(q * .945, .0065, 6, 44), [0, .06 - i * .052 + q * .3, s * (.022 + i * .028) + s * q * .17], [Math.PI / 2 + s * (.55 + i * .17), 0, 0]); for (let j = 0; j < 7; j++) { const b = (j - 3) * .42; a.add(M.brass, stud(.0085), [Math.sin(b) * q * .95, .06 - i * .052 + q * .42, s * (.03 + i * .028) + s * q * .74 * Math.cos(b)]); } }
      if (big === 1) for (const [x, y, z] of [[0, .22, .1], [.09, .18, .1], [-.09, .18, .1]]) a.add(M.bone, horn([[x, y - .02, z], [x * 1.35, y + .09, z + .05], [x * 1.4, y + .2, z + .015]], .03, .002, 18, 10, .06)).add(M.brass, new THREE.TorusGeometry(.03, .007, 6, 16), [x, y, z], [1.3, 0, 0]);
      f.add(M.skin, sculpt((x, y, z) => { let d = C(x, y, z, 0, .02, 0, 0, -.33, 0, .058, .036); d = sm(d, E(x, y, z, .024, -.075, s * .014, .054, .098, .05), .025); return sm(d, E(x, y, z, -.024, -.09, 0, .046, .1, .05), .025); }, [-.1, .1, -.38, .09, -.1, .1], .0145)).add(M.leather, turned([[.074, -.045], [.088, -.07], [.082, -.15], [.066, -.25], [.07, -.285]], 28)).add(M.plate, shape(new THREE.CylinderGeometry(.095, .072, .22, 24, 8, true, -1, 2), v => { v.z += Math.pow(Math.max(0, Math.cos(v.x * 16)), 6) * .012; }), [.002, -.16, 0], [0, Math.PI / 2, 0]).add(M.brass, new THREE.TorusGeometry(.094, .006, 6, 24, 2), [.002, -.05, 0], [Math.PI / 2, 0, -1]);
      for (const y of [-.075, -.16, -.245]) f.add(M.strap, band(.096 - (-.075 - y) * .13, .02), [0, y, 0]).add(M.brass, new THREE.TorusGeometry(.015, .004, 6, 4), [-.094 + (-.075 - y) * .1, y, .01], [0, Math.PI / 2, Math.PI / 4]); hand(f, M.leather, 1.35, -.37, s); for (let i = 0; i < 4; i++) f.add(M.plate, shape(stud(.017), v => { v.x *= .6; }), [.03, -.42, (i - 1.5) * .03]);
    }
    h.add(M.leather, band(.222, .13, .84, 1.1), [0, .02, 0]).add(M.strap, band(.232, .026, .84, 1.1), [0, .07, 0]).add(M.strap, band(.232, .026, .84, 1.1), [0, -.03, 0]).add(M.brass, new THREE.TorusGeometry(.058, .012, 8, 4), [.205, .02, 0], [0, Math.PI / 2, 0]).add(M.brass, box(.02, .02, .09), [.21, .02, 0]);
    h.add(M.bone, sculpt((x, y, z) => { const a = Math.abs(z); let d = sm(E(x, y, z, 0, .012, 0, .044, .044, .038), E(x, y, z, .014, -.03, 0, .028, .026, .024), .02); d = carve(d, E(x, y, a, .036, .008, .016, .016, .012, .011), .006); return carve(d, E(x, y, z, .044, -.014, 0, .01, .009, .006), .004); }, [-.06, .06, -.07, .07, -.05, .05], .006), [.195, .0, .15], [0, -.6, 0]);
    for (let i = 0; i < 18; i++) { const a = i / 18 * TAU, c = Math.cos(a), z = Math.sin(a), l = .34 + (i % 2) * .06; h.add(i % 2 ? M.leather : M.hide, strip(.092, l, .016), [c * (i % 2 ? .24 : .222), -.2, z * (i % 2 ? .292 : .275)], [0, Math.PI / 2 - a, 0]); if (i % 2) for (const y of [-.08, -.16, -.24, -.32]) h.add(M.brass, stud(.0095), [c * .252, y, z * .305]); }
    for (const s of [1, -1]) h.add(TC, strip(.17, .6, .016), [s * .262, -.28, 0], [0, s * Math.PI / 2, 0]).add(M.brass, box(.02, .012, .18), [s * .266, -.02, 0]);
    // Great helm over a scarred, bearded jaw
    const e = r.on('head'); face(e, M.skin, { jaw: 1.2, age: .3 }); e.add(M.plate, sculpt((x, y, z) => { const a = Math.abs(z), o = E(x, y, z, 0, .11, 0, .134, .172, .114), i = E(x, y, z, 0, .1, 0, .098, .13, .08); let d = Math.max(o, -i); d = Math.max(d, -(y - .055 - Math.max(0, .06 - x) * -.9)); d = sm(d, C(x, y, z, -.12, .2, 0, .1, .235, 0, .014, .012), .012); d = Math.max(d, -E(x, y, a, .115, .118, .042, .06, .018, .032)); return Math.max(d, -(E(x, y, z, .13, .03, 0, .09, .075, .042))); }, [-.16, .16, -.07, .31, -.14, .14], .0092)).add(M.plate, box(.014, .12, .022), [.138, .085, 0], [0, 0, -.06]).add(M.brass, new THREE.TorusGeometry(.128, .0085, 6, 44), [0, .152, 0], [Math.PI / 2, 0, 0], [1.05, .89, 1]); for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; e.add(M.brass, stud(.0075), [Math.cos(a) * .14, .152, Math.sin(a) * .119]); }
    for (let i = 0; i < 46; i++) { const a = (rnd() - .5) * 2.3, l = .09 + rnd() * .1, X = .03 + Math.cos(a) * .075, Z = Math.sin(a) * .066; e.add(M.furD, horn([[X, .03 - rnd() * .03, Z], [X + .025, -.03 - l * .3, Z * 1.15], [X + .01 + rnd() * .02, -.05 - l, Z * .7]], .009, .001, 5, 4)); } for (const s of [1, -1]) { e.add(M.bone, horn([[0, .18, s * .1], [-.02, .2, s * .21], [.05, .3, s * .275], [.13, .4, s * .24]], .045, .003, 40, 14, .09)).add(M.brass, new THREE.TorusGeometry(.046, .01, 8, 20), [-.004, .182, s * .125]).add(M.brass, new THREE.TorusGeometry(.04, .006, 8, 20), [-.012, .19, s * .165]); }
    // The blade off the mill: chipped steel with a ground edge, ribs and rivets
    const b = new THREE.Shape(); b.moveTo(0, -.1); b.lineTo(.4, -.13); b.lineTo(.43, -.115); b.lineTo(.85, -.155); b.lineTo(.88, -.14); b.lineTo(1.6, -.21); b.lineTo(1.98, .08); b.lineTo(1.5, .17); b.lineTo(1.43, .1); b.lineTo(1.02, .15); b.lineTo(.96, .085); b.lineTo(.55, .12); b.lineTo(.5, .08); b.lineTo(0, .1); for (const x of [.3, .62, .94, 1.26]) { const q = new THREE.Path(); q.absellipse(x, -.015, .075, .034, 0, TAU); b.holes.push(q); }
    const w = r.on('weapon'); w.add(M.strap, cyl(.028, .032, .52, 14), [-.08, 0, 0], [0, 0, Math.PI / 2]).add(M.brass, turned([[0, .05], [.035, .035], [.045, 0], [.03, -.04], [0, -.045]], 20), [-.37, 0, 0], [0, 0, Math.PI / 2]).add(M.plate, shape(new THREE.BoxGeometry(.09, .38, .1, 3, 14, 3), v => { v.x += v.y * v.y * 1.1; }), [.2, 0, 0]).add(M.brass, box(.022, .3, .115), [.262, 0, 0]).add(M.steel, new THREE.ExtrudeGeometry(b, { depth: .022, bevelEnabled: true, bevelThickness: .017, bevelSize: .045, bevelSegments: 3, curveSegments: 16 }), [.27, 0, -.011]).add(M.plate, box(1.35, .02, .07), [.98, .055, 0], [0, 0, .015]).add(M.gore, sculpt((x, y, z) => Math.abs(z) - .034 + Math.max(0, Math.abs(y + .02 + Math.sin(x * 19) * .02 + Math.sin(x * 47) * .012) - .045) * 2 + Math.max(0, Math.abs(x) - .28) * 2, [-.34, .34, -.13, .13, -.05, .05], .017), [1.62, -.08, 0], [0, 0, -.06]);
    for (let i = 0; i < 12; i++) w.add(M.leather, new THREE.TorusGeometry(.0315, .007, 6, 16), [-.31 + i * .038, 0, 0], [0, Math.PI / 2, .35]); for (let i = 0; i < 10; i++) for (const z of [.036, -.036]) w.add(M.brass, stud(.0105), [.38 + i * .125, .057, z]);
    return r.bake();
  },
  lamp() {
    const r = skeleton(new Rig(1.9), .235, .63); boots(r, M.hide, M.leather, M.brass); const t = r.on('torso'), h = r.on('hips'), C1 = M.coat;
    t.add(C1, sculpt((x, y, z) => { const a = Math.abs(z); let d = sm(E(x, y, z, 0, .36, 0, .15, .21, .215), E(x, y, z, 0, .06, 0, .142, .2, .18), .12); d = sm(d, C(x, y, a, -.01, .49, .19, 0, .56, .07, .07, .06), .06); const th = Math.atan2(z, x); return d + Math.sin(y * 34 + Math.sin(th * 3) * 2.2 + th * 2) * .0055 * sstep(.4, .15, y) + wob(x * 22, y * 16, z * 22) * .008; }, [-.22, .22, -.15, .66, -.33, .33], .0165)).add(M.leather, shape(new THREE.CylinderGeometry(.196, .17, .5, 26, 16, true, Math.PI / 2 - .5, 1), v => { v.x *= .86; v.z *= 1.05; v.x += Math.sin(v.y * 44) * .003; }), [.004, .2, 0]);
    for (const s of [1, -1]) { t.add(C1, shape(new THREE.BoxGeometry(.018, .44, .1, 1, 14, 5), v => { v.z += (v.y + .2) * .14 * s; v.x += Math.abs(v.z) * .15; }), [.166, .28, s * .1], [0, s * -.35, 0]).add(TC, box(.02, .44, .009), [.178, .28, s * .05], [s * -.12, 0, 0]); } for (let i = 0; i < 6; i++) t.add(M.brass, turned([[0, .008], [.009, .006], [.013, 0], [0, 0]], 12), [.172, .04 + i * .072, 0], [0, 0, -Math.PI / 2]);
    t.add(C1, skirt(.12, .335, .32, 8, .9, .09, .85), [0, .43, 0]).add(TC, skirt(.31, .345, .05, 8, .95, .03, .85), [0, .295, 0]).add(TC, sculpt((x, y, z) => { const q = Math.hypot(x, z * .9) - .105, a = Math.atan2(z, x); return Math.hypot(q, y * .75) - .042 + Math.sin(a * 6 + y * 50) * .006 + Math.sin(a * 13 - y * 30) * .003; }, [-.18, .18, -.09, .09, -.19, .19], .0115), [.01, .59, 0]).add(TC, strip(.09, .36, .018), [.19, .42, .07], [0, Math.PI / 2, .1]);
    for (let i = 0; i < 9; i++) { const k = i / 8, y = mix(.0, .47, k), z = mix(.17, -.18, k), x = .182 + Math.sin(k * 3.1) * .028; t.add(M.strap, box(.016, .072, .075), [x - .01, y, z], [.65, 0, 0]); if (i > 0 && i < 8) t.add(M.glass, turned([[0, -.036], [.015, -.032], [.0165, .012], [.009, .025], [.009, .034], [0, .036]], 14), [x + .015, y, z], [.65, 0, 0]).add(GLOW, cyl(.0085, .0085, .04, 8), [x + .018, y - .006, z], [.65, 0, 0]).add(M.brass, band(.0185, .012), [x + .015, y + .026, z - .02], [.65, 0, 0]); }
    t.add(M.black, turned([[0, -.21], [.09, -.2], [.085, 0], [.085, .18], [.06, .21], [0, .21]], 28), [-.245, .3, 0]).add(M.brass, turned([[.09, -.02], [.108, -.015], [.108, .015], [.09, .02]], 28), [-.245, .5, 0]).add(M.brass, turned([[.09, -.02], [.112, -.015], [.112, .015], [.09, .02]], 28), [-.245, .1, 0]).add(M.glass, ball(.062, 20, 14), [-.245, .56, 0]).add(GLOW, ball(.034, 12, 9), [-.245, .56, 0]); for (let i = 0; i < 17; i++) t.add(M.copper, new THREE.TorusGeometry(.091, .0065, 8, 30), [-.245, .135 + i * .0205, 0], [Math.PI / 2, 0, 0]); for (const s of [1, -1]) t.add(M.copper, horn([[-.22, .5, s * .07], [-.12, .61, s * .2], [.02, .5, s * .25]], .0105, .0105, 24, 8));
    h.add(C1, skirt(.18, .4, .88, 8, .75, .1), [-.01, -.38, 0]).add(M.hide, skirt(.165, .33, .82, 7, .6, .05), [0, -.36, 0]).add(TC, skirt(.383, .402, .045, 8, .78, .02), [-.012, -.765, 0]).add(M.strap, band(.198, .05, .82, 1.06), [0, .03, 0]).add(M.brass, new THREE.TorusGeometry(.036, .0075, 8, 4), [.17, .03, 0], [0, Math.PI / 2, 0]);
    for (const [a, w] of [[1.1, .09], [-1.2, .1], [2.2, .08], [-2.3, .09]]) h.add(M.leather, sculpt((x, y, z) => { const q = Math.hypot(Math.max(0, Math.abs(x) - w * .34), Math.max(0, Math.abs(y) - .034), Math.max(0, Math.abs(z) - .014)) - .02; return q + wob(x * 40, y * 40, z * 40) * .003; }, [-w * .62, w * .62, -.07, .07, -.05, .05], .0095), [Math.cos(a) * .19, -.03, Math.sin(a) * .235], [0, Math.PI / 2 - a, 0]).add(M.strap, box(w * 1.02, .042, .07), [Math.cos(a) * .192, .012, Math.sin(a) * .238], [0, Math.PI / 2 - a, 0]).add(M.brass, stud(.01), [Math.cos(a) * .228, -.004, Math.sin(a) * .277]);
    for (const [n, f, s] of [['armL', 'foreL', 1], ['armR', 'foreR', -1]]) { r.on(n).add(C1, sculpt((x, y, z) => sm(C(x, y, z, 0, .01, 0, 0, -.32, 0, .082, .068), E(x, y, z, 0, .02, 0, .092, .08, .09), .04) + Math.sin(y * 58 + Math.sin(Math.atan2(z, x) * 2 + s) * 2.2) * .0055 * sstep(-.02, -.2, y), [-.12, .12, -.42, .13, -.12, .12], .0145)); const k = r.on(f); k.add(C1, sculpt((x, y, z) => Math.max(C(x, y, z, 0, .02, 0, 0, -.24, 0, .072, .096), -(C(x, y, z, 0, -.15, 0, 0, -.32, 0, .064, .098)), -(y + .245)) + Math.sin(y * 52 + Math.atan2(z, x) * 2) * .004, [-.13, .13, -.27, .11, -.13, .13], .0135)).add(TC, turned([[.092, -.245], [.106, -.24], [.104, -.205], [.095, -.2]], 32)).add(M.leather, turned([[.05, -.17], [.062, -.22], [.056, -.29], [.05, -.34]], 22)); for (const s2 of [0, 1, 2]) k.add(M.brass, stud(.009), [.1, -.222, (s2 - 1) * .03]); hand(k, M.leather, 1.1, -.37, s); }
    // Plague mask: stitched leather, riveted goggles, a long beak
    const e = r.on('head'); e.add(M.leather, sculpt((x, y, z) => { const a = Math.abs(z); let d = sm(E(x, y, z, -.004, .105, 0, .118, .135, .1), C(x, y, z, -.01, .02, 0, -.02, -.07, 0, .075, .08), .06); d = sm(d, C(x, y, z, .07, .075, 0, .21, .062, 0, .068, .042), .04); d = sm(d, C(x, y, z, .21, .062, 0, .37, -.055, 0, .042, .007), .02); d = sm(d, C(x, y, a, .1, .16, .02, .07, .165, .08, .016, .012), .02); d = carve(d, C(x, y, a, .13, .055, .062, .3, .012, .03, .0045), .006); return d + wob(x * 34, y * 34, z * 34) * .0022; }, [-.15, .4, -.13, .26, -.13, .13], .0098)).add(M.black, horn([[.35, -.035, 0], [.385, -.07, 0], [.392, -.1, 0]], .018, .003, 10, 10));
    for (let i = 0; i < 13; i++) { const X = .12 + i * .018, Y = .146 - i * .0022 - i * i * .00042; e.add(M.strap, box(.005, .006, .026), [X, Y, 0], [0, 0, -.12 - i * .04]); } for (const s of [1, -1]) { e.add(M.brass, turned([[.034, -.02], [.046, -.016], [.05, .004], [.042, .018], [.036, .02]], 30), [.098, .124, s * .056], [0, s * -.5, -Math.PI / 2]).add(M.glass, shape(new THREE.SphereGeometry(.037, 20, 10, 0, TAU, 0, 1.4), v => { v.y *= .4; }), [.108, .124, s * .0615], [0, s * -.5, -Math.PI / 2]).add(GLOW, cyl(.024, .024, .006, 18), [.106, .124, s * .06], [0, s * -.5, -Math.PI / 2]); for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; e.add(M.brass, stud(.0045), [.121 + Math.cos(a) * .0 - Math.cos(a) * s * .0, .124 + Math.sin(a) * .045, s * .068 + Math.cos(a) * .04]); } for (let i = 0; i < 4; i++) e.add(M.black, stud(.0055), [.17 + i * .028, .05 - i * .009, s * (.045 - i * .005)]); } e.add(M.strap, band(.128, .024, 1, .86), [-.01, .125, 0]).add(M.strap, band(.122, .02, 1, .88), [-.01, .055, 0]);
    e.add(M.felt, shape(new THREE.TorusGeometry(.215, .118, 10, 72), v => { const z = -v.y; v.y = v.z * .055; v.z = z; const a = Math.atan2(v.z, v.x), q = Math.hypot(v.x, v.z); v.y += Math.sin(a * 2 + .6) * .035 * q * 3 - q * .05 + Math.sin(a * 7) * .004 * q * 3; if (q > .31) { const f = 1 + (lat(Math.round(a * 8 + 40), 3, 555) - .5) * .06; v.x *= f; v.z *= f; } }), [0, .215, 0], [0, 0, .05]).add(M.felt, shape(turned([[.128, -.005], [.13, .05], [.118, .14], [.116, .22], [.133, .31], [.128, .335], [.1, .322], [0, .305]], 48), v => { v.x += v.y * v.y * -.35; v.z += Math.sin(v.y * 16) * .008; const a = Math.atan2(v.z, v.x); v.x += Math.sin(v.y * 42 + a * 2) * .0045; v.z += Math.cos(v.y * 37 + a * 3) * .0045; }), [0, .21, 0]).add(TC, band(.137, .055), [-.003, .245, 0]).add(M.brass, new THREE.TorusGeometry(.026, .0055, 6, 4), [.136, .245, 0], [0, Math.PI / 2, Math.PI / 4]).add(M.black, shape(new THREE.PlaneGeometry(.055, .3, 6, 24), v => { v.x *= 1 - Math.abs(v.y) * 3.2 + Math.sin(v.y * 160) * .06; v.z += v.y * v.y * -1.6; }), [-.13, .4, .14], [.35, 1.2, .5]);
    const w = r.on('weapon'); w.add(M.beam, horn([[0, -.86, 0], [.014, -.45, .008], [-.012, .0, -.006], [.012, .5, .004], [.01, .98, 0]], .026, .02, 60, 12, .05)).add(M.brass, turned([[0, -.1], [.014, -.09], [.03, -.02], [.033, .05], [.026, .06]], 18), [0, -.82, 0]).add(M.black, horn([[.01, .94, 0], [.03, 1.14, 0], [.14, 1.2, 0], [.23, 1.12, 0], [.21, 1.05, 0]], .019, .008, 36, 10)).add(M.black, turned([[0, -.02], [.09, -.018], [.112, 0], [.1, .012], [0, .015]], 24), [.21, .7, 0]).add(M.black, turned([[.13, 0], [.11, .02], [.05, .07], [.02, .1], [0, .105]], 24), [.21, .955, 0]).add(M.brass, new THREE.TorusGeometry(.024, .006, 6, 16), [.21, 1.07, 0]).add(GLOW, turned([[0, 0], [.04, .025], [.054, .09], [.04, .16], [.012, .2], [0, .205]], 18), [.21, .725, 0]).add(M.glass, turned([[.075, 0], [.088, .06], [.088, .16], [.075, .235]], 26), [.21, .712, 0]);
    for (let i = 0; i < 8; i++) { const a = i / 8 * TAU; w.add(M.black, horn([[.21 + Math.cos(a) * .1, .7, Math.sin(a) * .1], [.21 + Math.cos(a) * .118, .83, Math.sin(a) * .118], [.21 + Math.cos(a) * .1, .96, Math.sin(a) * .1]], .0065, .0065, 10, 6)); } for (const y of [-.14, -.11, -.08, -.05, -.02, .01, .04, .07, .1, .13]) w.add(M.strap, new THREE.TorusGeometry(.0275, .008, 6, 16), [0, y, 0], [Math.PI / 2, .25, 0]); w.add(TC, strip(.07, .36, .01), [-.01, .5, .035], [0, .3, 0]);
    return r.bake();
  },
  // Priestess of the drowned: scale bodice, shell mantle, coral crown, a trident of living coral holding a drop of the sea
  sea() {
    const r = skeleton(new Rig(1.9), .225, .62); boots(r, M.hide, M.leather, M.shell); const t = r.on('torso'), h = r.on('hips'), R = M.shroud;
    t.add(M.scale, sculpt((x, y, z) => { const a = Math.abs(z); let d = sm(E(x, y, z, 0, .37, 0, .128, .18, .19), E(x, y, z, 0, .02, 0, .135, .17, .175), .13); d = sm(d, E(x, y, a, .082, .37, .078, .062, .066, .07), .035); d = sm(d, C(x, y, a, -.015, .5, .17, 0, .55, .06, .056, .05), .05); return sm(d, C(x, y, z, 0, .5, 0, .008, .64, 0, .058, .05), .04); }, [-.2, .2, -.16, .66, -.28, .28], .0155)).add(M.pale, sculpt((x, y, z) => sm(C(x, y, z, 0, .53, 0, .01, .68, 0, .06, .05), E(x, y, z, .02, .53, 0, .115, .05, .15), .05), [-.12, .17, .44, .72, -.18, .18], .0135));
    // Scallop pauldrons and a fan collar
    const scallop = (R0, ribs = 11) => shape(new THREE.SphereGeometry(R0, 66, 22, 0, TAU, 0, 1.45), v => { const a = Math.atan2(v.z, v.x), q = Math.hypot(v.x, v.z) / R0; const f = 1 + Math.abs(Math.sin(a * ribs / 2)) * .13 * q; v.x *= f; v.z *= f; v.y *= .62; v.y += Math.sin(q * 30) * .003; });
    for (const s of [1, -1]) { const a = r.on(s > 0 ? 'armL' : 'armR'); for (let i = 0; i < 3; i++) a.add(M.shell, scallop(.155 - i * .022), [0, .065 - i * .058, s * (.012 + i * .034)], [s * (.5 + i * .24), 0, 0]); for (let i = 0; i < 9; i++) a.add(M.pearl, ball(.0125 - (i % 3) * .003, 10, 8), [(i - 4) * .032, .1 - Math.abs(i - 4) * .012, s * (.115 + .015 * Math.cos(i))]); }
    for (let i = 0; i < 13; i++) { const a = (i - 6) * .29 + Math.PI, l = .25 + Math.cos((i - 6) * .29) * .12; t.add(M.fin, shape(new THREE.PlaneGeometry(.075, l, 4, 10), v => { v.x *= .45 + (v.y / l + .5) * 1.1; v.z = -Math.pow(v.y / l + .5, 2) * .09 + Math.cos(v.x * 60) * .006; if (v.y > l * .44) v.y -= Math.abs(v.x) * .5; }), [Math.cos(a) * .1, .56 + l * .42, Math.sin(a) * .13], [.28, Math.PI / 2 - a, 0]).add(M.coral, horn([[Math.cos(a) * .1, .54, Math.sin(a) * .13], [Math.cos(a) * .13, .56 + l * .5, Math.sin(a) * .17], [Math.cos(a) * .2, .56 + l * .98, Math.sin(a) * .26]], .0095, .002, 12, 6)); }
    for (let i = 0; i < 17; i++) { const a = (i - 8) * .15; t.add(M.pearl, ball(i === 8 ? .024 : .0115, 14, 10), [.105 + Math.cos(a) * .05, .52 - Math.cos(a) * .1, Math.sin(a) * .155]); } t.add(M.brass, new THREE.TorusGeometry(.032, .0065, 8, 26), [.163, .415, 0], [0, Math.PI / 2, 0]).add(GLOW, ball(.019, 12, 9), [.166, .415, 0]);
    // Wet, clinging layers; nets, kelp and a sash in your crew's colour
    h.add(R, skirt(.172, .42, .92, 9, .55, .13), [0, -.41, 0]).add(M.scale, skirt(.166, .3, .84, 6, .35, .04), [0, -.38, 0]).add(TC, skirt(.178, .31, .4, 8, 1.5, .12), [0, -.16, 0]).add(TC, skirt(.405, .425, .05, 9, .58, .03), [0, -.835, 0]).add(M.brass, band(.196, .036, .8, 1.04), [0, .045, 0]).add(M.brass, band(.2, .018, .82, 1.05), [0, .008, 0]).add(TC, strip(.13, .78, .013), [.243, -.38, 0], [0, Math.PI / 2, .12]).add(M.shell, scallop(.055, 9), [.165, .03, 0], [0, 0, -Math.PI / 2]);
    for (let i = 0; i < 20; i++) { const a = i / 20 * TAU + .1, l = .28 + rnd() * .42; h.add(i % 4 ? M.kelp : M.net, shape(new THREE.PlaneGeometry(.05, l, 3, 14), v => { v.x *= 1 - Math.abs(v.y / l) * .9 + Math.sin(v.y * 70 + i) * .14; v.x += Math.sin(v.y * 12 + i) * .02; v.z += (v.y - l / 2) * -.24 + Math.sin(v.y * 26 + i * 2) * .012; }), [Math.cos(a) * .2, -.03 - l / 2, Math.sin(a) * .235], [0, Math.PI / 2 - a, 0]); } for (let i = 0; i < 26; i++) { const a = rnd() * TAU, y = -.1 - rnd() * .6, q = mix(.19, .4, (-y) / .87); h.add(M.shell, turned([[.004, .02], [.009, .018], [.017, 0]], 9), [Math.cos(a) * q * .95, y, Math.sin(a) * q], [Math.sin(a) * 1.5, 0, -Math.cos(a) * 1.5], .7 + rnd() * .7); }
    for (const [n, f, s] of [['armL', 'foreL', 1], ['armR', 'foreR', -1]]) { r.on(n).add(M.pale, sculpt((x, y, z) => sm(C(x, y, z, 0, .01, 0, 0, -.32, 0, .058, .042), E(x, y, z, .008, -.13, 0, .05, .1, .046), .03), [-.08, .09, -.38, .09, -.08, .08], .0135)).add(M.brass, band(.056, .024), [.004, -.17, 0]).add(GLOW, ball(.009, 8, 6), [.062, -.17, 0]); const k = r.on(f);
      k.add(M.pale, sculpt((x, y, z) => sm(C(x, y, z, 0, .02, 0, 0, -.34, 0, .042, .026), E(x, y, z, .01, -.07, 0, .038, .085, .036), .02), [-.06, .07, -.38, .08, -.06, .06], .011)).add(M.scale, turned([[.044, -.1], [.053, -.12], [.045, -.24], [.04, -.3], [.034, -.305]], 22)); for (let i = 0; i < 5; i++) k.add(M.fin, shape(new THREE.PlaneGeometry(.16 - i * .018, .055, 6, 3), v => { v.y *= 1 - (v.x / .16 + .4) * .7; v.z += v.x * v.x * 1.4; }), [-.1 + i * .007, -.1 - i * .045, 0], [0, 0, -.6 - i * .07]); k.add(R, skirt(.062, .17, .34, 6, .6, .14, 1), [-.012, -.11, 0]); hand(k, M.pale, .92, -.37, s); }
    const e = r.on('head'); face(e, M.pale, { jaw: .86 }); for (const s of [1, -1]) for (let i = 0; i < 3; i++) e.add(M.gore, cap(.0035, .03), [-.005 - i * .012, -.012 - i * .012, s * .052], [.5, 0, -.5]); // gills
    for (let i = 0; i < 90; i++) { const a = Math.PI + (rnd() - .5) * 3.9, l = .3 + rnd() * .34, X = Math.cos(a) * .098, Z = Math.sin(a) * .088, top = .16 + rnd() * .08, w = (rnd() - .5) * .06; e.add(i % 5 ? M.hair : M.kelp, horn([[X * .55, .247, Z * .55], [X * 1.08, top, Z * 1.1], [X * 1.22, top - l * .45, Z * 1.3 + w], [X * 1.35 - .02, top - l, Z * 1.42 - w]], .0125, .002, 14, 5)); }
    // Coral crown, branching
    const branch = (k, p, d, l, q, n) => { const u = [p[0] + d[0] * l, p[1] + d[1] * l, p[2] + d[2] * l]; k.add(M.coral, horn([p, [p[0] + d[0] * l * .5 + (rnd() - .5) * l * .25, p[1] + d[1] * l * .5, p[2] + d[2] * l * .5 + (rnd() - .5) * l * .25], u], q, q * .68, 7, 7, .1)); if (!n) { k.add(M.coral, ball(q * .8, 7, 5), u); return; } for (const s of [1, -1]) branch(k, u, V3([d[0] + (rnd() - .5) * .7, d[1] + .25, d[2] + s * (.35 + rnd() * .35)]).normalize().toArray(), l * .72, q * .68, n - 1); };
    for (let i = 0; i < 9; i++) { const a = (i - 4) * .5; branch(e, [Math.cos(a) * .09 - .01, .215, Math.sin(a) * .083], V3([Math.cos(a) * .35, 1, Math.sin(a) * .5]).normalize().toArray(), i === 4 ? .11 : .075 + (i % 2) * .025, .0165, 2); } e.add(M.brass, band(.106, .022, 1, .87), [-.006, .205, 0], [0, 0, -.08]).add(GLOW, ball(.0135, 10, 8), [.107, .197, 0]); for (let i = 0; i < 12; i++) e.add(M.pearl, ball(.007, 8, 6), [Math.cos(i / 12 * TAU) * .108 - .006, .205 - Math.cos(i / 12 * TAU) * .008, Math.sin(i / 12 * TAU) * .094]);
    const w = r.on('weapon'); w.add(M.coral, horn([[0, -.86, 0], [.022, -.5, .012], [-.016, -.1, -.01], [.016, .35, .01], [0, .86, 0]], .027, .023, 70, 12, .1)).add(M.brass, turned([[.022, -.05], [.04, -.03], [.03, 0], [.044, .03], [.024, .05]], 22), [0, .84, 0]);
    for (const s of [1, -1]) w.add(M.coral, horn([[0, .86, 0], [0, .92, s * .13], [.01, 1.1, s * .185], [0, 1.3, s * .15], [0, 1.42, s * .17]], .026, .004, 36, 10, .1)).add(M.coral, horn([[.005, 1.05, s * .18], [.03, 1.13, s * .26], [.0, 1.22, s * .29]], .013, .002, 12, 7)); w.add(M.coral, horn([[0, 1.2, 0], [.012, 1.36, .008], [0, 1.56, 0]], .02, .003, 20, 9, .1)).add(M.coral, horn([[0, .86, 0], [.09, .98, 0], [.07, 1.16, 0], [0, 1.22, 0]], .017, .014, 20, 8, .1)).add(M.coral, horn([[0, .86, 0], [-.09, .98, 0], [-.07, 1.16, 0], [0, 1.22, 0]], .017, .014, 20, 8, .1)).add(M.glass, ball(.078, 26, 18), [0, 1.05, 0]).add(GLOW, ball(.042, 16, 12), [0, 1.05, 0]).add(TC, strip(.075, .4, .01), [.02, .62, .035], [0, .3, 0]); for (let i = 0; i < 16; i++) w.add(i % 3 ? M.shell : M.pearl, i % 3 ? turned([[.004, .018], [.008, .016], [.015, 0]], 8) : ball(.01, 8, 6), [Math.cos(i * 2.4) * .024, -.75 + i * .098, Math.sin(i * 2.4) * .024], [Math.sin(i * 2.4) * 1.5, 0, -Math.cos(i * 2.4) * 1.5]); for (let i = 0; i < 8; i++) w.add(M.rope, new THREE.TorusGeometry(.027, .007, 6, 14), [0, -.12 + i * .034, 0], [Math.PI / 2, .2, 0]);
    return r.bake();
  },
  fossil() {
    const r = skeleton(new Rig(1.9), .235, .62); boots(r, M.hide, M.leather, M.bone); const t = r.on('torso'), h = r.on('hips'), R = M.robeR;
    t.add(R, sculpt((x, y, z) => { const a = Math.abs(z); let d = sm(E(x, y, z, 0, .36, 0, .138, .2, .2), E(x, y, z, 0, .04, 0, .138, .19, .172), .12); d = sm(d, C(x, y, a, -.01, .49, .18, 0, .55, .06, .066, .056), .06); const th = Math.atan2(z, x); return d + Math.sin(th * 9 + y * 7) * .005 + wob(x * 24, y * 18, z * 24) * .007; }, [-.21, .21, -.15, .65, -.31, .31], .0165));
    // A rotted cope, a brass clasp, and a halo of ribs behind the shoulders
    t.add(M.kelp, skirt(.13, .34, .3, 9, .35, .12), [0, .47, 0]).add(TC, skirt(.12, .27, .14, 9, .2, .06), [0, .56, 0]).add(M.brass, new THREE.TorusGeometry(.045, .012, 8, 22), [.215, .44, 0], [0, Math.PI / 2, 0]).add(GLOW, ball(.024, 12, 8), [.218, .44, 0]);
    for (let i = 0; i < 9; i++) { const q = (i - 4) * .36, l = .42 + .1 * Math.cos(q); t.add(M.bone, horn([[-.16, .42 + Math.cos(q) * .06, Math.sin(q) * .1], [-.24, .5 + Math.cos(q) * l * .6, Math.sin(q) * l * .7], [-.17, .46 + Math.cos(q) * l * 1.25, Math.sin(q) * l * 1.25]], .017, .002, 16, 8, .05)); }
    h.add(R, skirt(.176, .42, .92, 8, .55, .1), [0, -.4, 0]).add(M.hide, skirt(.164, .36, .87, 7, .3, .05), [0, -.39, 0]).add(TC, strip(.17, .76, .014), [.258, -.37, 0], [.0, Math.PI / 2, .13]).add(TC, skirt(.402, .425, .05, 8, .58, .02), [0, -.825, 0]).add(M.strap, band(.196, .06, .82, 1.06), [0, .03, 0]);
    const skull = q => sculpt((x, y, z) => { x /= q; y /= q; z /= q; const a = Math.abs(z); let d = sm(E(x, y, z, -.01, .02, 0, .05, .048, .042), E(x, y, z, .02, -.028, 0, .03, .03, .027), .02); d = sm(d, C(x, y, a, .042, .024, .006, .03, .026, .03, .007), .008); d = carve(d, E(x, y, a, .044, .008, .0165, .017, .0125, .0115), .004); d = carve(d, E(x, y, z, .05, -.014, 0, .012, .0095, .0055), .003); d = carve(d, E(x, y, a, .02, -.03, .034, .02, .014, .01), .008); for (let i = 0; i < 3; i++) d = carve(d, C(x, y, a, .052, -.03, i * .008, .046, -.05, i * .008, .0011), .0016); return d * q; }, [-.075 * q, .068 * q, -.07 * q, .08 * q, -.056 * q, .056 * q], .0052 * q);
    h.add(M.bone, skull(1), [.165, .02, 0]).add(M.bone, skull(.72), [.12, .0, .17], [0, -1, 0]).add(M.bone, skull(.72), [.12, .0, -.17], [0, 1, 0]);
    for (let i = 0; i < 14; i++) { const a = (i + .5) / 14 * TAU, l = .12 + rnd() * .2; h.add(M.rope, cyl(.004, .004, l, 5), [Math.cos(a) * .19, -l / 2, Math.sin(a) * .235]).add(i % 3 ? M.bone : M.horn, i % 3 ? horn([[0, .03, 0], [.006, 0, 0], [.018, -.05, 0]], .012, .001, 8, 7) : new THREE.TorusGeometry(.021, .008, 8, 18), [Math.cos(a) * .195, -l - .03, Math.sin(a) * .242], [0, -a, 0]); }
    for (const [n, f, s] of [['armL', 'foreL', 1], ['armR', 'foreR', -1]]) { const a = r.on(n), k = r.on(f); a.add(R, sculpt((x, y, z) => sm(C(x, y, z, 0, .01, 0, 0, -.32, 0, .08, .072), E(x, y, z, 0, .02, 0, .088, .08, .086), .04) + Math.sin(y * 50 + Math.sin(Math.atan2(z, x) * 2 + s) * 2.4) * .006 * sstep(0, -.2, y), [-.12, .12, -.42, .13, -.12, .12], .0145)).add(M.kelp, skirt(.07, .17, .2, 7, .3, .06, 1), [0, .05, 0]); k.add(R, skirt(.082, .165, .34, 6, .3, .07, 1), [0, -.12, 0]).add(M.pale, sculpt((x, y, z) => sm(C(x, y, z, 0, .02, 0, 0, -.34, 0, .042, .027), E(x, y, z, .008, -.08, 0, .037, .08, .034), .02), [-.06, .07, -.38, .08, -.06, .06], .0115)); for (const z of [.016, -.016]) k.add(M.bone, sculpt((x, y, Z) => sm(C(x, y, Z, 0, .1, 0, 0, -.1, 0, .0095), sm(E(x, y, Z, 0, .11, 0, .015, .014, .013), E(x, y, Z, 0, -.11, 0, .014, .013, .013), .001), .012), [-.022, .022, -.13, .13, -.02, .02], .006), [.046, -.2, z]); for (const y of [-.13, -.2, -.27]) k.add(M.strap, band(.05 + (y + .13) * .06, .013), [.004, y, 0]); hand(k, M.pale, 1, -.37, s); }
    // His mitre has stayed on; the face beneath it is a dark veil with two lights in it, over a beard of weed
    const e = r.on('head'); e.add(M.black, sculpt((x, y, z) => sm(E(x, y, z, .01, .04, 0, .105, .135, .092), E(x, y, z, .07, .03, 0, .05, .08, .06), .04) + Math.sin(y * 160) * .0012, [-.12, .14, -.12, .2, -.12, .12], .0105)).add(M.shroud, shape(new THREE.CylinderGeometry(.012, .125, .36, 30, 8, true), v => { const k = (v.y + .18) / .36; v.x *= 1 - k * .35; v.z *= 1 + Math.sin(k * 3) * .22; }), [-.015, .31, 0], [0, 0, .1]).add(TC, box(.012, .3, .036), [.085, .3, 0], [0, 0, .3]).add(M.brass, band(.132, .035), [0, .14, 0]);
    for (const s of [1, -1]) e.add(GLOW, ball(.0135, 10, 8), [.108, .062, s * .038]); for (let i = 0; i < 9; i++) { const z = (i - 4) * .02, l = .22 - Math.abs(i - 4) * .025; e.add(M.kelp, horn([[.07 - Math.abs(z) * .4, -.045, z], [.12, -.05 - l * .5, z * 1.3], [.1, -.05 - l, z * 1.5]], .014, .003, 10, 6)); }
    const w = r.on('weapon'); w.add(M.beam, horn([[0, -.86, 0], [.03, -.3, 0], [0, .3, 0], [.03, .9, 0]], .021, .017, 50, 10, .06)); const vert = sculpt((x, y, z) => { const a = Math.abs(z); let d = E(x, y, z, 0, 0, 0, .03, .021, .03); d = sm(d, C(x, y, z, -.02, 0, 0, -.075, -.014, 0, .011, .003), .014); return sm(d, C(x, y, a, 0, 0, .02, -.012, .004, .055, .009, .004), .012); }, [-.09, .045, -.035, .035, -.07, .07], .008); for (let i = 0; i < 17; i++) { const y = .12 + i * .048; w.add(M.bone, vert, [.012 + Math.sin(y * 3) * .02, y, 0], [0, 0, 0], 1.05 - i * .012); }
    const sp = []; for (let i = 0; i <= 40; i++) { const a = i / 40 * TAU * 2.4, q = .18 * Math.exp(-a * .115); sp.push([.05 + Math.cos(a) * q, 1.12 + Math.sin(a) * q, 0]); } w.add(M.horn, horn(sp, .058, .008, 170, 16, .13)).add(GLOW, ball(.026, 14, 10), [.05, 1.12, .012]).add(M.bone, horn([[.18, 1.2, 0], [.26, 1.36, 0], [.2, 1.52, 0]], .022, .002, 20, 10, .07)).add(M.bone, skull(1.1), [.05, .93, 0]).add(TC, strip(.075, .38, .01), [.02, .72, .045], [0, .3, 0]); for (let i = 0; i < 8; i++) w.add(M.strap, new THREE.TorusGeometry(.0255, .0075, 6, 16), [.018, -.12 + i * .03, 0], [Math.PI / 2, .25, 0]);
    return r.bake();
  },
  // Rises twice a fighter's height out of its own black pool
  levi() {
    const r = new Rig(.75), N = 11, R = i => mix(.6, .34, i / N); for (let i = 0; i < N; i++) r.joint('b' + i, i ? 'b' + (i - 1) : null, 0, i ? .47 : -.35, 0); r.joint('head', 'b10', 0, .42, 0).joint('jaw', 'head', .02, .06, 0);
    for (let i = 0; i < N; i++) { const k = r.on('b' + i), q = R(i); k.add(M.scale, turned([[q * .86, -.06], [q * 1.04, .1], [q, .3], [q * .84, .52], [q * .5, .56]], 26)).add(M.belly, shape(new THREE.CylinderGeometry(q * .9, q * 1.02, .4, 12, 3, true, Math.PI / 2 - .75, 1.5), v => { v.multiplyScalar(1.035); }), [.012, .22, 0]); for (const s of [1, -1]) k.add(M.scale, new THREE.ConeGeometry(.09, .34, 6), [-q * .6, .28, s * q * .72], [s * 1.0, 0, .9]); k.add(M.fin, shape(new THREE.ConeGeometry(.26, .72, 5, 3), v => { v.z *= .12; }), [-q * .98, .3, 0], [0, 0, 1.15]); for (let n = 0; n < 4; n++) { const a = 1.2 + rnd() * 3.9; k.add(M.bone, cyl(.025, .055, .06, 7), [Math.cos(a) * q * .99, .1 + rnd() * .35, Math.sin(a) * q * .99], [Math.sin(a) * 1.5, 0, -Math.cos(a) * 1.5]); } }
    const e = r.on('head'), j = r.on('jaw'); e.add(M.scale, shape(new THREE.SphereGeometry(.44, 40, 28), v => { v.y *= .72; v.z *= .86; if (v.x > 0) { const k = v.x / .44; v.x += k * .5; v.z *= 1 - k * .35; v.y = Math.max(v.y * (1 - k * .3), -.06); } for (const s of [1, -1]) v.y += bump(v, .16, .2, s * .24, .16, .1); }), [.04, .24, 0]).add(M.gore, shape(new THREE.SphereGeometry(.34, 18, 12), v => { v.y *= .18; v.x *= 1.7; }), [.3, .17, 0]);
    j.add(M.scale, shape(new THREE.SphereGeometry(.4, 30, 18), v => { v.y = Math.min(v.y * .42, .02); v.z *= .8; if (v.x > 0) { const k = v.x / .4; v.x += k * .46; v.z *= 1 - k * .35; } }), [.04, .04, 0]).add(M.gore, horn([[.1, .07, 0], [.45, .12, 0], [.72, .05, 0]], .09, .03, 12, 8));
    for (const s of [1, -1]) { for (let i = 0; i < 9; i++) { const x = .2 + i * .085, z = s * (.31 - i * .021), l = .12 + (i % 3 === 1 ? .1 : 0); e.add(M.bone, new THREE.ConeGeometry(.026, l, 6), [x + .06, .16 - l / 2, z], [Math.PI, 0, 0]); j.add(M.bone, new THREE.ConeGeometry(.024, l, 6), [x, .06 + l / 2, z * .95]); } for (const [x, y, z, q] of [[.26, .36, .29, .055], [.12, .4, .34, .04], [.4, .32, .23, .035]]) e.add(M.void, ball(q * 1.35, 10, 8), [x, y, s * z]).add(GLOW, ball(q, 10, 8), [x + .02, y + .012, s * (z + .025)]); for (let i = 0; i < 3; i++) e.add(M.fin, shape(new THREE.ConeGeometry(.2, .8 - i * .12, 5, 4), v => { v.x *= .14; }), [-.2 - i * .04, .3 - i * .14, s * .42], [s * (1.0 + i * .35), s * -.5, .5]); e.add(M.horn, horn([[-.05, .46, s * .2], [-.3, .68, s * .28], [-.62, .7, s * .24]], .075, .008, 20, 8, .12)); j.add(M.kelp, horn([[.6, -.06, s * .15], [.7, -.3, s * .22], [.62, -.6, s * .2]], .025, .005, 14, 6)); }
    return r.bake(.15);
  },
};
const TC = M.team[0], defs = {}, defOf = k => (defs[k] ??= DEF[k]());

function person(cls, side) {
  const root = new THREE.Group(), body = new THREE.Group(); root.add(body); body.scale.setScalar(SIZE);
  const def = defOf(cls), { J, bones, U, matOf } = spawn(def, side, body), big = cls === 'mill', p = { root, body, ...J, bones, U, def, mill: big, staff: cls !== 'mill', phase: Math.random() * 9 };
  if (cls === 'lamp') p.glow = [LIGHT[side], .21, .83]; if (cls === 'fossil') p.glow = [LIGHT[side], .05, 1.12]; if (cls === 'sea') p.glow = [LIGHT[side], 0, 1.05];
  { // Cape in your side's colour, moved every frame
    const h = big ? .85 : 1.08, g = new THREE.PlaneGeometry(big ? .52 : .46, h, 16, 26), m = new THREE.Mesh(g, matOf(TC)); { const n = g.attributes.position.count, c = new Float32Array(n * 3), q = g.attributes.position; for (let i = 0; i < n; i++) c.fill(.5 + .5 * Math.abs(Math.cos(q.getX(i) * 22)) - .3 * sstep(0, .5, q.getY(i) / h), i * 3, i * 3 + 3); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); } g.rotateY(-Math.PI / 2); g.translate(0, -.5 * h, 0); m.position.set(big ? -.24 : -.21, .5, 0); if (cls === 'lamp') m.position.set(-.37, .5, 0); m.castShadow = true; m.frustumCulled = false; J.torso.add(m); p.cape = { m, base: g.attributes.position.array.slice() };
  }
  return p;
}
const SIZE = 1.42, ease = (o, k, v, q) => { o[k] += (v - o[k]) * q; };
// Every joint eases toward its pose, so one action always flows into the next.
function pose(r, o) {
  const { t, move, swing, spin, vault, stun, dt, cast = 0, tele } = o, q = dt === undefined ? 1 : Math.min(1, dt * 22), w = t * 16 + r.phase, s = Math.sin(w), c = Math.cos(w), br = Math.sin(t * 1.8 + r.phase) * .02, run = move && !vault && !spin;
  let lz = [.12, -.1], kn = [-.14, -.1], tz = -.05 + br, ty = 0, tx = 0, al = [0, .15 + br], fl = .3, ar = [0, .3 + br], fr = .45, W = r.mill ? .95 : 0, hy = .97, hz = .04;
  if (run) { lz = [s * 1.0 + .15, -s * 1.0 + .15]; kn = [-.25 - Math.max(0, c) * 1.35, -.25 - Math.max(0, -c) * 1.35]; tz = -.34; ty = s * .16; al = [0, -s * .85 + .1]; fl = 1.1; ar = [0, r.staff ? .35 + s * .15 : s * .7 - .1]; fr = r.staff ? .7 : r.mill ? .5 : 1; W = r.mill ? 2.5 : -.3; hy = .93 + Math.abs(c) * .07; hz = .22; }
  if (stun) { tz = -.5; hz = -.4 + Math.sin(t * 9) * .1; al = [.3, -.1]; ar = [-.3, 0]; hy = .9; kn = [-.5, -.45]; lz = [.35, .2]; }
  if (swing > 0) {
    if (r.mill) { const up = Math.min(1, swing / .4), d = swing < .4 ? 0 : Math.min(1, (swing - .4) / .16); ar = [0, mix(.3, 2.9, up) - d * 2.9]; fr = mix(.45, .9, up) - d * .7; al = [0, mix(.15, 2.3, up) - d * 2.2]; fl = .7; W = mix(.95, 2.9, up) - d * 3.7; ty = -.75 * up + d * 1.5; tz = .1 * up - d * .75; lz = [.5 * d + .15, -.35]; kn = [-.3 - d * .4, -.2]; hy = .97 - d * .12; }
  } else if (cast > 0 && !spin && !vault) {
    // One cast, paced exactly by the class's casting speed: gather, release on the frame it takes effect, recover.
    const at = tele ? .2 : .4, g = cast < at ? sstep(0, 1, cast / at) : 0, a = cast < at ? g : 1 - Math.pow((cast - at) / (1 - at), 1.6), out = cast < at ? 0 : a;
    if (tele) { ar = [a * 1.05, .3 + a * .5]; al = [-a * 1.05, .15 + a * .5]; fr = fl = .35 + a * .3; hy = .97 - a * .13; tz = -.08 - a * .16; hz = .04 + a * .25; lz = [.12 + a * .32, -.1 - a * .18]; kn = [-.14 - a * .6, -.1 - a * .45]; W = r.mill ? .95 : -a * .25; }
    else { ar = [a * .15, .3 + a * 1.45]; al = [-a * .3, .15 + a * 1.9]; fr = .45 + g * .7 - out * .3; fl = .3 + g * .8; tz = -.05 + g * .16 - out * .34; ty = g * -.25 + out * .35; hz = .04 + g * .14; W = r.staff ? g * .35 - out * .75 : .6; lz = [.12 + out * .36, -.1 - a * .28]; kn = [-.14 - out * .35, -.12]; hy = .97 - out * .05; }
  }
  if (vault) { lz = [1.25, .3]; kn = [-1.6, -1.2]; ar = al = [0, 2.7]; fr = fl = .4; W = 2.6 - vault * 3; tz = .15 - vault * .7; }
  if (spin) { tz = -.12; ar = [1.42, 0]; al = [-1.42, 0]; fr = fl = 0; lz = [.35, -.35]; kn = [-.5, -.35]; hy = .88; }
  const k = spin || vault || swing > 0 || cast > 0 ? Math.min(1, q * 1.7) : q;
  r.hips.position.y = r.hips.position.y + (hy - r.hips.position.y) * k; r.body.position.y = vault ? Math.sin(vault * Math.PI) * 2.6 : 0;
  ease(r.legL.rotation, 'z', lz[0], k); ease(r.legR.rotation, 'z', lz[1], k); ease(r.shinL.rotation, 'z', kn[0], k); ease(r.shinR.rotation, 'z', kn[1], k); ease(r.legL.rotation, 'x', spin ? -.3 : 0, k); ease(r.legR.rotation, 'x', spin ? .3 : 0, k);
  ease(r.torso.rotation, 'z', tz, k); ease(r.torso.rotation, 'y', ty, k); ease(r.head.rotation, 'z', hz, k); ease(r.head.rotation, 'y', -ty * .6, k);
  ease(r.armL.rotation, 'x', al[0] - .12, k); ease(r.armL.rotation, 'z', al[1], k); ease(r.foreL.rotation, 'z', fl, k); ease(r.armR.rotation, 'x', ar[0] + .12, k); ease(r.armR.rotation, 'z', ar[1], k); ease(r.foreR.rotation, 'z', fr, k);
  ease(r.weapon.rotation, 'z', spin ? -Math.PI / 2 : W - r.torso.rotation.z - r.armR.rotation.z - r.foreR.rotation.z, k);
  if (r.cape) { const p = r.cape.m.geometry.attributes.position, b = r.cape.base; r.blow = (r.blow ?? .12) + ((spin ? 1.1 : vault ? .9 : move ? .95 : .12) - (r.blow ?? .12)) * Math.min(1, q * .5); const f = r.blow; for (let i = 0; i < p.count; i++) { const y = -b[i * 3 + 1], z = b[i * 3 + 2]; p.setXYZ(i, -y * f - Math.sin(t * (move ? 15 : 2.4) - y * 6 + z * 3) * .06 * y - Math.cos(z * 22) * .03 * (1 + y), -y * (1 - f * .34), z * (1 + y * .45)); } p.needsUpdate = true; if (!o.cheap) r.cape.m.geometry.computeVertexNormals(); }
  r.tick?.(t);
}

// ---------- Particles ----------
// The processor only says where a particle starts and how fast. The graphics card works out where it is now, every frame.
class Particles {
  constructor(n, add) {
    this.n = n; this.i = 0; this.t = 0; this.from = -1; this.count = 0; this.wet = []; const W = 14; this.W = W; this.a = new Float32Array(n * W).fill(0); for (let i = 0; i < n; i++) this.a[i * W + 11] = -99;
    const b = this.buf = new THREE.InterleavedBuffer(this.a, W), g = new THREE.BufferGeometry(), at = (k, s, o) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(b, s, o)); b.setUsage(THREE.DynamicDrawUsage); at('position', 3, 0); at('vel', 3, 3); at('col', 4, 6); at('par', 4, 10);
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, uniforms: { map: { value: glowTex }, k: { value: 1 }, now: { value: 0 }, hard: { value: add ? 0 : 1 } },
      vertexShader: `attribute vec3 vel;attribute vec4 col,par;varying vec4 c;uniform float k,now;void main(){float t=now-par.y,q=t/par.z;if(t<0.||q>=1.){gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=0.;c=vec4(0.);return;}
bool blood=col.a>=2.;vec3 p=position+vel*t;p.y-=.5*par.w*t*t;if(!blood){float s=position.x*3.+position.z*5.+par.y*7.;p+=vec3(sin(p.y*2.3+s+t*2.),sin(p.x*1.9+s)*.4,cos(p.y*2.1+s-t*2.))*.22*min(t*1.5,1.);}
c=vec4(col.rgb,blood?1.:col.a*min(.89,(1.-q)*1.6));gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);gl_PointSize=par.x*k*(blood?1.:.75+q*.5);}`,
      fragmentShader: `uniform sampler2D map;uniform float hard;varying vec4 c;void main(){float a=texture2D(map,gl_PointCoord).a;a=mix(a,smoothstep(.15,.5,a),hard*step(.9,c.a));vec3 l=c.rgb;if(hard*step(.9,c.a)>.5){vec2 q=gl_PointCoord-.5;l+=vec3(.5,.35,.35)*smoothstep(.16,.02,length(q-vec2(-.1,-.12)));}gl_FragColor=vec4(l*mix(1.6,1.,hard),min(1.,c.a)*a);
#include <colorspace_fragment>
}` });
    this.mesh = new THREE.Points(g, this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = add ? 6 : 5;
  }
  add(x, y, z, vx, vy, vz, col, size, life, grav = 0, alpha = 1, blood = 0) {
    const i = this.i = (this.i + 1) % this.n; _c.set(col); if (this.from < 0) this.from = i; this.count++;
    if (blood && grav) { const land = (vy + Math.sqrt(Math.max(0, vy * vy + 2 * grav * Math.max(0, y - .04)))) / grav; if (land < life) { life = land; this.wet.push([this.t + land, x + vx * land, z + vz * land, size]); } }
    this.a.set([x, y, z, vx, vy, vz, _c.r, _c.g, _c.b, blood ? 2 : alpha, size, this.t, life, grav], i * this.W);
  }
  step(dt, land) {
    this.t += dt; this.mat.uniforms.now.value = this.t; if (this.count) { this.buf.clearUpdateRanges(); const W = this.W; if (this.from + this.count <= this.n) this.buf.addUpdateRange(this.from * W, this.count * W); this.buf.needsUpdate = true; this.from = -1; this.count = 0; }
    if (this.wet.length) this.wet = this.wet.filter(w => { if (w[0] > this.t) return true; land(w[1], w[2], w[3]); return false; });
  }
}

// ---------- Finishing pass ----------
// The world is drawn in high dynamic range with multisampling, then: contact shadows (High), bloom, sharpening, grade, tone map.
function finisher(gl, cam) {
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(), qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false; qs.add(quad);
  const vert = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}', U = o => Object.fromEntries(Object.entries(o).map(([k, value]) => [k, { value }]));
  const mat = (uniforms, body, o = {}) => new THREE.ShaderMaterial({ uniforms: U(uniforms), vertexShader: vert, fragmentShader: 'varying vec2 v;\n' + body, depthTest: false, depthWrite: false, ...o });
  const V2 = () => new THREE.Vector2(), NLEV = 6;
  const down = mat({ t: null, px: V2(), first: 0 }, `uniform sampler2D t;uniform vec2 px;uniform float first;
vec3 s(vec2 o){vec3 c=min(texture2D(t,v+o*px).rgb,vec3(12.));if(first>.5){float l=max(c.r,max(c.g,c.b));c*=smoothstep(.75,1.9,l)/(1.+l*.12);}return c;}
void main(){gl_FragColor=vec4(s(vec2(0))*.25+(s(vec2(1,1))+s(vec2(-1,1))+s(vec2(1,-1))+s(vec2(-1,-1)))*.1875,1.);}`);
  const up = mat({ t: null, px: V2(), k: 1 }, `uniform sampler2D t;uniform vec2 px;uniform float k;
void main(){vec3 c=texture2D(t,v).rgb*4.;c+=(texture2D(t,v+vec2(px.x,0)).rgb+texture2D(t,v-vec2(px.x,0)).rgb+texture2D(t,v+vec2(0,px.y)).rgb+texture2D(t,v-vec2(0,px.y)).rgb)*2.;c+=texture2D(t,v+px).rgb+texture2D(t,v-px).rgb+texture2D(t,v+vec2(px.x,-px.y)).rgb+texture2D(t,v+vec2(-px.x,px.y)).rgb;gl_FragColor=vec4(c/16.*k,1.);}`, { blending: THREE.AdditiveBlending, transparent: true });
  // Contact shadows: how much of the hemisphere above each point is covered by nearby surfaces
  const ao = mat({ d: null, size: V2(), px: V2(), range: 1, taps: 20 }, `uniform sampler2D d;uniform vec2 size,px;uniform float range;
uniform float taps;
vec3 P(vec2 u){return vec3((u-.5)*size,-texture2D(d,u).r*range);}
void main(){vec3 p=P(v),a=P(v+vec2(px.x,0))-p,b=p-P(v-vec2(px.x,0)),c=P(v+vec2(0,px.y))-p,e=p-P(v-vec2(0,px.y));vec3 n=normalize(cross(abs(a.z)<abs(b.z)?a:b,abs(c.z)<abs(e.z)?c:e));
float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),o=0.;
for(int i=0;i<20;i++){if(float(i)>=taps)break;float f=(float(i)+.5)/taps,g=(float(i)+j)*2.39996,R=mod(float(i),2.)<.5?.35:1.25;vec3 q=P(v+vec2(cos(g),sin(g))*sqrt(f)*R/size)-p;float l=dot(q,q);o+=max(0.,dot(n,q)-.03)/(l+.03+R*.05)*smoothstep(R*R*1.6,R*R*.2,l);}
gl_FragColor=vec4(vec3(clamp(1.-o*2.3/taps,0.,1.)),1.);}`);
  // Last step: smooth any edge that is still jagged, then a touch of dither against banding
  const last = mat({ t: null, px: V2() }, `uniform sampler2D t;uniform vec2 px;float L(vec3 c){return dot(c,vec3(.299,.587,.114));}
void main(){vec3 m=texture2D(t,v).rgb;float a=L(texture2D(t,v+px*vec2(-1,-1)).rgb),b=L(texture2D(t,v+px*vec2(1,-1)).rgb),c=L(texture2D(t,v+px*vec2(-1,1)).rgb),d=L(texture2D(t,v+px).rgb),l=L(m),lo=min(l,min(min(a,b),min(c,d))),hi=max(l,max(max(a,b),max(c,d)));
if(hi-lo>max(.06,hi*.16)){vec2 g=vec2(-((a+b)-(c+d)),(a+c)-(b+d));g=clamp(g/(min(abs(g.x),abs(g.y))+max((a+b+c+d)*.03,.008)),-6.,6.)*px;vec3 e=.5*(texture2D(t,v+g*(1./3.-.5)).rgb+texture2D(t,v+g*(2./3.-.5)).rgb),f=e*.5+.25*(texture2D(t,v-g*.5).rgb+texture2D(t,v+g*.5).rgb);float k=L(f);m=mix(m,k<lo||k>hi?e:f,.75);}
gl_FragColor=vec4(m+(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5)/255.,1.);}`, { toneMapped: false });
  const end = mat({ t: null, b: null, a: null, px: V2(), apx: V2(), bloom: .5, useAO: 0, sharp: .5, toneMappingExposure: 1.35 }, `#include <tonemapping_pars_fragment>
uniform sampler2D t,b,a;uniform vec2 px,apx;uniform float bloom,useAO,sharp;
vec3 T(vec2 o){vec3 c=texture2D(t,v+o*px).rgb;return c/(1.+max(c.r,max(c.g,c.b)));}
void main(){vec3 c=T(vec2(0)),n=T(vec2(0,1)),s=T(vec2(0,-1)),e=T(vec2(1,0)),w=T(vec2(-1,0));
vec3 lo=min(c,min(min(n,s),min(e,w))),hi=max(c,max(max(n,s),max(e,w)));c=clamp(c+(c*4.-n-s-e-w)*sharp*.25,lo*.85,hi*1.12);c/=max(.02,1.-max(c.r,max(c.g,c.b)));
if(useAO>.5){float o=0.;for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)o+=texture2D(a,v+vec2(x,y)*apx).r;o/=9.;c*=mix(o,1.,smoothstep(.6,3.,max(c.r,max(c.g,c.b))));}
c+=texture2D(b,v).rgb*bloom;
float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.1);c*=mix(vec3(.93,.99,1.09),vec3(1.05,1.,.95),smoothstep(.02,.5,l));c=max(vec3(0.),.18*pow(c/.18,vec3(1.07)));
c=ACESFilmicToneMapping(c);gl_FragColor=vec4(mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c)),1.);}`, { toneMapped: false });
  let main = null, aoT = null, ldr = null, lev = [], level = -1, W = 0, H = 0;
  const rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(Math.max(2, w | 0), Math.max(2, h | 0), { type: THREE.HalfFloatType, depthBuffer: false, ...o });
  const free = () => { main?.depthTexture?.dispose(); main?.dispose(); aoT?.dispose(); ldr?.dispose(); lev.forEach(l => l.dispose()); main = aoT = null; lev = []; };
  const pass = (m, to) => { quad.material = m; gl.setRenderTarget(to); gl.render(qs, qc); };
  return {
    setup(q, w, h) {
      if (q === level && w === W && h === H) return; level = q; W = w; H = h; free(); if (!q) return;
      main = rt(w, h, { samples: q > 1 ? 4 : 2, depthBuffer: true }); main.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); aoT = rt(w / 2, h / 2, { type: THREE.UnsignedByteType }); ldr = rt(w, h, { type: THREE.UnsignedByteType }); ao.uniforms.taps.value = q > 1 ? 20 : 10;
      for (let i = 1; i <= NLEV; i++) lev.push(rt(w >> i, h >> i));
    },
    draw(scene) {
      if (!level) { gl.setRenderTarget(null); gl.render(scene, cam); return; }
      gl.setRenderTarget(main); gl.render(scene, cam); const auto = gl.autoClear, sh = gl.shadowMap.autoUpdate; gl.shadowMap.autoUpdate = false; gl.autoClear = false;
      if (aoT) { const u = ao.uniforms; u.d.value = main.depthTexture; u.size.value.set(cam.right - cam.left, cam.top - cam.bottom); u.px.value.set(1 / W, 1 / H); u.range.value = cam.far - cam.near; pass(ao, aoT); }
      lev.forEach((l, i) => { const s = i ? lev[i - 1] : main; down.uniforms.t.value = s.texture; down.uniforms.px.value.set(1 / s.width, 1 / s.height); down.uniforms.first.value = i ? 0 : 1; pass(down, l); });
      for (let i = NLEV - 1; i > 0; i--) { up.uniforms.t.value = lev[i].texture; up.uniforms.px.value.set(1 / lev[i].width, 1 / lev[i].height); pass(up, lev[i - 1]); }
      const u = end.uniforms; u.t.value = main.texture; u.b.value = lev[0].texture; u.a.value = aoT?.texture || null; u.useAO.value = aoT ? 1 : 0; u.px.value.set(1 / W, 1 / H); if (aoT) u.apx.value.set(1 / aoT.width, 1 / aoT.height); u.bloom.value = .17; pass(end, ldr); last.uniforms.t.value = ldr.texture; last.uniforms.px.value.set(1 / W, 1 / H); pass(last, null);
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
  // Planar reflections: the world drawn again from below the water line, for puddles and the sea to show. Layer 2 is left out of it.
  const mirror = { cam: new THREE.OrthographicCamera(), rt: null, tRef: { value: new THREE.DataTexture(new Uint8Array(4), 1, 1) }, uRefM: { value: new THREE.Matrix4() }, uRef: { value: 0 } }; mirror.tRef.value.needsUpdate = true; mirror.none = mirror.tRef.value; mirror.cam.matrixAutoUpdate = true; cam.layers.enable(2); const dry = o => { o.layers.set(2); return o; };
  const figures = lo => { for (const d of Object.values(defs)) for (const [, g] of d.geos) { const i = lo ? g.lo : g.hi; if (g.index !== i) g.setIndex(i); } }, nowhere = new THREE.OrthographicCamera(-.1, .1, .1, -.1, .1, .2), dot = new THREE.WebGLRenderTarget(1, 1); nowhere.position.y = 900;
  // Shadows and reflections are drawn first, from the simplified figures; then the picture itself uses the full ones.
  function prepare() { if (!quality) return figures(true); const pom = uPom.value; uPom.value = 0; figures(true); if (mirror.rt) reflect(); else { gl.setRenderTarget(dot); gl.render(scene, nowhere); gl.setRenderTarget(null); } figures(false); uPom.value = pom; gl.shadowMap.autoUpdate = false; }
  function reflect() {
    const m = mirror.cam; m.position.set(cam.position.x, -cam.position.y, cam.position.z); m.up.set(0, -1, 0); m.lookAt(_v.set(cam.position.x - CAM.x * 110, 0, cam.position.z - CAM.z * 110)); Object.assign(m, { left: cam.left, right: cam.right, top: cam.top, bottom: cam.bottom, near: 1, far: 260 }); m.updateProjectionMatrix(); m.updateMatrixWorld();
    // Only what stands above the water line: height itself serves as depth, since it grows along every one of these rays.
    const n = _s.set(0, 1, 0).transformDirection(m.matrixWorldInverse), w = _v.set(0, 0, 0).applyMatrix4(m.matrixWorldInverse).dot(n), e = m.projectionMatrix.elements, D = 2 / 26; e[2] = n.x * D; e[6] = n.y * D; e[10] = n.z * D; e[14] = -w * D - 1; m.projectionMatrixInverse.copy(m.projectionMatrix).invert();
    mirror.uRefM.value.multiplyMatrices(m.projectionMatrix, m.matrixWorldInverse); mirror.uRef.value = 0; mirror.tRef.value = mirror.none; gl.setRenderTarget(mirror.rt); gl.render(scene, m); gl.setRenderTarget(null); mirror.tRef.value = mirror.rt.texture; mirror.uRef.value = 1;
  }
  const moon = new THREE.DirectionalLight(0xa9bfe0, 2.1); moon.castShadow = true; Object.assign(moon.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 110 }); moon.shadow.bias = -.0006; moon.shadow.normalBias = .04; moon.shadow.mapSize.set(2048, 2048);
  const own = new THREE.PointLight(0xffb98a, 62, 19, 1.7), pool = Array.from({ length: 7 }, () => new THREE.PointLight(0xffffff, 0, 13, 1.8)); scene.add(moon, moon.target, new THREE.HemisphereLight(0x5a6c88, 0x1c1614, 1.25), own, ...pool);

  // Ground: mud and old paving blended by a per-vertex mask, with large-scale stains so no two places look alike
  const PLAZAS = [[0, 0, 9], [Sim.SPAWN, -Sim.SPAWN, 7], [-Sim.SPAWN, Sim.SPAWN, 7], [48, 48, 7], [-48, -48, 7]];
  {
    const g = new THREE.PlaneGeometry(224, 224, 224, 224).rotateX(-Math.PI / 2), p = g.attributes.position, a = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getZ(i); let k = 0; for (const q of PLAZAS) k = Math.max(k, sstep(q[2] + 2, q[2] - 2, Math.hypot(x - q[0], y - q[1]))); for (const o of Sim.SOLIDS) if (o.kind !== 'tree' && o.kind !== 'ship') k = Math.max(k, sstep(3.4, .6, Sim.gap(o, x, y).d) * .85);
      const road = Math.abs(Math.sin(x * .045 + Math.sin(y * .03) * 1.4) * 14 - y * .35 + x * .35); k = Math.max(k, sstep(3, 1.4, road) * .72); a[i * 3] = k; a[i * 3 + 1] = .62 + fbm(x / 224 + .5, y / 224 + .5, 9, 400, 4) * .85; a[i * 3 + 2] = sstep(.42, .62, fbm(x / 224 + .5, y / 224 + .5, 14, 420, 4)); p.setY(i, (fbm(x / 224 + .5, y / 224 + .5, 40, 440, 2) - .4) * .12);
    }
    g.computeVertexNormals(); g.setAttribute('aMix', new THREE.BufferAttribute(a, 3)); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, p.getX(i) / 5.5, p.getZ(i) / 5.5);
    const mat = std(S.mud, 0xffffff, { bump: 1.1 }); mat.customProgramCacheKey = () => 'ground'; mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, { tC: { value: S.cobble.map }, tN: { value: S.cobble.normalMap }, tNoise: noiseU, uPom, uMoon, uT: time, tRef: mirror.tRef, uRefM: mirror.uRefM, uRef: mirror.uRef });
      s.vertexShader = 'attribute vec3 aMix;varying vec3 vMx;varying vec2 vW;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvMx=aMix;vW=position.xz;');
      const H = 'float paved(float b){return smoothstep(.38,.6,vMx.x+(b-.55)*.55);}\nfloat hgt(vec2 u){float a=textureLod(map,u,gL).a,b=textureLod(tC,u*1.15,gL).a;return mix(a,b,paved(b));}';
      s.fragmentShader = 'uniform sampler2D tC,tN,tNoise,tRef;uniform mat4 uRefM;uniform float uRef,uT;varying vec3 vMx;varying vec2 vW;\n' + s.fragmentShader.replace('#include <normalmap_pars_fragment>', '#include <normalmap_pars_fragment>\n' + PARALLAX.replace('HGT', H))
        .replace('#include <map_fragment>', `pUv=parallax(.24);vec4 mA=textureLod(map,pUv,max(0.,gL-.6)),mB=textureLod(tC,pUv*1.15,max(0.,gL-.6));float mk=paved(mB.a);float grit=(texture2D(tNoise,vMapUv*3.7).g*.6+texture2D(tNoise,vMapUv*9.3).b*.4)-.5;vec3 grass=mA.rgb*vec3(.86,1.06,.72);diffuseColor.rgb*=mix(mix(mA.rgb,grass,vMx.z),mB.rgb*.9,mk)*vMx.y*1.35*(1.+grit*.6)*pSh;
// Rain has pooled in the low places: dark, still, and mirror-smooth
float low=texture2D(tNoise,vW*.021).r*.62+texture2D(tNoise,vW*.067+.31).g*.38,lvl=smoothstep(.5,.72,low)*.7,pud=smoothstep(.0,.09,lvl-mix(mA.a,mB.a,mk)*.9),damp=smoothstep(-.3,0.,lvl-mix(mA.a,mB.a,mk));diffuseColor.rgb*=mix(1.,.62,damp);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*.3+vec3(.002,.004,.005),pud);`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(textureLod(roughnessMap,pUv,max(0.,gL-.6)).g,mix(.42,.85,mB.a),mk);roughnessFactor=mix(roughnessFactor*mix(1.,.7,damp),.13,pud);')
        .replace('#include <normal_fragment_maps>', 'vec3 flatN=normal;vec3 mapN=mix(textureLod(normalMap,pUv,max(0.,gL-.6)).xyz,textureLod(tN,pUv*1.15,max(0.,gL-.6)).xyz,mk)*2.-1.;mapN.xy+=vec2(dFdx(grit),dFdy(grit))*-1.6;mapN.xy*=normalScale;vec2 rip=(texture2D(tNoise,vW*.23+uT*vec2(.021,.013)).rg+texture2D(tNoise,vW*.41-uT*vec2(.017,.024)).gr-1.)*.07;normal=normalize(tbn*mix(mapN,vec3(rip,1.),pud));')
        .replace('#include <opaque_fragment>', 'if(uRef>.5){vec4 rp=uRefM*vec4(vW.x,.02,vW.y,1.);vec2 ru=rp.xy*.5+.5+(normal-flatN).xy*mix(.02,.11,pud);float fr=.1+.9*pow(1.-clamp(normal.z,0.,1.),3.);vec3 rf=texture2D(tRef,ru).rgb;rf/=1.+max(rf.r,max(rf.g,rf.b))*.9;outgoingLight+=rf*fr*(pud*2.3+damp*(1.-pud)*.35);}\n' + SAFE);
    };
    const m = dry(new THREE.Mesh(g, mat)); m.receiveShadow = true; scene.add(m);
  }
  // The tide: black water with a hole where the island is still dry
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(420, 420).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: time, R: uR, n: { value: noiseTex }, tRef: mirror.tRef, uRefM: mirror.uRefM, uRef: mirror.uRef }, vertexShader: 'varying vec2 w;void main(){w=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'varying vec2 w;uniform float t,R,uRef;uniform sampler2D n,tRef;uniform mat4 uRefM;void main(){float a=texture2D(n,w*.045+vec2(t*.012,t*.008)).r,b=texture2D(n,w*.11-vec2(t*.02,t*.013)).g,c=texture2D(n,w*.31+vec2(-t*.03,t*.02)).r;float d=length(w)-R+(a-.5)*2.2+sin(t*.8+a*6.)*.18;if(d<0.)discard;float wv=a*.5+b*.35+c*.15;vec3 col=mix(vec3(.004,.012,.016),vec3(.025,.06,.066),smoothstep(.35,.75,wv));col+=vec3(.35,.45,.5)*pow(smoothstep(.56,.8,b*.6+c*.45),3.)*.55;if(uRef>.5){vec4 rp=uRefM*vec4(w.x,.1,w.y,1.);col+=texture2D(tRef,rp.xy*.5+.5+(vec2(a,b)-.5)*.045).rgb*.42;}float f=smoothstep(.55,0.,d)+smoothstep(.28,0.,abs(d-1.3-a))*.45;col+=vec3(.42,.47,.46)*f*(.35+c*.8);gl_FragColor=vec4(col,max(f*.8,mix(.62,.985,smoothstep(0.,7.,d))));\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); sea.position.y = .1; sea.renderOrder = 2; scene.add(dry(sea));

  // Big things
  const emit = [], solids = Sim.SOLIDS.map(o => { const L = [], g = BUILD[o.kind](o, L); g.position.set(o.x, 0, o.y); g.rotation.y = -o.a; scene.add(g); g.updateMatrixWorld(true); for (const [x, y, z, c, i] of L) { const v = new THREE.Vector3(x, y, z).applyMatrix4(g.matrixWorld); emit.push({ x: v.x, y: v.y, z: v.z, c, i, f: rnd() * 9 }); } return { o, g, fade: 1 }; });
  const free = (x, y, d) => Math.hypot(x, y) < Sim.ARENA - 1 && !Sim.SOLIDS.some(o => Math.hypot(o.x - x, o.y - y) < o.b + d + 1 && Sim.gap(o, x, y).d < d);
  // Small things that do not block: graves, bones, dead grass
  const scatter = (geo, mat, n, d, fn, shadow) => { const m = new THREE.InstancedMesh(geo, mat, n); let i = 0; for (let k = 0; k < n * 12 && i < n; k++) { const a = rnd() * TAU, q = Math.sqrt(rnd()) * (Sim.ARENA - 2), x = Math.cos(a) * q, y = Math.sin(a) * q; if (!free(x, y, d)) continue; const r = fn(x, y); if (!r) continue; _m.compose(_v.set(x, r[0], y), _q.setFromEuler(_e.set(r[1], r[2], r[3])), _s.setScalar(r[4])); m.setMatrixAt(i++, _m); } m.count = i; m.castShadow = !!shadow; m.receiveShadow = true; m.frustumCulled = false; scene.add(dry(m)); };
  const one = (k, mat) => k.build().children.find(c => c.material === mat).geometry;
  const yard = (x, y) => fbm(x / 210 + .5, y / 210 + .5, 11, 460, 2) > .47;
  { const s = arch(.75, 1.05), g = new THREE.ExtrudeGeometry(new THREE.Shape(s.parameters.shapes.getPoints(5)), { depth: .16, bevelEnabled: true, bevelSize: .03, bevelThickness: .03, bevelSegments: 1 }); scatter(one(new Kit(.8).add(M.dark, g, [0, 0, -.08]).add(M.dark, box(1, .16, .4), [0, .05, 0]), M.dark), M.dark, 230, 1.2, (x, y) => yard(x, y) && [-.03, (rnd() - .5) * .3, Math.PI / 4 + (rnd() - .5) * .5 + (rnd() > .5 ? Math.PI / 2 : 0), (rnd() - .5) * .3, .8 + rnd() * .35], true); }
  { const g = new Kit(1).add(M.black, box(.07, 1.3, .07), [0, .6, 0]).add(M.black, box(.6, .07, .07), [0, .9, 0]); scatter(one(g, M.black), M.black, 90, 1, (x, y) => yard(x, y) && [0, (rnd() - .5) * .3, rnd() * 3, (rnd() - .5) * .4, .9], true); }
  { const g = new Kit(1).add(M.bone, ball(.12, 8, 6), [0, .09, 0], [0, 0, 0], [1.2, .9, .9]).add(M.bone, box(.1, .05, .12), [.12, .03, 0]).add(M.bone, cyl(.022, .022, .5, 5), [.1, .03, .3], [Math.PI / 2, 0, .8]).add(M.bone, cyl(.022, .022, .42, 5), [-.2, .03, .2], [Math.PI / 2, 0, -.5]); for (let i = 0; i < 4; i++) g.add(M.bone, new THREE.TorusGeometry(.14, .014, 4, 7, 2.4), [-.3 - i * .08, .02, -.1], [0, 1.57, 0]); scatter(one(g, M.bone), M.bone, 260, .6, () => [.01, 0, rnd() * TAU, 0, .8 + rnd() * .5]); }
  { const P = []; for (let i = 0; i < 9; i++) { const a = rnd() * TAU, q = rnd() * .22, x = Math.cos(a) * q, z = Math.sin(a) * q, h = .25 + rnd() * .4, lx = (rnd() - .5) * .4, lz = (rnd() - .5) * .4, w = .025; P.push(x - w, 0, z, x + w, 0, z + w, x + lx, h, z + lz); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); scatter(g, new THREE.MeshStandardMaterial({ color: 0x4a4a34, roughness: 1, side: 2 }), 5200, .3, (x, y) => fbm(x / 210 + .5, y / 210 + .5, 16, 470, 3) > .42 && [0, 0, rnd() * TAU, 0, .7 + rnd() * .9]); }
  for (const [px, py, r] of PLAZAS) for (let i = 0; i < 4; i++) { const a = i * TAU / 4 + Math.PI / 4, x = px + Math.cos(a) * r, y = py + Math.sin(a) * r; if (!free(x, y, .5)) continue; const g = new Kit(1).add(M.black, cyl(.05, .07, 1.3, 6), [0, .6, 0]).add(M.black, cyl(.36, .2, .3, 9), [0, 1.35, 0]).add(M.ember, ball(.27, 9, 6), [0, 1.5, 0], [0, 0, 0], [1, .45, 1]); for (let j = 0; j < 3; j++) g.add(M.black, box(.5, .05, .05), [Math.cos(j * 2.1) * .2, .1, Math.sin(j * 2.1) * .2], [0, -j * 2.1, .4]); const b = g.build(); b.position.set(x, 0, y); scene.add(b); emit.push({ x, y: 2, z: y, c: 0xff7a30, i: 26, f: rnd() * 9, fire: 1 }); }

  // Drifting mist
  const mist = Array.from({ length: 16 }, (_, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(17, 17).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: mistTex, transparent: true, opacity: .11, depthWrite: false, color: 0x8496ac })); m.position.set(rr(-25, 25), .7 + i * .05, rr(-25, 25)); m.rotation.y = i; m.renderOrder = 4; scene.add(dry(m)); return m; });

  const glow = new Particles(12000, true), dust = new Particles(12000, false); scene.add(glow.mesh, dry(dust.mesh));
  // Ash and embers drifting through the whole scene, moved entirely by the graphics card
  const ash = (() => { const n = 1500, g = new THREE.BufferGeometry(), p = new Float32Array(n * 3).map(() => Math.random()); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { t: time, c: { value: new THREE.Vector2() }, k: { value: 1 }, map: { value: glowTex } }, vertexShader: 'uniform float t,k;uniform vec2 c;varying vec4 q;void main(){vec3 r=position;float e=step(.86,fract(r.x*37.3+r.z*11.7));vec3 p=vec3(r.x*56.+t*(.5+r.y*.5)+sin(t*.7+r.z*40.)*.5,mod(r.y*9.+t*mix(-.35,.5,e)*(.6+r.z),9.),r.z*56.+t*.35+cos(t*.6+r.x*40.)*.5);p.xz=mod(p.xz-c+28.,56.)-28.+c;q=mix(vec4(.4,.45,.52,.3),vec4(1.9,.6,.15,.55+.4*sin(t*5.+r.x*99.)),e);q.a*=smoothstep(0.,1.,p.y)*smoothstep(9.,6.,p.y);gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);gl_PointSize=k*mix(2.6,3.6,e)*(.6+r.y);}', fragmentShader: 'uniform sampler2D map;varying vec4 q;void main(){gl_FragColor=vec4(q.rgb,q.a*texture2D(map,gl_PointCoord).a);\n#include <colorspace_fragment>\n}' }), o = dry(new THREE.Points(g, m)); o.frustumCulled = false; o.renderOrder = 6; scene.add(o); return m; })();
  // Blood on the ground stays for the whole match
  const stains = bloodTex.map((tex, k) => { const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x5a0508, map: tex, transparent: true, roughness: .28, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }), 260); m.count = 0; m.n = 0; m.frustumCulled = false; m.renderOrder = 1; m.receiveShadow = true; scene.add(dry(m)); return m; });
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
  const ringGeo = new THREE.RingGeometry(.86, 1, 40).rotateX(-Math.PI / 2), discGeo = new THREE.CircleGeometry(1, 36).rotateX(-Math.PI / 2), flat = (geo, col, op) => { const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: op, depthWrite: false })); m.position.y = .13; m.renderOrder = 3; m.layers.set(2); return m; };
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
  // Puddles burst at once; geysers and bombs show where they will land first.
  const mkField = s => { const g = mkPuddle(s.team); g.R = { puddle: Sim.PUDDLE_R, geyser: Sim.GEYSER_R, bomb: Sim.BOMB_R }[s.f]; g.children[2].scale.setScalar(1); if (s.f === 'geyser') { g.col = new THREE.Mesh(tall, vA[s.team]); g.col.renderOrder = 5; g.add(g.col); } if (s.f === 'bomb') { g.ball = new THREE.Mesh(new THREE.SphereGeometry(.5, 22, 16), new THREE.MeshStandardMaterial({ color: 0x2a6f86, roughness: .1, metalness: .2, emissive: LIGHT[s.team], emissiveIntensity: .5, transparent: true, opacity: .85 })); g.ball.castShadow = true; g.add(g.ball); } return g; };
  function moveField(o, s, t) {
    const k = Math.min(1, s.t / s.d), after = Math.max(0, s.t - s.d), [a, b, r] = o.children, R = o.R, on = after > 0; r.scale.setScalar(R);
    if (s.f === 'puddle') { const q = R * Math.min(1, .15 + after / .14); a.scale.setScalar(q); b.scale.setScalar(q * .6); const f = Math.max(0, 1 - after / .5); a.material.opacity = .6 * f; b.material.opacity = Math.random() * .8 * f; r.material.opacity = f; if (f) for (let i = 0; i < 4; i++) { const q = Math.random() * TAU, d = Math.sqrt(Math.random()) * R; glow.add(s.x + Math.cos(q) * d, .1, s.y + Math.sin(q) * d, 0, rr(2, 6), 0, LIGHT[s.team], rr(4, 10), .25); } }
    else { const f = on ? Math.max(0, 1 - after / .7) : 1; a.scale.setScalar(R * k); b.scale.setScalar(R * k * .6); a.material.opacity = .35 * f; b.material.opacity = .25 * f; r.material.opacity = f; }
    if (o.col) { o.col.visible = on; o.col.rotation.y = -t * 7; o.col.scale.set(1, Math.max(.01, Math.sin(Math.min(1, after / .8) * Math.PI) * 1.5), 1); }
    if (o.ball) { o.ball.visible = !on; o.ball.position.set((s.x0 - s.x) * (1 - k), 1.6 * (1 - k) + .3 + Math.sin(k * Math.PI) * (1.5 + 5.5 * (s.d - .4)), (s.y0 - s.y) * (1 - k)); const w = 1 + Math.sin(t * 20) * .08; o.ball.scale.set(w, 2 - w, w); }
  }
  // Sea creatures
  const mkPet = p => {
    const g = new THREE.Group(), body = new THREE.Group(); body.scale.setScalar(1.3); const a = spawn(defOf('levi'), p.team, body), d = flat(discGeo, 0x02070a, .9), f = flat(ringGeo, TEAM[p.team], .9); g.add(body, d, f); d.scale.setScalar(1.9); f.scale.setScalar(1.98); Object.assign(g, { J: a.J, U: a.U, body, born: 0, bite: 9, light: [LIGHT[p.team], 5] }); return g;
  };
  function movePet(o, p, t, dt, own) {
    const dx = p.x - o.position.x, dz = p.y - o.position.z, d = Math.hypot(dx, dz); if (d > 3 && o.born > .05) o.born = .12; o.born += dt; o.bite += dt; o.position.set(p.x, 0, p.y);
    const go = d > .004 && d < 3; if (go || o.a === undefined && own) { const a = go ? Math.atan2(-dz, dx) : -own.face; o.a = (o.a ?? a) + Math.atan2(Math.sin(a - (o.a ?? a)), Math.cos(a - (o.a ?? a))) * Math.min(1, dt * 7); } const rise = Math.min(1, o.born / .35), e = 1 - (1 - rise) ** 3, b = Math.max(0, 1 - o.bite / .4), snap = Math.sin(b * Math.PI);
    o.rotation.y = o.a || 0; o.body.position.y = -.85 + (e - 1) * 6; const A = [.3, .2, .1, 0, -.04, -.08, -.13, -.18, -.26, -.32, -.34]; for (let i = 0; i < 11; i++) { o.J['b' + i].rotation.z = A[i] + Math.sin(t * 2.2 - i * .55) * .055 - snap * .1; o.J['b' + i].rotation.x = Math.sin(t * 1.7 - i * .6) * .07; } o.J.head.rotation.z = .55 + Math.sin(t * 2.2) * .08 + snap * .5; o.J.jaw.rotation.z = -.22 - Math.sin(t * 1.3) * .08 - snap * .5; o.U.uFlash.value = p.hp < .3 ? .06 + Math.sin(t * 12) * .06 : 0; if (Math.random() < dt * 14) { const a = Math.random() * TAU; dust.add(p.x + Math.cos(a), .15, p.y + Math.sin(a), Math.cos(a), rr(1, 3), Math.sin(a), 0x37525c, rr(5, 12), .5, 7, .7); }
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
    setQuality(q) { quality = q; uPom.value = q; scene.environment = q ? sky : null; { const a = [2, 8, 16][q]; for (const s of Object.values(S)) for (const t of Object.values(s)) if (t.anisotropy !== a) { t.anisotropy = a; t.needsUpdate = true; } } pool.forEach((p, i) => { p.visible = i < [3, 5, 7][q]; }); gl.shadowMap.enabled = q > 0; moon.castShadow = q > 0; const n = q > 1 ? 4096 : 2048; if (moon.shadow.mapSize.x !== n) { moon.shadow.mapSize.set(n, n); moon.shadow.map?.dispose(); moon.shadow.map = null; } api.resize(W, H); },
    setScale(k) { scale = k; api.resize(W, H); },
    resize(w, h) { W = w; H = h; const d = globalThis.devicePixelRatio || 1; gl.setPixelRatio((quality > 1 ? Math.min(d, 2) : quality ? Math.min(d, 1.5) : Math.min(d, 1) * .85) * scale); gl.setSize(w, h, false); post.setup(quality, canvas.width, canvas.height); mirror.rt?.dispose(); mirror.rt = quality > 1 ? new THREE.WebGLRenderTarget(Math.max(2, canvas.width >> 1), Math.max(2, canvas.height >> 1), { type: THREE.HalfFloatType }) : null; if (!mirror.rt) { mirror.uRef.value = 0; mirror.tRef.value = mirror.none; } },
    reset(roster) {
      for (const p of people) { scene.remove(p.root); for (const m of p.husk?.meshes || []) scene.remove(m); } for (const g of gibs) scene.remove(g.m); for (const [, o] of live) kill(o); for (const f of fx) scene.remove(f.o); live.clear(); gibs = []; fx = []; for (const m of stains) { m.count = m.n = 0; }
      people = roster.map(r => { const p = person(r.cls, r.team); p.side = r.team; const base = flat(ringGeo, TEAM[r.team], .95), pad = flat(discGeo, TEAM[r.team], .3); base.scale.setScalar(.82); pad.scale.setScalar(.8); pad.position.y = .12; p.root.add(base, pad); p.base = base; p.mark = flat(new THREE.RingGeometry(.9, 1.02, 5, 1, 0, TAU * .8).rotateX(-Math.PI / 2), 0xffffff, .9); p.mark.visible = false; p.root.add(p.mark); if (r.cls === 'sea') { p.ring = new THREE.Group(); const a = new THREE.Mesh(new THREE.CylinderGeometry(Sim.STORM_R, Sim.STORM_R - .6, 2.1, 44, 1, true), vC[r.team]), b = new THREE.Mesh(new THREE.CylinderGeometry(Sim.STORM_R - .5, Sim.STORM_R - 1.4, 1.3, 40, 1, true), vD[r.team]); a.position.y = 1.05; b.position.y = .65; a.renderOrder = b.renderOrder = 5; p.ring.add(b, a); p.root.add(p.ring); } if (p.glow) { const s = sprite(p.glow[0], .8, .3); s.position.set(p.glow[1], p.glow[2], 0); p.weapon.add(s); } p.x = undefined; scene.add(p.root); return p; });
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
      else if (e[0] === 'burst') { const [, k, x, y] = e, hard = k !== 'puddle', R = { puddle: Sim.PUDDLE_R, geyser: Sim.GEYSER_R, bomb: Sim.BOMB_R }[k]; ringFx(x, y, R, 0xbfe4f0, .4); flash(x, 1.2, y, 0xa8dcff, hard ? 4 : 2.5, .25, 20); if (hard) for (let i = 0; i < 60; i++) { const a = Math.random() * TAU, f = rr(.5, k === 'bomb' ? 7 : 3); dust.add(x, .3, y, Math.cos(a) * f, rr(3, k === 'bomb' ? 8 : 15), Math.sin(a) * f, 0x6f949e, rr(5, 14), 1.2, 14, .85); } }
      else if (e[0] === 'bite') { const o = live.get('m' + e[1]); if (o) o.bite = 0; }
      else if (e[0] === 'pet' || e[0] === 'petdead') { const big = 1, n = big ? 60 : 12, dead = e[0] === 'petdead'; ringFx(e[1], e[2], big ? 2.6 : .8, 0xa8c4cc, .45); for (let i = 0; i < n; i++) { const a = Math.random() * TAU, f = rr(1, big ? 6 : 2.5); dust.add(e[1], rr(.2, dead && big ? 3 : .5), e[2], Math.cos(a) * f, rr(1, big ? 8 : 3), Math.sin(a) * f, dead && i % 2 ? 0x5c0407 : 0x4f6e78, rr(4, big ? 15 : 8), 1.4, 13, .8, dead && i % 2 ? 1 : 0); } if (dead && big) stain(e[1], e[2], 3); }
      else if (e[0] === 'puff') for (let i = 0; i < 12; i++) dust.add(e[1], 1.1, e[2], rr(-2, 2), rr(0, 2.4), rr(-2, 2), 0x3a3632, rr(10, 28), .55, 2, .7);
      else if (e[0] === 'cast' && u(e[1])) { const p = u(e[1]), id = Sim.CLASSES[lastRoster[e[1]].cls].skills[e[2]].id; if (id === 'slice') { const m = new THREE.Mesh(new THREE.RingGeometry(1, 2.75, 30, 1, -.95, 1.9).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xe8dcc8, transparent: true, opacity: 0, side: 2, depthWrite: false, blending: THREE.AdditiveBlending })); m.position.set(p[0], 1.25, p[1]); m.rotation.y = -p[3]; m.renderOrder = 5; scene.add(m); fx.push({ o: m, t: 0, d: .95, up(k) { m.material.opacity = k < .45 ? 0 : (1 - k) * 1.1; } }); } else if (id !== 'tele' && id !== 'whirl' && id !== 'vault') flash(p[0] + Math.cos(p[3]) * .7, 1.7, p[1] + Math.sin(p[3]) * .7, LIGHT[lastRoster[e[1]].team], 1.8, .25, 10); }
    },
    render(v) {
      const { t, dt } = v, z = v.zoom * PX; time.value = t; uR.value = v.R;
      const [gx, gy] = uniso(v.cx, v.cy); _v.set(gx, 0, gy); cam.position.copy(_v).addScaledVector(CAM, 110); cam.lookAt(_v); Object.assign(cam, { left: -W / 2 / z, right: W / 2 / z, top: H / 2 / z, bottom: -H / 2 / z }); cam.updateProjectionMatrix(); glow.mat.uniforms.k.value = dust.mat.uniforms.k.value = ash.uniforms.k.value = v.zoom * gl.getPixelRatio(); ash.uniforms.c.value.set(gx, gy); cam.updateMatrixWorld(); uMoon.value.set(-22, 46, 14).normalize().transformDirection(cam.matrixWorldInverse);
      const sx = Math.round(gx * 4) / 4, sy = Math.round(gy * 4) / 4; moon.target.position.set(sx, 0, sy); moon.position.set(sx - 22, 46, sy + 14);
      const near = (x, y, m = 26) => Math.abs((x - gx) - (y - gy)) * TW < W / v.zoom / 2 + m * 20 && Math.abs((x - gx) + (y - gy)) * TH < H / v.zoom / 2 + m * 16, lights = [];
      // Buildings turn ghostly only while you yourself are behind them
      for (const q of solids) { const { o, g } = q; g.visible = near(o.x, o.y, 30); const goal = v.behind === o ? .3 : 1; if (Math.abs(q.fade - goal) > .01) q.fade += (goal - q.fade) * Math.min(1, dt * 12); else q.fade = goal; const ghost = q.fade < .99; if (ghost || q.ghost) g.traverse(m => { if (!m.isMesh) return; m.userData.m ??= m.material; if (!ghost) { m.material = m.userData.m; return; } let c = fadeMats.get(m.userData.m); if (!c) { c = m.userData.m.clone(); c.transparent = true; fadeMats.set(m.userData.m, c); } c.opacity = q.fade; m.material = c; }); q.ghost = ghost; }
      for (const e of emit) if (near(e.x, e.z, 14)) { const f = .82 + Math.sin(t * 9 + e.f) * .09 + Math.sin(t * 23 + e.f * 3) * .09; lights.push([e.x, e.y, e.z, e.c, e.i * f, 0]); if (e.fire && Math.random() < dt * 26) glow.add(e.x + rr(-.15, .15), e.y - .4, e.z + rr(-.15, .15), rr(-.2, .2), rr(1, 2.2), rr(-.2, .2), Math.random() < .5 ? 0xff6a20 : 0xff9a3a, rr(9, 22), rr(.3, .7), 0, .7); }

      people.forEach((p, i) => {
        const u = v.units[i]; if (!u) { p.root.visible = false; return; } const on = p.root.visible = !!(u.fl & F.ALIVE) && near(u.x, u.y, 8); const sp = p.x === undefined ? 0 : Math.hypot(u.x - p.x, u.y - p.y), x0 = p.x, y0 = p.y; p.x = u.x; p.y = u.y; p.jumping = Math.max(0, (p.jumping || 0) - dt); if (u.fl & F.ALIVE && !(u.fl & (F.VAULT | F.SPIN)) && sp > (p.jumping ? Math.max(.7, dt * 24) : Math.max(3, dt * 45))) { p.jumping = 0; if (near(x0, y0, 6) || on) blink(p, x0, y0, u.x, u.y); }
        if (p.husk?.t !== undefined) { const h = p.husk; h.t += dt; h.U.uGone.value = Math.min(1, h.t / .32); h.U.uFlash.value = .5 * (1 - h.t / .32); if (h.t > .32) { h.t = undefined; for (const m of h.meshes) m.visible = false; } }
        p.move = clamp((p.move || 0) + (sp > dt * 2 && sp < Math.max(1.5, dt * 30) ? dt * 9 : -dt * 9)); if (!on) return;
        const spin = !!(u.fl & F.SPIN), mill = lastRoster[i].cls === 'mill'; p.root.position.set(u.x, u.fl & F.WET ? -.45 : 0, u.y); let a = -u.face; if (p.ang === undefined) p.ang = a; if (!spin) p.ang += Math.atan2(Math.sin(a - p.ang), Math.cos(a - p.ang)) * Math.min(1, dt * 26); if (spin) p.ang = (p.ang + dt * TAU / Sim.SPIN_EVERY) % TAU; p.body.rotation.y = p.ang; p.tp = (p.tp ?? 9) + dt; const tk = Math.max(0, 1 - p.tp / .2), sq = tk * tk; p.body.scale.set(SIZE * (1 - sq * .55), SIZE * (1 + sq * .5), SIZE * (1 - sq * .55)); p.U.uGone.value = tk * .75; p.U.uFlash.value = sq * .9; const stun = !!(u.fl & F.STUN);
        pose(p, { t, dt, cheap: !quality, move: p.move > .3, swing: v.swing(i), cast: v.cast(i), tele: v.tele(i), spin, vault: u.fl & F.VAULT ? Math.max(.01, u.vt) : 0, stun: stun && p.move < .3 }); { const rec = !!(u.fl & F.REC); if (rec && !p.rec) p.flinch = 1; p.rec = rec; p.flinch = Math.max(0, (p.flinch || 0) - dt * 5); if (p.flinch && !spin) { const k = Math.sin(p.flinch * Math.PI); p.torso.rotation.z += k * .22; p.torso.rotation.y += k * .2; p.head.rotation.z += k * .3; } p.U.uFlash.value = Math.max(p.U.uFlash.value, p.flinch * .22); }
        p.base.material.color.set(i === v.me ? 0xf4ead2 : TEAM[lastRoster[i].team]); p.mark.visible = i === v.lock || i === v.hover; if (p.mark.visible) { p.mark.scale.setScalar(i === v.lock ? 1.15 : .95); p.mark.rotation.y = i === v.lock ? t * 3 : 0; p.mark.material.color.set(i === v.lock ? 0xff3b30 : 0xffffff); }
        if (p.ring) { const s = u.fl & F.STORM; p.ring.visible = !!s; if (s) { p.ring.rotation.y = -t * 1.6; const low = u.st < 4 ? .55 + .45 * Math.sin(t * 14) : 1; p.ring.scale.set(1, low, 1); lights.push([u.x, 1.5, u.y, LIGHT[p.side], 7, 1]); for (let k = 0; k < 3; k++) { const q = Math.random() * TAU; glow.add(u.x + Math.cos(q) * (Sim.STORM_R - .5), rr(.1, 1.9), u.y + Math.sin(q) * (Sim.STORM_R - .5), -Math.sin(q) * 7, rr(-.5, 1.5), Math.cos(q) * 7, LIGHT[p.side], rr(3, 9), .35, 3, .7); } } }
        if (spin) { const q = -p.ang; for (let k = 0; k < 3; k++) { const b = q + k * 2.1; dust.add(u.x + Math.cos(b) * 1.6, .15, u.y + Math.sin(b) * 1.6, Math.cos(b) * 2, rr(.4, 1.6), Math.sin(b) * 2, 0x2c2621, rr(14, 34), .5, 1, .55); } if (!p.trail) { p.trail = new THREE.Mesh(new THREE.RingGeometry(1.2, 2.5, 40, 1, 0, 4.4).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xcfd6e0, transparent: true, opacity: .22, side: 2, depthWrite: false, blending: THREE.AdditiveBlending })); p.trail.renderOrder = 5; p.root.add(p.trail); } p.trail.position.y = 1.5; p.trail.rotation.y = p.ang; } if (p.trail) p.trail.visible = spin;
        if (u.fl & F.SWIRL) for (let k = 0; k < 3; k++) { const q = t * 9 + k * TAU / 3, h = 3.1 + k * .16; glow.add(u.x + Math.cos(q) * .62, h, u.y + Math.sin(q) * .62, 0, .1, 0, 0x7dffe0, 9, .22, 0, 1); }
        if (stun) for (let k = 0; k < 2; k++) glow.add(u.x + rr(-.5, .5), rr(.2, 2.3), u.y + rr(-.5, .5), rr(-1, 1), rr(0, 2), rr(-1, 1), 0xa8ecff, rr(3, 8), .2);
        if (u.hp < u.max * .35 && Math.random() < dt * 5) dust.add(u.x, 1.2, u.y, rr(-.4, .4), 0, rr(-.4, .4), 0x6a060a, rr(4, 8), 2, 12, 1, 1);
        if (p.glow) lights.push([u.x + Math.cos(u.face) * .9, 2.5, u.y + Math.sin(u.face) * .9, p.glow[0], 2.2, 0]);
      });
      const f = v.focus; own.visible = !!f; if (f) own.position.set(f.x + 2.2, 6.4, f.y + 1.2);

      sync(v.shots, 's', s => make[s.k](s)); sync(v.lamps, 'l', s => mkLamp(s.team)); sync(v.puddles, 'p', s => mkField(s)); sync(v.pets, 'm', mkPet);
      for (const [id, o] of live) {
        const s = o.data; if (s.k === 'wave') { const n = Math.min(100, Math.ceil(s.rr * 1.1 / .85) + 1); let k = 0; for (let i = 0; i < n; i++) { const a = s.a - .55 + 1.1 * i / Math.max(1, n - 1), x = s.x + Math.cos(a) * s.rr, y = s.y + Math.sin(a) * s.rr; if (!near(x, y, 4) || Sim.blocked(s.x, s.y, x, y)) continue; _m.compose(_v.set(x, .75 + Math.sin(i * 2.4 + t * 16) * .22, y), _q.setFromEuler(_e.set(t * 13 + i, -a, 0, 'YXZ')), _s.setScalar(.95 + (i * 7 % 5) * .13)); o.inst.setMatrixAt(k++, _m); if (Math.random() < .12) dust.add(x, .3, y, 0, rr(.3, 1), 0, 0x6d6455, rr(8, 22), .5, 0, .45); } _e.order = 'XYZ'; o.inst.count = k; o.inst.instanceMatrix.needsUpdate = true; continue; }
        if (id[0] === 'm') { o.visible = near(s.x, s.y, 9); movePet(o, s, t, dt, v.units[s.by]); { const L = v.lock === s.id + 8, on = L || v.hover === s.id + 8; if (on && !o.mark) { o.mark = flat(new THREE.RingGeometry(.9, 1.02, 5, 1, 0, TAU * .8).rotateX(-Math.PI / 2), 0xffffff, .9); o.add(o.mark); } if (o.mark) { o.mark.visible = on; o.mark.scale.setScalar(2.1); o.mark.rotation.y = L ? t * 3 : 0; o.mark.material.color.set(L ? 0xff3b30 : 0xffffff); } } if (o.visible && o.light) lights.push([s.x, 2.4, s.y, o.light[0], o.light[1], 1]); continue; }
        o.visible = near(s.x, s.y, 6); if (!o.visible) continue; o.position.set(s.x, 0, s.y);
        if (s.k === 'spout') { o.rotation.y = -t * 5; for (let k = 0; k < 2; k++) { const a = Math.random() * TAU, q = rr(.4, 1.2); glow.add(s.x + Math.cos(a) * q, .15, s.y + Math.sin(a) * q, -Math.sin(a) * 3, rr(1, 5), Math.cos(a) * 3, LIGHT[s.team], rr(3, 9), .4, 6, .7); } }
        else if (s.k) { o.rotation.y = -s.a; if (o.spin) { o.spin.rotation.z = -t * 7; dust.add(s.x + rr(-.2, .2), rr(.7, 1.3), s.y + rr(-.2, .2), 0, rr(.2, .8), 0, 0x1a0a0a, rr(16, 34), .7, 0, .6); if (Math.random() < .5) glow.add(s.x, 1, s.y, rr(-1, 1), rr(0, 2), rr(-1, 1), LIGHT[s.team], rr(3, 7), .4); } }
        else if (id[0] === 'p') moveField(o, s, t);
        else if (id[0] === 'l') { o.glow.material.opacity = .65 + Math.sin(t * 13 + s.id) * .12 + Math.random() * .1; o.flag.rotation.y = -.8 + Math.sin(t * 3 + s.id) * .3; }
        if (o.light) lights.push([s.x, 1.5, s.y, o.light[0], o.light[1], 1]);
      }
      fx = fx.filter(q => { q.t += dt; const k = q.t / q.d; if (k >= 1) { scene.remove(q.o); return false; } q.up(k); if (q.light) lights.push([q.o.position.x, 1.8, q.o.position.z, q.light[0], q.light[1] * (1 - k), 2]); return true; });
      for (const g of gibs) if (!g.still) { g.vy -= 15 * dt; const p = g.m.position; p.x += g.vx * dt; p.y += g.vy * dt; p.z += g.vz * dt; g.m.rotation.x += g.r[0] * dt; g.m.rotation.y += g.r[1] * dt; g.m.rotation.z += g.r[2] * dt; if (Math.random() < dt * 26) dust.add(p.x, p.y, p.z, rr(-.5, .5), 0, rr(-.5, .5), 0x62050a, rr(4, 8), 2, 12, 1, 1); if (p.y < .17) { p.y = .17; if (Math.abs(g.vy) > 3) { stain(p.x, p.z, rr(.5, 1.1)); g.vy *= -.32; g.vx *= .5; g.vz *= .5; } else g.still = true; } }
      // Only a fixed handful of real lights: give them to whatever is closest and brightest
      lights.sort((a, b) => (b[5] - a[5]) * 60 + Math.hypot(a[0] - gx, a[2] - gy) - Math.hypot(b[0] - gx, b[2] - gy)); pool.forEach((p, i) => { const l = lights[i]; p.intensity = l ? l[4] * 1.5 : 0; if (l) { p.position.set(l[0], l[1], l[2]); p.color.set(l[3]); } });
      mist.forEach((m, i) => { m.position.x += dt * (.35 + i * .03); m.position.z += dt * .2; for (const [k, c] of [['x', gx], ['z', gy]]) { if (m.position[k] - c > 27) m.position[k] -= 54; if (m.position[k] - c < -27) m.position[k] += 54; } m.rotation.y += dt * .02; });
      glow.step(dt, () => {}); dust.step(dt, splat); prepare(); post.draw(scene); gl.shadowMap.autoUpdate = true;
    },
    // Pictures of every fighter for the menu and the crew list, taken once with a throwaway renderer
    portraits() {
      const c = document.createElement('canvas'), g = new THREE.WebGLRenderer({ canvas: c, antialias: true, alpha: true, preserveDrawingBuffer: true }), out = {}; g.toneMapping = THREE.ACESFilmicToneMapping; g.toneMappingExposure = 1.5; g.setPixelRatio(1);
      const s = new THREE.Scene(), a = new THREE.DirectionalLight(0xffc89a, 3.4), b = new THREE.DirectionalLight(0x7fa4e0, 4), k = new THREE.OrthographicCamera(); a.position.set(3, 3, 3); b.position.set(-3, 3, -2); s.add(a, b, new THREE.HemisphereLight(0x8090a8, 0x302420, 1.3));
      for (const cls of Sim.CLASS_IDS) for (const team of [0, 1]) { const p = person(cls, team); pose(p, { t: 1, move: false, calm: true, swing: 0, spin: false, vault: 0, stun: false }); p.root.rotation.y = -.55; s.add(p.root); for (const bust of [0, 1]) { if (!bust && team) continue; const w = bust ? 192 : 260, h = bust ? 156 : 345, hh = bust ? .5 : 1.78, y = bust ? 2.42 : 1.66; g.setSize(w, h, false); Object.assign(k, { left: -hh * w / h, right: hh * w / h, top: hh, bottom: -hh, near: .1, far: 30 }); k.position.set(9, y + 1.2, 1.5); k.lookAt(0, y, 0); k.updateProjectionMatrix(); g.render(s, k); const o = document.createElement('canvas'); o.width = w; o.height = h; o.getContext('2d').drawImage(c, 0, 0); out[cls + team + (bust ? 'b' : '')] = o; } s.remove(p.root); }
      g.dispose(); g.forceContextLoss(); return out;
    },
  };
  return api;
}
