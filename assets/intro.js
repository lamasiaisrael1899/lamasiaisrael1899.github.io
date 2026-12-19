(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const intro = document.getElementById('intro');
  const mark = document.querySelector('.float .brand img');   // the full logo's home in the menu

  // one way: once the opening has been scrolled past it leaves the page; it plays again on every entry
  history.scrollRestoration = 'manual';   // a reload starts from the top, at the opening
  addEventListener('pageshow', e => { if (e.persisted && !intro.isConnected) location.reload(); });   // back button: play it again
  // once a visit: a later entry skips it (the page head has already hidden it, before the first paint)
  const again = document.documentElement.classList.contains('no-intro');
  try { sessionStorage.setItem('intro-seen', '1'); } catch (e) {}
  if (location.hash || again) {
    intro.remove();
    const t = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (t) requestAnimationFrame(() => t.scrollIntoView({ block:'start', behavior:'instant' }));
    return;
  }
  // show the big logo only once every layer is loaded and decoded, so it never appears piece by piece
  const stageEl = document.getElementById('stage');
  const ready = () => stageEl.classList.add('ready');
  try { sessionStorage.removeItem('logo-back'); } catch (e) {}   // the grow animation's flag (read in the page head) is used once
  Promise.all([...stageEl.querySelectorAll('img[data-depth]')].map(img => img.decode().catch(() => {}))).then(ready);
  setTimeout(ready, 4000);   // on a very slow connection, don't keep the screen empty forever

  let locked = false;
  if (!reduce) mark.style.opacity = 0;   // the menu's logo slot stays empty until the flight lands in it
  function lock() {
    if (locked) return;   // only once: a scroll or mouse move in the last moment of the dive would otherwise call it again, and fly a second logo
    locked = true;
    document.documentElement.classList.remove('intro-on');
    const h = intro.offsetHeight;
    intro.remove();
    scrollTo({ top: Math.max(0, scrollY - h), behavior:'instant' });   // the page under it stays exactly where it was
    if (!reduce) fly();
  }
  document.getElementById('intro-skip')?.addEventListener('click', () => lock());   // straight to the page, at once
  if (reduce) addEventListener('scroll', function watch() {   // reduced motion: the opening just scrolls by
    if (scrollY >= intro.offsetTop + intro.offsetHeight - 1) { removeEventListener('scroll', watch); lock(); }
  }, { passive:true });

  // the whole logo flies from the middle of the screen into its place in the menu
  function fly() {
    const to = mark.getBoundingClientRect();
    // it rises from where the dive ended, already smaller than the opening's logo, and leaves at once:
    // it never stands over the landing card, so the motto under it is never covered
    const big = Math.min(innerHeight * 0.36, innerWidth * 0.5 * 2000 / 1938);
    const s = big / to.height;
    const dx = innerWidth / 2 - to.width * s / 2 - to.left;
    const dy = innerHeight / 2 - big / 2 - to.top;
    const f = mark.cloneNode();
    f.className = 'fly';
    f.style.cssText = `position:fixed;left:${to.left}px;top:${to.top}px;width:${to.width}px;height:${to.height}px;transform-origin:0 0;z-index:70;pointer-events:none`;
    document.body.append(f);
    mark.style.opacity = 0;
    const from = `translate(${dx}px, ${dy}px) scale(${s})`;
    f.animate([
      { transform: from + ' scale(.92)', opacity: 0 },
      { transform: from, opacity: 1, offset: .12 },
      { transform: 'none', opacity: 1 }
    ], { duration: 760, easing: 'cubic-bezier(.16, 1, .3, 1)' }).finished.then(() => { mark.style.opacity = ''; f.remove(); });
  }

  if (reduce) return;

  // any scroll at all plays the whole dive by itself, then the page locks: no half-way states
  const DUR = 1100;
  let t0 = 0;
  document.documentElement.classList.add('intro-on');
  function go() { if (!t0) { t0 = performance.now(); kick(); } }
  const KEYS = ['ArrowDown', 'PageDown', 'End', ' ', 'Spacebar'];
  let ty0 = null;
  addEventListener('wheel', e => { if (locked) return; e.preventDefault(); if (e.deltaY > 0) go(); }, { passive:false });
  addEventListener('keydown', e => { if (!locked && KEYS.includes(e.key)) { e.preventDefault(); go(); } });
  addEventListener('touchstart', e => { ty0 = e.touches[0].clientY; }, { passive:true });
  addEventListener('touchmove', e => {
    if (locked) return;
    e.preventDefault();
    if (ty0 !== null && ty0 - e.touches[0].clientY > 8) go();
  }, { passive:false });
  const stage = document.getElementById('stage');
  const veil  = document.getElementById('veil');
  const hint  = document.getElementById('hint');
  const layers = [...stage.querySelectorAll('img[data-depth]')].map(el => ({ el, d: +el.dataset.depth }));
  const medallion = layers[3].el;
  const real = stage.querySelector('.real');   // photo version of the medallion, same box
  // The photo is also drawn outside the zooming logo, at its true on-screen size on every frame. Phones keep a
  // zoomed layer as the small picture they first drew and just stretch it, which blurred the photo; an image
  // whose real width and height change is drawn again at full resolution each time, as sharp as on a computer.
  const sharp = real.cloneNode();
  sharp.className = 'real-sharp';
  sharp.alt = '';
  veil.before(sharp);

  let tx = 0, ty = 0, x = 0, y = 0;   // pointer target / eased value, range -1..1
  let p = 0;                          // dive progress 0..1
  let running = false;

  function onPoint(nx, ny) { tx = Math.max(-1, Math.min(1, nx)); ty = Math.max(-1, Math.min(1, ny)); kick(); }
  addEventListener('pointermove', e => onPoint(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1), { passive:true });
  // phone tilt (Android gives it freely; iOS needs a permission prompt, so it simply stays still there)
  addEventListener('deviceorientation', e => {
    if (e.gamma == null) return;
    onPoint(e.gamma / 25, (e.beta - 45) / 25);
  }, { passive:true });
  addEventListener('scroll', kick, { passive:true });
  addEventListener('resize', kick);

  function kick() { if (!running) { running = true; requestAnimationFrame(frame); } }

  function frame() {
    if (locked) { running = false; return; }
    x += (tx - x) * 0.08;
    y += (ty - y) * 0.08;

    const pt = t0 ? Math.min(1, (performance.now() - t0) / DUR) : 0;
    p = pt;

    // dive: scale around the medallion until it covers the screen
    const medW = medallion.getBoundingClientRect().width / currentScale || 1;
    const need = Math.hypot(innerWidth, innerHeight) / medW * 1.15;
    const e = p * p * (3 - 2 * p);                       // smoothstep
    currentScale = 1 + (need - 1) * e;
    // glide the medallion (the transform origin) to the screen centre while zooming
    const h = stage.offsetHeight;
    const dy = innerHeight / 2 - ((innerHeight - h) / 2 + 0.8526 * h);
    stage.style.transform = `translate3d(0, ${(dy * e).toFixed(1)}px, 0) scale(${currentScale})`;

    const unit = stage.offsetWidth * 0.012 * (1 - e);   // parallax fades out while diving
    for (const { el, d } of layers) {
      const lift = el === medallion ? 0 : e * d * 40;     // front layers slide away faster
      el.style.transform = `translate3d(${(-x * d * unit).toFixed(2)}px, ${(-y * d * unit + lift).toFixed(2)}px, 0)`;
      if (el !== medallion) el.style.opacity = (1 - Math.max(0, (e - 0.35) / 0.4)).toFixed(3);
    }
    real.style.transform = medallion.style.transform;
    const realOn = Math.max(0, Math.min(1, (e - 0.3) / 0.35));   // drawing turns real, fully real before the veil
    if (realOn > 0) {
      const b = real.getBoundingClientRect();   // where the zoomed medallion is on screen right now
      sharp.style.cssText = `left:${b.left.toFixed(1)}px;top:${b.top.toFixed(1)}px;width:${b.width.toFixed(1)}px;height:${b.height.toFixed(1)}px;opacity:${realOn.toFixed(3)}`;
    } else sharp.style.opacity = 0;
    veil.style.opacity = Math.max(0, (p - 0.82) / 0.18).toFixed(3);
    hint.style.opacity = p > 0.02 ? 0 : '';
    if (p > 0.02) hint.style.animation = 'none';   // a dive started while the hint was still rising in: let it fade out at once

    if (p === 1) { running = false; setTimeout(lock, 120); return; }   // fully crimson: hand over to the site
    const settled = Math.abs(tx - x) < 0.001 && Math.abs(ty - y) < 0.001 && !t0;
    if (settled) { running = false; return; }            // idle: no work at all
    requestAnimationFrame(frame);
  }
  let currentScale = 1;
  kick();
})();
