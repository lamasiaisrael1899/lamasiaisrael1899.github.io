// The extras pages: comparing players, the quiz, and the reader's own players. Each part runs only on its page.
(() => {
  const D = JSON.parse(document.getElementById('xdata').textContent);
  const norm = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ'"׳״]/g, '');
  const ageOf = b => { if (!b) return null; const t = new Date(), [y, m, d] = b.split('-').map(Number);
    return t.getFullYear() - y - ((t.getMonth() + 1 < m || (t.getMonth() + 1 === m && t.getDate() < d)) ? 1 : 0); };
  const el = (tag, cls, text) => { const x = document.createElement(tag); if (cls) x.className = cls; if (text != null) x.textContent = text; return x; };
  const face = p => { const f = el('span', 'xface'); if (p.ph) { const i = new Image(); i.src = p.ph; i.alt = ''; i.loading = 'lazy'; f.append(i); } else f.textContent = p.a; return f; };

  // ---- comparison: two or three players side by side; the choice stays in the address
  const cmp = document.getElementById('cmp');
  if (cmp) {
    const byId = Object.fromEntries(D.players.map(p => [p.id, p]));
    const label = p => `${p.n} · ${p.t}${p.l ? ' · ' + p.l : ''}`;
    document.getElementById('cmp-list').append(...D.players.map(p => { const o = el('option'); o.value = label(p); return o; }));
    const find = v => D.players.find(p => label(p) === v) || D.players.find(p => norm(p.n) === norm(v) || norm(p.l) === norm(v));
    const q = new URLSearchParams(location.search);
    for (const k of ['a', 'b', 'c']) if (byId[q.get(k)]) cmp[k].value = label(byId[q.get(k)]);
    const ROWS = [['קבוצה', p => p.t], ['עמדה', p => p.p], ['גיל', p => ageOf(p.b)], ['מספר', p => p.no], ['גובה', p => p.height],
                  ['רגל חזקה', p => p.foot], ['לאום', p => p.nat], ['המסלול', p => p.path && p.path.map(([s, t]) => `${s} ${t}`).join(' ← ')]];
    function draw() {
      const ps = ['a', 'b', 'c'].map(k => find(cmp[k].value)).filter(Boolean), out = document.getElementById('cmp-out');
      out.replaceChildren();
      const p2 = new URLSearchParams(); ps.forEach((p, i) => p2.set('abc'[i], p.id));
      history.replaceState(history.state, '', p2.toString() ? `?${p2}` : location.pathname);
      if (ps.length < 2) { out.append(el('p', 'note', 'בחרו לפחות שני שחקנים.')); return; }
      const t = el('table', 'grid cmp-table'), head = el('tr');
      head.append(el('th'), ...ps.map(p => { const th = el('th'), a = el('a'); a.href = p.h; a.append(face(p), el('strong', null, p.n)); th.append(a); return th; }));
      const thead = el('thead'); thead.append(head); t.append(thead);
      const body = el('tbody');
      for (const [name, f] of ROWS) {
        const vals = ps.map(f);
        if (vals.every(v => v == null || v === '')) continue;
        const tr = el('tr'); tr.append(el('th', null, name), ...vals.map(v => el('td', null, v == null || v === '' ? '–' : v)));
        body.append(tr);
      }
      const tr = el('tr'); tr.append(el('th', null, 'סיקור'), ...ps.map(p => { const td = el('td'); if (p.rv) { const a = el('a', null, 'לסיקור'); a.href = p.rv; td.append(a); } else td.textContent = '–'; return td; }));
      body.append(tr); t.append(body); out.append(t);
      const same = new Set(ps.map(p => p.g)).size === 1;
      out.append(el('p', 'note', same ? 'כולם באותו קו במגרש, אז ההשוואה הוגנת יחסית.' : 'שימו לב: השחקנים בקווים שונים במגרש, אז ההשוואה ביניהם מוגבלת.'));
    }
    cmp.addEventListener('change', draw); cmp.addEventListener('submit', ev => ev.preventDefault()); draw();
  }

  // ---- the quiz: ten questions from the site's data, a new set every time
  const quiz = document.getElementById('quiz');
  if (quiz) {
    const pick = a => a[Math.floor(Math.random() * a.length)];
    const shuffle = a => a.map(x => [Math.random(), x]).sort((x, y) => x[0] - y[0]).map(x => x[1]);
    const KINDS = [
      () => { const p = pick(D.players); return { q: `באיזו קבוצה משחק ${p.n} העונה?`, a: p.t, pool: D.teams }; },
      () => { const p = pick(D.players.filter(p => p.g)); return { q: `באיזה קו משחק ${p.n}?`, a: p.g, pool: ['שוער', 'הגנה', 'קשר', 'התקפה'] }; },
      () => { const g = pick(D.grads); return { q: `באיזה מועדון משחק היום בוגר לה מאסיה ${g.n}?`, a: g.club, pool: D.grads.map(x => x.club) }; },
      () => { const g = pick(D.grads.filter(g => g.country)); return { q: `באיזו מדינה משחק היום ${g.n}?`, a: g.country, pool: D.grads.map(x => x.country) }; },
      () => { const g = pick(D.grads.filter(g => g.from)); return { q: `באיזו שנה הצטרף ${g.n} ללה מאסיה?`, a: String(g.from), pool: D.grads.map(x => String(x.from)).filter(x => x !== 'undefined') }; },
      () => { const t = pick(D.teams), inT = D.players.filter(p => p.t === t); if (inT.length < 1) return null;
              const p = pick(inT); return { q: `מי מהשחקנים האלה משחק ב${t}?`, a: p.n, pool: D.players.filter(x => x.t !== t).map(x => x.n) }; }
    ];
    function question() {
      for (;;) {
        const x = pick(KINDS)(); if (!x || !x.a) continue;
        const wrong = shuffle([...new Set(x.pool.filter(v => v && v !== x.a))]).slice(0, 3);
        if (wrong.length < 3) continue;
        return { ...x, options: shuffle([x.a, ...wrong]) };
      }
    }
    let n = 0, score = 0, set = [];
    function ask() {
      const x = set[n]; quiz.replaceChildren();
      quiz.append(el('p', 'qnum', `שאלה ${n + 1} מתוך ${set.length}`), el('h2', 'knit knit-m', x.q));
      const ul = el('ul', 'qopts');
      for (const o of x.options) {
        const li = el('li'), b = el('button', 'lbtn', o); b.type = 'button';
        b.onclick = () => {
          const right = o === x.a; if (right) score++;
          ul.querySelectorAll('button').forEach(k => { k.disabled = true; if (k.textContent === x.a) k.classList.add('right'); else if (k === b) k.classList.add('wrong'); });
          const next = el('button', 'lbtn qnext', n + 1 < set.length ? 'לשאלה הבאה' : 'לתוצאה'); next.type = 'button';
          next.onclick = () => { n++; n < set.length ? ask() : end(); };
          quiz.append(el('p', right ? 'qok' : 'qno', right ? 'נכון!' : `התשובה: ${x.a}`), next); next.focus();
        };
        li.append(b); ul.append(li);
      }
      quiz.append(ul); ul.querySelector('button').focus();
    }
    function end() {
      quiz.replaceChildren(el('h2', 'knit knit-l', `${score} מתוך ${set.length}`),
        el('p', 'lede', score >= 8 ? 'מכירים את לה מאסיה מקרוב.' : score >= 5 ? 'לא רע בכלל. עוד קצת קריאה באתר ואתם שם.' : 'זה הזמן לעבור על הסגלים בעמוד הקבוצות.'));
      const again = el('button', 'lbtn', 'עוד סיבוב'); again.type = 'button'; again.onclick = start;
      const share = el('button', 'lbtn', 'שיתוף התוצאה'); share.type = 'button';
      share.onclick = () => { const text = `קיבלתי ${score} מתוך ${set.length} בחידון לה מאסיה`, url = location.href.split('?')[0];
        if (navigator.share) navigator.share({ title: 'חידון לה מאסיה', text, url }).catch(() => {});
        else window.open(`https://wa.me/?text=${encodeURIComponent(text + ' ' + url)}`, '_blank', 'noopener'); };
      const row = el('p', 'qrow'); row.append(again, share); quiz.append(row); again.focus();
    }
    function start() { n = 0; score = 0; const seen = new Set(); set = []; while (set.length < 10) { const x = question(); if (!seen.has(x.q)) { seen.add(x.q); set.push(x); } } ask(); }
    document.getElementById('quiz-start').onclick = start;
  }

  // ---- the reader's players: the ones starred on their pages, with the newest texts about each
  const favs = document.getElementById('favs');
  if (favs) {
    let ids = []; try { ids = JSON.parse(localStorage.getItem('favs')) || []; } catch (e) {}
    const byId = Object.fromEntries(D.players.map(p => [p.id, p]));
    const mine = ids.map(i => byId[i]).filter(Boolean);
    document.getElementById('favs-none').hidden = mine.length > 0;
    for (const p of mine) {
      const li = el('li', 'favcard'), top = el('a', 'favtop'); top.href = p.h;
      const who = el('span'); who.append(el('strong', null, p.n), el('small', null, `${p.t} · ${p.p}${p.b ? ' · בן ' + ageOf(p.b) : ''}`));
      top.append(face(p), who); li.append(top);
      const news = D.latest[p.id];
      if (news) { const ul = el('ul', 'favnews'); for (const [k, t, h, d] of news) { const a = el('a'); a.href = h; a.append(el('span', 'tag', k), el('span', null, t), el('time', null, d)); const i = el('li'); i.append(a); ul.append(i); } li.append(ul); }
      else li.append(el('p', 'note', 'עוד לא נכתב עליו באתר.'));
      const rm = el('button', 'lbtn-s', 'הסרה מהרשימה'); rm.type = 'button';
      rm.onclick = () => { ids = ids.filter(i => i !== p.id); try { localStorage.setItem('favs', JSON.stringify(ids)); } catch (e) {} li.remove(); document.getElementById('favs-none').hidden = favs.children.length > 0; };
      li.append(rm); favs.append(li);
    }
  }
})();
