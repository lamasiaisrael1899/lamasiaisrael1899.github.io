// "בניית הרכב": a tactics board. Pick a formation, tap a place on the pitch (or on the bench), tap a player in the gallery.
// The formation decides where each player stands. A player dragged (mouse or finger) onto another place trades places with whoever is there;
// on a touch screen the same is done by tapping a player, "הזזה", and then the other place.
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
  // each place's role: the short mark on the pitch, and its name in Hebrew
  const ROLE = {
    GK: 'שוער', LB: 'מגן שמאלי', RB: 'מגן ימני', CB: 'בלם', LWB: 'מגן כנף שמאלי', RWB: 'מגן כנף ימני', DM: 'קשר אחורי', CM: 'קשר',
    AM: 'קשר התקפי', LM: 'קשר שמאלי', RM: 'קשר ימני', LW: 'כנף שמאל', RW: 'כנף ימין', ST: 'חלוץ'
  };
  const BENCH = 11;
  const $ = id => document.getElementById(id);
  const pitch = $('pitch'), bench = $('bench'), picker = $('picker'), list = $('picker-list'), title = $('picker-title'),
        team = $('picker-team'), q = $('picker-q'), note = $('lnote'), menu = $('xi-menu');
  const KIT = { f: pitch.dataset.kit, g: pitch.dataset.kitGk };
  const wide = matchMedia('(min-width:1000px)'), still = matchMedia('(prefers-reduced-motion: reduce)');
  const formation = () => document.querySelector('[name=formation]:checked').value;
  const radio = f => document.querySelector(`[name=formation][value="${f}"]`);

  function role(row, i, r) {
    const n = row.length, c = row[i];
    if (c === 'D') return n === 3 ? 'CB' : n === 4 ? ['LB', 'CB', 'CB', 'RB'][i] : ['LWB', 'CB', 'CB', 'CB', 'RWB'][i];
    if (c === 'A') return n === 1 || n === 2 ? 'ST' : row === 'AMA' ? (i ? 'RW' : 'LW') : ['LW', 'ST', 'RW'][i];
    if (row === 'AMA') return 'AM';
    if (n === 1) return r === 1 ? 'DM' : 'AM';
    if (n === 2) return 'DM';
    if (n === 4) return ['LM', 'CM', 'CM', 'RM'][i];
    if (n === 5) return ['LM', 'CM', 'CM', 'CM', 'RM'][i];
    return 'CM';
  }
  function places(f) {
    const rows = FORMATIONS[f], out = [{ g: 'G', r: 'GK', x: 50, y: 88 }];
    rows.forEach((row, r) => [...row].forEach((g, i) => {
      const x = X[row.length][i];
      // the wide players stand a little higher than the middle of their line
      out.push({ g, r: role(row, i, r + 1), x, y: 68 - r * 56 / (rows.length - 1) - (row.length > 2 ? Math.abs(x - 50) / 18 : 0) });
    }));
    return out;
  }

  // a face: the photo, or the shirt (the goalkeeper's for a goalkeeper) for a player with no photo
  function pic(p, cls) {
    const box = document.createElement('span'), img = new Image();
    box.className = cls; img.alt = ''; img.decoding = 'async'; img.draggable = false;
    if (p.ph) {
      img.width = p.ph.w; img.height = p.ph.h; img.src = p.ph.s;
      if (p.ph.a) img.title = `צילום: ${p.ph.a}${p.ph.l ? ' · ' + p.ph.l : ''}`;
    } else { box.classList.add('kit'); img.src = p.g === 'G' ? KIT.g : KIT.f; }
    box.append(img);
    return box;
  }

  // ---- the state: formation, the eleven (each with its place), the bench, the captain
  let slots = [], benchSlots = [], cap = null, current = null, moving = null;
  const all = () => [...slots, ...benchSlots];
  function make(s, onBench) {
    s.el = document.createElement('button');
    s.el.type = 'button'; s.bench = onBench;
    s.el.addEventListener('click', ev => { if (s.dragged) { s.dragged = false; ev.preventDefault(); return; } tap(s); });
    drag(s);
    return s;
  }
  function snapshot() {   // what is kept: ids, not names, so a renamed player keeps his place
    return { f: formation(), s: slots.map(s => s.p ? [s.p.id, s.want] : 0), b: benchSlots.map(s => s.p ? s.p.id : 0), c: cap };
  }
  function load(st) {
    if (!st || !FORMATIONS[st.f]) st = { f: '4-3-3', s: [], b: [], c: null };
    radio(st.f).checked = true;
    pitch.querySelectorAll('.xi-slot').forEach(el => el.remove());
    slots = places(st.f).map((s, i) => {
      const [id, want] = st.s[i] || [];
      s.p = BY_ID[id] || null; s.want = want || s.g;   // a player who has since left the squads leaves an empty place
      return make(s, false);
    });
    benchSlots = Array.from({ length: BENCH }, (_, i) => make({ g: '', r: '', p: BY_ID[(st.b || [])[i]] || null }, true));
    cap = st.c && BY_ID[st.c] ? st.c : null;
    moving = null; hideMenu();
    bench.replaceChildren(...benchSlots.map(s => s.el));
    slots.forEach(s => { draw(s); pitch.append(s.el); });
    benchSlots.forEach(draw);
    current = slots.find(s => !s.p) || slots[0];
    fill();
  }
  function save() {
    try { localStorage.setItem('lineup2', JSON.stringify(snapshot())); } catch (e) {}
    const used = all().some(s => s.p);
    $('clear').disabled = !used; $('share').disabled = !used; $('store').disabled = !used;
  }

  const plus = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6v12M6 12h12"/></svg>';
  function draw(s) {
    const where = s.bench ? 'ספסל' : ROLE[s.r];
    s.el.className = 'xi-slot' + (s.p ? '' : ' empty');
    if (!s.bench) { s.el.style.left = s.x + '%'; s.el.style.top = s.y + '%'; }
    s.el.setAttribute('aria-label', s.p ? `${where}: ${s.p.n}${s.p.id === cap && !s.bench ? ' (קפטן)' : ''}` : `${where}: מקום פנוי`);
    const name = document.createElement('span');
    name.className = 'xi-name';
    if (s.p) {
      const av = pic(s.p, 'xi-av');
      if (!s.bench) { const pos = document.createElement('span'); pos.className = 'xi-pos'; pos.textContent = s.r; pos.title = ROLE[s.r]; av.append(pos); }
      if (!s.bench && s.p.id === cap) { const c = document.createElement('b'); c.className = 'xi-c'; c.textContent = 'C'; c.title = 'קפטן'; av.append(c); }
      name.textContent = s.p.n;
      s.el.replaceChildren(av, name);
    } else {
      const av = document.createElement('span'); av.className = 'xi-av'; av.innerHTML = plus;
      name.textContent = s.bench ? 'מחליף' : ROLE[s.r];
      s.el.replaceChildren(av, name);
    }
    s.el.toggleAttribute('data-current', s === current);
    s.el.classList.toggle('moving', s === moving);
  }
  const redraw = () => all().forEach(draw);

  function mark() {
    all().forEach(s => { s.el.toggleAttribute('data-current', s === current); s.el.classList.toggle('moving', s === moving); });
    title.textContent = current.bench ? 'בחירת מחליף לספסל' : `בחירת ${ROLE[current.r]}`;
  }

  // ---- the gallery: search by name, a team, a position
  const norm = t => t.normalize('NFD').replace(/[\u0300-\u036f\u0591-\u05c7'"׳״`’.\-]/g, '').replace(/\s+/g, ' ').toLowerCase().trim();
  const ORDER = { G: 0, D: 1, M: 2, A: 3, '': 4 };
  let tab = '';
  function setTab(g) {
    tab = g || '';
    document.querySelectorAll('.xi-tab').forEach(b => b.setAttribute('aria-selected', b.dataset.g === tab));
  }
  function fill() {
    const at = list.scrollTop;
    const taken = new Set(all().filter(s => s.p).map(s => s.p.id));
    const want = norm(q.value);
    const of = P.filter(p => (!tab || p.g === tab) && (!team.value || p.t === team.value) && (!want || norm(p.n + ' ' + (p.l || '')).includes(want)))
                .sort((a, b) => ORDER[a.g] - ORDER[b.g]);
    list.replaceChildren(...of.map(p => {
      const li = document.createElement('li'), b = document.createElement('button'), n = document.createElement('b'), t = document.createElement('small'), i = document.createElement('i');
      b.type = 'button'; b.className = 'xi-card';
      n.textContent = p.n; i.textContent = GROUPS[p.g] || ''; t.append(p.t + (p.g ? ' · ' : ''), i);
      b.append(pic(p, 'ph'), n, t);
      b.setAttribute('aria-pressed', taken.has(p.id));
      b.setAttribute('aria-label', `${p.n}, ${p.t}${p.g ? ', ' + GROUPS[p.g] : ''}${taken.has(p.id) ? ', כבר בהרכב' : ''}`);
      b.onclick = () => put(p);
      li.append(b);
      return li;
    }));
    if (!of.length) { const none = document.createElement('li'); none.className = 'xi-none'; none.textContent = 'לא נמצא שחקן. אפשר לנקות את החיפוש או לבחור "הכל".'; list.append(none); }
    list.scrollTop = at;
    mark();
  }

  // ---- choosing a place
  function tap(s) {
    if (moving) {   // the second tap of a move: the two places trade
      const from = moving; moving = null;
      if (from !== s) { const who = from.p.n, other = s.p && s.p.n; trade(from, s); say(other ? `${who} ו${other} החליפו מקומות.` : `${who} עבר למקום החדש.`); }
      else say('ההזזה בוטלה.');
      redraw(); save(); fill();
      return;
    }
    current = s;
    if (s.p) { mark(); showMenu(s); return; }
    hideMenu(); choose(s);
  }
  function choose(s) {
    current = s;   // the position tab and the place in the gallery stay as they were: only the person changes them
    if (!picker.open) picker.showModal();
    fill();
    if (!wide.matches) title.focus({ preventScroll: true });
  }

  function trade(a, b) {
    [a.p, b.p] = [b.p, a.p];
    [a, b].forEach(s => { if (!s.bench) s.want = s.g; });   // a player moved into another line now belongs to it
  }

  function put(p) {
    const s = current, from = all().find(x => x.p === p);
    if (from === s) { if (!wide.matches) picker.close(); return; }
    if (from) trade(from, s); else { s.p = p; if (!s.bench) s.want = s.g; }   // already chosen: the two trade places
    draw(s); if (from) draw(from);
    if (!still.matches) s.el.firstChild.animate([{ scale: .6, opacity: 0 }, { scale: 1, opacity: 1 }], { duration: 260, easing: 'cubic-bezier(.16, 1, .3, 1)' });
    save();
    if (q.value) q.value = '';   // a search finds one player; the next pick starts from the whole list
    if (wide.matches) {
      const next = slots.find(x => !x.p) || benchSlots.find(x => !x.p);
      if (next) choose(next); else { current = s; fill(); }
    } else picker.close();
  }

  function arrange(f) {
    const free = places(f), next = [];
    const take = (s, i) => next.push([s, free.splice(i, 1)[0]]);
    // everyone chosen stays on the pitch: first in the line they were put in, then wherever there is room
    const queue = [...slots.filter(s => s.p), ...slots.filter(s => !s.p)], rest = [];
    queue.forEach(s => { const i = free.findIndex(x => x.g === (s.p ? s.want : s.g)); i < 0 ? rest.push(s) : take(s, i); });
    rest.forEach(s => take(s, 0));
    const order = places(f), at = x => order.findIndex(a => a.x === x.x && a.y === x.y);
    next.sort((a, b) => at(a[1]) - at(b[1]));
    hideMenu();
    slots = next.map(([s, to]) => { Object.assign(s, to); draw(s); return s; });   // the move itself is the CSS transition on left and top
    save(); fill();
  }

  // ---- the menu for a chosen player: replace, move, captain, remove
  function showMenu(s) {
    menu.querySelector('[data-act=cap]').hidden = s.bench;
    menu.querySelector('[data-act=cap]').setAttribute('aria-pressed', !s.bench && s.p.id === cap);
    menu.hidden = false;
    const r = s.el.firstChild.getBoundingClientRect(), m = menu.getBoundingClientRect(), vw = document.documentElement.clientWidth;
    const below = r.bottom + 34 + m.height < innerHeight;
    menu.style.top = (below ? r.bottom + 30 : r.top - m.height - 8) + 'px';
    menu.style.left = Math.min(vw - m.width / 2 - 8, Math.max(m.width / 2 + 8, r.left + r.width / 2)) + 'px';
    menu.querySelector('button').focus({ preventScroll: true });
  }
  function hideMenu() { menu.hidden = true; }
  menu.addEventListener('click', ev => {
    const act = ev.target.closest('button')?.dataset.act, s = current;
    if (!act || !s || !s.p) return;
    hideMenu();
    if (act === 'swap') choose(s);
    else if (act === 'move') { moving = s; mark(); say(`בחרו מקום אחר על המגרש או בספסל, ו${s.p.n} יעבור אליו.`); }
    else if (act === 'cap') { cap = cap === s.p.id ? null : s.p.id; redraw(); save(); say(cap ? `${s.p.n} הקפטן.` : 'אין קפטן.'); s.el.focus({ preventScroll: true }); }
    else if (act === 'drop') { if (s.p.id === cap) cap = null; const n = s.p.n; s.p = null; draw(s); save(); fill(); say(`${n} ירד מההרכב.`); s.el.focus({ preventScroll: true }); }
  });
  document.addEventListener('pointerdown', ev => { if (!menu.hidden && !menu.contains(ev.target) && !ev.target.closest('.xi-slot')) hideMenu(); });
  document.addEventListener('keydown', ev => {
    if (ev.key !== 'Escape') return;
    if (!menu.hidden) { hideMenu(); current.el.focus({ preventScroll: true }); }
    else if (moving) { moving = null; mark(); say('ההזזה בוטלה.'); }
  });
  addEventListener('scroll', hideMenu, { passive: true });
  addEventListener('resize', hideMenu);

  // ---- dragging (pointer events: a mouse, a pen or a finger): from the pitch or the bench, onto any other place
  function drag(s) {
    let start = null, ghost = null, over = null;
    s.el.addEventListener('pointerdown', ev => {
      if (!s.p || ev.button > 0) return;
      start = { x: ev.clientX, y: ev.clientY, id: ev.pointerId };
    });
    s.el.addEventListener('pointermove', ev => {
      if (!start || ev.pointerId !== start.id) return;
      if (!ghost) {
        if (Math.hypot(ev.clientX - start.x, ev.clientY - start.y) < 7) return;
        hideMenu();
        try { s.el.setPointerCapture(ev.pointerId); } catch (e) {}
        ghost = document.createElement('div'); ghost.className = 'xi-ghost';
        const av = s.el.firstChild.cloneNode(true), w = s.el.firstChild.getBoundingClientRect().width;
        av.style.width = w + 'px'; ghost.append(av); document.body.append(ghost);
        s.el.classList.add('lifted');
      }
      ghost.style.left = ev.clientX + 'px'; ghost.style.top = ev.clientY + 'px';
      const t = document.elementFromPoint(ev.clientX, ev.clientY)?.closest('.xi-slot');
      const to = t && t !== s.el ? all().find(o => o.el === t) : null;
      if (to !== over) { if (over) over.el.classList.remove('target'); over = to; if (over) over.el.classList.add('target'); }
    });
    const end = ev => {
      if (!start || ev.pointerId !== start.id) return;
      start = null;
      if (!ghost) return;
      ghost.remove(); ghost = null; s.el.classList.remove('lifted');
      s.dragged = true;   // the click that follows a drag does not open anything
      setTimeout(() => { s.dragged = false; }, 0);
      if (over && ev.type === 'pointerup') {
        over.el.classList.remove('target');
        trade(s, over); draw(s); draw(over); save(); fill();
      } else if (over) over.el.classList.remove('target');
      over = null;
    };
    s.el.addEventListener('pointerup', end);
    s.el.addEventListener('pointercancel', end);
  }

  // ---- saved lineups, by name, on this device
  const stored = () => { try { return JSON.parse(localStorage.getItem('lineups')) || []; } catch (e) { return []; } };
  function listStored() {
    const sel = $('saved'), list_ = stored();
    sel.replaceChildren(new Option(list_.length ? 'הרכבים שמורים' : 'אין הרכבים שמורים', ''), ...list_.map((x, i) => new Option(x.name, i)));
    sel.disabled = !list_.length; $('unsave').hidden = true;
  }
  $('store').onclick = () => {
    const name = (prompt('שם להרכב:', `הרכב ${formation()}`) || '').trim();
    if (!name) return;
    const list_ = stored().filter(x => x.name !== name);
    list_.unshift({ name, st: snapshot() });
    try { localStorage.setItem('lineups', JSON.stringify(list_.slice(0, 20))); } catch (e) {}
    listStored(); say(`ההרכב "${name}" נשמר במכשיר.`);
  };
  $('saved').onchange = ev => {
    const x = stored()[ev.target.value];
    if (x) { load(x.st); save(); say(`נטען ההרכב "${x.name}".`); }
    $('unsave').hidden = !x;
  };
  $('unsave').onclick = () => {
    const i = $('saved').value, list_ = stored();
    if (i === '' || !list_[i]) return;
    const [x] = list_.splice(i, 1);
    try { localStorage.setItem('lineups', JSON.stringify(list_)); } catch (e) {}
    listStored(); say(`ההרכב "${x.name}" נמחק מהרשימה.`);
  };
  function say(t) { note.textContent = t; }

  // ---- sharing: the lineup travels in the link itself
  const enc = st => btoa(unescape(encodeURIComponent(JSON.stringify(st)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  const dec = s => JSON.parse(decodeURIComponent(escape(atob(s.replace(/-/g, '+').replace(/_/g, '/')))));
  const link = () => `${location.origin}${location.pathname}#xi=${enc(snapshot())}`;

  // ---- the picture: 4:5, 9:16 or 1:1; on a pitch, in Barça's stripes, or plain; the page's logo in the top left corner
  const SIZES = { '4:5': [1080, 1350], '9:16': [1080, 1920], '1:1': [1080, 1080] };
  const cache = {};
  const loadImg = src => cache[src] || (cache[src] = new Promise(ok => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; }));
  const full = p => p.ph ? p.ph.s.replace(/-s\.webp$/, '.webp') : (p.g === 'G' ? KIT.g : KIT.f);   // the full photo, not the small copy the gallery uses
  async function picture({ ratio, look, heading, withBench }, S) {
    const [W, H] = SIZES[ratio], c = document.createElement('canvas'); c.width = W * S; c.height = H * S;
    const g = c.getContext('2d'), css = getComputedStyle(document.documentElement);
    g.scale(S, S); g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
    const col = (n, d) => css.getPropertyValue(n).trim() || d;
    const navy = '#0a1430', grana = '#8a0c38', blau = '#1a4fa0', gold = col('--gold', '#e9b949'), cream = '#f3ecdf';
    const light = look === 'plain', ink = light ? navy : cream, accent = light ? grana : gold;
    await Promise.all([400, 600, 700, 800].map(w => document.fonts.load(`${w} 20px "Rubik Text"`).catch(() => {})));
    const font = (w, s) => `${w} ${s}px "Rubik Text", Rubik, system-ui, sans-serif`;
    const rrect = (x, y, w, h, r) => { g.beginPath(); g.roundRect ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h); };
    g.direction = 'rtl';

    // the ground
    if (look === 'barca') {
      const n = 9, sw = W / n;
      for (let i = 0; i < n; i++) { g.fillStyle = i % 2 ? grana : blau; g.fillRect(i * sw, 0, sw + 1, H); }
      g.fillStyle = 'rgba(4,8,22,.42)'; g.fillRect(0, 0, W, H);
    } else { g.fillStyle = light ? '#f4efe6' : navy; g.fillRect(0, 0, W, H); }
    g.fillStyle = accent; g.fillRect(0, 0, W, 8); g.fillRect(0, H - 8, W, 8);

    // the head: the title on the right, the logo in the top left corner
    const top = 46, head = ratio === '9:16' ? 128 : ratio === '1:1' ? 92 : 108;
    const logo = await loadImg(document.querySelector('.brand img').src.replace('full.webp', 'full-hd.webp'));
    if (logo) { const lh = head, lw = logo.width / logo.height * lh; g.drawImage(logo, 48, top, lw, lh); }
    g.textAlign = 'right'; g.fillStyle = ink;
    const t = heading || 'ההרכב שלי';
    let hs = head * .5; g.font = font(800, hs);
    const tw = W - 48 - 48 - head * 1.2;
    if (g.measureText(t).width > tw) { hs *= tw / g.measureText(t).width; g.font = font(800, hs); }
    g.fillText(t, W - 48, top + head * .52);
    g.font = font(600, head * .26); g.fillStyle = accent;
    g.fillText(`לה מאסיה · ${formation()}`, W - 48, top + head * .92);

    const on = withBench ? benchSlots.filter(s => s.p).map(s => s.p) : [];
    const foot = 70, y0 = top + head + 30, room = H - y0 - foot, PR = 100 / 130;
    const side = on.length && ratio !== '9:16';
    let pw, ph, px, py, bench = null;
    const tall = ratio === '4:5';   // a post: the pitch takes all the height there is, longer than the builder's
    if (!on.length) { ph = Math.min(room, (W - 96) / PR); pw = ph * PR; if (tall) ph = room; px = (W - pw) / 2; py = y0 + (room - ph) / 2; }
    else if (side) {
      const bw = ratio === '1:1' ? 250 : 270;
      pw = Math.min(W - 96 - bw - 28, room * PR); ph = tall ? room : pw / PR; px = W - 48 - pw; py = y0 + (room - ph) / 2;
      bench = { side: true, x: 48, y: py + 46, w: bw, h: ph - 46 };
    } else {
      const cols = 6, cw = (W - 96) / cols, rows = Math.ceil(on.length / cols), bd = Math.min(104, cw * .62), rh = bd + 70;
      const bh = 50 + rows * rh;
      ph = Math.min(room - bh - 18, (W - 96) / PR); pw = ph * PR; px = (W - pw) / 2; py = y0;
      bench = { x: 48, y: py + ph + 18 + 50, cols, cw, bd, rh };
    }

    // the pitch
    g.save(); rrect(px, py, pw, ph, 14); g.clip();
    if (look === 'pitch') {
      for (let i = 0; i < 13; i++) { g.fillStyle = i % 2 ? '#1a3326' : '#1e3a2b'; g.fillRect(px, py + i * ph / 13, pw, ph / 13 + 1); }
    } else { g.fillStyle = light ? 'rgba(10,20,48,.045)' : 'rgba(0,0,0,.22)'; g.fillRect(px, py, pw, ph); }
    // the lines in pixels (a unit is a hundredth of the width), so a longer pitch keeps its boxes and its circles round
    {
      const u = pw / 100, m = 4 * u, b = ph - m, a0 = Math.asin(.436);
      g.translate(px, py);
      g.strokeStyle = light ? 'rgba(10,20,48,.32)' : 'rgba(255,255,255,.55)'; g.lineWidth = 2.4;
      g.strokeRect(m, m, pw - 2 * m, ph - 2 * m);
      g.beginPath(); g.moveTo(m, ph / 2); g.lineTo(pw - m, ph / 2); g.stroke();
      g.strokeRect(24 * u, m, 52 * u, 19 * u); g.strokeRect(38 * u, m, 24 * u, 7 * u);
      g.strokeRect(24 * u, b - 19 * u, 52 * u, 19 * u); g.strokeRect(38 * u, b - 7 * u, 24 * u, 7 * u);
      g.beginPath(); g.arc(50 * u, m + 14.64 * u, 10 * u, a0, Math.PI - a0); g.stroke();
      g.beginPath(); g.arc(50 * u, b - 14.64 * u, 10 * u, Math.PI + a0, -a0); g.stroke();
      g.beginPath(); g.arc(50 * u, ph / 2, 11 * u, 0, Math.PI * 2); g.stroke();
    }
    g.restore();

    // a face in a circle: the photo, or the shirt
    async function disc(p, cx, cy, d) {
      g.save(); g.beginPath(); g.arc(cx, cy, d / 2, 0, Math.PI * 2); g.closePath();
      g.fillStyle = p.ph ? blau : (light ? 'rgba(10,20,48,.1)' : 'rgba(243,236,223,.14)'); g.fill(); g.clip();
      const img = await loadImg(full(p));
      if (img && p.ph) {
        const k = Math.max(d / img.width, d / img.height), iw = img.width * k, ih = img.height * k;
        g.drawImage(img, cx - iw / 2, cy - d / 2 + (d - ih) * .18, iw, ih);
      } else if (img) {
        const k = Math.min(d * .68 / img.width, d * .68 / img.height), iw = img.width * k, ih = img.height * k;
        g.drawImage(img, cx - iw / 2, cy - ih / 2, iw, ih);
      }
      g.restore();
      g.beginPath(); g.arc(cx, cy, d / 2, 0, Math.PI * 2); g.lineWidth = Math.max(2, d * .035); g.strokeStyle = light ? navy : '#fff'; g.stroke();
    }
    // a name in one or two lines, inside its width
    function label(text, cx, y, maxW, fs, pill) {
      g.font = font(600, fs); g.textAlign = 'center';
      const words = text.split(' ');
      let lines = [text];
      if (g.measureText(text).width > maxW && words.length > 1) {
        let best = null;
        for (let i = 1; i < words.length; i++) {
          const a = words.slice(0, i).join(' '), b = words.slice(i).join(' '), m = Math.max(g.measureText(a).width, g.measureText(b).width);
          if (!best || m < best[0]) best = [m, [a, b]];
        }
        lines = best[1];
      }
      const widest = Math.max(...lines.map(l => g.measureText(l).width));
      if (widest > maxW) { fs *= maxW / widest; g.font = font(600, fs); }
      const lh = fs * 1.16, bw = Math.min(maxW, Math.max(...lines.map(l => g.measureText(l).width))) + fs * .9, bh = lines.length * lh + fs * .42;
      if (pill) { rrect(cx - bw / 2, y, bw, bh, fs * .32); g.fillStyle = light ? navy : 'rgba(4,10,24,.7)'; g.fill(); }
      g.fillStyle = pill ? '#fff' : ink;
      lines.forEach((l, k) => g.fillText(l, cx, y + fs * .21 + lh * k + fs * .9));
      return bh;
    }
    function tag(text, cx, cy, fs) {
      g.font = font(700, fs); g.textAlign = 'center'; g.direction = 'ltr';
      const w = g.measureText(text).width + fs * 1.1, h = fs * 1.5;
      rrect(cx - w / 2, cy - h / 2, w, h, h / 2); g.fillStyle = light ? '#fff' : navy; g.fill();
      g.lineWidth = 1.5; g.strokeStyle = light ? 'rgba(10,20,48,.35)' : 'rgba(233,185,73,.5)'; g.stroke();
      g.fillStyle = light ? grana : gold; g.fillText(text, cx, cy + fs * .36);
      g.direction = 'rtl';
    }
    function captain(cx, cy, r) {
      g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.fillStyle = gold; g.fill(); g.lineWidth = 3; g.strokeStyle = navy; g.stroke();
      g.fillStyle = navy; g.font = font(800, r * 1.15); g.textAlign = 'center'; g.direction = 'ltr'; g.fillText('C', cx, cy + r * .4); g.direction = 'rtl';
    }

    // the eleven, where they stand on the board
    const d = pw * (tall ? .158 : .128), nameFs = Math.max(17, pw * (tall ? .034 : .03)), nameW = pw * .19;
    for (const s of slots) {
      // on the longer pitch the lines spread to its ends, the goalkeeper's name still inside the lines
      const cx = px + s.x / 100 * pw, cy = py + ph * (!tall ? s.y / 100 : s.g === 'G' ? .845 : .09 + (s.y - 10) * .575 / 58);
      if (s.p) {
        await disc(s.p, cx, cy, d);
        tag(s.r, cx, cy + d / 2, Math.max(12, d * .148));
        if (s.p.id === cap) captain(cx + d * .4, cy - d * .38, d * .17);
        label(s.p.n, cx, cy + d / 2 + d * .2, nameW, nameFs, true);
      } else {
        g.save(); g.beginPath(); g.arc(cx, cy, d / 2, 0, Math.PI * 2); g.setLineDash([d * .09, d * .07]); g.lineWidth = 2.5;
        g.strokeStyle = light ? 'rgba(10,20,48,.5)' : 'rgba(255,255,255,.6)'; g.stroke(); g.restore();
        const pl = d * .17; g.lineWidth = 3; g.strokeStyle = light ? 'rgba(10,20,48,.6)' : 'rgba(255,255,255,.8)';
        g.beginPath(); g.moveTo(cx - pl, cy); g.lineTo(cx + pl, cy); g.moveTo(cx, cy - pl); g.lineTo(cx, cy + pl); g.stroke();
        g.save(); g.globalAlpha = .8; label(ROLE[s.r], cx, cy + d / 2 + 4, nameW, nameFs * .85, false); g.restore();
      }
    }

    // the bench
    if (bench) {
      g.fillStyle = accent; g.font = font(700, 30); g.textAlign = 'right';
      if (bench.side) {
        g.fillText('ספסל', bench.x + bench.w, bench.y - 14);
        const rh = Math.min(92, bench.h / on.length), bd = Math.min(70, rh * .78);
        for (const [i, p] of on.entries()) {
          const cy = bench.y + i * rh + rh / 2, cx = bench.x + bench.w - bd / 2;
          await disc(p, cx, cy, bd);
          let fs = Math.min(28, rh * .32); g.font = font(600, fs); g.textAlign = 'right'; g.fillStyle = ink;
          const room_ = bench.w - bd - 16;
          if (g.measureText(p.n).width > room_) { fs *= room_ / g.measureText(p.n).width; g.font = font(600, fs); }
          g.fillText(p.n, bench.x + bench.w - bd - 14, cy + fs * .36);
        }
      } else {
        g.fillText('ספסל', W - 48, bench.y - 18);
        for (const [i, p] of on.entries()) {
          const c_ = i % bench.cols, r_ = Math.floor(i / bench.cols);
          const cx = W - 48 - c_ * bench.cw - bench.cw / 2, cy = bench.y + r_ * bench.rh + bench.bd / 2;
          await disc(p, cx, cy, bench.bd);
          label(p.n, cx, cy + bench.bd / 2 + 8, bench.cw - 10, 24, false);
        }
      }
    }
    g.fillStyle = light ? 'rgba(10,20,48,.7)' : 'rgba(243,236,223,.8)'; g.font = font(600, 28); g.textAlign = 'center';
    g.fillText('בארסה מאניה: לה מאסיה', W / 2, H - 30);
    return new Promise(ok => c.toBlob(ok, 'image/png'));
  }

  const dlg = $('exporter'), preview = $('ex-preview');
  const opts = () => ({ ratio: dlg.querySelector('[name=ratio]:checked').value, look: dlg.querySelector('[name=look]:checked').value,
                        heading: $('ex-title-in').value.trim(), withBench: $('ex-bench').checked });
  let shown = 0, timer = 0;
  async function refresh() {
    const n = ++shown;
    preview.parentElement.classList.add('busy');
    const b = await picture(opts(), .6);
    if (n !== shown) return;
    if (preview.src) URL.revokeObjectURL(preview.src);
    preview.src = URL.createObjectURL(b);
    preview.parentElement.classList.remove('busy');
  }
  $('export').onclick = () => { dlg.showModal(); refresh(); };
  $('ex-close').onclick = () => dlg.close();
  dlg.addEventListener('click', ev => { if (ev.target === dlg) dlg.close(); });
  dlg.addEventListener('change', refresh);
  $('ex-title-in').addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(refresh, 250); });
  const fileName = () => `lineup-${opts().ratio.replace(':', 'x')}.png`;
  $('ex-download').onclick = async () => {
    // drawn at twice the size of the post (2160 px wide), so it stays sharp when a phone zooms in
    const b = await picture(opts(), 2), a = document.createElement('a');
    a.href = URL.createObjectURL(b); a.download = fileName(); a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  };
  $('ex-share').onclick = async () => {
    const b = await picture(opts(), 2), file = new File([b], 'lineup.png', { type: 'image/png' });
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try { await navigator.share({ files: [file], title: opts().heading || 'ההרכב שלי', text: link() }); } catch (e) {}
    } else { $('ex-download').click(); say('בדפדפן הזה אי אפשר לשתף תמונה ישירות, אז היא ירדה למכשיר.'); }
  };
  $('share').onclick = async () => {
    const url = link();
    if (navigator.share) { try { await navigator.share({ title: 'ההרכב שלי בלה מאסיה', url }); return; } catch (e) { if (e.name === 'AbortError') return; } }
    try { await navigator.clipboard.writeText(url); say('הקישור להרכב הועתק.'); } catch (e) { prompt('הקישור להרכב:', url); }
  };

  // ---- the rest of the controls
  document.querySelectorAll('[name=formation]').forEach(i => { i.onchange = () => arrange(i.value); });
  document.querySelectorAll('.xi-tab').forEach(b => { b.onclick = () => { setTab(b.dataset.g); list.scrollTop = 0; fill(); }; });
  team.onchange = () => { list.scrollTop = 0; fill(); };
  q.addEventListener('input', () => { list.scrollTop = 0; fill(); });
  $('clear').onclick = () => {
    if (!confirm('לאפס את ההרכב? כל השחקנים יורדו מהמגרש ומהספסל.')) return;
    load({ f: formation(), s: [], b: [], c: null }); save(); say('ההרכב אופס.');
  };
  $('picker-close').onclick = () => picker.close();
  picker.addEventListener('click', ev => { if (ev.target === picker && !wide.matches) picker.close(); });
  picker.addEventListener('close', () => { if (!wide.matches) current.el.focus({ preventScroll: true }); });
  function fit() {   // on a wide screen the gallery stands beside the pitch; on a phone it comes up as a sheet
    if (picker.open) picker.close();
    picker.toggleAttribute('open', wide.matches);
    hideMenu(); fill();
  }
  wide.addEventListener('change', fit);

  // start: a shared link first, then this device's last lineup (an older one kept names: matched by name)
  let st = null;
  if (location.hash.startsWith('#xi=')) { try { st = dec(location.hash.slice(4)); say('נטען הרכב מקישור ששותף.'); } catch (e) {} }
  if (!st) { try { st = JSON.parse(localStorage.getItem('lineup2')); } catch (e) {} }
  if (!st) { try { const old = JSON.parse(localStorage.getItem('lineup')); if (old) st = { f: old.f, s: old.s.map(x => x ? [(P.find(p => p.n === x[0]) || {}).id, x[1]] : 0), b: [], c: null }; } catch (e) {} }
  load(st); listStored(); save(); fit();
})();
