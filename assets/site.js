// Every knitted band is a scarf: it unrolls each time it comes into view, by scrolling or by arriving from a link,
// and rolls back up once it is fully off screen. It starts the moment its edge shows,
// so the screen is never left empty.
// Without JS or with reduced motion it is simply open.
(() => {
  const parts = [...document.querySelectorAll('.band:not(.top-band), main .rib')];
  const open = el => el.classList.add('is-open');
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || !('ResizeObserver' in window) || !Element.prototype.animate) return parts.forEach(open);
  const knitted = new WeakSet();
  let fromCard = null;
  try { fromCard = sessionStorage.getItem('card'); sessionStorage.removeItem('card'); } catch (e) {}
  const head = fromCard && document.querySelector('main .page-head');
  if (head) {   // arriving from a player's card: their page head is carried over from the card, so it is simply there
    open(head); knitted.add(head);
    head.style.viewTransitionName = 'player-card';
    head.querySelector('h1').style.viewTransitionName = 'player-name';
    setTimeout(() => { head.style.viewTransitionName = head.querySelector('h1').style.viewTransitionName = ''; }, 1000);
  }
  const T = { duration:560, easing:'cubic-bezier(.16,1,.3,1)', fill:'backwards' };
  function unroll(el, delay) {
    const w = el.offsetWidth;
    open(el);
    el.animate([{ clipPath:'inset(0 0 0 100%)' }, { clipPath:'inset(0 0 0 0)' }], { ...T, delay });
    if (!el.classList.contains('band')) return;   // thin rib stripes just open
    if (!knitted.has(el)) {   // the first time a band arrives its stitches are knitted in, row by row from the top
      knitted.add(el);
      const rows = Math.ceil((el.offsetHeight + 88) / 14);
      el.animate([{ clipPath:'inset(0 0 100% 0)' }, { clipPath:'inset(0 0 0 0)' }],
                 { pseudoElement:'::before', duration:420, easing:`steps(${rows}, end)`, delay:delay + 80, fill:'backwards' });
    }
    const r = document.createElement('i');
    r.className = 'roll'; r.setAttribute('aria-hidden', 'true');
    el.append(r);
    r.animate([{ transform:`translateX(${w - 26}px)` }, { transform:'translateX(0)' }], { ...T, delay }).finished
      .then(() => r.animate([{ opacity:1 }, { opacity:0 }], 250).finished).then(() => r.remove(), () => {});
  }
  function rollUp(el) {   // off screen, so nobody sees it: just reset for the next visit
    el.getAnimations({ subtree:true }).forEach(a => a.cancel());
    el.querySelector(':scope > .roll')?.remove();
    el.classList.remove('is-open');
  }
  // checked straight from each band's position: the browser's own visibility observer reads through the clipping and can miss a band
  let queued = false;
  function check() {
    queued = false;
    let i = 0;
    for (const el of parts) {
      const r = el.getBoundingClientRect(), seen = r.bottom > 0 && r.top < innerHeight, isOpen = el.classList.contains('is-open');
      if (seen && !isOpen) unroll(el, i++ * 50);   // once open it stays open: scrolling back never meets an empty band
    }
  }
  const soon = () => { if (!queued) { queued = true; requestAnimationFrame(check); } };
  addEventListener('scroll', soon, { passive:true });
  addEventListener('resize', soon);
  new ResizeObserver(soon).observe(document.body);   // the page changing height, e.g. when the opening leaves
  soon();
})();

// Settings: the gear opens the colour choice; the choice is kept on this device.
(() => {
  const btn = document.querySelector('.gear'), panel = document.getElementById('settings');
  if (!btn || !panel) return;
  const show = open => {
    panel.hidden = !open; btn.setAttribute('aria-expanded', String(open)); if (!open) undo();
  };
  btn.addEventListener('click', () => show(panel.hidden));
  document.addEventListener('click', e => {   // a click outside only closes the panel: it does not also open what was under it
    if (!panel.hidden && !panel.contains(e.target) && !btn.contains(e.target)) { e.preventDefault(); e.stopPropagation(); show(false); }
  }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !panel.hidden) { show(false); btn.focus(); } });
  let saved = null;
  try { saved = localStorage.getItem('theme'); } catch (e) {}
  for (const r of panel.querySelectorAll('input[name=theme]')) {
    r.checked = r.value === (saved || 'auto');
    r.addEventListener('change', () => {
      try { r.value === 'auto' ? localStorage.removeItem('theme') : localStorage.setItem('theme', r.value); } catch (e) {}
      window.setTheme();
    });
  }
  for (const r of panel.querySelectorAll('input[name=tone]')) {
    r.checked = r.value === document.documentElement.dataset.tone;
    r.addEventListener('change', () => {
      try { r.value === 'blend' ? localStorage.setItem('tone', 'blend') : localStorage.removeItem('tone'); } catch (e) {}
      window.setTheme();
    });
  }
  // a shirt is only tried on until it is confirmed: closing the panel without confirming puts the old one back
  let kit = null;
  try { kit = localStorage.getItem('kit'); } catch (e) {}
  const kits = panel.querySelectorAll('input[name=kit]'), ok = panel.querySelector('.kit-ok');
  const wornKit = () => { for (const r of kits) r.checked = r.value === (['third', 'black'].includes(kit) ? kit : 'home'); };
  wornKit();
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  for (const r of kits) r.addEventListener('change', () => {
    window.kitPick = r.value; if (ok) ok.hidden = false;
    if (still.matches || !document.startViewTransition) return window.setTheme();
    r.nextElementSibling.animate([{ rotate:'0deg' }, { rotate:'7deg', offset:.2 }, { rotate:'-5deg', offset:.45 }, { rotate:'2.5deg', offset:.7 }, { rotate:'0deg' }],
                                 { duration:900, easing:'ease-out' });   // the shirt swings on its hanger as it is taken
    document.documentElement.classList.add('rewear');
    document.startViewTransition(() => window.setTheme()).finished.finally(() => document.documentElement.classList.remove('rewear'));
  });
  if (ok) ok.addEventListener('click', e => {   // confirming keeps it and goes back to the opening, to see the new shirt from the start
    try { window.kitPick === 'home' ? localStorage.removeItem('kit') : localStorage.setItem('kit', window.kitPick); } catch (e) {}
    window.kitPick = null;   // kept now, so closing the panel on the way out does not undo it
    if (matchMedia('(prefers-reduced-motion: reduce)').matches || !Element.prototype.animate) return;
    e.preventDefault();
    const c = document.createElement('div');
    c.className = 'band reknit'; c.setAttribute('aria-hidden', 'true');
    document.body.append(c);
    c.animate([{ clipPath:'inset(0 0 100% 0)' }, { clipPath:'inset(0 0 0 0)' }],
              { duration:700, easing:`steps(${Math.ceil(innerHeight / 14)}, end)`, fill:'forwards' })
      .finished.then(() => { location.href = ok.href; });
  });
  function undo() { if (!window.kitPick) return; window.kitPick = null; wornKit(); window.setTheme(); if (ok) ok.hidden = true; }
})();

// A living cloth: the weave sits a little deeper than the words as the page scrolls.
// Only bands on screen do any work; with reduced motion the cloth stays still.
(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const bands = [...document.querySelectorAll('.band:not(.top-band)')];
  for (const b of bands) b.classList.add('alive');

  let queued = false;
  function frame() {
    queued = false;
    const vh = innerHeight;
    for (const b of bands) {
      const r = b.getBoundingClientRect(), on = r.bottom > 0 && r.top < vh;
      if (!on) continue;
      const mid = r.top + r.height / 2 - vh / 2;
      b.style.setProperty('--depth', Math.max(-40, Math.min(40, mid * -0.08)).toFixed(1) + 'px');
    }
  }
  const soon = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };
  addEventListener('scroll', soon, { passive:true });
  addEventListener('resize', soon);
  soon();
})();

// A player's card grows into the head of their page: the clicked card and the page head share a name across the link.
(() => {
  if (!('onpageswap' in window)) return;
  const clear = () => document.querySelectorAll('.plate a').forEach(a => { a.style.viewTransitionName = ''; a.querySelector('h3').style.viewTransitionName = ''; });
  document.addEventListener('click', e => {
    const a = e.target.closest('.plate a');
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    clear();
    a.style.viewTransitionName = 'player-card';
    a.querySelector('h3').style.viewTransitionName = 'player-name';
    try { sessionStorage.setItem('card', '1'); } catch (err) {}
  });
  // only the card carries over; every other link changes page as before
  addEventListener('pageswap', e => { let c = null; try { c = sessionStorage.getItem('card'); } catch (err) {} if (e.viewTransition && !c) e.viewTransition.skipTransition(); });
  addEventListener('pageshow', clear);   // coming back to this page, no card is still marked
})();

// Reading an article: the scarf stripe under the menu is knitted from right to left as you read, one stitch at a time.
(() => {
  const body = document.querySelector('main > article > .band:not(.page-head)'), rib = document.querySelector('.top-band .rib');
  if (!body || !rib) return;
  const read = document.createElement('i');
  read.className = 'read';
  rib.append(read); rib.classList.add('reading');
  let queued = false;
  function frame() {
    queued = false;
    const r = body.getBoundingClientRect(), p = Math.max(0, Math.min(1, (innerHeight - r.top) / r.height)), w = rib.offsetWidth;
    read.style.setProperty('--left', Math.round(w * (1 - p) / 12) * 12 + 'px');
  }
  const soon = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };
  addEventListener('scroll', soon, { passive:true });
  addEventListener('resize', soon);
  soon();
})();

// The menu logo leads home with a flourish: the logo grows from its corner to the middle of the screen,
// over the opening's background, and the home page's opening then starts exactly where it ends.
// The grown logo is built from the opening's own four layers (sharp at full size), fetched once the logo is pointed at, touched or focused.
(() => {
  const brand = document.querySelector('.float .brand');
  const mark = brand && brand.querySelector('img');
  if (!mark || matchMedia('(prefers-reduced-motion: reduce)').matches || !Element.prototype.animate) return;
  const dir = mark.getAttribute('src').replace('full.webp', '');   // the logo folder, from wherever this page sits
  const LAYERS = ['shield', 'captain', 'banner', 'medallion'];
  let imgs = null, busy = false;
  function load() {   // the four layers, as <img> elements already decoded (cached after the first time)
    if (!imgs) imgs = Promise.all(LAYERS.map(n => { const i = new Image(); i.className = n; i.alt = ''; i.src = dir + n + '.webp'; return i.decode().then(() => i); }));
    return imgs;
  }
  const warm = () => load().catch(() => {});
  for (const ev of ['pointerenter', 'touchstart', 'focus']) brand.addEventListener(ev, warm, { once:true, passive:true });

  brand.addEventListener('click', async e => {
    if (e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;   // new tab or window: leave it to the browser
    e.preventDefault();
    // one growing logo at a time; and nothing to do while the opening, or its logo's flight to the menu, is on screen
    if (busy || document.querySelector('.intro-on, .fly')) return;
    busy = true;
    const go = () => { try { sessionStorage.setItem('logo-back', '1'); } catch (err) {} location.href = brand.href; };
    // if the layers are not ready within a moment (very slow connection), simply go home without the animation
    const layers = await Promise.race([load(), new Promise(r => setTimeout(r, 1200))]).catch(() => null);
    if (!layers) return (location.href = brand.href);

    // the end box is the opening's own (.stage in site.css): centred, up to 72% of the screen height
    const h = Math.min(innerHeight * .72, innerWidth * .92 * 2000 / 1938), w = h * 1938 / 2000;
    const left = (innerWidth - w) / 2, top = (innerHeight - h) / 2;
    const from = mark.getBoundingClientRect();
    const bg = document.createElement('div');
    bg.className = 'logo-back';
    const big = document.createElement('div');
    big.className = 'logo-fly';
    big.style.cssText = `left:${left}px;top:${top}px;width:${w}px;height:${h}px`;
    big.append(...layers.map(i => i.cloneNode()));
    document.body.append(bg, big);
    mark.style.opacity = 0;

    // the movement: it starts from the logo's hover pose (slightly tilted), straightens as it grows,
    // goes a touch past its size and settles back, the way a real object lands rather than stopping dead
    const dx = from.left + from.width / 2 - (left + w / 2), dy = from.top + from.height / 2 - (top + h / 2);
    const k = from.height / h;
    bg.animate({ opacity: [0, 1] }, { duration: 600, easing: 'ease-out', fill: 'both' });
    big.animate([
      { transform: `translate(${dx}px, ${dy}px) scale(${k}) rotate(3deg)`, easing: 'cubic-bezier(.55,0,.2,1)' },
      { transform: 'translate(0, 0) scale(1.03) rotate(-1deg)', offset: .72, easing: 'cubic-bezier(.3,0,.3,1)' },
      { transform: 'translate(0, 0) scale(1) rotate(0deg)' }
    ], { duration: 1000, fill: 'both' }).finished.then(go);
  });

  // coming back to this page with the browser's back button: put the menu as it was
  addEventListener('pageshow', e => {
    if (!e.persisted) return;
    busy = false;
    document.querySelectorAll('.logo-back, .logo-fly').forEach(el => el.remove());
    mark.style.opacity = '';
  });
})();

// a player's photo: one of theirs at random on every visit, with that photo's credit
document.querySelectorAll('[data-photos]').forEach(box => {
  const ps = JSON.parse(box.dataset.photos), p = ps[Math.floor(Math.random() * ps.length)], img = box.querySelector('img');
  img.width = p.w; img.height = p.h; img.src = p.s;
  img.title = `צילום: ${p.a}${p.l ? ' · ' + p.l : ''}`;
  const a = box.querySelector('figcaption a');
  if (a) { a.href = p.p; a.textContent = p.a; box.querySelector('figcaption span').textContent = p.l ? ' · ' + p.l : ''; }
});

// the news column beside the articles: hide any item that would be cut off at the bottom
(() => {
  const box = document.querySelector('.press .newsbox');
  if (!box) return;
  const fit = () => {
    const items = box.querySelectorAll('.news li');
    items.forEach(li => li.hidden = false);
    if (getComputedStyle(box).contain.indexOf('size') < 0) return;
    const bottom = box.getBoundingClientRect().bottom;
    items.forEach(li => { if (li.getBoundingClientRect().bottom > bottom + 1) li.hidden = true; });
  };
  fit();
  addEventListener('resize', fit);
  addEventListener('load', fit);
})();

// Search: the magnifier opens a box that looks through players (Hebrew or Latin names), teams, reviews, articles, news,
// graduates, transfers and games. Results come as you type; small spelling slips and the different ways a foreign name
// is written in Hebrew (קסטרו / קאסטרו, פרננדס / פרננדז) still find it. Arrow keys move through the results, Enter opens one.
(() => {
  const btn = document.querySelector('.find'), dlg = document.getElementById('search');
  if (!btn || !dlg) return;
  const q = document.getElementById('search-q'), list = document.getElementById('search-results');
  const root = new URL('../', document.querySelector('script[src*="assets/site.js"]').src);
  const FINAL = { 'ך':'כ', 'ם':'מ', 'ן':'נ', 'ף':'פ', 'ץ':'צ' };
  // one spelling for the sounds Hebrew writes in more than one way
  const heb = w => w.replace(/[ךםןףץ]/g, c => FINAL[c]).replace(/[׳'`’]/g, '').replace(/ז/g, 'ס').replace(/ת/g, 'ט').replace(/כ/g, 'ק')
    .replace(/(.)\1+/g, '$1').replace(/(?!^)[אע]/g, '').replace(/ה$/, '').replace(/^ו(?=ו)/, '');
  const lat = w => w.replace(/l·l/g, 'll').replace(/ph/g, 'f').replace(/(.)\1+/g, '$1');
  const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/["״\-–.,:()]/g, ' ')
    .split(/\s+/).filter(Boolean).map(w => /[֐-׿]/.test(w) ? heb(w) : lat(w)).join(' ');
  function near(a, b) {   // at most one slip in a short word, two in a long one (insert, drop or change a letter)
    const max = a.length >= 7 ? 2 : a.length >= 4 ? 1 : 0;
    if (!max || Math.abs(a.length - b.length) > max) return false;
    let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i]; let best = i;
      for (let j = 1; j <= b.length; j++) { cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); best = Math.min(best, cur[j]); }
      if (best > max) return false;
      prev = cur;
    }
    return prev[b.length] <= max;
  }
  let data = null, sel = -1, shown = [];
  const load = () => data ? Promise.resolve(data) : fetch(new URL('assets/search.json', root)).then(r => r.json()).then(d => {
    data = d.map(x => { const name = norm(x.t + ' ' + x.l); return { ...x, name, all: norm(x.t + ' ' + x.l + ' ' + x.s), words: name.split(' ') }; });
    return data; });
  const ORDER = ['שחקן', 'קבוצה', 'בוגר', 'סיקור', 'כתבה', 'אקטואליה', 'משחק', 'הגעות ועזיבות'];
  function find(words) {
    let fuzzy = false;
    let hits = data.filter(x => words.every(w => x.all.includes(w)));
    if (!hits.length) {   // nothing as typed: allow a slip in each word, against the names
      fuzzy = true;
      hits = data.filter(x => words.every(w => x.all.includes(w) || x.words.some(t => near(w, t) || (t.length > w.length && near(w, t.slice(0, w.length))))));
    }
    const allWords = x => (x.all.split(' '));
    // whole words first, then names that hold the words, then names that start with them; the rest after
    const rank = x => (words.every(w => allWords(x).includes(w)) ? 0 : 4) + (words.every(w => x.name.includes(w)) ? 0 : 2) + (x.words.some(t => t.startsWith(words[0])) ? 0 : 1);
    hits.sort((a, b) => rank(a) - rank(b) || ORDER.indexOf(a.k) - ORDER.indexOf(b.k));
    const seen = new Set();   // one line per page: a player found as a squad member and as a review shows twice only if they are two pages
    return { fuzzy, hits: hits.filter(x => !seen.has(x.h + x.k) && seen.add(x.h + x.k)).slice(0, 24) };
  }
  function mark(i) {
    sel = i;
    shown.forEach((a, k) => a.setAttribute('aria-selected', k === sel));
    if (shown[sel]) { shown[sel].scrollIntoView({ block:'nearest' }); q.setAttribute('aria-activedescendant', shown[sel].id); }
    else q.removeAttribute('aria-activedescendant');
  }
  function show() {
    const words = norm(q.value).split(' ').filter(Boolean);
    list.replaceChildren(); shown = []; sel = -1;
    if (!data) return;
    if (!words.length) {   // before typing: where people usually go
      const li = document.createElement('li'); li.className = 'none';
      li.textContent = 'למשל: שם של שחקן (בעברית או באנגלית), קבוצה כמו "נוער א\'", מועדון של בוגר, או יריבה במשחק.';
      list.append(li); return;
    }
    const { fuzzy, hits } = find(words);
    if (!hits.length) { const li = document.createElement('li'); li.className = 'none'; li.textContent = 'לא נמצאו תוצאות'; list.append(li); return; }
    if (fuzzy) { const li = document.createElement('li'); li.className = 'none'; li.textContent = 'לא נמצא בדיוק כמו שנכתב. אולי התכוונתם ל:'; list.append(li); }
    hits.forEach((x, k) => {
      const li = document.createElement('li'), a = document.createElement('a');
      a.href = new URL(x.h, root).href; a.id = 'sr-' + k; a.setAttribute('role', 'option');
      a.innerHTML = '<span class="tag"></span><strong></strong><span class="meta"></span>';
      a.querySelector('.tag').textContent = x.k; a.querySelector('strong').textContent = x.t;
      a.querySelector('.meta').textContent = [x.s, x.l].filter(Boolean).join(' · ');
      a.addEventListener('click', () => dlg.close());
      li.append(a); list.append(li); shown.push(a);
    });
    mark(0);
  }
  list.setAttribute('role', 'listbox'); q.setAttribute('role', 'combobox'); q.setAttribute('aria-controls', list.id); q.setAttribute('aria-autocomplete', 'list');
  q.addEventListener('keydown', ev => {
    if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); if (shown.length) mark((sel + (ev.key === 'ArrowDown' ? 1 : -1) + shown.length) % shown.length); }
    else if (ev.key === 'Enter' && shown[sel]) { ev.preventDefault(); dlg.close(); location.href = shown[sel].href; }
  });
  btn.addEventListener('click', () => { dlg.showModal(); q.focus(); load().then(show); });
  q.addEventListener('input', () => load().then(show));
  dlg.addEventListener('click', ev => { if (ev.target === dlg) dlg.close(); });
  // "/" opens the search from anywhere on the page (not while typing in a field)
  addEventListener('keydown', ev => { if (ev.key === '/' && !/input|textarea|select/i.test(document.activeElement.tagName) && !dlg.open) { ev.preventDefault(); btn.click(); } });
})();

// Sharing a page: the device's own share sheet where there is one, otherwise WhatsApp, Telegram or copying the link.
document.querySelectorAll('.share').forEach(bar => {
  const { url, title } = bar.dataset, native = bar.querySelector('.share-native'), copy = bar.querySelector('.share-copy');
  if (navigator.share) { native.hidden = false; native.addEventListener('click', () => navigator.share({ title, url }).catch(() => {})); }
  copy.addEventListener('click', () => navigator.clipboard?.writeText(url).then(() => { copy.textContent = 'הקישור הועתק'; setTimeout(() => copy.textContent = 'העתקת קישור', 2000); }));
});

// Back to the top: shown on long pages once the reader is two screens down.
(() => {
  const b = document.querySelector('.to-top');
  if (!b || document.documentElement.scrollHeight < innerHeight * 3) return;
  const upd = () => { b.hidden = scrollY < innerHeight * 2; };
  addEventListener('scroll', upd, { passive:true }); upd();
  b.addEventListener('click', ev => { ev.preventDefault(); scrollTo({ top:0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); });
})();

// Arrivals and departures: choose a window, a team, a kind, or type a name or a club; the totals follow.
(() => {
  const f = document.getElementById('tfilter');
  if (!f) return;
  const rows = [...document.querySelectorAll('.tx-row')], norm = s => (s || '').replace(/['"׳״]/g, '').toLowerCase();
  const main = document.querySelector('main.tx');
  function apply() {
    const w = f.w.value, team = f.team.value, kind = f.kind.value, q = norm(f.q.value).trim();
    const n = { in:0, out:0, loan:0 };
    for (const tr of rows) {
      const k = tr.dataset.kind, loan = tr.hasAttribute('data-loan');   // a loan counts as an arrival or a departure, and as a loan
      const ok = (!w || tr.dataset.w === w) && (!team || tr.dataset.team === team) &&
                 (!kind || k === kind || (kind === 'loan' && loan)) && (!q || norm(tr.dataset.text).includes(q));
      tr.hidden = !ok;
      if (ok) { n[k]++; if (loan) n.loan++; }
    }
    // a column the kind leaves out is gone; one that only has nobody this time says so, so the two columns keep their places
    const narrowed = !!q || kind === 'loan';
    let any = false;
    document.querySelectorAll('.tx-team').forEach(s => {
      const c = {};
      s.querySelectorAll('.tx-col').forEach(col => {
        const k = col.dataset.col, cnt = col.querySelectorAll('.tx-row:not([hidden])').length;
        c[k] = cnt;
        col.querySelector('.count').textContent = cnt;
        col.querySelector('.tx-empty').hidden = cnt > 0;
        col.hidden = (kind === 'in' || kind === 'out') && kind !== k;
      });
      const show = c.in + c.out > 0 && !(team && s.dataset.team !== team);
      s.hidden = !show; any ||= show;
      s.querySelectorAll('.tx-col').forEach(col => { if (narrowed && !c[col.dataset.col]) col.hidden = true; });
      s.classList.toggle('one', [...s.querySelectorAll('.tx-col')].filter(x => !x.hidden).length < 2);
    });
    for (const k in n) document.getElementById('n-' + k).textContent = n[k];
    main.toggleAttribute('data-one-window', !!w);   // one window chosen: the window tag on each row says nothing new
    document.querySelectorAll('.wnote').forEach(p => { p.hidden = !!w && p.dataset.w !== w; });
    document.getElementById('tnone').hidden = any;
  }
  f.addEventListener('input', apply); f.addEventListener('submit', ev => ev.preventDefault()); apply();
})();

// Ages: worked out from the birth date on the reader's own day.
(() => {
  const t = new Date(), today = [t.getFullYear(), t.getMonth() + 1, t.getDate()];
  document.querySelectorAll('[data-born]').forEach(el => {
    const [y, m, d] = el.dataset.born.split('-').map(Number);
    el.textContent = today[0] - y - ((today[1] < m || (today[1] === m && today[2] < d)) ? 1 : 0);
  });
})();

// The players table: sort by any column (again to reverse), filter by team, position, birth year or a name.
(() => {
  const t = document.getElementById('ptable'), f = document.getElementById('pfilter');
  if (!t) return;
  const body = t.tBodies[0], rows = [...body.rows];
  const val = (tr, k) => { const c = tr.cells[k]; return c.dataset.v ?? c.textContent.trim(); };
  let key = -1, dir = 1;
  t.querySelectorAll('th button').forEach(b => b.addEventListener('click', () => {
    const k = +b.dataset.k;
    dir = key === k ? -dir : 1; key = k;
    const rev = b.dataset.rev ? -1 : 1;   // age: the oldest first means the earliest birth date first
    rows.sort((a, c) => { const x = val(a, k), y = val(c, k);
      if (!x && y) return 1; if (x && !y) return -1;
      return x.localeCompare(y, 'he') * dir * rev; });
    body.append(...rows);
    t.querySelectorAll('th').forEach(th => th.removeAttribute('aria-sort'));
    b.parentElement.setAttribute('aria-sort', dir * rev > 0 ? 'ascending' : 'descending');
  }));
  const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ'"׳״]/g, '');
  function apply() {
    const q = norm(f.q.value).trim(); let n = 0;
    for (const tr of rows) {
      const ok = (!f.team.value || tr.dataset.team === f.team.value) && (!f.pos.value || tr.dataset.pos === f.pos.value) &&
                 (!f.year.value || tr.dataset.year === f.year.value) && (!q || norm(tr.cells[0].textContent).includes(q));
      tr.hidden = !ok; n += ok;
    }
    document.getElementById('p-n').textContent = n;
  }
  f.addEventListener('input', apply); f.addEventListener('submit', ev => ev.preventDefault());
})();

// A link to a past season's team opens that team's squad.
(() => {
  const open = () => { const t = location.hash ? document.getElementById(location.hash.slice(1)) : null; t?.querySelector(':scope > details')?.setAttribute('open', ''); };
  open(); addEventListener('hashchange', open);
})();

// Links that leave the site open in a new tab (the pages already say so; this also covers links added by scripts).
document.addEventListener('click', ev => {
  const a = ev.target.closest('a[href^="http"]');
  if (a && a.host !== location.host && !a.target) { a.target = '_blank'; a.rel = 'noopener'; }
}, true);

// The games page: filter by team, competition and month. The choice is kept in the address, so going back
// to the page (or sharing it) shows the same games.
(() => {
  const f = document.getElementById('mfilter');
  if (!f) return;
  const q = new URLSearchParams(location.search);
  for (const k of ['team', 'comp', 'month']) if (q.get(k)) f[k].value = q.get(k);
  function apply() {
    const v = { team:f.team.value, comp:f.comp.value, month:f.month.value };
    document.querySelectorAll('.mgames').forEach(sec => {
      let n = 0;
      sec.querySelectorAll('li[data-team]').forEach(li => {
        const ok = (!v.team || li.dataset.team === v.team) && (!v.comp || li.dataset.comp === v.comp) && (!v.month || li.dataset.month === v.month);
        li.hidden = !ok; n += ok;
      });
      sec.querySelector('.mcount').textContent = `(${n})`;
      sec.querySelector('.mnone').hidden = n > 0;
    });
    const p = new URLSearchParams(Object.entries(v).filter(([, x]) => x));
    history.replaceState(history.state, '', p.toString() ? `?${p}` : location.pathname);
  }
  f.addEventListener('input', apply); f.addEventListener('submit', ev => ev.preventDefault()); apply();
})();

// Graduates in the world: a map, cards or a list, one filter for all three. A country on the map (or its marker)
// filters to the graduates who play there. The map is fetched only the first time it is shown.
(() => {
  const f = document.getElementById('gfilter');
  if (!f) return;
  const box = document.getElementById('gmap'), cards = document.getElementById('gcards'), list = document.getElementById('glist');
  const items = [...document.querySelectorAll('.gcard, #glist tbody tr')];
  const NS = 'http://www.w3.org/2000/svg';
  const q0 = new URLSearchParams(location.search);
  for (const k of ['country', 'league', 'pos', 'age', 'q']) if (q0.get(k)) f[k].value = q0.get(k);
  let view = q0.get('view') || 'map', drawn = false;
  const ageOf = b => { if (!b) return null; const t = new Date(), [y, m, d] = b.split('-').map(Number);
    return t.getFullYear() - y - ((t.getMonth() + 1 < m || (t.getMonth() + 1 === m && t.getDate() < d)) ? 1 : 0); };
  const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ'"׳״]/g, '');
  function counts() {   // graduates per country, under the filters other than the country
    const n = {};
    for (const el of document.querySelectorAll('.gcard')) if (el.dataset.geo && match(el, true)) n[el.dataset.geo] = (n[el.dataset.geo] || 0) + 1;
    return n;
  }
  function match(el, anyCountry) {
    const [lo, hi] = (f.age.value || '0-999').split('-').map(Number), a = ageOf(el.dataset.b);   // data-b: data-born would be filled with the age
    return (anyCountry || !f.country.value || el.dataset.country === f.country.value) && (!f.league.value || el.dataset.league === f.league.value)
      && (!f.pos.value || el.dataset.pos === f.pos.value) && (!f.age.value || (a !== null && a >= lo && a <= hi))
      && (!f.q.value.trim() || norm(el.dataset.text).includes(norm(f.q.value.trim())));
  }
  async function draw() {
    drawn = true;
    const w = await (await fetch(box.dataset.src)).json();
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${w.w} ${w.h}`); svg.setAttribute('role', 'group'); svg.setAttribute('aria-label', 'מפת העולם: מדינות עם בוגרים');
    const byGeo = {};
    for (const el of document.querySelectorAll('.gcard')) if (el.dataset.geo) byGeo[el.dataset.geo] = el.dataset.country;
    for (const c of w.countries) {
      const p = document.createElementNS(NS, 'path'); p.setAttribute('d', c.d); p.dataset.geo = c.n;
      if (byGeo[c.n]) { p.classList.add('has'); p.addEventListener('click', () => pick(byGeo[c.n])); }
      svg.append(p);
    }
    for (const [n, [x, y]] of Object.entries(w.pins)) {
      if (!byGeo[n]) continue;
      const g = document.createElementNS(NS, 'g'); g.classList.add('pin'); g.dataset.geo = n;
      g.setAttribute('tabindex', '0'); g.setAttribute('role', 'button');
      // an invisible ring around the pin keeps it at least 24 px to tap on a phone, where the map is drawn small
      g.innerHTML = `<circle class="hit" cx="${x}" cy="${y}" r="11"></circle><circle class="dot" cx="${x}" cy="${y}" r="11"></circle><text x="${x}" y="${y + 4}" text-anchor="middle"></text>`;
      g.addEventListener('click', () => pick(byGeo[n]));
      g.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); pick(byGeo[n]); } });
      svg.append(g);
    }
    box.append(svg);
    const chips = document.createElement('ul'); chips.className = 'chips gchips'; chips.setAttribute('aria-label', 'מדינות');
    for (const [geo, name] of Object.entries(byGeo)) {
      const li = document.createElement('li'), btn = document.createElement('button');
      btn.type = 'button'; btn.dataset.geo = geo; btn.dataset.name = name; btn.addEventListener('click', () => pick(name));
      li.append(btn); chips.append(li);
    }
    box.append(chips); paint();
  }
  // a country picked on the map: its players right under the map (name and club), and a way on to their cards
  const near = document.createElement('div'); near.className = 'gnear'; near.hidden = true; near.setAttribute('aria-live', 'polite');
  box.after(near);
  function pick(country) {
    f.country.value = f.country.value === country ? '' : country; apply();
    if (!f.country.value) { near.hidden = true; return; }
    const shown = [...document.querySelectorAll('.gcard')].filter(c => !c.hidden && c.dataset.country === f.country.value);
    const h = document.createElement('h3'); h.textContent = `${f.country.value}: ${shown.length} בוגרים`;
    const ul = document.createElement('ul');
    for (const c of shown) {
      const li = document.createElement('li'), b = document.createElement('strong'), s = document.createElement('span');
      b.textContent = c.querySelector('h3').firstChild.textContent.trim(); s.textContent = c.querySelector('.gclub')?.textContent || '';
      li.append(b, s); ul.append(li);
    }
    const go = document.createElement('button'); go.type = 'button'; go.className = 'lf-reset'; go.textContent = 'לכרטיסים המלאים';
    go.addEventListener('click', () => cards.scrollIntoView({ behavior:'smooth', block:'start' }));
    near.replaceChildren(h, ul, go); near.hidden = false;
  }
  function paint() {
    if (!drawn || !box.firstChild) return;
    const n = counts(), byGeo = {};
    for (const el of document.querySelectorAll('.gcard')) if (el.dataset.geo) byGeo[el.dataset.geo] = el.dataset.country;
    const svgEl = box.querySelector('svg'), vb = svgEl.viewBox.baseVal, unit = vb && svgEl.getBoundingClientRect().width ? vb.width / svgEl.getBoundingClientRect().width : 1;   // map units per screen pixel
    box.querySelectorAll('.pin').forEach(g => {
      const k = n[g.dataset.geo] || 0, name = byGeo[g.dataset.geo];
      g.querySelector('text').textContent = k; g.classList.toggle('empty', !k);
      g.classList.toggle('on', f.country.value === name);
      g.setAttribute('aria-label', `${name}: ${k} בוגרים`);
      const r = 9 + Math.min(10, Math.sqrt(k) * 3);
      g.querySelector('.dot').setAttribute('r', r);
      g.querySelector('.hit').setAttribute('r', Math.max(r, 12 * unit));
    });
    box.querySelectorAll('path.has').forEach(p => p.classList.toggle('on', f.country.value === byGeo[p.dataset.geo]));
    [...box.querySelectorAll('.gchips button')].sort((x, y) => (n[y.dataset.geo] || 0) - (n[x.dataset.geo] || 0)).forEach(btn => {
      btn.textContent = `${btn.dataset.name} ${n[btn.dataset.geo] || 0}`; btn.setAttribute('aria-pressed', f.country.value === btn.dataset.name);
      btn.parentElement.hidden = !n[btn.dataset.geo]; btn.parentElement.parentElement.append(btn.parentElement);
    });
  }
  function apply() {
    let shown = 0;
    for (const el of items) { const ok = match(el); el.hidden = !ok; if (ok && el.classList.contains('gcard')) shown++; }
    document.getElementById('gn').textContent = shown;
    document.getElementById('gnone').hidden = shown > 0;
    box.hidden = view !== 'map'; cards.hidden = view === 'list'; list.hidden = view !== 'list';
    document.querySelectorAll('.gviews button').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === view));
    if (view === 'map' && !drawn) draw(); else paint();
    const p = new URLSearchParams([...['country', 'league', 'pos', 'age', 'q'].map(k => [k, f[k].value.trim()]), ['view', view === 'map' ? '' : view]].filter(([, v]) => v));
    history.replaceState(history.state, '', (p.toString() ? `?${p}` : location.pathname) + location.hash);
  }
  document.querySelectorAll('.gviews button').forEach(b => b.addEventListener('click', () => { view = b.dataset.view; apply(); }));
  f.addEventListener('input', apply); f.addEventListener('submit', ev => ev.preventDefault()); apply();
})();

// Following a player: the star on his page adds him to "השחקנים שלי" (kept on this device only).
document.querySelectorAll('.fav[data-fav]').forEach(b => {
  const id = b.dataset.fav, get = () => { try { return JSON.parse(localStorage.getItem('favs')) || []; } catch (e) { return []; } };
  const show = () => { const on = get().includes(id); b.setAttribute('aria-pressed', on); b.querySelector('span').textContent = on ? 'במעקב' : 'מעקב'; };
  b.addEventListener('click', () => {
    const all = get(), on = all.includes(id);
    try { localStorage.setItem('favs', JSON.stringify(on ? all.filter(x => x !== id) : [...all, id])); } catch (e) {}
    show();
  });
  show();
});

// The menu on a phone: a button opens the whole list (every section, plus the extras), instead of a strip to swipe.
(() => {
  const btn = document.querySelector('.menu-btn'), nav = document.getElementById('main-nav');
  if (!btn || !nav) return;
  // each row's place in the line, so they come in one after another
  nav.querySelectorAll('li').forEach((li, i) => li.style.setProperty('--i', i));
  const set = open => {
    if (open) nav.style.setProperty('--menu-top', `${Math.round(btn.closest('header').getBoundingClientRect().bottom)}px`);
    btn.setAttribute('aria-expanded', open); btn.setAttribute('aria-label', open ? 'סגירת התפריט' : 'תפריט');
    nav.classList.toggle('open', open); document.documentElement.classList.toggle('menu-open', open);
  };
  btn.addEventListener('click', () => set(btn.getAttribute('aria-expanded') !== 'true'));
  addEventListener('keydown', ev => { if (ev.key === 'Escape' && nav.classList.contains('open')) { set(false); btn.focus(); } });
  nav.addEventListener('click', ev => { if (ev.target.closest('a')) set(false); });
  matchMedia('(min-width:1000px)').addEventListener('change', () => set(false));
})();

// List filters (reviews, articles, news): each select filters by the item's data attribute of its name; an attribute
// that holds several values (" a b ") matches any of them. The choice stays in the address, so going back keeps it.
document.querySelectorAll('.lfilter').forEach(f => {
  const norm = s => (s || '').replace(/['"׳״]/g, '').toLowerCase();
  const items = [...document.querySelectorAll(f.dataset.items)], groups = f.dataset.groups ? [...document.querySelectorAll(f.dataset.groups)] : [];
  const box = f.parentElement, none = box.querySelector('.lnone'), count = box.querySelector('.lf-count'), reset = box.querySelector('.lf-reset');
  const fields = [...f.elements].filter(x => x.name);
  // a search inside the players' list: typing narrows its choices, by the Hebrew or the Latin name
  const find = f.querySelector('.lf-find'), psel = f.elements.players;
  if (find && psel) find.addEventListener('input', ev => {
    ev.stopPropagation();
    const t = norm(find.value).trim();
    let first = null;
    [...psel.options].forEach((o, k) => { const ok = !k || !t || norm(o.text).includes(t) || norm(o.dataset.lat).includes(t); o.hidden = !ok; if (ok && k && !first) first = o; });
    if (t && first && psel.value !== first.value && [...psel.options].filter(o => !o.hidden).length === 2) { psel.value = first.value; apply(); }
  });
  const q = new URLSearchParams(location.search);
  fields.forEach(x => { if (q.get(x.name)) x.value = q.get(x.name); });
  function apply() {
    let n = 0;
    for (const li of items) {
      const ok = fields.every(x => { const v = x.value, d = li.dataset[x.name] ?? '';
        if (x.name === 'q') return !v.trim() || norm(li.dataset.title).includes(norm(v).trim());   // a search in the headlines
        return !v || d === v || d.includes(` ${v} `); });
      li.hidden = !ok; n += ok;
    }
    groups.forEach(g => { g.hidden = !g.querySelector(f.dataset.items.split(' ').pop() + ':not([hidden])'); });
    if (none) none.hidden = n > 0;   // only when nothing at all is left
    const active = fields.some(x => x.value.trim());
    if (count) count.textContent = active ? `${n} תוצאות` : `${items.length} פריטים`;
    if (reset) reset.hidden = !active;
    const p = new URLSearchParams(fields.filter(x => x.value).map(x => [x.name, x.value]));
    history.replaceState(history.state, '', (p.toString() ? `?${p}` : location.pathname) + location.hash);
  }
  f.addEventListener('input', apply); f.addEventListener('submit', ev => ev.preventDefault());
  reset?.addEventListener('click', () => { fields.forEach(x => { x.value = ''; }); if (find) { find.value = ''; [...psel.options].forEach(o => { o.hidden = false; }); } apply(); f.querySelector('select, input')?.focus(); });
  apply();
});

// The transfers and the players table keep their filters in the address too, for going back to them.
['tfilter', 'pfilter'].forEach(id => {
  const f = document.getElementById(id);
  if (!f) return;
  const fields = [...f.elements].filter(x => x.name);
  const q = new URLSearchParams(location.search);
  let changed = false;
  fields.forEach(x => { if (!q.has(x.name)) return; if (x.type === 'radio') x.checked = x.value === q.get(x.name); else x.value = q.get(x.name); changed = true; });
  if (changed) f.dispatchEvent(new Event('input', { bubbles:true }));
  f.addEventListener('input', () => {
    const p = new URLSearchParams(fields.filter(x => x.type === 'radio' ? x.checked && x.value : x.value !== (x.defaultValue ?? '') || (x.tagName === 'SELECT' && x.selectedIndex !== 0)).map(x => [x.name, x.value]));
    history.replaceState(history.state, '', (p.toString() ? `?${p}` : location.pathname) + location.hash);
  });
});

// Tabs (the reviews page): one panel at a time, picked by the address's #id so a link can open any of them.
// Without JS every panel is simply shown one after another.
(() => {
  const nav = document.querySelector('.tabs');
  if (!nav) return;
  const links = [...nav.querySelectorAll('a[data-tab]')], panels = links.map(a => document.getElementById(a.dataset.tab)).filter(Boolean);
  if (!panels.length) return;
  const ids = new Set(panels.map(p => p.id));
  function show(id, scroll) {
    if (!ids.has(id)) id = panels[0].id;
    panels.forEach(p => { p.hidden = p.id !== id; });
    links.forEach(a => a.dataset.tab === id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    const panel = document.getElementById(id);
    panel.querySelectorAll('.band, .rib').forEach(b => b.classList.add('is-open'));
    if (scroll) nav.scrollIntoView({ block:'start', behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
  links.forEach(a => a.addEventListener('click', ev => { ev.preventDefault(); history.replaceState(history.state, '', location.pathname + location.search + '#' + a.dataset.tab); show(a.dataset.tab, false); }));
  addEventListener('hashchange', () => show(location.hash.slice(1), false));
  show(location.hash.slice(1), false);
})();

// The hall of fame (graduates page): a horizontal gallery; the exhibit nearest the middle is lit.
// Arrows, the keyboard, a drag with the mouse or a swipe move through it; a click opens the exhibit.
(() => {
  const hall = document.querySelector('.hof');
  if (!hall) return;
  const track = hall.querySelector('.hof-track'), items = [...track.children], data = JSON.parse(hall.querySelector('.hof-data').textContent);
  const prev = hall.querySelector('.hof-prev'), next = hall.querySelector('.hof-next'), bar = hall.querySelector('.hof-progress'), count = hall.querySelector('.hof-count span');
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  // a ring with no start or end: a copy of the row on each side; when the gallery comes to rest on a copy it moves, unseen, to the same exhibit in the real row
  let drag = null, moved = false;
  const n = items.length, twin = () => items.map(li => { const c = li.cloneNode(true); c.setAttribute('aria-hidden', 'true'); c.classList.remove('is-center');
    c.querySelectorAll('button, a, [tabindex]').forEach(x => x.setAttribute('tabindex', '-1')); c.querySelectorAll('img').forEach(x => { x.loading = 'lazy'; }); return c; });
  track.prepend(...twin()); track.append(...twin());
  const all = [...track.children], real = k => ((k % n) + n) % n;
  let cur = -1;
  function centre() {   // the exhibit whose middle is nearest the middle of the track
    const mid = track.getBoundingClientRect().left + track.clientWidth / 2;
    let best = 0, d = Infinity;
    all.forEach((li, i) => { const r = li.getBoundingClientRect(), x = Math.abs(r.left + r.width / 2 - mid); if (x < d) { d = x; best = i; } });
    if (best === cur) return;
    cur = best;
    all.forEach((li, i) => li.classList.toggle('is-center', i === cur));
    bar.style.setProperty('--p', `${(real(cur) + 1) / n * 100}%`);
    count.textContent = real(cur) + 1;
  }
  function rest() {   // back into the real row, without a visible move
    aim = -1;
    if (drag || touching || cur < 0 || (cur >= n && cur < 2 * n)) return;
    const to = all[real(cur) + n], from = all[cur];
    track.classList.add('jump');
    track.scrollLeft += to.getBoundingClientRect().left - from.getBoundingClientRect().left;
    centre();
    requestAnimationFrame(() => requestAnimationFrame(() => track.classList.remove('jump')));
  }
  let aim = -1;   // where the arrows are taking it, so quick presses add up
  // brings exhibit k to the middle by moving the gallery alone: scrollIntoView would also scroll the page up or down to it
  function slide(k, behavior) {
    const t = track.getBoundingClientRect(), r = all[k].getBoundingClientRect();
    track.scrollTo({ left:track.scrollLeft + (r.left + r.width / 2) - (t.left + t.width / 2), behavior });
  }
  const go = k => slide(aim = Math.max(0, Math.min(all.length - 1, k)), still.matches ? 'auto' : 'smooth');
  let raf = 0, idle = 0;
  track.addEventListener('scroll', () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(centre); clearTimeout(idle); idle = setTimeout(rest, 160); }, { passive:true });
  // a phone's address bar showing or hiding also resizes the window: only a change of width moves the gallery
  let wide0 = innerWidth;
  addEventListener('resize', () => { if (innerWidth === wide0) return; wide0 = innerWidth; const k = real(cur) + n; cur = -1; slide(k, 'instant'); centre(); });
  // a finger resting on the gallery: no move back into the real row until it lifts
  let touching = false;
  track.addEventListener('touchstart', () => { touching = true; clearTimeout(idle); }, { passive:true });
  const lift = () => { touching = false; clearTimeout(idle); idle = setTimeout(rest, 160); };
  track.addEventListener('touchend', lift, { passive:true }); track.addEventListener('touchcancel', lift, { passive:true });
  prev.addEventListener('click', () => go((aim < 0 ? cur : aim) - 1));
  next.addEventListener('click', () => go((aim < 0 ? cur : aim) + 1));
  track.addEventListener('keydown', ev => {   // right to left: the next exhibit is to the left
    if (ev.key === 'ArrowLeft') { ev.preventDefault(); go(cur + 1); }
    else if (ev.key === 'ArrowRight') { ev.preventDefault(); go(cur - 1); }
    else if (ev.key === 'Home') { ev.preventDefault(); go(n); }
    else if (ev.key === 'End') { ev.preventDefault(); go(2 * n - 1); }
  });
  // drag with a mouse (fingers already scroll the track natively)
  track.addEventListener('dragstart', ev => ev.preventDefault());   // the pictures are not to be dragged out
  track.addEventListener('pointerdown', ev => { if (ev.pointerType !== 'mouse' || ev.button) return; drag = { x:ev.clientX, s:track.scrollLeft }; moved = false; });
  addEventListener('pointermove', ev => {
    if (!drag) return;
    const dx = ev.clientX - drag.x;
    if (!moved && Math.abs(dx) > 6) { moved = true; track.classList.add('dragging'); }
    if (moved) track.scrollLeft = drag.s - dx;
  });
  addEventListener('pointerup', () => { if (!drag) return; drag = null; if (moved) { track.classList.remove('dragging'); centre(); go(cur); } else rest(); });
  // the exhibit opened: its details in a dialog
  const dlg = hall.querySelector('.hof-dialog'), fig = dlg.querySelector('.hofd-pic'), img = fig.querySelector('img');
  function open(i) {
    const p = data[i];
    dlg.querySelector('h3').textContent = p.n;
    dlg.querySelector('.hofd-lat').textContent = p.l;
    if (p.ph) {
      fig.classList.remove('mono'); img.hidden = false; img.src = p.ph.s; img.width = p.ph.w; img.height = p.ph.h; img.alt = p.n;
      const a = Object.assign(document.createElement('a'), { href:p.ph.p, textContent:p.ph.c });
      fig.querySelector('figcaption').replaceChildren('צילום: ', a);
    } else {   // no photo on the site: his initials, in gold, where the picture would hang
      fig.classList.add('mono'); img.hidden = true; img.removeAttribute('src'); fig.querySelector('figcaption').replaceChildren();
      fig.dataset.mono = p.n.split(' ').map(w => w[0]).join('').slice(0, 2);
    }
    const rows = [['עמדה', p.pos], ['בלה מאסיה', p.m], ['בקבוצה הראשונה', p.y], ['מספר', p.num], ['תארים בבוגרת', p.t]].filter(r => r[1]);
    dlg.querySelector('dl').replaceChildren(...rows.flatMap(([a, b]) => [Object.assign(document.createElement('dt'), { textContent:a }), Object.assign(document.createElement('dd'), { textContent:b })]));
    const nt = dlg.querySelector('.hofd-note'); nt.textContent = p.note || ''; nt.hidden = !p.note;
    dlg.querySelector('.hofd-honours').replaceChildren(...(p.h || []).map(t => Object.assign(document.createElement('li'), { textContent:t })));
    const more = dlg.querySelector('.hofd-more');
    more.replaceChildren(...(p.rev ? [Object.assign(document.createElement('a'), { href:p.rev, textContent:'לסיקור המלא' })] : []));
    dlg.showModal();
  }
  all.forEach((li, k) => li.querySelector('.hof-exhibit').addEventListener('click', ev => {
    if (moved) { ev.preventDefault(); moved = false; return; }   // the end of a drag is not a click
    if (k !== cur) { go(k); return; }   // an exhibit at the side first comes to the middle
    open(real(k));
  }));
  dlg.querySelector('.hofd-close').addEventListener('click', () => dlg.close());
  dlg.addEventListener('click', ev => { if (ev.target === dlg) dlg.close(); });
  dlg.addEventListener('close', () => all[cur]?.querySelector('.hof-exhibit').focus({ preventScroll:true }));
  // the gallery opens on the first legend the site has a photo of, so the first thing lit is a face
  const first = Math.max(0, data.findIndex(p => p.ph));
  requestAnimationFrame(() => { slide(first + n, 'instant'); centre(); });
})();

// The first team on a pitch (graduates page): pointing at a player lights his zone; a click shows his details beside the pitch.
(() => {
  const sec = document.querySelector('.ftp');
  if (!sec) return;
  const pitch = sec.querySelector('.ft-pitch'), panel = sec.querySelector('.ft-panel'), data = JSON.parse(sec.querySelector('.ft-data').textContent);
  const btns = [...sec.querySelectorAll('.ft-player')], wide = matchMedia('(min-width:900.02px)');
  const el = (tag, cls, text) => { const x = document.createElement(tag); if (cls) x.className = cls; if (text != null) x.textContent = text; return x; };
  const age = b => { const [y, m, d] = b.split('-').map(Number), t = new Date(); return t.getFullYear() - y - ((t.getMonth() + 1 < m || (t.getMonth() + 1 === m && t.getDate() < d)) ? 1 : 0); };
  const date = b => b.split('-').reverse().map(Number).join('.');
  btns.forEach(b => {
    b.setAttribute('aria-pressed', 'false');
    const on = () => { pitch.dataset.zone = b.dataset.zone; }, off = () => { pitch.dataset.zone = sec.querySelector('.ft-player[aria-pressed="true"]')?.dataset.zone || ''; };
    b.addEventListener('pointerenter', on); b.addEventListener('pointerleave', off); b.addEventListener('focus', on); b.addEventListener('blur', off);
    b.addEventListener('click', () => show(b));
  });
  function show(b) {
    const p = data[b.dataset.id];
    btns.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    pitch.dataset.zone = b.dataset.zone;
    const box = el('div', 'ftd'), top = el('div', 'ftd-top'), fig = el('figure', 'ftd-pic'), img = new Image();
    if (p.ph) { img.src = p.ph.s; img.width = p.ph.w; img.height = p.ph.h; img.alt = p.n; }
    else { img.src = b.querySelector('img').src; img.className = 'ft-kit'; img.alt = ''; }
    fig.append(img); if (p.num) fig.append(el('span', 'ftd-num', p.num));
    const head = el('div'); head.append(el('h3', '', p.n), el('p', 'ftd-lat', p.l), el('p', 'ftd-pos', p.pos));
    top.append(fig, head); box.append(top);
    const rows = [['גיל', p.b ? `${age(p.b)} (נולד ${date(p.b)})` : ''], ['מספר חולצה', p.num], ['בכורה בקבוצה הראשונה', p.debut],
                  ['בסגל הבוגר מאז', p.joined], ['לאום', p.nat], ['גובה', p.height], ['רגל חזקה', p.foot], ['חוזה עד', p.contract]].filter(r => r[1]);
    const dl = el('dl'); rows.forEach(([a, v]) => dl.append(el('dt', '', a), el('dd', '', v))); box.append(dl);
    if (p.note) box.append(el('p', 'ftd-note', p.note));
    if (p.ph) { const c = el('p', 'ftd-credit', 'צילום: '), a = el('a', '', p.ph.c); a.href = p.ph.p; c.append(a); box.append(c); }
    const more = el('p', 'ftd-more'), a = el('a', '', `לעמוד של ${p.n}`); a.href = p.href; more.append(a); box.append(more);
    panel.replaceChildren(box);
    if (!wide.matches) panel.scrollIntoView({ block:'nearest', behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
})();

// The Israeli corner: four tabs for each player (overview, his way, achievements, texts). Without the script all four show.
document.querySelectorAll('.il-tabs[data-tabs]').forEach(box => {
  const tabs = [...box.querySelectorAll('[role="tab"]')], panels = tabs.map(t => document.getElementById(t.getAttribute('aria-controls')));
  function pick(i, focus) {
    tabs.forEach((t, j) => { const on = i === j; t.setAttribute('aria-selected', String(on)); t.tabIndex = on ? 0 : -1; panels[j].hidden = !on; });
    if (focus) tabs[i].focus();
  }
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => pick(i));
    t.addEventListener('keydown', ev => {   // right to left: the next tab is to the left
      const k = { ArrowLeft:i + 1, ArrowRight:i - 1, Home:0, End:tabs.length - 1 }[ev.key];
      if (k === undefined) return;
      ev.preventDefault(); pick((k + tabs.length) % tabs.length, true);
    });
  });
  box.classList.add('on'); pick(0);
});

// Reviews: a search by name and a sort by date over the shelf on show; for the academy's players also team, year and
// position, and a view by position or all together.
(() => {
  const f = document.getElementById('rv-tools');
  if (!f) return;
  const norm = s => (s || '').replace(/['"׳״]/g, '').toLowerCase();
  const list = document.getElementById('cur-list'), blocks = [...list.querySelectorAll('.rv-block')];
  const flat = document.createElement('ul'); flat.className = 'rv-grid rv-flat'; flat.hidden = true; list.append(flat);
  const shelf = () => document.querySelector('.rv-panel:not([hidden])') || document.querySelector('.rv-panel');
  function arrange() {   // all together, or back on their positions' shelves
    const all = f.view.value === 'all';
    if (all) blocks.forEach(b => flat.append(...b.querySelectorAll('.rv-card')));
    else flat.querySelectorAll('.rv-card').forEach(li => blocks.find(b => b.dataset.group === li.dataset.group)?.querySelector('.rv-grid').append(li));
    flat.hidden = !all;
  }
  function apply() {
    const panel = shelf(), cur = panel.id === 'current';
    f.querySelectorAll('[data-only]').forEach(x => { x.hidden = x.dataset.only !== panel.id; });
    if (cur) arrange();
    const q = norm(f.q.value).trim(), dir = f.sort.value === 'old' ? 1 : -1;
    let n = 0;
    panel.querySelectorAll('.rv-grid').forEach(ul => {
      const cards = [...ul.querySelectorAll(':scope > .rv-card')];
      cards.sort((a, b) => dir * a.dataset.date.localeCompare(b.dataset.date)).forEach(li => ul.append(li));
      cards.forEach(li => {
        const ok = (!q || norm(li.dataset.name).includes(q)) &&
                   (!cur || ['team', 'year', 'group'].every(k => !f[k].value || li.dataset[k] === f[k].value));
        li.hidden = !ok; n += ok;
      });
    });
    if (cur) blocks.forEach(b => { b.hidden = f.view.value === 'all' || !b.querySelector('.rv-card:not([hidden])'); });
    panel.querySelector('.rv-none-msg').hidden = n > 0;
  }
  // the choices are kept in the address, so going back to the page finds them; a reset clears them all at once
  const keys = ['q', 'sort', 'team', 'year', 'group', 'view'], qs = new URLSearchParams(location.search);
  keys.forEach(k => { if (!qs.has(k)) return; if (k === 'view') { const r = f.querySelector(`input[name=view][value="${qs.get(k)}"]`); if (r) r.checked = true; } else f[k].value = qs.get(k); });
  const count = document.querySelector('.rv-status .lf-count'), reset = document.querySelector('.rv-status .lf-reset');
  function keep() {
    const p = new URLSearchParams();
    keys.forEach(k => { const v = f[k].value; if (v && !(k === 'sort' && v === 'new') && !(k === 'view' && v === 'groups')) p.set(k, v); });
    history.replaceState(history.state, '', (p.toString() ? `?${p}` : location.pathname) + location.hash);
    const active = [...p.keys()].some(k => k !== 'sort' && k !== 'view');
    const shown = shelf().querySelectorAll('.rv-card:not([hidden])').length;
    count.textContent = active ? `${shown} תוצאות` : `${shown} סיקורים`;
    reset.hidden = !active;
  }
  f.addEventListener('input', () => { apply(); keep(); }); f.addEventListener('submit', ev => ev.preventDefault());
  reset.addEventListener('click', () => { ['q', 'team', 'year', 'group'].forEach(k => { f[k].value = ''; }); apply(); keep(); f.q.focus(); });
  addEventListener('hashchange', () => setTimeout(() => { apply(); keep(); }));
  document.querySelectorAll('.rv-tabs a').forEach(a => a.addEventListener('click', () => setTimeout(() => { apply(); keep(); })));
  apply(); keep();
})();

// Reviews: the large frame turns through every review in a new random order on each visit, one every few seconds;
// a pointer over it does not hold it; the stop button does. Without the script it shows the newest review.
(() => {
  const deck = document.querySelector('.rv-deck');
  if (!deck) return;
  const all = JSON.parse(deck.querySelector('.rv-deck-data').textContent);
  for (let i = all.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [all[i], all[j]] = [all[j], all[i]]; }
  const card = deck.querySelector('.rv-lead'), a = card.querySelector('a'), ctl = deck.querySelector('.rv-deck-ctl');
  const count = ctl.querySelector('.rv-count'), pauseBtn = ctl.querySelector('.rv-pause');
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let i = 0, timer = 0, stopped = still;
  function fill(k) {
    const s = all[k];
    a.href = s.h;
    card.className = 'rv-lead ' + s.k;
    const pic = a.querySelector('.rv-pic'), img = pic.querySelector('img');
    if (s.s) { pic.className = 'rv-pic ' + s.f; img.src = s.s; img.width = s.w; img.height = s.hh; }
    a.querySelector('.rv-kind').textContent = s.kh;
    a.querySelector('.rv-name').textContent = s.n;
    let meta = a.querySelector('.rv-meta');
    if (!meta) { meta = document.createElement('span'); meta.className = 'rv-meta'; a.querySelector('.rv-name').after(meta); }
    meta.textContent = s.m; meta.hidden = !s.m;
    const t = a.querySelector('time'); t.textContent = s.d; t.dateTime = s.dt;
    count.textContent = `${k + 1} / ${all.length}`;
    const nx = all[(k + 1) % all.length]; if (nx.s) new Image().src = nx.s;   // the next picture ready before it is needed
  }
  function go(k) {
    i = (k + all.length) % all.length;
    if (still) { fill(i); return; }
    card.classList.add('out');
    setTimeout(() => { fill(i); card.classList.remove('out'); }, 260);
  }
  // the time left to the next turn is kept when the tab is hidden, and goes on from there, not from the start
  const STEP = 4000;
  let left = STEP, since = 0;
  function plan(fresh) {
    if (timer) { clearTimeout(timer); timer = 0; left = Math.max(0, left - (performance.now() - since)); }
    if (fresh) left = STEP;
    if (stopped || document.hidden) return;
    since = performance.now();
    timer = setTimeout(() => { timer = 0; go(i + 1); left = STEP; plan(); }, left);
  }
  ctl.querySelector('.rv-prev').addEventListener('click', () => { go(i - 1); plan(true); });
  ctl.querySelector('.rv-next').addEventListener('click', () => { go(i + 1); plan(true); });
  pauseBtn.addEventListener('click', () => {
    stopped = !stopped; pauseBtn.setAttribute('aria-pressed', String(stopped)); pauseBtn.textContent = stopped ? 'הפעלה' : 'עצירה'; plan();
  });
  document.addEventListener('visibilitychange', plan);
  if (still) { pauseBtn.hidden = true; }
  ctl.hidden = false; fill(0); plan();
})();

// The tools in the menu (all the players, the seasons, compare, the quiz, my players): a list that drops from its button;
// Escape or a click elsewhere closes it and the focus goes back to the button. The page you are on is marked.
(() => {
  const btn = document.querySelector('.tools-btn'), list = document.getElementById('nav-more');
  if (!btn || !list) return;
  const norm = p => p.replace(/\/index\.html$/, '/').replace(/\.html$/, '');
  list.querySelectorAll('a').forEach(a => { if (norm(new URL(a.href).pathname) === norm(location.pathname)) { a.setAttribute('aria-current', 'page'); btn.style.color = 'var(--cream)'; } });
  const set = open => { btn.setAttribute('aria-expanded', String(open)); list.classList.toggle('open', open); };
  btn.addEventListener('click', () => set(btn.getAttribute('aria-expanded') !== 'true'));
  document.addEventListener('click', ev => { if (!btn.contains(ev.target) && !list.contains(ev.target)) set(false); });
  document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && list.classList.contains('open')) { set(false); btn.focus(); } });
})();

// Transfers: each age group folds away and back with the button beside its name
document.querySelectorAll('.tx-fold').forEach(b => b.addEventListener('click', () => {
  const open = b.getAttribute('aria-expanded') !== 'true', cols = document.getElementById(b.getAttribute('aria-controls'));
  b.setAttribute('aria-expanded', String(open)); cols.hidden = !open;
}));
