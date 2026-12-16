// "בניית הרכב": pick a formation, tap a place on the pitch (or on the bench), tap a player.
// The formation decides where each player stands. A player dragged (mouse or finger) onto another swaps places with him.
// The lineup is kept on this device (and several can be saved by name), can be shared as a link, and exported as a picture.
(() => {
  const P = JSON.parse(document.getElementById('lineup-data').textContent);
  const BY_ID = Object.fromEntries(P.map(p => [p.id, p]));
  const GROUPS = { G: 'שוער', D: 'הגנה', M: 'קשר', A: 'התקפה' };
  // the rows in front of the goalkeeper, from the defence up, each read from left to right
  const FORMATIONS = {
    '4-3-3': ['DDDD', 'MMM', 'AAA'], '4-2-3-1': ['DDDD', 'MM', 'AMA', 'A'], '4-4-2': ['DDDD', 'MMMM', 'AA'],
    '3-4-3': ['DDD', 'MMMM', 'AAA'], '3-5-2': ['DDD', 'MMMMM', 'AA'], '5-3-2': ['DDDDD', 'MMM', 'AA'], '4-1-4-1': ['DDDD', 'M', 'MMMM', 'A']
  };
  const X = { 1: [50], 2: [32, 68], 3: [20, 50, 80], 4: [13, 37.5, 62.5, 87], 5: [10, 30, 50, 70, 90] };
  const BENCH = 11;
  const $ = id => document.getElementById(id);
  const pitch = $('pitch'), bench = $('bench'), picker = $('picker'), list = $('picker-list'), title = $('picker-title'),
        team = $('picker-team'), q = $('picker-q'), drop = $('picker-drop'), capBtn = $('picker-cap'), note = $('lnote');
  const wide = matchMedia('(min-width:1000px)'), still = matchMedia('(prefers-reduced-motion: reduce)');
  const formation = () => document.querySelector('[name=formation]:checked').value;
  const radio = f => document.querySelector(`[name=formation][value="${f}"]`);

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
  function face(p, captain) {
    const f = document.createElement('span'), pic = document.createElement('span'), name = document.createElement('strong'), t = document.createElement('small');
    f.className = 'pcard'; pic.className = 'ppic'; name.textContent = p.n; t.textContent = p.t;
    if (p.ph) {
      const img = new Image(p.ph.w, p.ph.h);
      img.alt = ''; img.loading = 'lazy'; img.src = p.ph.s; img.draggable = false;   // a dragged photo would start the browser's own drag
      img.title = `צילום: ${p.ph.a}${p.ph.l ? ' · ' + p.ph.l : ''}`;
      pic.append(img);
    } else pic.textContent = p.a;
    f.append(pic, name, t);
    if (captain) { const c = document.createElement('b'); c.className = 'cap'; c.textContent = 'C'; c.title = 'קפטן'; f.append(c); }
    return f;
  }

  // ---- the state: formation, the eleven (each with its place), the bench, the captain
  let slots = [], benchSlots = [], cap = null, current = null;
  function make(s, onBench) {
    s.el = document.createElement('button');
    s.el.type = 'button'; s.el.className = onBench ? 'slot bslot' : 'slot';
    s.bench = onBench;
    s.el.addEventListener('click', ev => { if (s.dragged) { s.dragged = false; ev.preventDefault(); return; } choose(s); });
    if (!onBench) drag(s);
    return s;
  }
  function snapshot() {   // what is kept: ids, not names, so a renamed player keeps his place
    return { f: formation(), s: slots.map(s => s.p ? [s.p.id, s.want] : 0),
             b: benchSlots.map(s => s.p ? s.p.id : 0), c: cap };
  }
  function load(st) {
    if (!st || !FORMATIONS[st.f]) st = { f: '4-3-3', s: [], b: [], c: null };
    radio(st.f).checked = true;
    pitch.querySelectorAll('.slot').forEach(el => el.remove());
    slots = places(st.f).map((s, i) => {
      const [id, want] = st.s[i] || [];
      s.p = BY_ID[id] || null; s.want = want || s.g;   // a player who has since left the squads leaves an empty place
      return make(s, false);
    });
    benchSlots = Array.from({ length: BENCH }, (_, i) => make({ g: '', p: BY_ID[(st.b || [])[i]] || null }, true));
    cap = st.c && BY_ID[st.c] ? st.c : null;
    bench.replaceChildren(...benchSlots.map(s => s.el));
    slots.forEach(s => { draw(s); pitch.append(s.el); });
    benchSlots.forEach(draw);
    current = slots[0];
    if (picker.open || wide.matches) fill(); else mark();
  }
  function save() {
    try { localStorage.setItem('lineup2', JSON.stringify(snapshot())); } catch (e) {}
    const used = [...slots, ...benchSlots].some(s => s.p);
    $('clear').disabled = !used; $('share').disabled = !used; $('store').disabled = !used;
  }

  function draw(s) {
    if (!s.bench) { s.el.style.left = s.x + '%'; s.el.style.top = s.y + '%'; }
    const where = s.bench ? 'ספסל' : GROUPS[s.g];
    s.el.setAttribute('aria-label', s.p ? `${where}: ${s.p.n}${s.p.id === cap ? ' (קפטן)' : ''}` : `${where}: מקום פנוי`);
    if (s.p) s.el.replaceChildren(face(s.p, s.p.id === cap));
    else s.el.innerHTML = `<span class="pempty"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="square"/></svg>${where}</span>`;
  }
  const redraw = () => [...slots, ...benchSlots].forEach(draw);

  function mark() {
    [...slots, ...benchSlots].forEach(s => s.el.toggleAttribute('data-current', s === current && (picker.open || wide.matches)));
    drop.hidden = !current.p;
    capBtn.hidden = !current.p || current.bench;
    capBtn.setAttribute('aria-pressed', !!current.p && current.p.id === cap);
    title.textContent = current.bench ? 'שחקנים לספסל' : `שחקנים: ${GROUPS[current.g]}`;
  }

  // the name search: Hebrew without geresh, quotes or niqqud, Latin without accents, any case
  const norm = t => t.normalize('NFD').replace(/[\u0300-\u036f\u0591-\u05c7'"׳״`’.\-]/g, '').replace(/\s+/g, ' ').toLowerCase().trim();
  let listAt = 0;
  list.addEventListener('scroll', () => { if (list.isConnected && list.offsetParent) listAt = list.scrollTop; }, { passive: true });

  function fill() {
    if (list.offsetParent) listAt = list.scrollTop;
    const order = [...Object.keys(GROUPS), ''];   // always the same order, so the list does not jump
    const taken = new Set([...slots, ...benchSlots].filter(s => s.p).map(s => s.p.id));
    const want = norm(q.value);
    list.replaceChildren(...order.flatMap(g => {
      const of = P.filter(p => p.g === g && (!team.value || p.t === team.value) && (!want || norm(p.n + ' ' + (p.l || '')).includes(want)));
      if (!of.length) return [];
      const h = document.createElement('h3'), ul = document.createElement('ul');
      h.textContent = GROUPS[g] || 'שחקנים נוספים';
      ul.append(...of.map(p => {
        const li = document.createElement('li'), b = document.createElement('button');
        b.type = 'button'; b.append(face(p)); b.onclick = () => put(p);
        b.setAttribute('aria-pressed', taken.has(p.id));
        li.append(b);
        return li;
      }));
      return [h, ul];
    }));
    if (!list.children.length) { const none = document.createElement('p'); none.className = 'pnone'; none.textContent = 'לא נמצא שחקן בשם הזה.'; list.append(none); }
    list.scrollTop = listAt;   // stay where the list was scrolled to
    mark();
  }

  function choose(s) {
    current = s;
    if (!picker.open) picker.showModal();
    fill();
    title.focus({ preventScroll: true });
  }

  function put(p) {
    const s = current, from = [...slots, ...benchSlots].find(x => x.p === p);
    if (from && from !== s) { from.p = s.p; if (!from.bench) from.want = from.g; draw(from); }   // already chosen: the two trade places
    s.p = p; if (!s.bench) s.want = s.g;   // want: the line this player was put in, kept through formation changes
    draw(s);
    if (!still.matches) s.el.firstChild.animate([{ translate: '0 -18px', clipPath: 'inset(0 0 100% 0)' }, { translate: '0 0', clipPath: 'inset(0 0 0 0)' }],
      { duration: 420, easing: 'cubic-bezier(.16, 1, .3, 1)' });
    save();
    if (q.value) { q.value = ''; }   // a search finds one player; the next pick starts from the whole list
    if (wide.matches) choose([...slots, ...benchSlots].find(x => !x.p) || s);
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
      Object.assign(s, to); s.moved = false; draw(s); pitch.append(s.el);
      if (!still.matches) s.el.animate([was, { left: s.x + '%', top: s.y + '%' }], { duration: 650, easing: 'cubic-bezier(.16, 1, .3, 1)' });
      return s;
    });
    save();
    if (picker.open || wide.matches) fill(); else mark();
  }

  // ---- dragging on the pitch (pointer events: a mouse, a pen or a finger)
  function drag(s) {
    let start = null;
    s.el.addEventListener('pointerdown', ev => {
      if (!s.p || ev.button > 0) return;
      start = { x: ev.clientX, y: ev.clientY, id: ev.pointerId, moving: false };
    });
    s.el.addEventListener('pointermove', ev => {
      if (!start || ev.pointerId !== start.id) return;
      if (!start.moving) {
        if (Math.hypot(ev.clientX - start.x, ev.clientY - start.y) < 6) return;
        start.moving = true; s.el.setPointerCapture(ev.pointerId); s.el.classList.add('dragging');
      }
      const r = pitch.getBoundingClientRect();
      s.x = Math.min(96, Math.max(4, (ev.clientX - r.left) / r.width * 100));
      s.y = Math.min(95, Math.max(5, (ev.clientY - r.top) / r.height * 100));
      s.el.style.left = s.x + '%'; s.el.style.top = s.y + '%';
      const near = nearest(s);
      slots.forEach(o => o.el.classList.toggle('target', o === near));
    });
    const end = ev => {
      if (!start || ev.pointerId !== start.id) return;
      const moved = start.moving; start = null;
      s.el.classList.remove('dragging'); slots.forEach(o => o.el.classList.remove('target'));
      if (!moved) return;
      s.dragged = true;   // the click that follows a drag does not open the list
      const near = nearest(s);
      // dropped on another player: the two swap; anywhere else: back to its place (the formation decides where players stand)
      if (near) { [s.p, near.p] = [near.p, s.p]; [s.want, near.want] = [near.want, s.want]; }
      s.x = s.px; s.y = s.py;
      draw(s); if (near) draw(near);
      save();
    };
    s.el.addEventListener('pointerup', end);
    s.el.addEventListener('pointercancel', end);
    s.el.addEventListener('pointerdown', () => { s.px = s.x; s.py = s.y; });
  }
  function nearest(s) {
    let best = null, d = 9;
    for (const o of slots) if (o !== s) { const k = Math.hypot(o.x - s.x, (o.y - s.y) * 1.42); if (k < d) { d = k; best = o; } }
    return best;
  }

  // ---- saved lineups, by name, on this device
  const stored = () => { try { return JSON.parse(localStorage.getItem('lineups')) || []; } catch (e) { return []; } };
  function listStored() {
    const sel = $('saved'), all = stored();
    sel.replaceChildren(new Option(all.length ? 'הרכבים שמורים' : 'אין הרכבים שמורים', ''), ...all.map((x, i) => new Option(x.name, i)));
    sel.disabled = !all.length; $('unsave').hidden = true;
  }
  $('store').onclick = () => {
    const name = (prompt('שם להרכב:', `הרכב ${formation()}`) || '').trim();
    if (!name) return;
    const all = stored().filter(x => x.name !== name);
    all.unshift({ name, st: snapshot() });
    try { localStorage.setItem('lineups', JSON.stringify(all.slice(0, 20))); } catch (e) {}
    listStored(); say(`ההרכב "${name}" נשמר במכשיר.`);
  };
  $('saved').onchange = ev => {
    const x = stored()[ev.target.value];
    $('unsave').hidden = !x;
    if (x) { load(x.st); save(); say(`נטען ההרכב "${x.name}".`); }
  };
  $('unsave').onclick = () => {
    const i = $('saved').value, all = stored();
    if (i === '' || !all[i]) return;
    const [x] = all.splice(i, 1);
    try { localStorage.setItem('lineups', JSON.stringify(all)); } catch (e) {}
    listStored(); say(`ההרכב "${x.name}" נמחק מהרשימה.`);
  };
  function say(t) { note.textContent = t; }

  // ---- sharing: the lineup travels in the link itself
  const enc = st => btoa(unescape(encodeURIComponent(JSON.stringify(st)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  const dec = s => JSON.parse(decodeURIComponent(escape(atob(s.replace(/-/g, '+').replace(/_/g, '/')))));
  const link = () => `${location.origin}${location.pathname}#xi=${enc(snapshot())}`;

  // ---- the picture: the pitch in the site's colours, with the page's logo, in 4:5, 9:16 or 1:1
  const SIZES = { '4:5': [1080, 1350], '9:16': [1080, 1920], '1:1': [1080, 1080] };
  const loadImg = src => new Promise(ok => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });
  async function picture(ratio) {
    // drawn at twice the size of the post (2160 px wide), so it stays sharp when a phone zooms in or a site scales it
    const [W, H] = SIZES[ratio], S = 2, c = document.createElement('canvas'); c.width = W * S; c.height = H * S;
    const g = c.getContext('2d'), css = getComputedStyle(document.documentElement);
    g.scale(S, S); g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
    const col = n => css.getPropertyValue(n).trim();
    const navy = col('--navy') || '#0a1430', grana = col('--grana') || '#8a0c38', blau = col('--blau') || '#1a4fa0', gold = col('--gold') || '#e9b949', cream = '#f3ecdf';
    await document.fonts.ready;
    const font = (w, s) => `${w} ${s}px "Rubik UI", "Rubik Text", Rubik, sans-serif`;
    const rrect = (x, y, w, h, r) => { g.beginPath(); g.roundRect ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h); };
    g.fillStyle = navy; g.fillRect(0, 0, W, H);
    // scarf stripes at top and bottom, like the site's ribs
    [[0, grana], [10, gold], [14, blau], [24, gold]].forEach(([y, f]) => { g.fillStyle = f; g.fillRect(0, y, W, y < 20 ? 10 : 4); g.fillRect(0, H - y - (y < 20 ? 10 : 4), W, y < 20 ? 10 : 4); });
    const logo = await loadImg(document.querySelector('.brand img').src.replace('full.webp', 'full-hd.webp'));   // the sharp copy, made from the logo's layers
    const top = 44, head = ratio === '9:16' ? 120 : ratio === '1:1' ? 84 : 96;
    if (logo) g.drawImage(logo, W - 50 - head * .96, top, head * .96, head);
    g.direction = 'rtl'; g.textAlign = 'right'; g.fillStyle = cream;
    g.font = font(800, head * .52); g.fillText('ההרכב שלי', W - 74 - head, top + head * .5);
    g.font = font(600, head * .32); g.fillStyle = gold; g.fillText(`לה מאסיה · ${formation()}`, W - 74 - head, top + head * .95);
    const foot = 64, y0 = top + head + 24, room = H - y0 - foot, PR = 100 / 142;   // the pitch keeps the builder's shape
    const on = benchSlots.filter(s => s.p).map(s => s.p);

    // a card as the builder draws it: the photo (or initials) over the name, framed in gold; the captain's C in its corner
    async function card(p, x, y, w, nameFs) {
      const ph = w * .92, nh = nameFs * 2.05 + w * .05, h = ph + nh, r = Math.max(4, w * .04), lw = Math.max(2, w * .016);
      g.save(); rrect(x, y, w, h, r); g.fillStyle = navy; g.fill(); g.clip();
      g.fillStyle = blau; g.fillRect(x, y, w, ph);
      const img = p.ph ? await loadImg(p.ph.s.replace(/-s\.webp$/, '.webp')) : null;   // the full photo, not the small copy the list uses
      if (img) {   // cover, as the builder's object-position 50% 20%, kept inside the photo's part of the card
        const k = Math.max(w / img.width, ph / img.height), iw = img.width * k, ih = img.height * k;
        g.save(); g.beginPath(); g.rect(x, y, w, ph); g.clip(); g.drawImage(img, x + (w - iw) / 2, y + (ph - ih) * .2, iw, ih); g.restore();
      } else { g.fillStyle = gold; g.font = font(700, w * .32); g.textAlign = 'center'; g.direction = 'rtl'; g.fillText(p.a, x + w / 2, y + ph / 2 + w * .11); }
      // the name: on one line where it fits, else in two (the words split where the builder's card would wrap them)
      g.font = font(700, nameFs); g.textAlign = 'center'; g.direction = 'rtl'; g.fillStyle = cream;
      const words = p.n.split(' '), maxW = w * .94; let lines = [p.n];
      if (g.measureText(p.n).width > maxW && words.length > 1) {
        let best = null;
        for (let i = 1; i < words.length; i++) {
          const a = words.slice(0, i).join(' '), b = words.slice(i).join(' '), m = Math.max(g.measureText(a).width, g.measureText(b).width);
          if (!best || m < best[0]) best = [m, [a, b]];
        }
        lines = best[1];
      }
      const widest = Math.max(...lines.map(t => g.measureText(t).width));
      if (widest > maxW) g.font = font(700, nameFs * maxW / widest);   // a long single word shrinks to fit
      const lh = nameFs * 1.02, ny = y + ph + nh / 2 - (lines.length - 1) * lh / 2 + nameFs * .36;
      lines.forEach((t, k) => g.fillText(t, x + w / 2, ny + k * lh));
      g.restore();
      rrect(x + lw / 2, y + lw / 2, w - lw, h - lw, r); g.lineWidth = lw; g.strokeStyle = gold; g.stroke();
      if (p.id === cap) {
        const cr = w * .1, cx = x + w - w * .04 - cr, cy = y + w * .04 + cr;
        g.beginPath(); g.arc(cx, cy, cr, 0, Math.PI * 2); g.fillStyle = gold; g.fill();
        g.fillStyle = navy; g.font = font(800, cr * 1.1); g.textAlign = 'center'; g.fillText('C', cx, cy + cr * .38);
      }
      return h;
    }
    // a place nobody was picked for: a dashed frame with a plus and its line's name, as in the builder
    function empty(x, y, w, h, label) {
      const r = Math.max(4, w * .04);
      g.save(); rrect(x, y, w, h, r); g.fillStyle = 'rgba(0,0,0,.35)'; g.fill();
      g.setLineDash([w * .06, w * .045]); g.lineWidth = Math.max(2, w * .014); g.strokeStyle = 'rgba(243,236,223,.6)'; g.stroke(); g.restore();
      const pl = w * .19, cx = x + w / 2, cy = y + h * .42;
      g.strokeStyle = cream; g.lineWidth = Math.max(3, w * .035);
      g.beginPath(); g.moveTo(cx - pl, cy); g.lineTo(cx + pl, cy); g.moveTo(cx, cy - pl); g.lineTo(cx, cy + pl); g.stroke();
      g.fillStyle = cream; g.font = font(700, w * .16); g.textAlign = 'center'; g.direction = 'rtl'; g.fillText(label, cx, y + h * .78);
    }

    // a bench player beside the pitch: the face, and the name in one or two lines next to it, framed like a card
    async function row(p, x, y, w, h) {
      const r = Math.max(4, h * .08), lw = 2, fw = h;
      g.save(); rrect(x, y, w, h, r); g.fillStyle = navy; g.fill(); g.clip();
      g.fillStyle = blau; g.fillRect(x + w - fw, y, fw, h);
      const img = p.ph ? await loadImg(p.ph.s.replace(/-s\.webp$/, '.webp')) : null;
      if (img) { const k = Math.max(fw / img.width, h / img.height), iw = img.width * k, ih = img.height * k; g.drawImage(img, x + w - fw + (fw - iw) / 2, y + (h - ih) * .2, iw, ih); }
      else { g.fillStyle = gold; g.font = font(700, h * .36); g.textAlign = 'center'; g.direction = 'rtl'; g.fillText(p.a, x + w - fw / 2, y + h * .62); }
      g.restore();
      const tw = w - fw - 16; let fs = Math.min(32, h * .42);
      g.font = font(700, fs); g.textAlign = 'right'; g.direction = 'rtl'; g.fillStyle = cream;
      const words = p.n.split(' ');
      let lines = g.measureText(p.n).width <= tw || words.length < 2 ? [p.n] : [words.slice(0, -1).join(' '), words[words.length - 1]];
      const widest = Math.max(...lines.map(t => g.measureText(t).width));
      if (widest > tw) { fs *= tw / widest; g.font = font(700, fs); }
      const lh = fs * 1.08, ty = y + h / 2 - (lines.length - 1) * lh / 2 + fs * .36;
      lines.forEach((t, k) => g.fillText(t, x + w - fw - 8, ty + k * lh));
      rrect(x + lw / 2, y + lw / 2, w - lw, h - lw, r); g.lineWidth = lw; g.strokeStyle = gold; g.stroke();
      if (p.id === cap) { const cr = h * .16; g.beginPath(); g.arc(x + w - fw + cr + 4, y + cr + 4, cr, 0, Math.PI * 2); g.fillStyle = gold; g.fill(); }
    }

    // where things go: in a story the bench is under the pitch; in a post or a square it is a column beside it
    const gap = 12, side = ratio !== '9:16' && on.length;
    let pw, ph, px, py, bench = null;
    if (!on.length) { ph = Math.min(room, (W - 80) / PR); pw = ph * PR; px = (W - pw) / 2; py = y0 + (room - ph) / 2; }
    else if (side) {
      // the bench takes a column of rows; the pitch the rest, as tall as the picture allows
      const bw = ratio === '1:1' ? 300 : 250;
      pw = Math.min(W - 80 - bw - 28, room * PR); ph = pw / PR; px = W - 40 - pw; py = y0 + (room - ph) / 2;
      const rh = Math.min(84, (ph - 44 - gap * (on.length - 1)) / on.length);
      bench = { side: true, x: 40, y: py + 44, w: bw, rh };
    } else {
      const cols = Math.min(6, on.length), cw = Math.min(170, (W - 80 - gap * (cols - 1)) / cols), rows = Math.ceil(on.length / cols);
      const bh = 44 + rows * (cw * .97 + Math.max(22, cw * .2) * 2.05 + gap);
      ph = Math.min(room - bh - 16, (W - 80) / PR); pw = ph * PR; px = (W - pw) / 2; py = y0;
      bench = { x: (W - (cols * cw + (cols - 1) * gap)) / 2, y: py + ph + 16 + 44, cols, cw, w: cols * cw + (cols - 1) * gap };
    }
    // the pitch: grana, a darker stripe every other tenth, and its lines (the builder's own drawing)
    g.save(); rrect(px, py, pw, ph, 10); g.clip();
    g.fillStyle = grana; g.fillRect(px, py, pw, ph);
    for (let i = 0; i < 10; i += 2) { g.fillStyle = 'rgba(0,0,0,.16)'; g.fillRect(px, py + i * ph / 10, pw, ph / 10); }
    g.translate(px, py); g.scale(pw / 100, ph / 140);
    g.strokeStyle = 'rgba(243,236,223,.4)'; g.lineWidth = .5;
    g.stroke(new Path2D('M4 4h92v132H4zM4 70h92M24 4v20h52V4M38 4v7h24V4M24 136v-20h52v20M38 136v-7h24v7M41 24a11 11 0 0 0 18 0M41 116a11 11 0 0 1 18 0'));
    g.beginPath(); g.arc(50, 70, 13, 0, Math.PI * 2); g.stroke();
    g.restore();
    // the eleven where they stand in the builder, each card centred on its place
    const cw = pw * .175, nameFs = pw * .05, chFull = cw * .92 + nameFs * 2.05 + cw * .05;
    for (const s of slots) {
      const cx = px + s.x / 100 * pw, cy = py + s.y / 100 * ph;
      if (s.p) await card(s.p, cx - cw / 2, cy - chFull / 2, cw, nameFs);
      else { const eh = cw / .75; empty(cx - cw / 2, cy - eh / 2, cw, eh, GROUPS[s.g]); }
    }
    // the bench: the same cards, in rows (RTL: the first one on the right)
    if (bench && bench.side) {
      g.fillStyle = gold; g.font = font(700, 34); g.textAlign = 'right'; g.direction = 'rtl';
      g.fillText('ספסל', bench.x + bench.w, bench.y - 12);
      for (const [i, p] of on.entries()) await row(p, bench.x, bench.y + i * (bench.rh + gap), bench.w, bench.rh);
    } else if (bench) {
      g.fillStyle = gold; g.font = font(700, 34); g.textAlign = 'right'; g.direction = 'rtl';
      g.fillText('ספסל', bench.x + bench.w, bench.y - 12);
      const bf = Math.max(22, bench.cw * .2), rowH = bench.cw * .92 + bf * 2.05 + bench.cw * .05 + gap;
      for (const [i, p] of on.entries()) {
        const col_ = i % bench.cols, row = Math.floor(i / bench.cols);
        await card(p, bench.x + bench.w - (col_ + 1) * bench.cw - col_ * gap, bench.y + row * rowH, bench.cw, bf);
      }
    }
    g.fillStyle = 'rgba(243,236,223,.8)'; g.font = font(600, 32); g.textAlign = 'center'; g.direction = 'rtl';
    g.fillText('בארסה מאניה: לה מאסיה', W / 2, H - 30);
    return new Promise(ok => c.toBlob(ok, 'image/png'));
  }
  const dlg = $('exporter');
  $('export').onclick = () => dlg.showModal();
  $('ex-close').onclick = () => dlg.close();
  const ratio = () => dlg.querySelector('[name=ratio]:checked').value;
  $('ex-download').onclick = async () => {
    const b = await picture(ratio()), a = document.createElement('a');
    a.href = URL.createObjectURL(b); a.download = `lineup-${ratio().replace(':', 'x')}.png`; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  };
  $('ex-share').onclick = async () => {
    const b = await picture(ratio()), file = new File([b], 'lineup.png', { type: 'image/png' });
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try { await navigator.share({ files: [file], title: 'ההרכב שלי', text: link() }); } catch (e) {}
    } else { $('ex-download').click(); say('בדפדפן הזה אי אפשר לשתף תמונה ישירות, אז היא ירדה למכשיר.'); }
  };
  $('share').onclick = async () => {
    const url = link();
    if (navigator.share) { try { await navigator.share({ title: 'ההרכב שלי בלה מאסיה', url }); return; } catch (e) { if (e.name === 'AbortError') return; } }
    try { await navigator.clipboard.writeText(url); say('הקישור להרכב הועתק.'); } catch (e) { prompt('הקישור להרכב:', url); }
  };

  // ---- the rest of the controls
  document.querySelectorAll('[name=formation]').forEach(i => { i.onchange = () => arrange(i.value); });
  team.onchange = fill;
  q.addEventListener('input', () => { listAt = 0; fill(); });
  drop.onclick = () => { if (current.p && current.p.id === cap) cap = null; current.p = null; draw(current); save(); if (wide.matches) choose(current); else picker.close(); };
  capBtn.onclick = () => { if (!current.p) return; cap = cap === current.p.id ? null : current.p.id; redraw(); save(); mark(); };
  $('clear').onclick = () => {
    if (!confirm('לאפס את ההרכב? כל השחקנים יורדו מהמגרש ומהספסל.')) return;
    load({ f: formation(), s: [], b: [], c: null }); save(); say('ההרכב אופס.');
  };
  $('picker-close').onclick = () => picker.close();
  picker.onclick = ev => { if (ev.target === picker && !wide.matches) picker.close(); };
  picker.addEventListener('close', () => { mark(); if (!wide.matches) current.el.focus({ preventScroll: true }); });
  function fit() {   // on a wide screen the players stand beside the pitch; on a phone they come up as a sheet
    if (picker.open) picker.close();
    picker.toggleAttribute('open', wide.matches);
    fill();
  }
  wide.addEventListener('change', fit);

  // start: a shared link first, then this device's last lineup (an older one kept names: matched by name)
  let st = null;
  if (location.hash.startsWith('#xi=')) { try { st = dec(location.hash.slice(4)); say('נטען הרכב מקישור ששותף.'); } catch (e) {} }
  if (!st) { try { st = JSON.parse(localStorage.getItem('lineup2')); } catch (e) {} }
  if (!st) { try { const old = JSON.parse(localStorage.getItem('lineup')); if (old) st = { f: old.f, s: old.s.map(x => x ? [(P.find(p => p.n === x[0]) || {}).id, x[1]] : 0), b: [], c: null }; } catch (e) {} }
  load(st); listStored(); save(); fit();
})();
