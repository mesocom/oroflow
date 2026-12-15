// oroflow 3D viewer: terrain, CM1 cloud or wind-speed volume, vertical-motion layer and particle trails.
// Data: data/<case>/ from post/export3d.py.  Units km: x east, y up (MSL), z = -north.
// Query: ?case=<id>  and, for video capture, &render=1&view=<id>&t0=&t1=&mpf=&w=&h=&orbit=&port=
import * as THREE from './vendor/three.module.js';
import { OrbitControls } from './vendor/OrbitControls.js';

{
const Q = new URLSearchParams(location.search);
const RENDER = Q.has('render');
const MOBILE = !RENDER && (matchMedia('(pointer: coarse)').matches || innerWidth < 700);
const $ = (id) => document.getElementById(id);
const say = (t) => { const s = $('status'); if (s) s.textContent = t; };
let BASE = 'data/';

async function bytes(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  let buf;
  if (url.endsWith('.json')) {
    const bin = atob((await r.json()).data);
    buf = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  } else buf = new Uint8Array(await r.arrayBuffer());
  if (buf[0] !== 0x1f || buf[1] !== 0x8b) return buf;
  const ds = new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(ds).arrayBuffer());
}

function sunDir(date, lat0, lon0) {
  const rad = Math.PI / 180;
  const n = date.getTime() / 86400000 + 2440587.5 - 2451545.0;
  const L = (280.46 + 0.9856474 * n) % 360;
  const g = ((357.528 + 0.9856003 * n) % 360) * rad;
  const lam = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * rad;
  const eps = (23.439 - 0.0000004 * n) * rad;
  const dec = Math.asin(Math.sin(eps) * Math.sin(lam));
  const ra = Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam));
  const gmst = (18.697374558 + 24.06570982441908 * n) % 24;
  const ha = (gmst * 15 + lon0) * rad - ra;
  const lat = lat0 * rad;
  const el = Math.asin(Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(ha));
  const az = Math.atan2(-Math.sin(ha), Math.tan(dec) * Math.cos(lat) - Math.sin(lat) * Math.cos(ha));
  return { el: el / rad, v: new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)) };
}

const VOL_VS = `
  uniform vec3 camObj;
  out vec3 vOrigin;
  out vec3 vDir;
  void main() {
    vOrigin = camObj;
    vDir = position - camObj;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }`;

// mode 0: cloud (scattering, sun light-march); mode 1: glowing wind speed above a threshold.
const VOL_FS = `
  precision highp float;
  precision highp sampler3D;
  in vec3 vOrigin;
  in vec3 vDir;
  out vec4 outColor;
  uniform sampler3D volA;
  uniform sampler3D volB;
  uniform sampler2D ground;
  uniform float mixT;
  uniform vec3 scaleKm;
  uniform vec3 sunObj;
  uniform vec3 litColor;
  uniform vec3 shadeColor;
  uniform vec3 hazeColor;
  uniform float hazeKm;
  uniform float sigma;
  uniform float steps;
  uniform float maxKm;
  uniform int mode;
  uniform float thresh;

  vec2 hitBox(vec3 o, vec3 d) {
    vec3 inv = 1.0 / d;
    vec3 t0 = (vec3(-0.5) - o) * inv;
    vec3 t1 = (vec3(0.5) - o) * inv;
    vec3 tmin = min(t0, t1), tmax = max(t0, t1);
    return vec2(max(max(tmin.x, tmin.y), tmin.z), min(min(tmax.x, tmax.y), tmax.z));
  }
  vec3 tex(vec3 p) { return vec3(p.x + 0.5, 0.5 - p.z, p.y + 0.5); }
  float dens(vec3 p) { vec3 c = tex(p); return mix(texture(volA, c).r, texture(volB, c).r, mixT); }
  float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
  vec3 heat(float x) {
    x = clamp(x, 0.0, 1.0);
    vec3 a = vec3(0.98, 0.83, 0.25), b = vec3(0.95, 0.42, 0.10), c = vec3(0.62, 0.09, 0.22), d = vec3(1.0, 0.97, 0.85);
    return x < 0.33 ? mix(c, b, x / 0.33) : x < 0.75 ? mix(b, a, (x - 0.33) / 0.42) : mix(a, d, (x - 0.75) / 0.25);
  }

  void main() {
    vec3 d = normalize(vDir);
    vec2 b = hitBox(vOrigin, d);
    if (b.x > b.y) discard;
    b.x = max(b.x, 0.0);
    float kmPerT = length(d * scaleKm);
    b.y = min(b.y, b.x + maxKm / kmPerT);
    float dt = (b.y - b.x) / steps;
    float t = b.x + dt * hash(gl_FragCoord.xy);
    vec3 col = vec3(0.0);
    float alpha = 0.0;
    float tFirst = -1.0;
    for (float i = 0.0; i < 600.0; i += 1.0) {
      if (i >= steps || alpha > 0.97) break;
      vec3 p = vOrigin + d * t;
      vec3 c = tex(p);
      if (c.z < texture(ground, c.xy).r) break;
      float q = dens(p);
      if (mode == 0) {
        if (q > 0.03) {
          if (tFirst < 0.0) tFirst = t;
          float a = 1.0 - exp(-q * sigma * dt * kmPerT);
          float od = 0.0;
          vec3 lp = p;
          vec3 ls = sunObj * 0.01;
          for (int k = 0; k < 6; k++) { lp += ls; od += dens(lp); }
          float lit = exp(-od * sigma * length(ls * scaleKm) * 1.2);
          vec3 cc = mix(shadeColor, litColor, lit);
          col += (1.0 - alpha) * a * cc;
          alpha += (1.0 - alpha) * a;
        }
      } else if (q > thresh) {
        if (tFirst < 0.0) tFirst = t;
        float x = (q - thresh) / (1.0 - thresh);
        float a = 1.0 - exp(-(0.15 + 2.5 * x) * sigma * dt * kmPerT);
        col += (1.0 - alpha) * a * heat(x);
        alpha += (1.0 - alpha) * a;
      }
      t += dt;
    }
    if (alpha < 0.01) discard;
    vec3 c = col / max(alpha, 1e-3);
    float h = 1.0 - exp(-tFirst * kmPerT / hazeKm);
    outColor = vec4(mix(c, hazeColor, clamp(h, 0.0, 0.6)), alpha);
  }`;

const W_VS = `out vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const W_FS = `
  precision highp float;
  in vec2 vUv;
  out vec4 outColor;
  uniform sampler2D wA; uniform sampler2D wB; uniform float mixT;
  uniform vec3 upColor; uniform vec3 downColor;
  void main() {
    float w = (mix(texture(wA, vUv).r, texture(wB, vUv).r, mixT) * 255.0 - 128.0) / 127.0;
    float m = smoothstep(0.04, 0.4, abs(w));
    if (m < 0.01) discard;
    outColor = vec4(w > 0.0 ? upColor : downColor, m * 0.85);
  }`;

const TRAIL_VS = `
  attribute vec4 rgba;
  varying vec4 vC;
  void main() { vC = rgba; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const TRAIL_FS = `varying vec4 vC; void main() { if (vC.a < 0.01) discard; gl_FragColor = vC; }`;

const S = { m: null, frames: [], playing: false, exag: 1.5, wLevel: -1, needs: true, t: 0, speed: 2, trailsOn: true };
let renderer, scene, camera, controls, terrain, vol, wPlane, sun, amb, groundTex, trails, sky, T = null;
const labels = [];
const SKY = { haze: new THREE.Color('#c9d6e3'), lit: new THREE.Color('#ffffff'), shade: new THREE.Color('#8c94a8') };
const TRAIL_LEN = 10;          // frames of tail

async function loadTerrain(m) {
  const g = m.grid;
  const raw = await bytes(BASE + 'terrain.' + (m.ext || 'bin.gz'));
  const h = new Uint16Array(raw.buffer, raw.byteOffset, g.nx * g.ny);
  const pos = new Float32Array(g.nx * g.ny * 3);
  const uv = new Float32Array(g.nx * g.ny * 2);
  for (let j = 0; j < g.ny; j++) for (let i = 0; i < g.nx; i++) {
    const k = j * g.nx + i;
    pos[3 * k] = g.x0_km + i * g.dx_km; pos[3 * k + 1] = h[k] / 1000; pos[3 * k + 2] = -(g.y0_km + j * g.dx_km);
    uv[2 * k] = i / (g.nx - 1); uv[2 * k + 1] = j / (g.ny - 1);
  }
  const idx = new Uint32Array((g.nx - 1) * (g.ny - 1) * 6);
  let n = 0;
  for (let j = 0; j < g.ny - 1; j++) for (let i = 0; i < g.nx - 1; i++) {
    const a = j * g.nx + i, b = a + 1, c = a + g.nx, d = c + 1;
    idx[n++] = a; idx[n++] = b; idx[n++] = c; idx[n++] = b; idx[n++] = d; idx[n++] = c;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geo.setIndex(new THREE.BufferAttribute(idx, 1));
  geo.computeVertexNormals();
  const tex = await new THREE.TextureLoader().loadAsync(BASE + 'terrain.png');
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
  terrain = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: tex }));
  scene.add(terrain);
  const gb = new Uint8Array(g.nx * g.ny);
  const top = g.z0_km + (g.nz - 1) * g.dz_km;
  for (let k = 0; k < gb.length; k++) gb[k] = Math.max(0, Math.min(255, ((h[k] / 1000 - g.z0_km) / (top - g.z0_km)) * 255));
  groundTex = new THREE.DataTexture(gb, g.nx, g.ny, THREE.RedFormat, THREE.UnsignedByteType);
  groundTex.magFilter = groundTex.minFilter = THREE.LinearFilter;
  groundTex.needsUpdate = true;
}

function box(m) {
  const g = m.grid;
  const w = (g.nx - 1) * g.dx_km, d = (g.ny - 1) * g.dx_km, ht = (g.nz - 1) * g.dz_km;
  return { w, d, ht, cx: g.x0_km + w / 2, cz: -(g.y0_km + d / 2), cy: g.z0_km + ht / 2 };
}

function makeVolume(m) {
  const b = box(m);
  const empty = new THREE.Data3DTexture(new Uint8Array(1), 1, 1, 1);
  empty.format = THREE.RedFormat; empty.needsUpdate = true;
  const glow = m.volume !== 'qc';
  vol = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, vertexShader: VOL_VS, fragmentShader: VOL_FS,
    uniforms: {
      volA: { value: empty }, volB: { value: empty }, ground: { value: groundTex }, mixT: { value: 0 },
      camObj: { value: new THREE.Vector3() }, scaleKm: { value: new THREE.Vector3() },
      sunObj: { value: new THREE.Vector3(0, 1, 0) }, litColor: { value: SKY.lit }, shadeColor: { value: SKY.shade },
      hazeColor: { value: SKY.haze }, hazeKm: { value: 160 }, sigma: { value: glow ? 1.5 : 9.0 },
      steps: { value: RENDER ? 520 : MOBILE ? 110 : 200 }, maxKm: { value: 110 },
      mode: { value: glow ? 1 : 0 }, thresh: { value: glow ? (m.glow_from || 20) / m.vol_max : 0 },
    },
    transparent: true, depthWrite: false, depthTest: false, side: THREE.BackSide,
  }));
  vol.position.set(b.cx, b.cy, b.cz);
  vol.scale.set(b.w, b.ht, b.d);
  vol.renderOrder = 3;
  scene.add(vol);
  wPlane = new THREE.Mesh(new THREE.PlaneGeometry(b.w, b.d), new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, vertexShader: W_VS, fragmentShader: W_FS,
    uniforms: { wA: { value: null }, wB: { value: null }, mixT: { value: 0 },
      upColor: { value: new THREE.Color('#e0533f') }, downColor: { value: new THREE.Color('#3f7fd6') } },
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
  }));
  wPlane.rotation.x = -Math.PI / 2;
  wPlane.position.set(b.cx, 1.5, b.cz);
  wPlane.renderOrder = 1;
  wPlane.visible = false;
  scene.add(wPlane);
}

function frameTextures(buf, m) {
  const g = m.grid, nv = g.nx * g.ny * g.nz;
  const v = new THREE.Data3DTexture(buf.subarray(0, nv), g.nx, g.ny, g.nz);
  v.format = THREE.RedFormat; v.minFilter = v.magFilter = THREE.LinearFilter; v.unpackAlignment = 1; v.needsUpdate = true;
  const ws = m.w_levels_m.map((_, n) => {
    const s = new Int8Array(buf.buffer, buf.byteOffset + nv + n * g.nx * g.ny, g.nx * g.ny);
    const u8 = new Uint8Array(s.length);
    for (let k = 0; k < s.length; k++) u8[k] = s[k] + 128;
    const t = new THREE.DataTexture(u8, g.nx, g.ny, THREE.RedFormat, THREE.UnsignedByteType);
    t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true;
    return t;
  });
  return { vol: v, ws };
}

async function loadTrails(m) {
  if (!m.trails) return;
  const raw = await bytes(BASE + 'trails.' + (m.ext || 'bin.gz'));
  const n = m.trails.n, nf = m.trails.frames;
  const h = new Uint16Array(raw.buffer, raw.byteOffset, n * nf * 3);
  const f = new Float32Array(h.length);
  for (let i = 0; i < h.length; i++) f[i] = half(h[i]);
  T = { n, nf, f };
  const nv = n * TRAIL_LEN * 2;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(nv * 3), 3).setUsage(THREE.DynamicDrawUsage));
  geo.setAttribute('rgba', new THREE.BufferAttribute(new Float32Array(nv * 4), 4).setUsage(THREE.DynamicDrawUsage));
  trails = new THREE.LineSegments(geo, new THREE.ShaderMaterial({
    vertexShader: TRAIL_VS, fragmentShader: TRAIL_FS, transparent: true, depthWrite: false,
  }));
  trails.frustumCulled = false;
  trails.renderOrder = 2;
  scene.add(trails);
}

function half(h) {
  const s = (h & 0x8000) ? -1 : 1, e = (h >> 10) & 0x1f, f = h & 0x3ff;
  if (e === 0) return s * 6.103515625e-5 * (f / 1024);
  if (e === 31) return f ? NaN : s * Infinity;
  return s * Math.pow(2, e - 15) * (1 + f / 1024);
}

// Trail colour: cloud cases by vertical motion (rising warm, sinking blue), wind cases by speed.
function trailColor(dx, dy, dz, out) {
  if (S.m.volume === 'qc') {
    const w = dz * 1000 / 60;                     // m/s, frames 1 min apart
    const a = Math.max(-1, Math.min(1, w / 3));
    if (a > 0) out.set(1, 0.85 - 0.55 * a, 0.55 - 0.45 * a); else out.set(0.55 + 0.25 * a, 0.8 + 0.1 * a, 1);
  } else {
    const sp = Math.hypot(dx, dy) * 1000 / 60;
    const x = Math.max(0, Math.min(1, (sp - 5) / 30));
    out.set(0.75 + 0.25 * x, 0.85 - 0.45 * x * x, 1 - 0.85 * x);
  }
}

function updateTrails(pos) {
  if (!trails) return;
  const { n, nf, f } = T;
  const P = trails.geometry.attributes.position.array, C = trails.geometry.attributes.rgba.array;
  const fi = Math.floor(pos), fr = pos - fi;
  const col = new THREE.Color();
  const at = (p, k, o) => f[(p * nf + k) * 3 + o];
  let v = 0;
  const show = S.trailsOn && vol;
  for (let p = 0; p < n; p++) {
    // head position interpolated at the current time, then back along the stored path
    const pts = [];
    const k0 = Math.min(fi, nf - 1), k1 = Math.min(fi + 1, nf - 1);
    let hx = at(p, k0, 0), hy = at(p, k0, 1), hz = at(p, k0, 2);
    const nx_ = at(p, k1, 0);
    if (show && !Number.isNaN(hx)) {
      if (!Number.isNaN(nx_) && k1 !== k0) { hx += (nx_ - hx) * fr; hy += (at(p, k1, 1) - hy) * fr; hz += (at(p, k1, 2) - hz) * fr; }
      pts.push([hx, hy, hz]);
      for (let k = k0; k > k0 - TRAIL_LEN && k >= 0; k--) {
        const x = at(p, k, 0);
        if (Number.isNaN(x)) break;
        pts.push([x, at(p, k, 1), at(p, k, 2)]);
      }
    }
    for (let s = 0; s < TRAIL_LEN; s++) {
      const a = pts[s], b = pts[s + 1];
      for (let e = 0; e < 2; e++, v++) {
        if (!a || !b) { C[v * 4 + 3] = 0; continue; }
        const q = e === 0 ? a : b;
        P[v * 3] = q[0]; P[v * 3 + 1] = q[2] * S.exag; P[v * 3 + 2] = -q[1];
        trailColor(a[0] - b[0], a[1] - b[1], a[2] - b[2], col);
        const fade = 1 - (s + e) / TRAIL_LEN;
        C[v * 4] = col.r; C[v * 4 + 1] = col.g; C[v * 4 + 2] = col.b; C[v * 4 + 3] = 0.9 * fade * fade;
      }
    }
  }
  trails.geometry.attributes.position.needsUpdate = true;
  trails.geometry.attributes.rgba.needsUpdate = true;
}

function setExag(e) {
  S.exag = e;
  const m = S.m, b = box(m);
  terrain.scale.y = e;
  vol.scale.y = b.ht * e;
  vol.position.y = b.cy * e;
  if (S.wLevel >= 0) wPlane.position.y = (m.w_levels_m[S.wLevel] / 1000) * e;
  if ($('exag')) $('exag').value = String(e);
  placeLabels();
  S.needs = true;
}

function placeLabels() {
  const wrap = $('labels');
  labels.length = 0;
  if (wrap) wrap.textContent = '';
  terrain.updateMatrixWorld();
  for (const p of S.m.places) {
    let el = null;
    if (wrap) {
      el = document.createElement('div');
      el.className = 'lab' + (p.kind === 'peak' ? ' peak' : '');
      el.textContent = p.name;
      wrap.append(el);
    }
    const [x, y] = p.xy_km;
    const hit = new THREE.Raycaster(new THREE.Vector3(x, 80, -y), new THREE.Vector3(0, -1, 0)).intersectObject(terrain)[0];
    if (!hit) { if (el) el.remove(); continue; }
    labels.push({ el, name: p.name, peak: p.kind === 'peak', pos: new THREE.Vector3(x, hit.point.y + 0.12 * S.exag, -y) });
  }
}

function labelScreen(l, w, h) {
  const v = l.pos.clone().project(camera);
  const d = camera.position.distanceTo(l.pos);
  const vis = v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05 && d < 95 && !(w < 640 && l.peak && d > 40);
  return { vis, x: (v.x + 1) / 2 * w, y: (1 - v.y) / 2 * h };
}

function updateLabels() {
  const r = renderer.domElement.getBoundingClientRect();
  for (const l of labels) {
    if (!l.el) continue;
    const s = labelScreen(l, r.width, r.height);
    l.el.style.display = s.vis ? '' : 'none';
    if (s.vis) l.el.style.transform = `translate(${s.x}px, ${s.y}px) translate(-50%, -100%)`;
  }
}

function views() { return S.m.views; }

function setView(id) {
  const v = views().find((x) => x.id === id) || views()[0];
  setExag(v.exag);
  camera.fov = v.fov;
  camera.updateProjectionMatrix();
  camera.position.set(v.cam[0], v.cam[1] * v.exag, -v.cam[2]);
  controls.target.set(v.tgt[0], v.tgt[1] * v.exag, -v.tgt[2]);
  controls.update();
  for (const b of document.querySelectorAll('#views button')) b.setAttribute('aria-pressed', String(b.dataset.v === v.id));
  S.needs = true;
}

let fmt;
const clock = (mins) => new Date(Date.parse(S.m.start + 'Z') + mins * 60000);

function applyTime(minutes) {
  const fr = S.frames;
  if (!fr.length) return;
  S.t = minutes;
  let i = 0;
  while (i < fr.length - 2 && fr[i + 1].min <= minutes) i++;
  const a = fr[i], b = fr[Math.min(fr.length - 1, i + 1)];
  const f = b.min > a.min ? Math.max(0, Math.min(1, (minutes - a.min) / (b.min - a.min))) : 0;
  const u = vol.material.uniforms;
  if (a.tex && b.tex) {
    u.volA.value = a.tex.vol; u.volB.value = b.tex.vol; u.mixT.value = f;
    if (S.wLevel >= 0) {
      const wu = wPlane.material.uniforms;
      wu.wA.value = a.tex.ws[S.wLevel]; wu.wB.value = b.tex.ws[S.wLevel]; wu.mixT.value = f;
    }
  }
  const t = clock(minutes);
  const s = sunDir(t, S.m.grid.lat0, S.m.grid.lon0);
  const day = s.el > 4;
  const lv = day ? s.v : new THREE.Vector3(-0.35, 0.55, 0.45).normalize();
  sun.position.copy(lv).multiplyScalar(100);
  sun.intensity = day ? 1.5 + Math.min(1, s.el / 30) : S.m.night ? 2.0 : 1.9;
  const sc = vol.scale;
  u.sunObj.value.set(lv.x / sc.x, lv.y / sc.y, lv.z / sc.z).normalize();
  updateTrails(i + f);
  if ($('time')) $('time').textContent = `${fmt.format(t)}, model minute ${Math.round(minutes)}`;
  S.needs = true;
}

async function loadFrames() {
  const m = S.m;
  S.frames = m.frames.map((f) => ({ ...f, tex: null }));
  const sl = $('slider');
  if (sl) { sl.min = String(S.frames[0].min); sl.max = String(S.frames.at(-1).min); sl.step = '0.1'; }
  let done = 0;
  const ext = m.ext || 'bin.gz';
  const queue = S.frames.slice();
  const worker = async () => {
    while (queue.length) {
      const f = queue.shift();
      f.tex = frameTextures(await bytes(`${BASE}frames/${f.id}.${ext}`), m);
      done++;
      if (done % 5 === 0 || done === S.frames.length) say(`Loaded ${done} of ${S.frames.length} frames`);
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
  say(`${S.frames.length} frames, model minutes ${S.frames[0].min} to ${S.frames.at(-1).min}`);
}

function resize() {
  if (RENDER) return;
  const el = $('stage');
  renderer.setSize(el.clientWidth, el.clientHeight, false);
  camera.aspect = el.clientWidth / el.clientHeight;
  camera.updateProjectionMatrix();
  S.needs = true;
}

function makeSky(night) {
  const top = new THREE.Color(night ? '#0a1426' : '#4a78b0'), hor = new THREE.Color(night ? '#3b4d6e' : '#c9d6e3');
  sky = new THREE.Mesh(new THREE.SphereGeometry(500, 32, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: top }, hor: { value: hor } },
    vertexShader: 'varying vec3 vP; void main() { vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 top; uniform vec3 hor; varying vec3 vP; void main() { float h = clamp(vP.y * 2.5, 0.0, 1.0); gl_FragColor = vec4(mix(hor, top, pow(h, 0.6)), 1.0); }',
  }));
  sky.renderOrder = -1;
  scene.add(sky);
}

function draw() {
  sky.position.copy(camera.position);
  vol.updateMatrixWorld();
  vol.material.uniforms.camObj.value.copy(camera.position).applyMatrix4(new THREE.Matrix4().copy(vol.matrixWorld).invert());
  vol.material.uniforms.scaleKm.value.copy(vol.scale);
  renderer.render(scene, camera);
}

let last = 0;
function loop(ts) {
  requestAnimationFrame(loop);
  if (S.playing && S.frames.length) {
    const sl = $('slider');
    let v = S.t + Math.min(100, ts - last) / 1000 * S.speed;
    if (v > S.frames.at(-1).min) v = S.frames[0].min;
    sl.value = String(v);
    applyTime(v);
  }
  last = ts;
  if (!S.needs) return;
  S.needs = false;
  draw();
  updateLabels();
}

// ---- video capture: render each frame, composite labels and caption, POST PNG to the capture server ----
async function renderVideo() {
  const t0 = +(Q.get('t0') || S.frames[0].min), t1 = +(Q.get('t1') || S.frames.at(-1).min);
  const mpf = +(Q.get('mpf') || 0.25), orbit = +(Q.get('orbit') || 0) * Math.PI / 180;
  const port = Q.get('port') || '8899';
  const W = renderer.domElement.width, H = renderer.domElement.height;
  const c2 = document.createElement('canvas');
  c2.width = W; c2.height = H;
  const g = c2.getContext('2d');
  const n = Math.floor((t1 - t0) / mpf) + 1;
  const tgt = controls.target.clone();
  const off = camera.position.clone().sub(tgt);
  const cap = Q.get('caption') || '';
  for (let k = 0; k < n; k++) {
    const a = orbit * (k / Math.max(1, n - 1) - 0.5);
    const o = off.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), a);
    camera.position.copy(tgt).add(o);
    camera.lookAt(tgt);
    applyTime(t0 + k * mpf);
    draw();
    g.drawImage(renderer.domElement, 0, 0);
    const sc = H / 1080;
    g.font = `500 ${Math.round(26 * sc)}px Inter, DejaVu Sans, sans-serif`;
    g.textAlign = 'center';
    for (const l of labels) {
      const s = labelScreen(l, W, H);
      if (!s.vis) continue;
      g.lineWidth = 4 * sc; g.strokeStyle = 'rgba(11,23,38,0.75)'; g.fillStyle = l.peak ? '#ffe1a8' : '#ffffff';
      g.strokeText(l.name, s.x, s.y - 8 * sc); g.fillText(l.name, s.x, s.y - 8 * sc);
    }
    g.textAlign = 'left';
    g.fillStyle = 'rgba(11,23,38,0.72)';
    g.fillRect(24 * sc, H - 92 * sc, 900 * sc, 68 * sc);
    g.fillStyle = '#e6edf5';
    g.font = `600 ${Math.round(28 * sc)}px Inter, DejaVu Sans, sans-serif`;
    g.fillText(cap || S.m.title, 40 * sc, H - 60 * sc);
    g.font = `400 ${Math.round(22 * sc)}px Inter, DejaVu Sans, sans-serif`;
    g.fillStyle = '#9fb4cc';
    g.fillText(`${fmt.format(clock(S.t))}  ·  model minute ${S.t.toFixed(0)}  ·  CM1 250 m`, 40 * sc, H - 32 * sc);
    if (globalThis.gc && k % 10 === 0) globalThis.gc();
    const blob = await new Promise((r) => c2.toBlob(r, 'image/png'));
    for (let tries = 0; ; tries++) {
      try { await fetch(`http://127.0.0.1:${port}/frame/${String(k).padStart(5, '0')}`, { method: 'POST', body: blob }); break; }
      catch (e) { if (tries > 5) throw e; await new Promise((r) => setTimeout(r, 1000)); }
    }
  }
  await fetch(`http://127.0.0.1:${port}/done`, { method: 'POST', body: String(n) });
}

async function main() {
  try {
    const id = Q.get('case') || location.hash.slice(1) || 'chatt';
    addEventListener('hashchange', () => location.reload());
    for (const a of document.querySelectorAll('#cases a')) a.setAttribute('aria-current', String(a.getAttribute('href') === '#' + id));
    BASE = `data/${id}/`;
    say('Loading terrain');
    S.m = await (await fetch(BASE + 'manifest.json')).json();
    const m = S.m;
    fmt = new Intl.DateTimeFormat('en-US', { timeZone: m.tz, hour: 'numeric', minute: '2-digit', timeZoneName: 'short' });
    renderer = new THREE.WebGLRenderer({ antialias: !MOBILE, alpha: true, preserveDrawingBuffer: RENDER });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    if (RENDER) {
      renderer.setPixelRatio(1);
      renderer.setSize(+(Q.get('w') || 1920), +(Q.get('h') || 1080), false);
      document.body.append(renderer.domElement);
      renderer.setClearColor(new THREE.Color('#9db8d3'), 1);
    } else {
      renderer.setPixelRatio(Math.min(devicePixelRatio, MOBILE ? 1.25 : 1.5));
      $('stage').prepend(renderer.domElement);
    }
    scene = new THREE.Scene();
    if (m.night) {
      SKY.haze = new THREE.Color('#2a3954'); SKY.shade = new THREE.Color('#3d4660');
    }
    scene.fog = new THREE.Fog(SKY.haze, 50, 240);
    makeSky(!!m.night);
    camera = new THREE.PerspectiveCamera(50, RENDER ? (+(Q.get('w') || 1920)) / (+(Q.get('h') || 1080)) : 1, 0.05, 600);
    controls = new OrbitControls(camera, renderer.domElement);
    controls.maxPolarAngle = Math.PI * 0.56;
    controls.minDistance = 1;
    controls.maxDistance = 260;
    controls.zoomSpeed = 1.2;
    controls.addEventListener('change', () => { S.needs = true; });
    amb = m.night ? new THREE.HemisphereLight(new THREE.Color('#9fb3d8'), new THREE.Color('#4a4740'), 1.5)
                  : new THREE.HemisphereLight(new THREE.Color('#bcd3ea'), new THREE.Color('#5b5a48'), 1.2);
    sun = new THREE.DirectionalLight(new THREE.Color(m.night ? '#b9c8ff' : '#fff2dc'), 2);
    scene.add(amb, sun);
    await loadTerrain(m);
    makeVolume(m);
    await loadTrails(m);
    if (!RENDER) {
      $('views').innerHTML = views().map((v) => `<button type="button" data-v="${v.id}">${v.name}</button>`).join('');
      $('views').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setView(b.dataset.v); });
      $('slider').addEventListener('input', (e) => applyTime(+e.target.value));
      $('play').addEventListener('click', () => { S.playing = !S.playing; $('play').textContent = S.playing ? 'Pause' : 'Play'; });
      $('speed').addEventListener('change', (e) => { S.speed = +e.target.value; });
      $('exag').addEventListener('change', (e) => { setExag(+e.target.value); applyTime(S.t); });
      $('vol').addEventListener('change', (e) => { vol.visible = e.target.checked; S.needs = true; });
      $('trails').addEventListener('change', (e) => { S.trailsOn = e.target.checked; applyTime(S.t); });
      const ws = $('wlevel');
      ws.textContent = '';
      ws.append(new Option('No vertical motion layer', '-1'));
      m.w_levels_m.forEach((z, i) => ws.append(new Option(`Vertical motion at ${(z / 1000).toFixed(1)} km`, String(i))));
      ws.addEventListener('change', (e) => {
        S.wLevel = +e.target.value;
        wPlane.visible = S.wLevel >= 0;
        setExag(S.exag);
        applyTime(S.t);
      });
      new ResizeObserver(resize).observe($('stage'));
      resize();
    }
    setView(Q.get('view') || views()[0].id);
    await loadFrames();
    applyTime(+(Q.get('t') || m.start_min || S.frames[Math.floor(S.frames.length * 0.6)].min));
    if ($('slider')) $('slider').value = String(S.t);
    if (RENDER) { await renderVideo(); return; }
    requestAnimationFrame(loop);
  } catch (err) {
    say(`Could not start the 3-D view: ${err.message}`);
    console.error(err);
    if (RENDER) fetch(`http://127.0.0.1:${Q.get('port') || '8899'}/done`, { method: 'POST', body: 'error ' + err.message });
  }
}

main();
}
