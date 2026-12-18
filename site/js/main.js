/* ART AND MEDIA – Prototyp. Vanilla JS, keine Abhängigkeiten. */
(() => {
  'use strict';
  const doc = document.documentElement;
  doc.classList.add('js');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  // Browser mit CSS Scroll-Driven Animations: Animationen laufen synchron im Scroll-Prozess (CSS),
  // JavaScript liefert dann nur noch einmalig gemessene Werte.
  const SDA = window.CSS && CSS.supports('animation-timeline: scroll()');
  const TOUCH = window.matchMedia('(hover: none)').matches;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const easeInOut = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

  /* ---------- Bilder sanft einblenden ---------- */
  $$('.media img').forEach(img => {
    if ((img.complete && img.naturalWidth) || img.getAttribute('fetchpriority') === 'high' || img.closest('.fly')) return;
    img.setAttribute('data-loading', '');
    const done = () => img.removeAttribute('data-loading');
    img.addEventListener('load', done, { once: true });
    img.addEventListener('error', done, { once: true });
  });

  /* ---------- Beim Neuladen immer oben starten (außer bei Sprungzielen wie #anfrage) ---------- */
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  if (!location.hash) {
    window.scrollTo(0, 0);
    window.addEventListener('pageshow', e => { if (!e.persisted) window.scrollTo(0, 0); });
  }

  /* ---------- Bilder früh vorladen ---------- */
  if ('IntersectionObserver' in window) {
    const pre = new IntersectionObserver(entries => entries.forEach(en => {
      if (!en.isIntersecting) return;
      const img = en.target;
      img.loading = 'eager';
      pre.unobserve(img);
      const dec = () => { if (img.decode) img.decode().catch(() => {}); };
      if (img.complete && img.naturalWidth) dec(); else img.addEventListener('load', dec, { once: true });
    }), { rootMargin: '150% 0px 150% 0px' });
    $$('img[loading="lazy"]').forEach(img => pre.observe(img));
  }

  /* ---------- Bilder weich von unten einblenden (Apple-Stil) ----------
     Start erst, wenn das Bild dekodiert ist (kein „leerer Kasten, dann Bild“).
     Gleichzeitig sichtbar werdende Bilder werden von links nach rechts gestaffelt. */
  const flies = $$('.fly');
  if (flies.length) {
    const ready = el => {
      const img = $('img', el);
      if (!img) return Promise.resolve();
      if (img.loading === 'lazy') img.loading = 'eager';
      const done = img.complete && img.naturalWidth ? Promise.resolve() : new Promise(r => { img.addEventListener('load', r, { once: true }); img.addEventListener('error', r, { once: true }); });
      const decoded = done.then(() => (img.decode ? img.decode().catch(() => {}) : null));
      return Promise.race([decoded, new Promise(r => setTimeout(r, 1500))]);
    };
    // Web Animations API: feste Keyframes von unsichtbar/unten nach sichtbar/oben – kein Springen in Safari
    const EXPO = 'cubic-bezier(.16,1,.3,1)', SOFT = 'cubic-bezier(.25,.1,.25,1)';
    const play = (node, frames, ms, easing, delay) => node.animate(frames, { duration: ms, easing, delay, fill: 'both' });
    const show = (el, delay) => {
      // zwei Frames Puffer: Safari zeichnet ein frisch dekodiertes Bild sonst erst etwas später
      requestAnimationFrame(() => requestAnimationFrame(() => {
        const img = $('img', el), anims = [];
        if (el.closest('.grid')) {
          // Mosaik: Kachel bleibt stehen, Foto gleitet in der Kachel hoch, blendet ein und zoomt sanft
          if (img) {
            anims.push(play(img, [{ opacity: 0 }, { opacity: 1 }], 1100, SOFT, delay));
            anims.push(play(img, [{ translate: '0 14%', scale: '1.14' }, { translate: '0 0', scale: '1' }], 1700, EXPO, delay));
          }
          const cap = $('.card__caption', el);
          if (cap) anims.push(play(cap, [{ opacity: 0, transform: 'translate3d(0,16px,0)' }, { opacity: 1, transform: 'none' }], 1000, EXPO, delay + 150));
        } else {
          // Freistehende Bilder: das ganze Bild gleitet von unten hoch und blendet ein, Foto zoomt sanft
          anims.push(play(el, [{ opacity: 0 }, { opacity: 1 }], 1200, SOFT, delay));
          anims.push(play(el, [{ transform: 'translate3d(0,100px,0)' }, { transform: 'none' }], 1600, EXPO, delay));
          if (img) anims.push(play(img, [{ scale: '1.1' }, { scale: '1' }], 2000, EXPO, delay));
        }
        el.classList.add('is-shown');
        // Danach Animationen entfernen, damit Hover-Effekte wieder frei greifen
        Promise.all(anims.map(a => a.finished.catch(() => {}))).then(() => anims.forEach(a => a.cancel()));
      }));
    };
    window.__flyNow = el => { if (el.classList.contains('is-shown') || el._flyQueued) return; el._flyQueued = true; ready(el).then(() => show(el, 0)); };
    if (reduce || !('IntersectionObserver' in window)) flies.forEach(el => el.classList.add('is-shown'));
    else {
      // Bilder schon vorab laden, Animation erst beim Sichtbarwerden
      const pre = new IntersectionObserver(es => es.forEach(en => { if (en.isIntersecting) { ready(en.target); pre.unobserve(en.target); } }), { rootMargin: '150% 0px 150% 0px' });
      const io = new IntersectionObserver(es => {
        const vis = es.filter(en => en.isIntersecting || en.boundingClientRect.bottom <= 0).sort((a, b) => (a.boundingClientRect.top - b.boundingClientRect.top) || (a.boundingClientRect.left - b.boundingClientRect.left));
        let row = null, k = 0;
        vis.forEach(en => {
          io.unobserve(en.target);
          const top = Math.round(en.boundingClientRect.top / 40);
          k = row === top ? k + 1 : 0; row = top;
          const delay = Math.min(k, 3) * 120;
          en.target._flyQueued = true;
          ready(en.target).then(() => show(en.target, delay));
        });
      }, { rootMargin: '0px 0px -6% 0px', threshold: 0.08 });
      flies.forEach(el => { pre.observe(el); io.observe(el); });
    }
  }

  /* ---------- Lade-Animation ---------- */
  requestAnimationFrame(() => document.body.classList.add('is-loaded'));

  /* ---------- Header: Glas-Effekt + Ausblenden beim Runterscrollen ---------- */
  const header = $('.header');
  // Höhe, die sich beim Ein-/Ausblenden der Mobil-Adressleiste NICHT ändert
  let vhStable = window.innerHeight;
  let lastY = window.scrollY;
  let hScrolled = null, hHidden = false;
  const onHeader = () => {
    const y = window.scrollY;
    const sc = y > 8;
    if (sc !== hScrolled) { hScrolled = sc; header.classList.toggle('is-scrolled', sc); }
    const menuOpen = document.body.classList.contains('menu-open');
    if (!menuOpen && !reduce) {
      const threshold = vhStable * 0.6;
      let hide = hHidden;
      if (y > lastY + 4 && y > threshold) hide = true;
      else if (y < lastY - 4 || y < threshold) hide = false;
      if (hide !== hHidden) { hHidden = hide; header.classList.toggle('is-hidden', hide); }
    }
    lastY = y;
  };

  /* ---------- Mobile-Menü ---------- */
  const burger = $('.burger');
  const menu = $('.menu');
  const setMenu = open => {
    document.body.classList.toggle('menu-open', open);
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Menü schließen' : 'Menü öffnen');
    menu.inert = !open;
    header.classList.remove('is-hidden');
    if (open) $('a', menu).focus({ preventScroll: true });
  };
  if (burger && menu) {
    menu.inert = true;
    burger.addEventListener('click', () => setMenu(!document.body.classList.contains('menu-open')));
    $$('a', menu).forEach(a => a.addEventListener('click', () => setMenu(false)));
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('menu-open')) { setMenu(false); burger.focus(); } });
    window.matchMedia('(min-width: 1024px)').addEventListener('change', e => { if (e.matches) setMenu(false); });
  }

  /* ---------- Reveal beim Scrollen ---------- */
  // Einblenden, sobald sichtbar – oder sofort, wenn ein schneller Wisch das Element komplett übersprungen hat
  const revealIO = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (!en.isIntersecting && en.boundingClientRect.bottom > 0) return;
      en.target.classList.add('is-in');
      revealIO.unobserve(en.target);
    });
  }, { rootMargin: '0px 0px -12% 0px', threshold: 0.01 });
  $$('[data-reveal], [data-split]').forEach(el => revealIO.observe(el));

  let sweepTimer = 0;
  const sweep = () => {
    const limit = window.innerHeight * 0.88;
    $$('[data-reveal]:not(.is-in), [data-split]:not(.is-in)').forEach(el => {
      if (el.getBoundingClientRect().top < limit && el.offsetParent) { el.classList.add('is-in'); revealIO.unobserve(el); }
    });
    if (window.__flyNow) $$('.fly:not(.is-shown)').forEach(el => {
      if (el.getBoundingClientRect().top < limit && el.offsetParent) window.__flyNow(el);
    });
  };
  window.addEventListener('scroll', () => { clearTimeout(sweepTimer); sweepTimer = setTimeout(sweep, 140); }, { passive: true });

  /* ---------- Scroll-Animationen (Hero, Statement, Parallax) ----------
     Performance-Regeln:
     - pro Frame nur window.scrollY lesen; Positionen werden vorab gemessen (kein Layout pro Frame)
     - nur transform/opacity direkt am Element setzen (keine geerbten CSS-Variablen → kaum Style-Arbeit)
     - nur schreiben, wenn sich der Wert ändert
     - Höhenänderungen durch die Mobil-Adressleiste lösen keine Neuberechnung aus */
  const hero = $('.hero');
  const pHero = $('.p-hero');
  const pHeroImg = pHero && !TOUCH && $('img', pHero);
  const statements = $$('.statement');
  statements.forEach(st => { st._words = $$('.w', st); st._lit = -1; });

  const H = hero && {
    text: $('.hero__text', hero), img: $('.hero__media img', hero), shade: $('.hero__shade', hero),
    caption: $('.hero__caption', hero), cue: $('.hero__scroll', hero),
    t: $('.hf-t', hero), b: $('.hf-b', hero), l: $('.hf-l', hero), r: $('.hf-r', hero),
    tl: $('.hc-tl', hero), tr: $('.hc-tr', hero), bl: $('.hc-bl', hero), br: $('.hc-br', hero),
    top: 0, total: 1, end: 0, T: 0, X: 0, B: 0, shift: 0, last: -1
  };
  let pHeroTop = 0, pHeroH = 1, pLast = -1;

  const measure = () => {
    vhStable = window.innerHeight;
    const vw = document.documentElement.clientWidth;
    if (H) {
      const vh = H.text.parentElement.clientHeight;
      H.top = hero.getBoundingClientRect().top + window.scrollY;
      H.total = Math.max(1, (hero.offsetHeight - vh) * 0.85);
      H.end = H.top + hero.offsetHeight;
      const mobile = vw < 768, shortLand = vh < 560 && vw > vh;
      const gap = Math.min(40, Math.max(18, vh * 0.03));
      H.T = Math.min(H.text.offsetHeight + gap, vh * 0.72);
      H.X = vw * (shortLand ? 0.22 : mobile ? 0.05 : 0.09);
      H.B = vh * (mobile ? 0.04 : 0.06);
      H.shift = H.T * 0.6;
      H.last = -1;
      hero.style.setProperty('--hT', `${Math.round(H.T)}px`);
      hero.style.setProperty('--hX', `${Math.round(H.X)}px`);
      hero.style.setProperty('--hB', `${Math.round(H.B)}px`);
      hero.style.setProperty('--hS', `${Math.round(H.shift)}px`);
    }
    if (pHero) { pHeroTop = pHero.getBoundingClientRect().top + window.scrollY; pHeroH = pHero.offsetHeight; pLast = -1; }
    statements.forEach(st => { st._top = st.getBoundingClientRect().top + window.scrollY; st._h = st.offsetHeight; });
  };

  const renderHero = y => {
    const p = clamp((y - H.top) / H.total);
    const key = Math.round(p * 2000);
    if (key === H.last) return;
    H.last = key;
    const e = easeInOut(clamp(p * 1.15)), k = 1 - e;
    const T = Math.round(H.T * k), X = Math.round(H.X * k), B = Math.round(H.B * k);
    H.t.style.transform = `translate3d(0, calc(-100% + ${T}px), 0)`;
    H.b.style.transform = `translate3d(0, calc(100% - ${B}px), 0)`;
    H.l.style.transform = `translate3d(calc(-100% + ${X}px), 0, 0)`;
    H.r.style.transform = `translate3d(calc(100% - ${X}px), 0, 0)`;
    H.tl.style.transform = `translate3d(${X}px, ${T}px, 0) scale(${k})`;
    H.tr.style.transform = `translate3d(${-X}px, ${T}px, 0) scale(${k})`;
    H.bl.style.transform = `translate3d(${X}px, ${-B}px, 0) scale(${k})`;
    H.br.style.transform = `translate3d(${-X}px, ${-B}px, 0) scale(${k})`;
    H.img.style.transform = `translate3d(0, ${k * H.shift}px, 0) scale(${1.18 - e * 0.18})`;
    H.shade.style.opacity = e;
    H.text.style.opacity = clamp(1 - p * 2.6);
    H.text.style.transform = `translate3d(0, ${-p * vhStable * 0.12}px, 0) scale(${1 - p * 0.08})`;
    H.caption.style.opacity = clamp((p - 0.72) * 4);
    H.caption.style.visibility = p > 0.72 ? 'visible' : 'hidden';
    H.caption.style.transform = `translate3d(0, ${(1 - p) * 30}px, 0)`;
    if (H.cue) H.cue.style.opacity = clamp(1 - p * 8);
  };

  const scrub = () => {
    const y = window.scrollY, vh = vhStable;
    if (SDA) return;                       // alles läuft per CSS
    if (H && !reduce && y < H.end) renderHero(y);
    if (pHeroImg && !reduce && y < pHeroTop + pHeroH) {
      const p = clamp((y - pHeroTop) / pHeroH), key = Math.round(p * 1000);
      if (key !== pLast) { pLast = key; pHeroImg.style.transform = `translate3d(0, ${p * vh * 0.12}px, 0) scale(${1 + p * 0.06})`; }
    }
    for (const st of statements) {
      const top = st._top - y;
      if (top + st._h < 0 || top > vh) continue;
      const p = reduce ? 1 : clamp((vh * 0.82 - top) / (st._h + vh * 0.35));
      const lit = Math.round(p * st._words.length);
      if (lit === st._lit) continue;
      st._words.forEach((w, i) => { if ((i < lit) !== (i < st._lit)) w.classList.toggle('on', i < lit); });
      st._lit = lit;
    }
  };

  let ticking = false;
  const onScroll = () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => { onHeader(); scrub(); ticking = false; });
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  if (SDA || TOUCH) statements.forEach(st => { st._words.forEach(w => w.classList.add('on')); st._words = []; });

  /* Laufband nur animieren, wenn sichtbar */
  $$('.marquee').forEach(m => {
    if (!('IntersectionObserver' in window)) return;
    new IntersectionObserver(es => es.forEach(en => m.classList.toggle('is-paused', !en.isIntersecting))).observe(m);
  });

  // Neu messen nur bei echter Größenänderung (Breite oder große Höhenänderung), nicht bei der Adressleiste
  let lastW = document.documentElement.clientWidth, lastH = window.innerHeight, resizeTimer = 0;
  window.addEventListener('resize', () => {
    const w = document.documentElement.clientWidth, h = window.innerHeight;
    if (w === lastW && Math.abs(h - lastH) < 160) return;
    lastW = w; lastH = h;
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => { measure(); scrub(); }, 120);
  }, { passive: true });
  const remeasure = () => { measure(); scrub(); };
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(remeasure);
  window.addEventListener('load', remeasure);
  measure(); onHeader(); scrub();

  /* ---------- Leistungen: Sticky-Bühne ---------- */
  const svcItems = $$('.svc__item');
  const svcFrames = $$('.svc__frame');
  if (svcItems.length && svcFrames.length) {
    const setActive = i => {
      svcItems.forEach((el, j) => el.classList.toggle('is-active', i === j));
      svcFrames.forEach((el, j) => el.classList.toggle('is-active', i === j));
    };
    setActive(0);
    const io = new IntersectionObserver(entries => {
      entries.forEach(en => { if (en.isIntersecting) setActive(svcItems.indexOf(en.target)); });
    }, { rootMargin: '-45% 0px -45% 0px' });
    svcItems.forEach(el => io.observe(el));
  }

  /* ---------- Zahlen hochzählen ---------- */
  const countIO = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (!en.isIntersecting) return;
      countIO.unobserve(en.target);
      const el = en.target, to = +el.dataset.count, from = +(el.dataset.from || 0);
      if (reduce) { el.textContent = to; return; }
      const t0 = performance.now(), dur = 1600;
      const step = t => {
        const k = clamp((t - t0) / dur);
        el.textContent = Math.round(from + (to - from) * (1 - Math.pow(1 - k, 4)));
        if (k < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  }, { threshold: 0.6 });
  $$('[data-count]').forEach(el => countIO.observe(el));

  /* ---------- Projekt-Filter mit FLIP-Animation ---------- */
  const filter = $('.filter');
  if (filter) {
    const chips = $$('.chip', filter);
    const cards = $$('.grid .card');
    const count = $('.filter__count', filter);
    const apply = (key, animate = true) => {
      const first = new Map(cards.map(c => [c, c.getBoundingClientRect()]));
      let n = 0;
      cards.forEach(c => {
        const show = key === 'alle' || c.dataset.l.split(' ').includes(key);
        c.classList.toggle('is-hidden', !show);
        if (show) { n++; c.classList.add('is-in'); }
      });
      chips.forEach(ch => ch.setAttribute('aria-pressed', String(ch.dataset.key === key)));
      if (count) count.textContent = `${n} ${n === 1 ? 'Projekt' : 'Projekte'}`;
      if (!animate || reduce) return;
      cards.forEach(c => {
        if (c.classList.contains('is-hidden')) return;
        const a = first.get(c), b = c.getBoundingClientRect();
        if (!a.width) { c.animate([{ opacity: 0, transform: 'scale(.96)' }, { opacity: 1, transform: 'none' }], { duration: 600, easing: 'cubic-bezier(.22,1,.36,1)' }); return; }
        const dx = a.left - b.left, dy = a.top - b.top;
        if (dx || dy) c.animate([{ transform: `translate(${dx}px,${dy}px)` }, { transform: 'none' }], { duration: 700, easing: 'cubic-bezier(.22,1,.36,1)' });
      });
    };
    chips.forEach(ch => ch.addEventListener('click', () => {
      const key = ch.dataset.key;
      apply(key);
      const url = new URL(location.href);
      if (key === 'alle') url.searchParams.delete('leistung'); else url.searchParams.set('leistung', key);
      history.replaceState(null, '', url);
      ch.scrollIntoView({ inline: 'nearest', block: 'nearest', behavior: reduce ? 'auto' : 'smooth' });
    }));
    const initial = new URLSearchParams(location.search).get('leistung');
    apply(chips.some(c => c.dataset.key === initial) ? initial : 'alle', false);
  }

  /* ---------- Lightbox ----------
     Flüssig: Öffnen/Schließen als Zoom aus dem angeklickten Bild (nur transform/opacity),
     sofort mit dem bereits geladenen Vorschaubild, hochauflösendes Bild erst nach decode().
     Wischen folgt dem Finger; nach unten ziehen schließt. */
  const items = $$('.gallery__item');
  if (items.length) {
    const lb = $('.lb');
    const bg = $('.lb__bg', lb);
    const img = $('.lb__img', lb);
    const cnt = $('.lb__count', lb);
    const EASE = 'cubic-bezier(.22,1,.36,1)';
    let idx = 0, lastFocus = null, isOpen = false, busy = false;

    const thumbOf = i => $('img', items[i]);
    const setHiRes = i => {
      const t = thumbOf(i), hi = new Image();
      hi.sizes = '100vw'; hi.srcset = t.srcset; hi.src = items[i].dataset.full;
      const apply = () => { if (idx === i && isOpen) { img.srcset = hi.srcset; img.sizes = '100vw'; } };
      (hi.decode ? hi.decode() : Promise.resolve()).then(apply, apply);
    };
    const preloadNeighbours = () => [idx + 1, idx - 1].forEach(k => {
      const t = thumbOf((k + items.length) % items.length); const n = new Image(); n.sizes = '100vw'; n.srcset = t.srcset;
    });
    const fill = i => {
      idx = (i + items.length) % items.length;
      const t = thumbOf(idx);
      img.removeAttribute('srcset');
      img.src = t.currentSrc || t.src;          // sofort: schon geladenes Vorschaubild
      img.alt = t.alt;
      cnt.textContent = `${idx + 1} / ${items.length}`;
      setHiRes(idx);
      preloadNeighbours();
    };
    // Transformation, die das Lightbox-Bild auf das Vorschaubild legt
    const fromThumb = i => {
      const a = thumbOf(i).getBoundingClientRect(), b = img.getBoundingClientRect();
      if (!b.width || !a.width) return 'scale(0.9)';
      const s = Math.min(a.width / b.width, a.height / b.height);
      const dx = (a.left + a.width / 2) - (b.left + b.width / 2), dy = (a.top + a.height / 2) - (b.top + b.height / 2);
      return `translate3d(${dx}px, ${dy}px, 0) scale(${s})`;
    };
    const anim = (el, frames, ms) => el.animate(frames, { duration: reduce ? 1 : ms, easing: EASE, fill: 'forwards' }).finished.catch(() => {});

    const open = i => {
      if (isOpen) return;
      lastFocus = document.activeElement; isOpen = true;
      fill(i);
      lb.classList.add('is-open'); lb.inert = false; document.body.style.overflow = 'hidden';
      requestAnimationFrame(() => {
        const start = fromThumb(idx);
        anim(img, [{ transform: start, opacity: 0.6 }, { transform: 'none', opacity: 1 }], 520);
        anim(bg, [{ opacity: 0 }, { opacity: 1 }], 420);
        $('.lb__close', lb).focus({ preventScroll: true });
      });
    };
    const close = async () => {
      if (!isOpen || busy) return;
      busy = true;
      const end = fromThumb(idx);
      lb.classList.add('is-closing');
      await Promise.all([
        anim(img, [{ transform: getComputedStyle(img).transform === 'none' ? 'none' : getComputedStyle(img).transform, opacity: 1 }, { transform: end, opacity: 0.4 }], 420),
        anim(bg, [{ opacity: getComputedStyle(bg).opacity }, { opacity: 0 }], 380)
      ]);
      lb.classList.remove('is-open', 'is-closing'); lb.inert = true; document.body.style.overflow = '';
      img.getAnimations().forEach(a => a.cancel()); bg.getAnimations().forEach(a => a.cancel());
      isOpen = false; busy = false;
      lastFocus && lastFocus.focus({ preventScroll: true });
    };
    const go = async (dir, fromX = 0) => {
      if (busy) return;
      busy = true;
      const w = window.innerWidth;
      await anim(img, [{ transform: `translate3d(${fromX}px,0,0)`, opacity: 1 }, { transform: `translate3d(${-dir * w * 0.35}px,0,0)`, opacity: 0 }], 220);
      fill(idx + dir);
      await anim(img, [{ transform: `translate3d(${dir * w * 0.35}px,0,0)`, opacity: 0 }, { transform: 'none', opacity: 1 }], 380);
      busy = false;
    };

    lb.inert = true;
    items.forEach((it, i) => {
      it.addEventListener('click', () => open(i));
      it.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(i); } });
    });
    $('.lb__close', lb).addEventListener('click', close);
    $('.lb__prev', lb).addEventListener('click', () => go(-1));
    $('.lb__next', lb).addEventListener('click', () => go(1));
    document.addEventListener('keydown', e => {
      if (!isOpen) return;
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowRight') go(1);
      if (e.key === 'ArrowLeft') go(-1);
    });

    // Ziehen: Bild folgt dem Finger
    let sx = 0, sy = 0, dx = 0, dy = 0, drag = false, axis = '';
    lb.addEventListener('pointerdown', e => {
      if (e.target.closest('.lb__btn') || busy) return;
      drag = true; axis = ''; sx = e.clientX; sy = e.clientY; dx = dy = 0;
      img.getAnimations().forEach(a => { a.commitStyles && a.commitStyles(); a.cancel(); });
    });
    lb.addEventListener('pointermove', e => {
      if (!drag) return;
      dx = e.clientX - sx; dy = e.clientY - sy;
      if (!axis && Math.hypot(dx, dy) > 8) axis = Math.abs(dx) > Math.abs(dy) ? 'x' : 'y';
      if (axis === 'x') img.style.transform = `translate3d(${dx}px,0,0)`;
      if (axis === 'y' && dy > 0) {
        img.style.transform = `translate3d(${dx * 0.3}px,${dy}px,0) scale(${1 - Math.min(dy, 400) / 1600})`;
        bg.style.opacity = 1 - Math.min(dy, 400) / 500;
      }
    });
    const endDrag = e => {
      if (!drag) return;
      drag = false;
      if (axis === 'x' && Math.abs(dx) > 60) { img.style.transform = ''; go(dx < 0 ? 1 : -1, dx); }
      else if (axis === 'y' && dy > 110) { close().then(() => { img.style.transform = ''; bg.style.opacity = ''; }); }
      else if (axis) {
        const from = img.style.transform; img.style.transform = ''; const fromBg = bg.style.opacity || 1; bg.style.opacity = '';
        anim(img, [{ transform: from }, { transform: 'none' }], 320); anim(bg, [{ opacity: fromBg }, { opacity: 1 }], 320);
      } else if (!axis) {
        // einfacher Tipp neben das Bild schließt
        if (e && e.target === bg) close();
      }
      axis = '';
    };
    lb.addEventListener('pointerup', endDrag);
    lb.addEventListener('pointercancel', endDrag);
  }

  /* ---------- Kontaktformular (Prototyp: nur Validierung) ---------- */
  const form = $('.form');
  if (form) {
    const fields = $$('.field', form);
    const validate = f => {
      const input = $('input, textarea', f);
      const ok = input.checkValidity();
      f.classList.toggle('is-invalid', !ok);
      return ok;
    };
    fields.forEach(f => {
      const input = $('input, textarea', f);
      input.addEventListener('blur', () => { if (input.value) validate(f); });
      input.addEventListener('input', () => { if (f.classList.contains('is-invalid')) validate(f); });
    });
    form.addEventListener('submit', e => {
      e.preventDefault();
      const bad = fields.filter(f => !validate(f));
      const consent = $('input[name="datenschutz"]', form);
      if (bad.length) { $('input, textarea', bad[0]).focus(); return; }
      if (!consent.checked) { consent.focus(); consent.closest('.check').animate([{ transform: 'translateX(0)' }, { transform: 'translateX(-6px)' }, { transform: 'translateX(6px)' }, { transform: 'translateX(0)' }], { duration: 360 }); return; }
      form.classList.add('is-sent');
      form.scrollIntoView({ block: 'center', behavior: reduce ? 'auto' : 'smooth' });
    });
  }

})();
