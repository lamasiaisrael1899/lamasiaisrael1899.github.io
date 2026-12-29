// Still pictures of the 3D racks (assets/kit/rack), shown until the 3D shirts are ready. Run again after the shirts, the hanger or
// the rack's layout change: python3 -m http.server 8765 (from the site's folder), node tools/rack_stills.js, python3 build.py
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const OUT = path.join(__dirname, '../assets/kit/rack'), RACKS = [...Array.from({ length: 14 }, (_, i) => 'k' + (i + 1)), 'g1', 'g2', 'g3', 'g4'];
(async () => {
  fs.mkdirSync(OUT, { recursive: true }); const sizes = { racks: RACKS };
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  await Promise.all([['d', 1366, 46], ['p', 760, 4]].map(async ([kind, w, sx]) => {
    const p = await (await b.newContext({ viewport: { width: w, height: 700 }, deviceScaleFactor: 2 })).newPage();
    await p.addInitScript(() => { window.LK3D_ANY = 1; window.LK3D_STILL = 1; });
    await p.goto('http://localhost:8765/teams/barca-atletic.html'); await p.waitForFunction(() => window.LK3D);
    await p.addStyleTag({ content: '*,*::before,*::after{visibility:hidden!important;background:none!important;box-shadow:none!important} canvas.lk3d{visibility:visible!important} .lgroups{min-height:500px;padding-top:90px!important} html{scrollbar-width:none}' });
    for (const id of RACKS) {
      const clip = await p.evaluate(async ([id, kind, sx]) => {
        const old = document.querySelector('.locker'), el = old.cloneNode(true), n = +id.slice(1), gk = id[0] === 'g';
        const li = window.LI ||= { g: old.querySelector('.hang.gk').closest('li').cloneNode(true), k: old.querySelector('.hang:not(.gk)').closest('li').cloneNode(true) };
        el.querySelector('canvas')?.remove(); el.querySelector('.lgroups').innerHTML = '<div class="lrow"><div class="lgroup"><div class="rk"><ul class="rack"></ul></div></div></div>';
        const ul = el.querySelector('.rack'); for (let i = 0; i < n; i++) { const x = li[gk ? 'g' : 'k'].cloneNode(true); x.querySelector('.hang').className = 'hang' + (gk ? ' gk' : ''); ul.append(x); }
        old.replaceWith(el); scrollTo({ top: 0, behavior: 'instant' }); const top = el.getBoundingClientRect().top; scrollTo({ top: top - 20, behavior: 'instant' });
        const wide = ul.scrollWidth, u = ul.getBoundingClientRect();
        // a phone shows only the first shirts of a long rack: the eye is opposite the middle of what it shows, not of the whole rack
        if (kind === 'p' && wide > 350) ul.getBoundingClientRect = function () { const q = Element.prototype.getBoundingClientRect.call(this), c = q.right - 175; return new DOMRect(c - 700, q.top, 1400, q.height); };
        el.dispatchEvent(new Event('locker:add', { bubbles: true })); await new Promise(r => setTimeout(r, 900));
        return { x: Math.max(0, u.left - sx), y: u.top - 60, width: u.right + sx - Math.max(0, u.left - sx), height: ul.offsetHeight - (ul.offsetHeight - ul.clientHeight) + 106 };
      }, [id, kind, sx]);
      sizes[kind] = clip.height; await p.screenshot({ path: `${OUT}/${kind}-${id}.png`, clip, omitBackground: true });
    }
  }));
  await b.close(); fs.writeFileSync(OUT + '/sizes.json', JSON.stringify(sizes));
  execFileSync('python3', ['-c', 'import sys,glob,os\nfrom PIL import Image\nfor f in glob.glob(sys.argv[1]+"/*.png"):\n    Image.open(f).save(f[:-3]+"webp",quality=80,alpha_quality=90,method=6); os.remove(f)', OUT]);
})();
