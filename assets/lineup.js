// "בניית הרכב": pick a formation, tap a place on the pitch, tap a player.
(() => {
  const P = JSON.parse(document.getElementById('lineup-data').textContent);
  const GROUPS = { G: 'שוער', D: 'הגנה', M: 'קשר', A: 'התקפה' };
  // the rows in front of the goalkeeper, from the defence up, each read from left to right
  const FORMATIONS = {
    '4-3-3': ['DDDD', 'MMM', 'AAA'], '4-2-3-1': ['DDDD', 'MM', 'AMA', 'A'], '4-4-2': ['DDDD', 'MMMM', 'AA'],
    '3-4-3': ['DDD', 'MMMM', 'AAA'], '3-5-2': ['DDD', 'MMMMM', 'AA']
  };
  const X = { 1: [50], 2: [32, 68], 3: [20, 50, 80], 4: [13, 37.5, 62.5, 87], 5: [10, 30, 50, 70, 90] };
  const $ = id => document.getElementById(id);
  const pitch = $('pitch'), picker = $('picker'), list = $('picker-list'), title = $('picker-title'), team = $('picker-team'), drop = $('picker-drop');
  const wide = matchMedia('(min-width:1000px)'), still = matchMedia('(prefers-reduced-motion: reduce)');

  function places(f) {
    const rows = FORMATIONS[f], out = [{ g: 'G', x: 50, y: 89 }];
    rows.forEach((row, r) => [...row].forEach((g, i) => {
      const x = X[row.length][i];
      // the wide players stand a little higher than the middle of their line
      out.push({ g, x, y: 69 - r * 57.5 / (rows.length - 1) - (row.length > 2 ? Math.abs(x - 50) / 18 : 0) });
    }));
    return out;
  }

  // what a card shows: the photo (or initials), the name and the team
  function face(p) {
    const f = document.createElement('span'), pic = document.createElement('span'), name = document.createElement('strong'), t = document.createElement('small');
    f.className = 'pcard'; pic.className = 'ppic'; name.textContent = p.n; t.textContent = p.t;
    if (p.ph) {
      const img = new Image(p.ph.w, p.ph.h);
      img.alt = ''; img.loading = 'lazy'; img.src = p.ph.s;
      img.title = `צילום: ${p.ph.a}${p.ph.l ? ' · ' + p.ph.l : ''}`;
      pic.append(img);
    } else pic.textContent = p.a;
    f.append(pic, name, t);
    return f;
  }

  // the eleven is kept on the visitor's own device: the formation, and who stands in each place
  const radio = f => document.querySelector(`[name=formation][value="${f}"]`);
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem('lineup')); } catch (e) {}
  if (saved && FORMATIONS[saved.f]) radio(saved.f).checked = true; else saved = null;
  function save() {
    const f = document.querySelector('[name=formation]:checked').value;
    try { localStorage.setItem('lineup', JSON.stringify({ f, s: slots.map(s => s.p ? [s.p.n, s.want] : 0) })); } catch (e) {}
  }

  let slots = places(document.querySelector('[name=formation]:checked').value).map((s, i) => {
    const [n, want] = saved && saved.s[i] || [];
    s.p = P.find(p => p.n === n) || null; s.want = want;   // a player who has since left the squads leaves an empty place
    s.el = document.createElement('button');
    s.el.type = 'button'; s.el.className = 'slot';
    s.el.onclick = () => choose(s);
    return s;
  });
  let current = slots[0];

  function draw(s) {
    s.el.style.left = s.x + '%'; s.el.style.top = s.y + '%';
    s.el.setAttribute('aria-label', s.p ? `${GROUPS[s.g]}: ${s.p.n}` : `${GROUPS[s.g]}: מקום פנוי`);
    if (s.p) s.el.replaceChildren(face(s.p));
    else s.el.innerHTML = `<span class="pempty"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="square"/></svg>${GROUPS[s.g]}</span>`;
  }

  function mark() {
    slots.forEach(s => s.el.toggleAttribute('data-current', s === current && picker.open));
    drop.hidden = !current.p;
    $('clear').disabled = !slots.some(s => s.p);
  }

  function fill() {
    const order = [current.g, ...Object.keys(GROUPS).filter(g => g !== current.g), ''];
    list.replaceChildren(...order.flatMap(g => {
      const of = P.filter(p => p.g === g && (!team.value || p.t === team.value));
      if (!of.length) return [];
      const h = document.createElement('h3'), ul = document.createElement('ul');
      h.textContent = GROUPS[g] || 'שחקנים נוספים';
      ul.append(...of.map(p => {
        const li = document.createElement('li'), b = document.createElement('button');
        b.type = 'button'; b.append(face(p)); b.onclick = () => put(p);
        b.setAttribute('aria-pressed', slots.some(s => s.p === p));
        li.append(b);
        return li;
      }));
      return [h, ul];
    }));
    list.scrollTop = 0;
    mark();
  }

  function choose(s) {
    current = s;
    if (!picker.open) picker.showModal();
    fill();
    title.focus({ preventScroll: true });
  }

  function put(p) {
    const s = current, from = slots.find(x => x.p === p);
    if (from && from !== s) { from.p = s.p; from.want = from.g; draw(from); }   // already on the pitch: the two trade places
    s.p = p; s.want = s.g; draw(s);   // want: the line this player was put in, kept through formation changes
    if (!still.matches) s.el.firstChild.animate([{ translate: '0 -18px', clipPath: 'inset(0 0 100% 0)' }, { translate: '0 0', clipPath: 'inset(0 0 0 0)' }],
      { duration: 420, easing: 'cubic-bezier(.16, 1, .3, 1)' });
    save();
    if (wide.matches) choose(slots.find(x => !x.p) || s);
    else picker.close();
  }

  function arrange(f) {
    const free = places(f), next = [];
    const take = (s, i) => next.push([s, free.splice(i, 1)[0]]);
    // everyone chosen stays on the pitch: first in the line they were put in, then wherever there is room
    const queue = [...slots.filter(s => s.p), ...slots.filter(s => !s.p)], rest = [];
    queue.forEach(s => { const i = free.findIndex(x => x.g === (s.p ? s.want : s.g)); i < 0 ? rest.push(s) : take(s, i); });
    rest.forEach(s => take(s, 0));
    const all = places(f), at = x => all.findIndex(a => a.x === x.x && a.y === x.y);
    next.sort((a, b) => at(a[1]) - at(b[1]));
    slots = next.map(([s, to]) => {
      const was = { left: s.x + '%', top: s.y + '%' };
      Object.assign(s, to); draw(s); pitch.append(s.el);
      if (!still.matches) s.el.animate([was, { left: s.x + '%', top: s.y + '%' }], { duration: 650, easing: 'cubic-bezier(.16, 1, .3, 1)' });
      return s;
    });
    save();
    if (picker.open) fill(); else mark();
  }

  // on a wide screen the players stand beside the pitch; on a phone they come up as a sheet
  function fit() {
    if (picker.open) picker.close();
    picker.toggleAttribute('open', wide.matches);
    fill();
  }

  document.querySelectorAll('[name=formation]').forEach(i => { i.onchange = () => arrange(i.value); });
  slots.forEach(s => { draw(s); pitch.append(s.el); });
  team.onchange = fill;
  drop.onclick = () => { current.p = null; draw(current); save(); if (wide.matches) choose(current); else picker.close(); };
  $('clear').onclick = () => { slots.forEach(s => { s.p = null; draw(s); }); save(); current = slots[0]; fill(); };
  $('picker-close').onclick = () => picker.close();
  picker.onclick = ev => { if (ev.target === picker && !wide.matches) picker.close(); };
  picker.addEventListener('close', () => { mark(); if (!wide.matches) current.el.focus({ preventScroll: true }); });
  wide.addEventListener('change', fit);
  fit();
})();
