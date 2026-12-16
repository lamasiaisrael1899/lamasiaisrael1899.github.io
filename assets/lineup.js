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
    const [W, H] = SIZES[ratio], c = document.createElement('canvas'); c.width = W; c.height = H;
    const g = c.getContext('2d'), css = getComputedStyle(document.documentElement);
    g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
    const col = n => css.getPropertyValue(n).trim();
    const navy = col('--navy') || '#0a1430', grana = col('--grana') || '#8a0c38', blau = col('--blau') || '#1a4fa0', gold = col('--gold') || '#e9b949', cream = '#f3ecdf';
    await document.fonts.ready;
    const font = (w, s) => `${w} ${s}px "Rubik UI", "Rubik Text", Rubik, sans-serif`;
    g.fillStyle = navy; g.fillRect(0, 0, W, H);
    // scarf stripes at top and bottom, like the site's ribs
    [[0, grana], [10, gold], [14, blau], [24, gold]].forEach(([y, f]) => { g.fillStyle = f; g.fillRect(0, y, W, y < 20 ? 10 : 4); g.fillRect(0, H - y - (y < 20 ? 10 : 4), W, y < 20 ? 10 : 4); });
    const logo = await loadImg(document.querySelector('.brand img').src.replace('full.webp', 'full-hd.webp'));   // the sharp copy, made from the logo's layers
    const top = 44, head = ratio === '9:16' ? 120 : 96;
    if (logo) g.drawImage(logo, W - 50 - head * .96, top, head * .96, head);
    g.direction = 'rtl'; g.textAlign = 'right'; g.fillStyle = cream;
    g.font = font(800, head * .52); g.fillText('ההרכב שלי', W - 74 - head, top + head * .5);
    g.font = font(600, head * .32); g.fillStyle = gold; g.fillText(`לה מאסיה · ${formation()}`, W - 74 - head, top + head * .95);
    // the pitch
    const on = benchSlots.filter(s => s.p).map(s => s.p);
    // the bench: in a story, faces in two rows; in a post or a square, the names as lines of text
    const benchFace = ratio === '9:16', br = 48, bfs = 28, rowH = 2 * br + 2 * bfs * 1.18 + 34;
    g.font = font(600, 32); g.direction = 'rtl';
    const benchText = [];
    const label = 'ספסל: ', labW = (g.measureText(label).width);
    if (on.length && !benchFace) {
      let line = '';
      for (const [k, p] of on.entries()) {
        const add = p.n + (k < on.length - 1 ? ', ' : '');
        if (g.measureText(line + add).width > W - 80 - (benchText.length ? 0 : labW) && line.trim()) { benchText.push(line); line = ''; }
        line += add;
      }
      benchText.push(line);
    }
    const benchH = !on.length ? 0 : benchFace ? 50 + Math.ceil(on.length / 6) * rowH : benchText.length * 44 + 16, foot = 70;
    const py = top + head + 22, ph = H - py - benchH - foot, pw = Math.min(W - 70, ph / (ratio === '1:1' ? .95 : 1.15)), px = (W - pw) / 2;
    g.fillStyle = grana; g.fillRect(px, py, pw, ph);   // the site's pitch: grana, with a darker stripe every other tenth
    for (let i = 0; i < 10; i += 2) { g.fillStyle = 'rgba(0,0,0,.16)'; g.fillRect(px, py + i * ph / 10, pw, ph / 10); }
    g.strokeStyle = 'rgba(243,236,223,.45)'; g.lineWidth = 3;
    const L = (x, y) => [px + x / 100 * pw, py + y / 140 * ph];
    g.strokeRect(...L(4, 4), pw * .92, ph * 132 / 140);
    g.beginPath(); g.moveTo(...L(4, 70)); g.lineTo(...L(96, 70)); g.stroke();
    g.beginPath(); g.arc(...L(50, 70), pw * .13, 0, Math.PI * 2); g.stroke();
    g.strokeRect(...L(24, 4), pw * .52, ph * 20 / 140); g.strokeRect(...L(24, 116), pw * .52, ph * 20 / 140);
    // as big as the pitch allows, with room for every line's faces and two-line names (more lines, smaller faces)
    // names: on one line where the line of players leaves room, else in two (first name, surname); faces as big as the
    // pitch allows with room for every line's faces and names
    const rowsF = FORMATIONS[formation()], lines = rowsF.length + 1, slotW = pw / Math.max(...rowsF.map(x => x.length)) * .92, NFS = ratio === '9:16' ? 34 : ratio === '4:5' ? 30 : 28;
    g.font = font(700, NFS);
    const nameLines = p => { const w = p.n.split(' ');
      return g.measureText(p.n).width + 18 <= slotW || w.length < 2 ? [p.n] : [w.slice(0, -1).join(' '), w[w.length - 1]]; };
    const maxL = Math.max(1, ...slots.filter(s => s.p).map(s => nameLines(s.p).length));
    const lab = maxL * NFS * 1.18 + 14;
    const R = Math.max(30, Math.min(pw * .078, ph * .062, (ph / lines - lab - 16) / 2));
    async function token(p, x, y, r) {
      g.save(); g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fillStyle = blau; g.fill(); g.clip();
      const img = p.ph ? await loadImg(p.ph.s.replace(/-s\.webp$/, '.webp')) : null;   // the full photo, not the small copy the page uses
      if (img) { const s = Math.max(2 * r / img.width, 2 * r / img.height); g.drawImage(img, x - img.width * s / 2, y - r * 1.1, img.width * s, img.height * s); }
      else { g.fillStyle = gold; g.font = font(800, r * .8); g.textAlign = 'center'; g.direction = 'rtl'; g.fillText(p.a, x, y + r * .28); }
      g.restore();
      g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.lineWidth = 4; g.strokeStyle = gold; g.stroke();
      if (p.id === cap) { g.beginPath(); g.arc(x + r * .75, y - r * .75, r * .32, 0, Math.PI * 2); g.fillStyle = gold; g.fill();
        g.fillStyle = navy; g.font = font(800, r * .4); g.textAlign = 'center'; g.fillText('C', x + r * .75, y - r * .6); }
      // the full name under the face: first name(s), then the surname, each on its own line
      const fs = r === br ? bfs : NFS, lh = fs * 1.18;
      g.font = font(700, fs);
      const words = p.n.split(' '), lines = r === br ? (words.length > 1 ? [words.slice(0, -1).join(' '), words[words.length - 1]] : [p.n]) : nameLines(p);
      g.font = font(700, fs); g.textAlign = 'center'; g.direction = 'rtl';
      const tw = Math.max(...lines.map(t => g.measureText(t).width)) + 18;
      g.fillStyle = 'rgba(10,20,48,.85)'; g.fillRect(x - tw / 2, y + r + 6, tw, lh * lines.length + 8);
      g.fillStyle = cream; lines.forEach((t, k) => g.fillText(t, x, y + r + 6 + lh * (k + 1) - fs * .2));
    }
    // the lines spread over the whole pitch: the forwards' faces at the top edge, the goalkeeper's name above the bottom edge
    const ys = slots.map(s => s.y), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const a = (R + 10) / ph, b = 1 - (R + lab + 10) / ph;
    for (const s of slots) {
      const x = px + s.x / 100 * pw, y = py + (a + (s.y - y0) / (y1 - y0) * (b - a)) * ph;
      if (s.p) { await token(s.p, x, y, R); continue; }
      // a place nobody was picked for: an open circle with its line's name
      g.save(); g.setLineDash([12, 9]); g.beginPath(); g.arc(x, y, R, 0, Math.PI * 2); g.fillStyle = 'rgba(10,20,48,.35)'; g.fill();
      g.lineWidth = 3; g.strokeStyle = 'rgba(243,236,223,.6)'; g.stroke(); g.restore();
      g.font = font(600, NFS * .8); g.textAlign = 'center'; g.direction = 'rtl'; g.fillStyle = 'rgba(243,236,223,.75)';
      g.fillText(GROUPS[s.g], x, y + NFS * .28);
    }
    // the bench: names in a row (in a square picture, a single line of names)
    g.direction = 'rtl'; g.textAlign = 'right';
    if (on.length && benchFace) {
      const by = py + ph + 14, gap = (W - 80) / 6;
      g.fillStyle = gold; g.font = font(700, 36); g.fillText('ספסל', W - 40, by + 36);
      for (const [i, p] of on.entries()) {
        const row = Math.floor(i / 6), inRow = Math.min(6, on.length - row * 6), x0 = (W - gap * inRow) / 2;
        await token(p, W - x0 - gap * (i % 6) - gap / 2, by + 50 + br + row * rowH, br);
      }
    } else if (on.length) {
      g.font = font(600, 32);
      g.fillStyle = gold; g.fillText(label, W - 40, py + ph + 44);
      benchText.forEach((t, k) => { g.fillStyle = cream; g.fillText(t, W - 40 - (k ? 0 : labW), py + ph + 44 + k * 44); });
    }
    g.fillStyle = 'rgba(243,236,223,.8)'; g.font = font(600, 32); g.textAlign = 'center';
    g.fillText('בארסה מאניה: לה מאסיה', W / 2, H - 34);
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
