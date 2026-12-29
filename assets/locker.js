// The locker room: a click on a shirt brings it from the rack to the front, turns it to its back
// (name and number) and opens the player's card beside it. Arrows, the keyboard or a swipe move to the
// next shirt; Esc, the close button or a click on the room puts it back.
(() => {
  const lockers = [...document.querySelectorAll('.locker')], later = [...document.querySelectorAll('template.lk-later')];
  if (!lockers.length && !later.length) return;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const me = document.querySelector('script[src*="locker.js"]');
  const DIGITS = new URL('kit/n/', me ? me.src : location.href).href, DIGITS_GK = new URL('kit/n-gk/', me ? me.src : location.href).href, KIT_V = (document.querySelector('.locker')?.dataset.kitv) || '';
  // the digits this page's shirts need are fetched at once (not when a shirt opens), decoded, and kept:
  // an opened shirt shows copies of these, which the browser draws straight from memory
  const FIG = new Map(), figSrc = (gk, d) => `${gk ? DIGITS_GK : DIGITS}${d}.webp?v=${KIT_V}`;
  const need = new Set();
  [...document.querySelectorAll('.locker-data'), ...later.flatMap(t => [...t.content.querySelectorAll('.locker-data')])].forEach(el => { try { JSON.parse(el.textContent).forEach(p => { if (p.num) String(p.num).split('').forEach(d => need.add(figSrc(p.gk, d))); }); } catch (e) {} });
  need.forEach(src => { const i = new Image(); i.fetchPriority = 'high'; i.decoding = 'async'; i.src = src; i.decode?.().catch(() => {}); FIG.set(src, i); });
  const MONTHS = d => d.split('-').reverse().map(Number).join('.');
  const age = born => { const [y, m, d] = born.split('-').map(Number), t = new Date();
    return t.getFullYear() - y - ((t.getMonth() + 1 < m || (t.getMonth() + 1 === m && t.getDate() < d)) ? 1 : 0); };

  // one stage for the page, filled with whichever shirt is open
  const stage = document.createElement('div');
  stage.className = 'lk-stage';
  stage.hidden = true;
  stage.setAttribute('role', 'dialog');
  stage.setAttribute('aria-modal', 'true');
  stage.innerHTML = `
    <div class="lk-shirtbox">
      <button type="button" class="lk-btn lk-prev" aria-label="השחקן הקודם"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      <div class="lk-move"><div class="lk-shirt">
        <div class="lk-face front"><svg viewBox="0 0 200 240" aria-hidden="true"><use/></svg><span class="num"></span></div>
        <div class="lk-face back"><svg viewBox="0 0 200 240" aria-hidden="true"><use/></svg><span class="lk-name"></span><span class="num"></span><span class="lk-pos"></span></div>
      </div></div>
      <button type="button" class="lk-btn lk-next" aria-label="השחקן הבא"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M15 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      <p class="lk-count" aria-live="polite" dir="ltr"></p>
    </div>
    <section class="lk-card" aria-live="polite">
      <p class="lk-kicker"><span class="lk-team"></span><span class="lk-posk"></span></p>
      <figure class="lk-photo" hidden><img alt="" decoding="async"></figure>
      <div class="lk-head"><span class="num"></span><div><h2 id="lk-title"></h2><p class="lat-n" lang="en" dir="ltr"></p></div></div>
      <dl></dl>
      <div class="lk-links"></div>
      <p class="lk-src"></p>
      <p class="lk-credit" hidden></p>
      <p class="lk-hint">מעבר בין שחקנים: החצים, המקלדת או החלקה על החולצה.</p>
    </section>
    <button type="button" class="lk-btn lk-close" aria-label="סגירה"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></button>`;
  stage.setAttribute('aria-labelledby', 'lk-title');
  document.body.append(stage);
  // two layers: .lk-move slides and fades, .lk-shirt only turns (fading a turning layer would flatten it and show its front mirrored)
  const shirt = stage.querySelector('.lk-shirt'), move = stage.querySelector('.lk-move'), box = stage.querySelector('.lk-shirtbox');
  let L = null, k = 0, opener = null, solid = false, shut = false;   // solid: this shirt is the 3D one (locker3d.js)

  function fill() {
    const p = L.data[k], kit = p.gk ? '-gk' : '';
    stage.classList.toggle('gk', p.gk);
    stage.querySelector('.front use').setAttribute('href', '#lk-front' + kit);
    stage.querySelector('.back use').setAttribute('href', '#lk-back' + kit);
    // the kit's front carries no number; its back has the club's own figures (assets/kit/n), the goalkeepers' drawn shirt plain ones
    stage.querySelector('.front .num').textContent = '';
    const back = stage.querySelector('.back .num');
    back.classList.toggle('digits', !!p.num);
    if (p.num) {   // gold figures on the outfield shirt, white ones on the goalkeeper's
      back.replaceChildren(...String(p.num).split('').map(d => { const src = figSrc(p.gk, d), i = FIG.get(src)?.cloneNode() || Object.assign(new Image(), { src }); i.alt = ''; i.decoding = 'sync'; return i; }));
      back.setAttribute('aria-label', p.num);
    } else { back.textContent = p.num || ''; back.removeAttribute('aria-label'); }
    // the full name on the back: first name(s) above, the surname below, sized by the longer line (--len also sizes the position)
    const nm = stage.querySelector('.lk-name'), words = p.n.split(' '), lines = words.length > 1 ? [words.slice(0, -1).join(' '), words[words.length - 1]] : [p.n];
    nm.replaceChildren(...lines.map(t => Object.assign(document.createElement('span'), { textContent:t })));
    nm.parentNode.style.setProperty('--len', Math.max(...lines.map(t => t.length), 4));
    stage.querySelector('.lk-pos').textContent = p.num ? '' : p.pos;
    stage.querySelector('.lk-team').textContent = L.team;
    stage.querySelector('.lk-posk').textContent = p.pos;
    stage.querySelector('.lk-head .num').textContent = p.num || '';
    const h = stage.querySelector('#lk-title');
    h.textContent = p.n;
    if (p.cap) h.insertAdjacentHTML('beforeend', '<span class="lk-captain">קפטן</span>');
    stage.querySelector('.lat-n').textContent = p.lat;
    const dl = stage.querySelector('dl'), rows = [];
    if (p.pos) rows.push(['עמדה', p.tm_pos || p.pos]);
    if (p.num) rows.push(['מספר', p.num]);
    if (p.born) rows.push(['נולד', `${MONTHS(p.born)} (בן ${age(p.born)})`]);
    // from Transfermarkt, where the site has it
    for (const [label, key] of [['לאום', 'nat'], ['גובה', 'height'], ['רגל חזקה', 'foot'], ['חוזה עד', 'contract'], ['שווי שוק', 'value']])
      if (p[key]) rows.push([label, p[key]]);
    rows.push(['קבוצה', L.team]);
    dl.replaceChildren(...rows.flatMap(([a, b]) => { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = a; dd.textContent = b; return [dt, dd]; }));
    if (p.path.length) {
      const dt = document.createElement('dt'), dd = document.createElement('dd'), ol = document.createElement('ol');
      dt.textContent = 'המסלול'; ol.className = 'lk-path';
      for (const s of p.path) { const li = document.createElement('li'); li.innerHTML = '<span class="num"></span>'; li.firstChild.textContent = s.s; li.append(s.t); ol.append(li); }
      dd.append(ol); dl.append(dt, dd);
    }
    stage.querySelector('.lk-src').textContent = p.src || '';
    // his photo, whole, pops in when the site has one
    const fig = stage.querySelector('.lk-photo'), img = fig.querySelector('img'), cr = stage.querySelector('.lk-credit');
    fig.hidden = !p.ph; cr.hidden = !p.ph || !p.ph.c;
    if (p.ph) {
      img.src = p.ph.s; img.alt = p.n; img.style.aspectRatio = `1 / ${p.ph.r}`;
      const ca = Object.assign(document.createElement('a'), { href:p.ph.p, target:'_blank', rel:'noopener', textContent:p.ph.c });
      cr.replaceChildren('צילום: ', ca);
      if (!still) fig.animate([{ transform:'scale(.4)', opacity:0 }, { transform:'scale(1.08)', opacity:1, offset:.7 }, { transform:'scale(1)' }],
                              { duration:520, delay:220, easing:'cubic-bezier(.3,.7,.3,1)', fill:'backwards' });
    } else img.removeAttribute('src');
    const links = stage.querySelector('.lk-links');
    links.replaceChildren();
    for (const [href, label] of [[p.review, 'לסיקור'], [p.player, 'לעמוד השחקן']]) {
      if (!href) continue;
      const a = document.createElement('a'); a.href = href; a.textContent = label; links.append(a);
    }
    stage.querySelector('.lk-count').textContent = `${k + 1} / ${L.data.length}`;
    L.buttons.forEach((b, i) => b.classList.toggle('away', i === k));
  }

  function open(locker, i, from) {
    // pressed in the moment before the 3D shirts arrive: it opens as soon as they do (or the flat ones are shown)
    if (document.documentElement.classList.contains('lk3d-wait')) { addEventListener('lk3d-ready', () => open(locker, i, from), { once:true }); setTimeout(() => window.LK3D_SETTLE?.(), 1500); return; }
    L = locker; k = i; opener = from;
    // nothing left over from the last time (the fade-out kept the stage at no opacity, so it opened unseen and blocked the page)
    [shirt, move, stage].forEach(x => x.getAnimations().forEach(a => a.cancel()));
    fill();
    stage.hidden = false;
    document.documentElement.classList.add('lk-open');
    stage.querySelector('.lk-close').focus({ preventScroll:true });
    solid = !!window.LK3D;
    if (solid) { LK3D.open(L.data[k], from); stage.animate([{ opacity:0 }, { opacity:1 }], { duration:260 }); return; }
    if (still) { shirt.style.transform = 'rotateY(180deg)'; return; }
    // from the rack to the front: the shirt flies from where it hangs, growing, and turns to its back
    const a = from.querySelector('.tee').getBoundingClientRect(), b = shirt.getBoundingClientRect();
    const dx = a.left + a.width / 2 - (b.left + b.width / 2), dy = a.top + a.height / 2 - (b.top + b.height / 2), s = a.width / b.width;
    shirt.animate([{ transform:`translate(${dx}px, ${dy}px) scale(${s}) rotateY(0deg)` },
                   { transform:'translate(0, -4%) scale(1.04) rotateY(40deg)', offset:.45 },
                   { transform:'rotateY(180deg)' }],
                  { duration:950, easing:'cubic-bezier(.25,.7,.25,1)', fill:'forwards' });
    stage.animate([{ opacity:0 }, { opacity:1 }], { duration:300 });
  }

  function close() {
    if (stage.hidden) return;
    const done = () => { stage.hidden = true; document.documentElement.classList.remove('lk-open'); L.buttons.forEach(b => b.classList.remove('away'));
      [shirt, move, stage].forEach(x => x.getAnimations().forEach(a => a.cancel())); shirt.style.transform = '';
      // the focus goes back to the shirt (for the keyboard), but the shirt goes back to its place in the row: it is not lifted in front of the others
      const btn = L.buttons[k]; btn.classList.add('quiet'); btn.focus({ preventScroll:true });
      btn.addEventListener('blur', () => btn.classList.remove('quiet'), { once:true }); };
    if (solid && window.LK3D) { if (shut) return; shut = true; stage.classList.add('leaving'); LK3D.close(L.buttons[k]).then(() => { shut = false; stage.classList.remove('leaving'); done(); }); return; }
    if (still) return done();
    const a = L.buttons[k].querySelector('.tee').getBoundingClientRect(), b = shirt.getBoundingClientRect();
    shirt.getAnimations().forEach(x => x.cancel());
    const dx = a.left + a.width / 2 - (b.left + b.width / 2), dy = a.top + a.height / 2 - (b.top + b.height / 2), s = a.width / b.width;
    L.buttons[k].classList.remove('away');
    shirt.animate([{ transform:'rotateY(180deg)' }, { transform:`translate(${dx}px, ${dy}px) scale(${s}) rotateY(360deg)` }],
                  { duration:600, easing:'cubic-bezier(.5,0,.75,0)', fill:'forwards' });
    stage.animate([{ opacity:1 }, { opacity:0 }], { duration:600, easing:'ease-in', fill:'forwards' }).finished.then(done, done);
  }

  // to the next shirt: the one in front swings away to its side, the next swings in from the other side, already turned
  let busy = false;
  function go(step) {
    if (busy || shut || !L) return;
    const n = (k + step + L.data.length) % L.data.length;
    if (solid && window.LK3D) { busy = true; k = n; fill(); LK3D.swap(L.data[k], step > 0 ? 1 : -1).finally(() => { busy = false; }); return; }
    if (still) { k = n; fill(); shirt.style.transform = 'rotateY(180deg)'; return; }
    busy = true;
    shirt.getAnimations().forEach(a => a.cancel());
    const side = step > 0 ? -1 : 1;   // right to left: the next shirt waits on the left
    const out = { duration:260, easing:'ease-in', fill:'forwards' }, back = { duration:420, easing:'cubic-bezier(.2,.8,.3,1)', fill:'forwards' };
    shirt.animate([{ transform:'rotateY(180deg)' }, { transform:`rotateY(${180 - side * 60}deg)` }], out);
    move.animate([{ transform:'none', opacity:1 }, { transform:`translateX(${-side * 70}%)`, opacity:0 }], out).finished.then(() => {
      k = n; fill();
      shirt.animate([{ transform:`rotateY(${180 + side * 60}deg)` }, { transform:'rotateY(180deg)' }], back);
      return move.animate([{ transform:`translateX(${side * 70}%)`, opacity:0 }, { transform:'none', opacity:1 }], back).finished;
    }).finally(() => { busy = false; });
  }

  function add(el) {
    const data = JSON.parse(el.nextElementSibling.textContent);
    const buttons = [...el.querySelectorAll('.hang')];
    const locker = { data, buttons, team: el.dataset.team };
    buttons.forEach(b => b.addEventListener('click', () => open(locker, +b.dataset.k, b)));
  }
  lockers.forEach(add);
  // the teams page puts a team's locker in the page only when that team is chosen (see below)
  document.addEventListener('locker:add', ev => add(ev.target));
  stage.querySelector('.lk-close').addEventListener('click', close);
  stage.querySelector('.lk-next').addEventListener('click', () => go(1));
  stage.querySelector('.lk-prev').addEventListener('click', () => go(-1));
  stage.addEventListener('click', ev => { if (ev.target === stage) close(); });
  addEventListener('keydown', ev => {
    if (stage.hidden) return;
    if (ev.key === 'Escape') close();
    else if (ev.key === 'ArrowLeft') go(1);    // in Hebrew the next one is to the left
    else if (ev.key === 'ArrowRight') go(-1);
    else if (ev.key === 'Tab') {   // keep the keyboard inside the open card
      const f = [...stage.querySelectorAll('button, a[href]')], first = f[0], last = f[f.length - 1];
      if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
      else if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
    }
  });
  // a swipe on the shirt moves the shirts the way the finger goes: to the right brings the next one in from the left, as the arrows do
  let x0 = null;
  box.addEventListener('pointerdown', ev => { x0 = ev.clientX; });
  box.addEventListener('pointerup', ev => { if (x0 === null || solid) return; const dx = ev.clientX - x0; x0 = null; if (Math.abs(dx) > 50) go(dx > 0 ? 1 : -1); });
  box.addEventListener('pointercancel', () => { x0 = null; });
})();

// The teams page: one team at a time. The address's #team picks it (so every link to a team still works);
// the picker above switches between them. Without JS every team is simply shown one after another.
(() => {
  const panels = [...document.querySelectorAll('.team-panel')];
  if (!panels.length) return;
  const ids = new Set(panels.map(p => p.id)), chips = [...document.querySelectorAll('.team-picker a[data-team]')];
  const fallback = ids.has('barca-atletic') ? 'barca-atletic' : panels[0].id;
  function show(id, scroll) {
    if (!ids.has(id)) id = fallback;
    panels.forEach(p => { p.hidden = p.id !== id; });
    chips.forEach(c => c.toggleAttribute('aria-current', c.dataset.team === id) || c.removeAttribute('aria-current'));
    chips.forEach(c => { if (c.dataset.team === id) c.setAttribute('aria-current', 'true'); });
    const panel = document.getElementById(id);
    panel.querySelectorAll('template.lk-later').forEach(t => {   // this team's locker, put in the page the first time it is shown
      t.replaceWith(t.content.cloneNode(true));
      panel.querySelectorAll('.locker').forEach(el => el.dispatchEvent(new Event('locker:add', { bubbles:true })));
    });
    panel.querySelectorAll('.band').forEach(b => b.classList.add('is-open'));
    if (scroll) panel.scrollIntoView({ block:'start', behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
  chips.forEach(c => c.addEventListener('click', ev => { ev.preventDefault(); history.pushState(null, '', '#' + c.dataset.team); show(c.dataset.team, true); }));
  addEventListener('popstate', () => show(location.hash.slice(1), false));
  addEventListener('hashchange', () => { const id = location.hash.slice(1); if (ids.has(id)) show(id, true); });
  const first = location.hash.slice(1);
  show(first, ids.has(first));
})();

// Each row holds two racks side by side. When they would not fit, the shirts of that row are made a little
// smaller (down to 72%) so every shirt stays in view; on screens narrower still, the racks scroll sideways.
(() => {
  const fit = (row) => {
    const racks = [...row.querySelectorAll('.rack')];
    if (!row.clientWidth) return;
    const size = z => racks.forEach(r => { r.style.zoom = z; const s = r.nextElementSibling; if (s) s.style.zoom = z; });   // the rack and its still picture
    size('');
    if (getComputedStyle(row).flexDirection === 'column') return;
    const gap = parseFloat(getComputedStyle(row).columnGap) || 0;
    const need = racks.reduce((s, r) => s + r.scrollWidth, 0) + gap * (racks.length - 1);
    const s = Math.max(0.72, Math.min(1, (row.clientWidth - 2) / need));
    if (s < 1) size(s.toFixed(3));
  };
  const ro = new ResizeObserver(es => es.forEach(x => fit(x.target)));
  document.querySelectorAll('.lrow').forEach(r => ro.observe(r));
})();
