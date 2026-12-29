// The same locker room, with shirts that have a body. The page's own buttons, names and card stay as they are;
// this file draws the rail, the hangers and the shirts, and tells locker.js how a shirt leaves the rack, turns and returns.
// Without WebGL, or with reduced motion, nothing here runs and the page works as before.
// It is not fetched at all on a connection that saves data.
(() => {
  const me = document.currentScript.src, rooms = [...document.querySelectorAll('.locker-band')];
  if (!rooms.length || matchMedia('(prefers-reduced-motion: reduce)').matches || navigator.connection?.saveData || !window.WebGL2RenderingContext) return;
  // no 3D where the browser would have to draw it without a graphics card; asked before anything is fetched
  const able = () => { if (window.LK3D_ANY) return true; try { const g = document.createElement('canvas').getContext('webgl2', { failIfMajorPerformanceCaveat: true }); if (!g) return false; const i = g.getExtension('WEBGL_debug_renderer_info'), n = String(g.getParameter(i ? i.UNMASKED_RENDERER_WEBGL : g.RENDERER)); g.getExtension('WEBGL_lose_context')?.loseContext(); return !/swiftshader|llvmpipe|software|basic render/i.test(n); } catch (e) { return false; } };
  const live = /\/assets\//.test(me), file = f => new URL(f + (live ? new URL(me).search : ''), me).href;
  const get = f => new Promise((ok, no) => { const s = document.createElement('script'); s.src = file(f); s.onload = ok; s.onerror = no; document.head.append(s); });
  // the head's script (build.py, rack3d_head) already asked for both files and holds the flat shirts back meanwhile; this lets them show
  const settle = () => window.LK3D_SETTLE?.();
  if (!document.querySelector('.locker, template.lk-later')) return settle();
  if (!able()) { try { localStorage.lk3d = '0'; } catch (e) {} return settle(); }   // remembered, so the next page neither waits nor fetches
  try { delete localStorage.lk3d; } catch (e) {}
  Promise.all([get('three.min.js'), get(live ? 'locker3d-shirt.js' : 'shirt-data.js')]).then(start).catch(settle);
function start() {
  const T = THREE, D = LKSHIRT, PI = Math.PI, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), U = 700;   // a shirt is 700 units wide and 840 tall
  T.ColorManagement.enabled = false;
  const bytes = (s, A) => new A(Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer);
  const images = [], pic = src => { const i = new Image(); i.src = src; images.push(i.decode().catch(() => {})); return i; };
  const tex = i => { const t = new T.Texture(i); t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; i.decode().then(() => { t.needsUpdate = true; racks.wake(); }, () => {}); return t; };
  const racks = { wake() {} }, KIT = {};
  for (const k of ['k', 'g']) { const f = pic(D[k].front), b = pic(D[k].back); KIT[k] = { b, front: tex(f), back: tex(b) }; }
  const DIG = D.n.map(pic), DIGG = D.ng.map(pic), INK = [document.fonts.load('800 40px "Rubik Text"', 'אב\'')];

  // ---- one half of a shirt: its points, its picture coordinates and its normals (shared/make_model.py)
  function half(k, lod, side) {
    const m = D[k][lod + side], v = bytes(m.v, Int16Array), t = bytes(m.t, Int16Array), g = new T.BufferGeometry(), uv = new Float32Array(m.n * 2);
    for (let i = 0; i < m.n; i++) uv.set([t[i * 2] / 30000, t[i * 2 + 1] < 0 ? -1 : 1 - t[i * 2 + 1] / 30000], i * 2);
    g.setAttribute('position', new T.BufferAttribute(Float32Array.from(v, a => a / 40), 3)); g.setAttribute('uv', new T.BufferAttribute(uv, 2)); g.setAttribute('normal', new T.BufferAttribute(Float32Array.from(bytes(m.m, Int8Array), a => a / 127), 3)); g.setIndex(new T.BufferAttribute(bytes(m.i, Uint16Array), 1)); return g;
  }
  const HALF = {}, geo = (k, l, s) => HALF[k + l + s] ||= half(k, l, s), FLAT = .55;   // on the rack a shirt hangs flatter than on a body
  // the hanger: a hook over the rail, a stem and two arms inside the shoulders
  const HANGER = (() => {
    const v = (x, y, z) => new T.Vector3(x, y, z), hook = []; for (let a = -.35; a <= 1; a += .09) hook.push(v(0, 48 + Math.sin(a * PI) * 25, Math.cos(a * PI) * -25)); hook.push(v(0, 34, 20), v(0, 25, 5), v(0, 14, 0), v(0, 4, 0));
    const tube = (p, r, n) => new T.TubeGeometry(new T.CatmullRomCurve3(p), n, r, 6), a = tube(hook, 5, 34), b = tube([v(-196, -92, 0), v(-120, -52, 0), v(-40, -10, 0), v(0, 4, 0), v(40, -10, 0), v(120, -52, 0), v(196, -92, 0)], 8, 30);
    const g = new T.BufferGeometry(), n0 = a.attributes.position.count; for (const k of ['position', 'normal']) g.setAttribute(k, new T.BufferAttribute(new Float32Array([...a.attributes[k].array, ...b.attributes[k].array]), 3)); g.setIndex([...a.index.array, ...[...b.index.array].map(i => i + n0)]); return g; })();

  // the cloth: the hem follows the shoulders a moment later, in every direction, so a turn twists it and a push makes it swing
  const MOVE = `attribute vec4 P,R,Q;uniform float piv,t;varying vec2 u;varying vec3 nn;varying vec2 loc;varying float far;
  vec3 ry(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(c*p.x+s*p.z,p.y,c*p.z-s*p.x);}vec3 rx(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(p.x,c*p.y-s*p.z,s*p.y+c*p.z);}vec3 rz(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(c*p.x-s*p.y,s*p.x+c*p.y,p.z);}
  void main(){vec3 q=position,n=normal;q.z*=Q.w;n.z/=Q.w;HOOK
  float h=clamp(-q.y/840.,0.,1.),w=h*h*(3.-2.*h),yaw=mix(R.x,R.y,w),roll=mix(R.z,R.w,w),pit=mix(Q.x,Q.y,w),st=min(abs(R.x-R.y)*1.6+abs(R.z-R.w)*2.+abs(Q.x-Q.y)*2.,1.);
  q.z+=sin(q.x*.017+h*5.+t*5.)*st*22.*h;q.x*=1.-.05*st*h;loc=position.xy;u=UV;
  q.y-=piv;q=rz(rx(ry(q,yaw),pit),roll);n=rz(rx(ry(n,yaw),pit),roll);nn=n;vec4 v=modelViewMatrix*vec4(P.xyz+q*P.w,1.);far=-v.z;gl_Position=projectionMatrix*v;}`;
  const CLOTH = `uniform sampler2D map;uniform vec3 inL,inR,rib;uniform float fade,inn;varying vec2 u;varying vec3 nn;varying vec2 loc;varying float sh;
  void main(){vec3 N=normalize(nn);vec3 c;float d=dot(N,normalize(vec3(-.35,.5,.8)));
  if(gl_FrontFacing){c=u.x<-.5?rib:texture2D(map,u).rgb;float k=.5+.62*max(d,0.)+.1*N.y;c*=k;c+=vec3(1.,.95,.88)*pow(max(dot(N,normalize(vec3(-.45,.62,.95))),0.),22.)*.07;c+=vec3(.55,.6,.8)*pow(1.-abs(N.z),3.)*.1;}
  else if(u.x<-.5)c=rib*.85;else{c=mix(inL,inR,smoothstep(-2.,2.,loc.x))*mix(.74,.16,smoothstep(20.,230.,-loc.y))*inn;}
  gl_FragColor=vec4(c*sh,fade);}`;
  const WIRE = `varying vec3 nn;uniform float fade;void main(){vec3 N=normalize(nn);float d=max(dot(N,normalize(vec3(-.3,.8,.6))),0.);gl_FragColor=vec4(vec3(.79,.76,.71)*(.35+.75*d)+pow(d,18.)*.35,fade);}`;
  const vs = (cloth) => MOVE.replace('HOOK', cloth ? '' : 'float keep=step(10.,q.y);').replace('UV', cloth ? 'uv' : 'vec2(0.)').replace('yaw=mix(R.x,R.y,w)', cloth ? 'yaw=mix(R.x,R.y,w)' : 'yaw=R.x*(1.-keep)').replace('varying float far;', cloth ? 'varying float sh;' : '')
    .replace('far=-v.z;', cloth ? 'float e=smoothstep(Q.z-70.,Q.z+130.,position.x);sh=mix(.42,1.,e);' : '');
  const lining = { k: [[.93, .74, .82], [.66, .82, .94]], g: [[.74, .86, .8], [.74, .86, .8]] };
  function set(k, lod, n, map, piv) {   // n shirts of one kit, moved together by three small tables
    const at = ['P', 'R', 'Q'].map(() => { const a = new T.InstancedBufferAttribute(new Float32Array(n * 4), 4); a.setUsage(T.DynamicDrawUsage); return a; }), w = ['P', 'R', 'Q'].map(() => { const a = new T.InstancedBufferAttribute(new Float32Array(n * 4), 4); a.setUsage(T.DynamicDrawUsage); return a; });
    const uni = { t: { value: 0 }, piv: { value: piv }, fade: { value: 1 } }, group = new T.Group();
    const add = (g, A, mat) => { const G = new T.InstancedBufferGeometry(); G.setIndex(g.index.clone()); for (const a in g.attributes) G.setAttribute(a, g.attributes[a].clone()); ['P', 'R', 'Q'].forEach((x, i) => G.setAttribute(x, A[i])); G.instanceCount = n; const m = new T.Mesh(G, mat); m.frustumCulled = false; group.add(m); return m; };
    const mat = (m, inn) => new T.ShaderMaterial({ uniforms: { ...uni, inn: { value: inn }, rib: { value: new T.Vector3(...(k === 'k' ? [.085, .095, .2] : [.03, .5, .36])) }, map: { value: m }, inL: { value: new T.Vector3(...lining[k][0]) }, inR: { value: new T.Vector3(...lining[k][1]) } }, vertexShader: vs(1), fragmentShader: CLOTH, side: T.DoubleSide });
    const f = add(geo(k, lod, 'f'), at, mat(map.front, k === 'k' ? .12 : .3)), b = add(geo(k, lod, 'b'), at, mat(map.back, 1)), h = lod === 'lo' ? add(HANGER, w, new T.ShaderMaterial({ uniforms: uni, vertexShader: vs(0), fragmentShader: WIRE })) : null;
    return { group, uni, at, w, f, b, h, put(i, s, hide) { const a = [s.x, s.y, s.z, s.s, s.yaw, s.yh, s.roll, s.rh, s.pit, s.ph, s.edge ?? -9999, s.d ?? 1]; for (let j = 0; j < 3; j++) for (let c = 0; c < 4; c++) { at[j].array[i * 4 + c] = hide && !j ? (c === 3 ? 0 : a[c]) : a[j * 4 + c]; w[j].array[i * 4 + c] = a[j * 4 + c]; } },
      flush() { at.forEach(a => a.needsUpdate = true); w.forEach(a => a.needsUpdate = true); }, free() { group.children.forEach(m => { m.geometry.dispose(); m.material.dispose(); }); } };
  }
  const paint = (cv, a = true) => { const r = new T.WebGLRenderer({ canvas: cv, antialias: true, alpha: a, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: !window.LK3D_ANY }); r.outputColorSpace = T.LinearSRGBColorSpace; r.setClearColor(0, 0); r.autoClear = false; r.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); return r; };
  // a camera whose plane z = 0 lies exactly on the page: one unit is one CSS pixel, x to the right and y up from the view's middle
  const lens = (cam, w, h, d) => { cam.aspect = w / h; cam.fov = 2 * Math.atan(h / 2 / d) * 180 / PI; cam.position.set(0, 0, d); cam.near = d / 20; cam.far = d * 3; cam.updateProjectionMatrix(); };
  const spring = (o, p, v, to, k, c, dt) => { o[v] += ((to - o[p]) * k - o[v] * c) * dt; o[p] += o[v] * dt; };

  // ================= the rack =================
  const cv = document.createElement('canvas'); cv.className = 'lk3d'; cv.setAttribute('aria-hidden', 'true');
  let R; try { R = paint(cv); } catch (e) { return settle(); }
  const cam = new T.PerspectiveCamera(); let room = null, list = [], run = 0, last = 0, warm = 0, size = [0, 0];
  const railMat = new T.ShaderMaterial({ uniforms: {}, vertexShader: 'varying vec3 n;void main(){n=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec3 n;void main(){float d=dot(normalize(n),normalize(vec3(0.,.75,.65)));gl_FragColor=vec4(mix(vec3(.3,.28,.25),vec3(.95,.92,.87),smoothstep(-.3,.95,d))+pow(max(d,0.),40.)*.2,1.);}' });
  const railGeo = new T.CylinderGeometry(3.6, 3.6, 1, 14, 1).rotateZ(PI / 2);
  const REST = -.46; let first = true;
  function leave() { list.forEach(r => { r.set.free(); r.off(); }); list = []; }
  function enter(el) {
    leave(); room = el; const host = el.querySelector('.lgroups'); host.prepend(cv); el.classList.add('is3d');
    list = [...el.querySelectorAll('.rack')].map(ul => {
      const btn = [...ul.querySelectorAll('.hang')], k = btn[0].classList.contains('gk') ? 'g' : 'k', s = set(k, 'lo', btn.length, KIT[k], 48), scene = new T.Scene(), rail = new T.Mesh(railGeo, railMat); scene.add(s.group, rail);
      const r = { ul, btn, set: s, scene, rail, hot: -1, px: 0, py: 0, sl: ul.scrollLeft, S: btn.map((b, i) => ({ dx: first ? 0 : 70 + i * 16, vx: 0, z: 0, vz: 0, yaw: REST, vy: 0, yh: REST, vyh: 0, roll: first ? 0 : .16, vr: first && !window.LK3D_STILL ? .3 : 0, rh: first ? 0 : .3, vrh: 0, pit: 0, vp: 0, ph: 0, vph: 0, s: 1, x: 0, y: 0 })) };
      let mx = null, mt = 0; const ix = e => btn.indexOf(e.target.closest?.('.hang'));
      // a hand run along the shirts: each one it passes is pushed the way the hand goes
      const over = e => { const i = ix(e); if (e.pointerType === 'mouse') { const now = e.timeStamp; if (mx !== null && now > mt) { const v = clamp((e.clientX - mx) / (now - mt), -3, 3); r.S.forEach((s, j) => { const c = btn[j].getBoundingClientRect(), d = Math.abs(e.clientX - c.left - c.width / 2) / c.width; if (d < 1) { s.vr += v * .22 * (1 - d); s.vy += v * .5 * (1 - d); } }); } mx = e.clientX; mt = now; if (i >= 0) { const b = btn[i].getBoundingClientRect(); r.px = clamp((e.clientX - b.left) / b.width * 2 - 1, -1, 1); r.py = clamp((e.clientY - b.top) / b.height * 2 - 1, -1, 1); } r.hot = i; } wake(); };
      const out = () => { r.hot = -1; mx = null; wake(); }, down = e => { if (e.pointerType !== 'mouse') { r.hot = ix(e); r.px = r.py = 0; wake(); } }, foc = e => { if (e.target.matches?.(':focus-visible') && !e.target.classList.contains('quiet')) { r.hot = ix(e); r.px = r.py = 0; wake(); } };
      const roll = () => { const d = ul.scrollLeft - r.sl; r.sl = ul.scrollLeft; r.S.forEach(s => { s.vr -= clamp(d, -40, 40) * .035; s.vy -= clamp(d, -40, 40) * .05; }); wake(); draw(); };
      const ev = [['pointermove', over], ['pointerleave', out], ['pointerdown', down], ['pointerup', e => e.pointerType !== 'mouse' && out()], ['pointercancel', out], ['focusin', foc], ['focusout', out], ['scroll', roll]]; ev.forEach(([n, f]) => ul.addEventListener(n, f, { passive: true })); r.off = () => ev.forEach(([n, f]) => ul.removeEventListener(n, f)); return r; });
    // the first rack takes over from its own still picture (tools/rack_stills.js), so its shirts start exactly where the picture has them, and are drawn at once
    first = !!window.LK3D_STILL; fit(); draw(); wake();
  }
  function fit() { if (!room) return; const b = cv.parentNode.getBoundingClientRect(), w = Math.round(b.width), h = Math.round(b.height); if (w && h && (w !== size[0] || h !== size[1])) { size = [w, h]; R.setSize(w, h, false); } }
  function step(dt) {
    let e = 0;
    for (const r of list) { const n = r.S.length, W = r.btn[0].offsetWidth || 124;
      r.S.forEach((s, i) => { const hot = r.hot === i, d = r.hot < 0 ? 9 : i - r.hot, near = Math.abs(d) < 5 && !hot ? Math.sign(d) / Math.abs(d) : 0;
        const a = r.S[i - 1], b = r.S[i + 1], drag = ((a ? a.roll : s.roll) + (b ? b.roll : s.roll) - 2 * s.roll) * 40;
        spring(s, 'dx', 'vx', -near * W * .2, 120, 15, dt); spring(s, 'z', 'vz', hot ? W * .62 : 0, 150, 17, dt); spring(s, 'yaw', 'vy', hot ? r.px * .42 : REST - near * .16, 90, 9, dt); s.vr += drag * dt; spring(s, 'roll', 'vr', hot ? -.02 : 0, 60, 3.6, dt); spring(s, 'pit', 'vp', hot ? r.py * .1 : 0, 70, 7, dt);
        spring(s, 'yh', 'vyh', s.yaw, 95, 7, dt); spring(s, 'rh', 'vrh', s.roll * 1.25, 85, 5.5, dt); spring(s, 'ph', 'vph', s.pit * 1.4, 80, 6, dt); s.roll = clamp(s.roll, -.5, .5); s.rh = clamp(s.rh, -.8, .8); s.yaw = clamp(s.yaw, -1.5, 1.2);
        e = Math.max(e, Math.abs(s.vx) * .02, Math.abs(s.vz) * .02, Math.abs(s.vy), Math.abs(s.vr) * 2, Math.abs(s.vrh) * 2, Math.abs(s.vyh)); }); r.set.uni.t.value += dt; }
    return e;
  }
  function draw() {
    if (!room || !room.offsetParent || !window.LK3D) return; fit(); const C = cv.getBoundingClientRect(); if (!C.width) return; const pr = 1; R.setScissorTest(false); R.setViewport(0, 0, size[0], size[1]); R.clear(); R.setScissorTest(true); const vh = innerHeight;
    for (const r of list) { const u = r.ul.getBoundingClientRect(); if (u.bottom < -60 || u.top > vh + 60) continue;
      const z = (parseFloat(r.ul.style.zoom) || 1), up = 60, dn = 46, clip = r.ul.scrollWidth > r.ul.clientWidth + 2, sx = clip ? 4 : 46, x0 = u.left - C.left - sx, w = u.width + sx * 2, y0 = u.top - C.top - up, h = u.height + up + dn, cx = u.left + u.width / 2, cy = u.top + u.height / 2 + (dn - up) / 2;
      R.setViewport(x0, size[1] - y0 - h, w, h); R.setScissor(x0, size[1] - y0 - h, w, h); lens(cam, w, h, 1150);
      const ry = cy - (u.top + 10.5 * z); r.rail.position.set(0, ry, 0); r.rail.scale.set(u.width + (clip ? 60 : 8), z, z);
      r.S.forEach((s, i) => { const b = r.btn[i].getBoundingClientRect(), n = r.btn[i + 1]; s.s = b.width / U; s.x = b.left + b.width / 2 - cx + s.dx * z; s.y = ry; s.d = FLAT; s.edge = n && !n.classList.contains('away') && r.hot !== i ? (() => { const q = n.getBoundingClientRect(), o = r.S[i + 1]; return clamp((q.left + q.width / 2 + o.dx - b.left - b.width / 2 - s.dx) / s.s / Math.cos(REST) + 235 - s.z * 4, -9999, 400); })() : -9999; r.set.put(i, s, r.btn[i].classList.contains('away')); }); r.set.flush(); R.render(r.scene, cam); }
  }
  // a device that cannot keep up gets fewer pixels first, and then the flat rack
  let slow = 0, ratio = Math.min(devicePixelRatio || 1, 2);
  function pace(ms) { if (window.LK3D_ANY || ms > 400) return; slow = Math.max(0, slow + (ms > 48 ? 1 : -.5)); if (slow < 22) return; slow = 0; if (ratio > 1) { ratio = 1; R.setPixelRatio(1); size = [0, 0]; fit(); } else if (!G || G.stage.hidden) flat(); }
  function frame(now) { run = 0; pace(now - last); const dt = Math.min(.04, (now - last) / 1e3 || .016); last = now; if (!room || !room.offsetParent || document.hidden) return; let e = 0; for (let i = 0; i < 3; i++) e = step(dt / 3); draw(); if (e > .012 || now < warm) run = requestAnimationFrame(frame); }
  function wake() { warm = performance.now() + 120; if (!run) { last = performance.now(); run = requestAnimationFrame(frame); } } racks.wake = wake;
  const visible = () => { const el = [...document.querySelectorAll('.locker')].find(l => l.offsetParent); if (el && el !== room) enter(el); else if (el) { fit(); wake(); } };
  document.addEventListener('locker:add', () => requestAnimationFrame(visible)); new MutationObserver(() => requestAnimationFrame(visible)).observe(document.querySelector('main') || document.body, { subtree: true, attributes: true, attributeFilter: ['hidden'] });
  addEventListener('resize', () => { visible(); wake(); }); addEventListener('scroll', () => wake(), { passive: true }); document.addEventListener('visibilitychange', () => wake());
  const spot = b => { for (const r of list) { const i = r.btn.indexOf(b); if (i >= 0) return { r, i, s: r.S[i] }; } };

  // ================= the shirt at the front =================
  let G = null;
  function front() {
    if (G) return G; const stage = document.querySelector('.lk-stage'), box = stage.querySelector('.lk-shirtbox'), c = document.createElement('canvas'); c.className = 'lk3d-stage'; c.setAttribute('aria-hidden', 'true'); stage.prepend(c); stage.classList.add('is3d');
    c.addEventListener('webglcontextlost', () => flat()); const P = paint(c), sc = new T.Scene(), cm = new T.PerspectiveCamera(); G = { stage, box, c, P, sc, cm, now: null, old: null, run: 0, last: 0 };
    const flip = document.createElement('button'); flip.type = 'button'; flip.className = 'lk-btn lk-flip'; flip.setAttribute('aria-label', 'לסובב את החולצה לצד השני'); flip.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M4 12c0-2.2 3.6-4 8-4s8 1.8 8 4-3.600 4-8 4M12 13l-3 3 3 3" fill="none" stroke="currentColor" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round"/></svg>'; box.append(flip); flip.onclick = e => { e.stopPropagation(); turn(); };
    G.flip = flip; G.hint = stage.querySelector('.lk-hint').textContent; stage.querySelector('.lk-hint').textContent = 'גוררים את החולצה כדי לסובב אותה, ולחיצה עליה הופכת צד. גלגלת או צביטה מקרבות. בין שחקנים עוברים בחצים, במקלדת או בהחלקה על הכרטיס.';
    // the shirt in your hand
    const pts = new Map; let moved = 0, pinch = 0;
    box.addEventListener('pointerdown', e => { if (e.target.closest('button') || !G.now) return; box.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; const s = G.now; s.held = true; s.vy = 0; s.goal = null; pinch = 0; go(); });
    box.addEventListener('pointermove', e => { const s = G.now; if (!s) return; const p = pts.get(e.pointerId); if (!p) { if (e.pointerType === 'mouse') { const b = box.getBoundingClientRect(); s.tx = clamp((e.clientX - b.left) / b.width * 2 - 1, -1, 1); s.ty = clamp((e.clientY - b.top) / b.height * 2 - 1, -1, 1); go(); } return; }
      const dx = e.clientX - p[0], dy = e.clientY - p[1]; pts.set(e.pointerId, [e.clientX, e.clientY]); if (pts.size > 1) { const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) near(d / pinch, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); pinch = d; moved = 99; return; }
      moved += Math.abs(dx) + Math.abs(dy); const k = 3.3 / box.clientWidth; s.yaw += dx * k; s.hv = dx * k / Math.max(.008, (e.timeStamp - (s.ht || 0)) / 1e3); s.ht = e.timeStamp; s.pt = clamp(s.pt + dy * k * .55, -.55, .55); go(); });
    const up = e => { if (!pts.delete(e.pointerId)) return; const s = G.now; pinch = 0; if (!s || pts.size) return; s.held = false; if (moved < 7) { if (e.type === 'pointerup') turn(); else s.goal = Math.round(s.yaw / PI) * PI; } else s.vy = e.timeStamp - s.ht < 90 ? clamp(s.hv, -16, 16) : 0; go(); };
    box.addEventListener('pointerup', up); box.addEventListener('pointercancel', up); box.addEventListener('pointerleave', () => { if (G.now) { G.now.tx = G.now.ty = 0; go(); } });
    box.addEventListener('wheel', e => { e.preventDefault(); near(Math.exp(-e.deltaY * .0016), e.clientX, e.clientY); }, { passive: false });
    // the swipe between players lives on the card now
    const card = stage.querySelector('.lk-card'); let c0 = null; card.addEventListener('pointerdown', e => { c0 = [e.clientX, e.clientY]; }); card.addEventListener('pointerup', e => { if (!c0) return; const dx = e.clientX - c0[0], dy = e.clientY - c0[1]; c0 = null; if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) stage.querySelector(dx > 0 ? '.lk-next' : '.lk-prev').click(); }); card.addEventListener('pointercancel', () => { c0 = null; }); card.style.touchAction = 'pan-y';
    addEventListener('resize', () => { if (!stage.hidden) { shape(); go(); } }); return G;
  }
  const near = (f, x, y) => { const s = G.now; if (!s) return; const z = clamp(s.zt * f, 1, 2.6), b = G.box.getBoundingClientRect(), px = x - b.left - b.width / 2, py = -(y - b.top - b.height / 2), r = z / s.zt; s.ox = z === 1 ? 0 : px - (px - s.ox) * r; s.oy = z === 1 ? 0 : py - (py - s.oy) * r; s.zt = z; go(); };
  function turn() { const s = G.now; if (!s || s.fly) return; s.goal = (Math.round((s.goal ?? s.yaw) / PI) + 1) * PI; s.vy += 3; go(); }
  function shape() { const b = G.box.getBoundingClientRect(), w = innerWidth, h = innerHeight; if (G.w !== w || G.h !== h) { G.w = w; G.h = h; G.P.setSize(w, h, false); } G.cx = b.left + b.width / 2; G.cy = b.top + b.height / 2; G.bw = b.width; const hw = Math.max(G.cx, w - G.cx), hh = Math.max(G.cy, h - G.cy); G.hw = hw; G.hh = hh; lens(G.cm, hw * 2, hh * 2, 1500); }
  // the back, printed as the site prints it (locker.css: .lk-name, .num.digits, .lk-pos)
  function print(p, k) {
    const c = document.createElement('canvas'), W = c.width = 1050, H = c.height = 1260, g = c.getContext('2d'); g.drawImage(KIT[k].b, 0, 0, W, H); g.direction = 'rtl'; g.textAlign = 'center';
    const w = p.n.split(' '), L = w.length > 1 ? [w.slice(0, -1).join(' '), w.at(-1)] : [p.n], len = Math.max(...L.map(t => t.length), 4), ink = p.gk ? '#fff' : '#f0b93a', x = W / 2;
    const text = (t, mid, fs) => { g.font = `800 ${fs * .52 / .9}px "Rubik Text"`; const b = mid + (.935 - .25) / 2 * fs * .52; g.fillStyle = 'rgba(0,0,0,.3)'; g.fillText(t, x, b + W * .0045); g.fillStyle = ink; g.fillText(t, x, b); };
    const fs = Math.min(.1625, 1.456 / len) * W; g.letterSpacing = fs * .02 + 'px'; L.forEach((t, j) => text(t, .17 * H + (j + .5) * fs * .56, fs)); g.letterSpacing = '0px';
    if (p.num) { const S = [...String(p.num)].map(d => (p.gk ? DIGG : DIG)[d]), h = .31 * W, ws = S.map(i => h * i.width / i.height), gap = .012 * W; let a = x - (ws.reduce((a, b) => a + b, 0) + gap * (S.length - 1)) / 2; g.shadowColor = 'rgba(0,0,0,.35)'; g.shadowOffsetY = W * .0045; g.shadowBlur = W * .0045; S.forEach((i, j) => { g.drawImage(i, a, H / 2 - h / 2, ws[j], h); a += ws[j] + gap; }); }
    else if (p.pos) text(p.pos, H / 2, Math.min(.15, 1.18 / len) * .75 * W);
    const t = new T.CanvasTexture(c); t.anisotropy = 8; return t;
  }
  function make(p) { const k = p.gk ? 'g' : 'k', back = print(p, k), st = set(k, 'hi', 1, { front: KIT[k].front, back }, -420); G.sc.add(st.group);
    return { flat: FLAT, d: 1, set: st, x: 0, y: 0, z: 0, s: G.bw / U, k: 1, yaw: PI, vy: 0, yh: PI, vyh: 0, roll: 0, rh: 0, vrh: 0, pit: 0, vp: 0, pt: 0, ph: 0, vph: 0, tx: 0, ty: 0, goal: PI, zm: 1, zt: 1, ox: 0, oy: 0, px: 0, py: 0, free() { G.sc.remove(st.group); st.free(); back.dispose(); } }; }
  const ease = u => 1 - Math.pow(1 - u, 3), io = u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2, mix = (a, b, u) => a + (b - a) * u;
  const fly = (s, ms, f) => new Promise(ok => { s.fly = { t: 0, ms, f, ok }; go(); });
  function tick(now) {
    G.run = 0; if (G.stage.hidden || !window.LK3D) return; const dt = Math.min(.04, (now - G.last) / 1e3 || .016); G.last = now; let on = false;
    for (const s of [G.old, G.now]) { if (!s) continue; const y0 = s.yaw;
      if (s.fly) { const f = s.fly; f.t = Math.min(1, f.t + dt * 1e3 / f.ms); f.f(f.t); s.vy = (s.yaw - y0) / dt; if (f.t >= 1) { s.fly = null; s.goal ??= Math.round(s.yaw / PI) * PI; f.ok(); } on = true; }
      else if (!s.held) { if (s.goal === null) { s.vy *= Math.exp(-dt * 1.7); s.yaw += s.vy * dt; if (Math.abs(s.vy) < 2.6) s.goal = Math.round((s.yaw + s.vy * .35) / PI) * PI; } else for (let i = 0; i < 3; i++) spring(s, 'yaw', 'vy', s.goal - s.tx * .2, 34, 7.5, dt / 3); s.pt *= Math.exp(-dt * 4); }
      const vy = (s.yaw - y0) / Math.max(dt, .004); for (let i = 0; i < 3; i++) { spring(s, 'pit', 'vp', s.pt + (s.held ? 0 : s.ty * .08), 90, 14, dt / 3); spring(s, 'yh', 'vyh', s.yaw, 70, 6.2, dt / 3); spring(s, 'rh', 'vrh', s.roll, 60, 5, dt / 3); spring(s, 'ph', 'vph', s.pit + Math.min(.12, Math.abs(vy) * .012), 60, 6, dt / 3); }
      s.yh = clamp(s.yh, s.yaw - 1.1, s.yaw + 1.1); const q = 1 - Math.exp(-dt * 14); s.zm += (s.zt - s.zm) * q; s.px += (s.ox - s.px) * q; s.py += (s.oy - s.py) * q;
      const o = { ...s, x: s.x + s.px, y: s.y + s.py, s: G.bw / U * s.k * s.zm }; s.set.put(0, o); s.set.flush(); s.set.uni.t.value += dt; if (s.held || Math.abs(s.vy) > .004 || Math.abs(s.vyh) > .006 || Math.abs(s.vp) > .003 || Math.abs(s.zt - s.zm) > .002 || (s.goal === null)) on = true; }
    const P = G.P; P.setViewport(0, 0, G.w, G.h); P.clear(); P.setViewport(G.cx - G.hw, G.h - G.cy - G.hh, G.hw * 2, G.hh * 2); P.render(G.sc, G.cm); if (on) go();
  }
  function go() { if (!G.run) { if (performance.now() - G.last > 60) G.last = performance.now(); G.run = requestAnimationFrame(tick); } }
  const away = b => { const q = b.querySelector('.tee').getBoundingClientRect(); return { x: q.left + q.width / 2 - G.cx, y: G.cy - q.top - q.height / 2, k: q.width / G.bw }; };
  Promise.all([...images, ...INK]).then(() => {
    window.LK3D = {
      open(p, b) { front(); shape(); [G.old, G.now].forEach(s => s && s.free()); G.old = null; const s = G.now = make(p), a = away(b), h = spot(b), y0 = h ? h.s.yaw : REST; if (h) { h.s.vr += .9; h.r.hot = -1; h.r.S.forEach((q, j) => { if (Math.abs(j - h.i) === 1) { q.vr += (j - h.i) * -.8; q.vy += 1.2; } }); wake(); }
        Object.assign(s, { yaw: y0, yh: y0, goal: null }); const f = u => { const e = io(u); s.x = mix(a.x, 0, e); s.y = mix(a.y, 0, e) + Math.sin(u * PI) * 30; s.k = mix(a.k, 1, e); s.z = Math.sin(u * PI) * 190; s.yaw = mix(y0, PI, ease(u) * .35 + io(u) * .65); s.roll = Math.sin(u * PI) * .1 * Math.sign(a.x || 1); s.d = mix(s.flat, 1, e); }; f(0); fly(s, 1050, f).then(() => { s.goal = PI; }); },
      close(b) { const s = G.now; if (!s) return Promise.resolve(); const ul = b.closest('.rack'); { const q = b.getBoundingClientRect(), u = ul.getBoundingClientRect(); if (q.left < u.left) ul.scrollLeft += q.left - u.left - 20; else if (q.right > u.right) ul.scrollLeft += q.right - u.right + 20; }
        const a = away(b), y0 = s.yaw, to = Math.round((y0 - REST) / (2 * PI)) * 2 * PI + REST, p0 = [s.x, s.y, s.k, s.zm]; s.zt = 1; s.ox = s.oy = 0; s.pt = 0; s.tx = s.ty = 0; s.held = false; return fly(s, 720, u => { const e = io(u); s.x = mix(p0[0], a.x, e); s.y = mix(p0[1], a.y, e); s.k = mix(p0[2], a.k, e); s.z = Math.sin(u * PI) * 120; s.yaw = mix(y0, to, e); s.d = mix(1, s.flat, e); }).then(() => { const h = spot(b); if (h) { h.s.vr += 1.3; h.s.vz += 60; h.r.S.forEach((q, j) => { const d = j - h.i; if (d && Math.abs(d) < 4) q.vr -= Math.sign(d) * .8 / Math.abs(d); }); } wake(); setTimeout(() => { if (G.now === s) { s.free(); G.now = null; } }, 0); }); },
      swap(p, dir) { G.old?.free(); const o = G.old = G.now, s = G.now = make(p), R0 = G.bw * 1.05, f0 = o.yaw, ring = (q, a) => { q.x = Math.sin(a) * R0; q.z = (Math.cos(a) - 1) * R0 * 1.1; }; o.zt = 1; o.ox = o.oy = 0; o.held = false; const fade = (q, v) => { q.set.group.children.forEach(m => { m.material.transparent = v < 1; }); q.set.uni.fade.value = v; };
        ring(s, -dir * 1.9); s.yaw = s.yh = PI - dir * 1.9; fade(s, 0); const a = fly(o, 620, u => { const e = io(u) * 1.9 * dir; ring(o, e); o.yaw = f0 + e; fade(o, 1 - u * u); }).then(() => { o.free(); if (G.old === o) G.old = null; }), b = fly(s, 700, u => { const e = (1 - ease(u)) * -1.9 * dir; ring(s, e); s.yaw = PI + e; fade(s, Math.min(1, u * 1.8)); }).then(() => { s.goal = PI; }); return Promise.all([a, b]); },
      turn, get state() { return G && G.now; }, get racks() { return list; } };
    document.documentElement.classList.add('lk3d-on'); visible(); settle(); }).catch(settle);
  cv.addEventListener('webglcontextlost', e => { e.preventDefault(); flat(); });
  function flat() { settle(); delete window.LK3D; document.documentElement.classList.remove('lk3d-on'); if (!G) return; G.stage.classList.remove('is3d', 'leaving'); G.c.remove(); G.flip.remove(); G.stage.querySelector('.lk-hint').textContent = G.hint; const f = [G.old, G.now]; G.old = G.now = null; f.forEach(s => s?.fly?.ok()); }   // the graphics card gave up: back to the flat rack
}
})();
