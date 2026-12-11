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
  const T = { duration:1300, easing:'cubic-bezier(.16,1,.3,1)', fill:'backwards' };
  function unroll(el, delay) {
    const w = el.offsetWidth;
    open(el);
    el.animate([{ clipPath:'inset(0 0 0 100%)' }, { clipPath:'inset(0 0 0 0)' }], { ...T, delay });
    if (!el.classList.contains('band')) return;   // thin rib stripes just open
    if (!knitted.has(el)) {   // the first time a band arrives its stitches are knitted in, row by row from the top
      knitted.add(el);
      const rows = Math.ceil((el.offsetHeight + 88) / 14);
      el.animate([{ clipPath:'inset(0 0 100% 0)' }, { clipPath:'inset(0 0 0 0)' }],
                 { pseudoElement:'::before', duration:900, easing:`steps(${rows}, end)`, delay:delay + 250, fill:'backwards' });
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
      if (seen && !isOpen) unroll(el, i++ * 120);
      else if (!seen && isOpen) rollUp(el);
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
  const show = open => { panel.hidden = !open; btn.setAttribute('aria-expanded', String(open)); if (!open) undo(); };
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
  const wornKit = () => { for (const r of kits) r.checked = r.value === (['third', 'black', 'lace'].includes(kit) ? kit : 'home'); };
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
