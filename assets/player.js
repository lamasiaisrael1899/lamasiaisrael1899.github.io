// A player's page: a long line of seasons opens at this season; "לכל הכתבות" opens every text that names him, under the three newest.
(() => {
  const line = document.querySelector('.pp-scroll');
  if (line && line.scrollWidth > line.clientWidth) { line.scrollLeft = -line.scrollWidth; line.tabIndex = 0; line.setAttribute('role', 'group'); line.setAttribute('aria-label', 'עונות'); }
  const b = document.querySelector('.pp-all'), rest = document.getElementById('pp-rest');
  if (!b || !rest) return;
  b.addEventListener('click', () => {
    const on = rest.classList.toggle('is-open');
    b.setAttribute('aria-expanded', on);
    if (on) rest.querySelector('a')?.focus({ preventScroll:true });
  });
})();
