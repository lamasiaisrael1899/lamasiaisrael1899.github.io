// A player's page: a long line of seasons opens at this season; "לכל הכתבות" opens every text that names him, under the four newest.
(() => {
  const line = document.querySelector('.pp-scroll');
  if (line && line.scrollWidth > line.clientWidth) { line.scrollLeft = -line.scrollWidth; line.tabIndex = 0; line.setAttribute('role', 'group'); line.setAttribute('aria-label', 'עונות'); }
  // the list of players closes on a click outside it and on Escape, and opens at this player
  const list = document.querySelector('.pp-choose');
  if (list) {
    document.addEventListener('click', e => { if (!list.contains(e.target)) list.open = false; });
    list.addEventListener('keydown', e => { if (e.key === 'Escape' && list.open) { list.open = false; list.querySelector('summary').focus(); } });
    list.addEventListener('toggle', () => { const ul = list.querySelector('ul'), me = list.querySelector('[aria-current]'); if (list.open && me) ul.scrollTop = me.offsetTop - ul.clientHeight / 2; });
  }
  const b = document.querySelector('.pp-all'), rest = document.getElementById('pp-rest');
  if (!b || !rest) return;
  b.addEventListener('click', () => {
    const on = rest.classList.toggle('is-open');
    b.setAttribute('aria-expanded', on);
    if (on) rest.querySelector('a')?.focus({ preventScroll:true });
  });
})();
