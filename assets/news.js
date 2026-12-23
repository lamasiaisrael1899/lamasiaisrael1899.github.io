// The news feed (news/index.html). The filter itself is the site's (.lfilter in site.js); here: the kinds of update as buttons,
// a search in the full texts, older updates a few at a time, and the side panel with a whole update.
(() => {
  const nf = document.querySelector('.nf'), form = nf.querySelector('.nf-form'), kind = form.elements.kind, q = form.elements.q;
  const items = [...nf.querySelectorAll('.nf-item')], days = [...nf.querySelectorAll('.nf-day')], load = nf.querySelector('.nf-load');
  const panel = document.getElementById('nf-panel'), body = panel.querySelector('.nf-pbody'), STEP = 20;
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  const again = () => form.dispatchEvent(new Event('input', { bubbles:true }));
  const shown = () => items.filter(li => !li.hidden);

  // the menu's real height, for what sticks under it
  const top = document.querySelector('.top-band');
  const measure = () => { if (top) nf.style.setProperty('--menu', top.offsetHeight + 'px'); };
  measure(); addEventListener('resize', measure);

  // ---- the full texts: fetched once, when first needed
  let texts = null, wait = null;
  const get = () => wait ||= fetch(nf.dataset.texts).then(r => { if (!r.ok) throw r.status; return r.json(); }).then(t => {
    texts = t;
    const box = document.createElement('template');
    items.forEach(li => {
      const x = t[li.dataset.id];
      if (!x) return;
      box.innerHTML = x.b.replace(/<br>|<\/p>/g, ' ');
      li.fullText = [box.content.textContent, x.s, li.querySelector('.nf-meta').textContent].join(' ');
    });
    return t;
  }).catch(e => { wait = null; throw e; });
  // while the texts are on their way a search does not claim that nothing was found
  let asked = false;
  function need() {
    if (asked) return;
    asked = true; form.dataset.loading = ''; nf.querySelector('.nf-none').hidden = true;
    get().catch(() => {}).finally(() => { delete form.dataset.loading; again(); });
  }
  q.addEventListener('focus', need);

  // ---- the kinds, and what is on in the folded part of the filter
  const kinds = [...nf.querySelectorAll('.nf-k')], more = nf.querySelector('.nf-more'), badge = more.querySelector('b');
  kinds.forEach(b => b.addEventListener('click', () => { kind.value = kind.value === b.dataset.kind ? '' : b.dataset.kind; again(); }));
  more.addEventListener('click', () => more.setAttribute('aria-expanded', form.classList.toggle('is-wide')));

  // ---- older updates wait for the reader; a filter starts again from its newest results
  let limit = STEP, auto = 2, state = null;
  function lay() {
    const list = shown();
    list.forEach((li, k) => li.classList.toggle('nf-later', k >= limit));
    days.forEach(d => {
      const on = [...d.querySelectorAll('.nf-item:not([hidden]):not(.nf-later)')];
      d.classList.toggle('nf-later', !on.length);
      on.forEach((li, k) => { li.classList.toggle('is-first', !k); li.classList.toggle('is-last', k === on.length - 1); });   // the ends of the day's line
    });
    load.hidden = list.length <= limit;
  }
  function filtered() {
    if (q.value.trim()) need();   // typed, or already in the address
    const now = location.search;
    const changed = state !== null && state !== now;
    if (changed) { limit = STEP; auto = 2; }
    state = now;
    kinds.forEach(b => b.setAttribute('aria-pressed', b.dataset.kind === kind.value));
    const n = ['teams', 'players', 'month'].filter(x => form.elements[x].value).length;
    badge.hidden = !n; badge.textContent = n;
    lay();
    if (shown().length === 1) nf.querySelector('.lf-count').textContent = 'תוצאה אחת';
    if (changed) toFeed();
  }
  // a new choice made far down the feed shows its first results
  const rail = nf.querySelector('.nf-rail'), feed = nf.querySelector('.nf-feed');
  function toFeed() {
    const side = matchMedia('(min-width:1041px)').matches, y = feed.getBoundingClientRect().top + scrollY - (top?.offsetHeight || 0) - (side ? 36 : rail.offsetHeight + 18);
    if (scrollY > y) scrollTo({ top:Math.max(0, y), behavior:'instant' });
  }
  form.addEventListener('filtered', filtered);
  const next = () => { limit += STEP; lay(); };
  load.addEventListener('click', () => { const from = shown()[limit]; next(); from?.querySelector('a').focus({ preventScroll:true }); });
  new IntersectionObserver(([x]) => { if (x.isIntersecting && auto > 0 && !load.hidden) { auto--; next(); } }, { rootMargin:'500px' }).observe(load);

  // ---- the panel
  let at = null, from = null, pushed = false, closing = false;
  const html = document.documentElement;
  const pic = p => Object.assign(new Image(p.w, p.h), { className:'nf-ppic', src:p.s, alt:at.dataset.title, decoding:'async' });
  function draw() {
    const id = at.dataset.id, x = texts[id], day = at.closest('.nf-day').querySelector('time'), list = shown(), k = list.indexOf(at);
    const meta = at.querySelector('.nf-meta').cloneNode(true), title = el('h2', '', at.dataset.title), copy = el('div', 'nf-pcopy'), facts = el('dl', 'nf-facts'), act = el('div', 'nf-act');
    meta.querySelector('.nf-origin')?.remove();
    title.id = 'nf-ptitle'; copy.innerHTML = x.b;   // the site's own page text, built from the channel's post
    const date = el('p', 'nf-pdate'), t = el('time', '', `${day.textContent.replace(/ \d{4}$/, '')} ${day.dateTime.slice(0, 4)}`); t.dateTime = day.dateTime; date.append(t);
    const row = (name, ...v) => { const dd = el('dd'); dd.append(...v); facts.append(el('dt', '', name), dd); };
    const link = (text, href, out) => { const a = el('a', '', text); a.href = href; if (out) { a.target = '_blank'; a.rel = 'noopener'; } return a; };
    if (x.st || x.s) row(x.st && x.s ? 'מקור' : x.s ? 'מקור' : 'סטטוס', [x.st, x.s].filter(Boolean).join(' · '));
    if (x.w.length) row(x.w.length > 1 ? 'שחקנים' : 'שחקן', ...x.w.map(([n, h]) => link(n, h)));
    row('פורסם', link('בערוץ הטלגרם', x.tg, true));
    const share = el('button', '', 'שיתוף'); share.type = 'button';
    share.addEventListener('click', () => {
      if (navigator.share) { navigator.share({ title:at.dataset.title, url:x.u }).catch(() => {}); return; }
      navigator.clipboard?.writeText(x.u).then(() => { share.textContent = 'הקישור הועתק'; setTimeout(() => { share.textContent = 'שיתוף'; }, 2000); });
    });
    act.append(share, link('וואטסאפ', `https://wa.me/?text=${encodeURIComponent(`${at.dataset.title} ${x.u}`)}`, true));
    const [lead, ...rest] = x.p.map(pic), more = el('div', 'nf-gal');   // one photo over the words; the others after them
    more.append(...rest);
    body.replaceChildren(...[meta, title, date, lead, copy, rest.length && more, facts, act].filter(Boolean));
    body.dataset.kind = at.dataset.kind; body.scrollTop = 0;
    body.classList.remove('is-new'); void body.offsetWidth; body.classList.add('is-new');
    panel.querySelector('.nf-pos').textContent = k < 0 ? '' : `${k + 1} / ${list.length}`;
    panel.querySelector('[data-go="-1"]').disabled = k <= 0; panel.querySelector('[data-go="1"]').disabled = k < 0 || k >= list.length - 1;
    items.forEach(li => li.classList.toggle('is-open', li === at));
  }
  function lock(on) {   // the feed behind does not move, and nothing jumps when its scrollbar goes
    const bar = innerWidth - html.clientWidth;
    html.style.overflow = on ? 'hidden' : ''; document.body.style.paddingInlineStart = '';
    if (on && bar) document.body.style.paddingLeft = html.dir === 'rtl' ? `${bar}px` : ''; else document.body.style.paddingLeft = '';
  }
  const address = id => location.pathname + location.search + (id ? `#${id}` : '');
  async function open(li, push) {
    try { await get(); } catch (e) { location.href = li.querySelector('a').href; return; }   // no texts: the update's own page
    if (!texts[li.dataset.id]) { location.href = li.querySelector('a').href; return; }
    at = li; from = li.classList.contains('nf-later') || li.hidden ? null : li;
    if (push) { history.pushState({ nf:1 }, '', address(li.dataset.id)); pushed = true; }
    draw();
    if (!panel.open) { lock(true); panel.showModal(); }
    body.focus({ preventScroll:true });
  }
  function shut() {
    if (!panel.open || closing) return;
    closing = true;
    const end = () => { closing = false; panel.classList.remove('is-out'); panel.close(); lock(false); items.forEach(li => li.classList.remove('is-open')); from?.querySelector('a').focus({ preventScroll:true }); };
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return end();
    panel.classList.add('is-out'); setTimeout(end, 170);
  }
  function leave() { if (pushed) { pushed = false; history.back(); } else history.replaceState(null, '', address()); shut(); }
  function go(step) {
    const list = shown(), li = list[list.indexOf(at) + step];
    if (!li) return;
    at = li; history.replaceState(history.state, '', address(li.dataset.id)); draw(); body.focus({ preventScroll:true });
  }
  nf.addEventListener('click', ev => {
    const a = ev.target.closest('.nf-row');
    if (!a || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button) return;
    ev.preventDefault(); open(a.closest('.nf-item'), true);
  });
  nf.addEventListener('pointerover', ev => { if (ev.target.closest('.nf-row')) get().catch(() => {}); }, { once:true });
  panel.addEventListener('click', ev => { if (ev.target === panel || ev.target.closest('.nf-close')) leave(); const b = ev.target.closest('[data-go]'); if (b) go(+b.dataset.go); });
  panel.addEventListener('cancel', ev => { ev.preventDefault(); leave(); });
  panel.addEventListener('keydown', ev => { if (ev.key === 'ArrowLeft') go(1); else if (ev.key === 'ArrowRight') go(-1); });
  const linked = () => { const id = location.hash.slice(1); return /^\d+$/.test(id) && items.find(li => li.dataset.id === id); };
  addEventListener('popstate', () => { const li = linked(); if (li) { pushed = history.state?.nf === 1; open(li, false); } else { pushed = false; shut(); } });
  if (linked()) open(linked(), false);

  again();
})();
