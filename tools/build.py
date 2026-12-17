"""Baut den statischen Prototyp nach site/ aus content/.

Aufruf (aus dem Repo-Root):
    python3 tools/images.py   # einmalig bzw. wenn neue Bilder dazukommen
    python3 tools/build.py
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'content')
SITE = os.path.join(ROOT, 'site')

site = json.load(open(os.path.join(CONTENT, 'site.json')))
data = json.load(open(os.path.join(CONTENT, 'projekte', 'projekte.json')))
manifest = json.load(open(os.path.join(SITE, 'img', 'manifest.json')))
PROJECTS = data['projekte']
BY_SLUG = {p['slug']: p for p in PROJECTS}

e = html.escape


def asset_version(rel):
    import hashlib
    return hashlib.md5(open(os.path.join(SITE, rel), 'rb').read()).hexdigest()[:10]


SITE_URL = os.environ.get('SITE_URL', 'https://artand.media').rstrip('/')
CSS_V = asset_version('css/style.css')
JS_V = asset_version('js/main.js')

# ---------------------------------------------------------------------------
# Leistungen: Schlüssel, Labels, Seitendateien, Originaltexte
# ---------------------------------------------------------------------------
SVC_DATA = json.load(open(os.path.join(CONTENT, 'leistungen.json')))['leistungen']
# Tupel: key, label, kurz, seite, md-datei, bild (slug, index)
SERVICES = [(d['key'], d['label'], d['kurz'], d['seite'], d['original_md'], tuple(d['bild'])) for d in SVC_DATA]
SVC = {s[0]: s for s in SERVICES}
INFO = {d['key']: d for d in SVC_DATA}
TEASER = {d['key']: d['teaser'] for d in SVC_DATA}


def read_md(name):
    raw = open(os.path.join(CONTENT, 'pages', name), encoding='utf-8').read()
    body = raw.split('---', 2)[2]
    body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    body = body.split('## Bilder')[0]
    lines = [l.strip() for l in body.strip().splitlines()]
    return [l for l in lines if l and l not in ('...', '…', 'welcome', 'Start', 'Gallerie')]


# ---------------------------------------------------------------------------
# Bausteine
# ---------------------------------------------------------------------------
ICON_ARROW = '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M3 8h10m-4-4 4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
ICON_EXT = '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M5 11 11 5m-5 0h5v5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
ICON_CHEV = '<svg viewBox="0 0 10 10" fill="none" aria-hidden="true"><path d="m2 3.5 3 3 3-3" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'

# Logos aus den Original-Vektordaten (erzeugt von tools/logos.py aus upload/logos/*.pdf)
BRAND = json.load(open(os.path.join(SITE, 'brand', 'inline.json')))
LOGO_MARK = BRAND['mark']
MARKE = json.load(open(os.path.join(CONTENT, 'marke.json')))
LOGO = (f'<a class="logo" href="index.html" aria-label="ART AND MEDIA – Startseite">{LOGO_MARK}{BRAND["word"]}</a>')


def img_tag(rel, sizes='100vw', alt='', eager=False, extra=''):
    m = manifest[rel]
    srcset = ', '.join(f"img/{m['name']}-{w}.webp {w}w" for w in m['sizes'])
    src = f"img/{m['name']}-{[w for w in m['sizes'] if w <= 1600][-1]}.webp"
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img src="{src}" srcset="{srcset}" sizes="{sizes}" width="{m["w"]}" height="{m["h"]}" '
            f'alt="{e(alt)}" decoding="async" {load} {extra}>')


def media(rel, sizes='100vw', alt='', eager=False, cls='', style='', img_extra=''):
    m = manifest[rel]
    return (f'<div class="media {cls}" style="--c:{m["color"]};{style}">'
            f'{img_tag(rel, sizes, alt, eager, img_extra)}</div>')


def full_src(rel):
    m = manifest[rel]
    return f"img/{m['name']}-{m['sizes'][-1]}.webp"


def card(p, sizes='(max-width: 639px) 66vw, (max-width: 1023px) 50vw, 33vw', delay=0, fly=True):
    keys = ' '.join(p['leistung_keys'])
    tags = ' · '.join(SVC[k][2] for k in p['leistung_keys'])
    alt = f"{p['kunde']} – {p['titel']}"
    reveal = '' if fly else ' data-reveal'
    return f'''<a class="card{' fly' if fly else ''}" href="projekt-{p['slug']}.html" data-l="{keys}"{reveal} style="--d:{delay}">
  <figure class="card__media media" style="--c:{manifest[p['cover']]['color']}">{img_tag(p['cover'], sizes, alt)}</figure>
  <div class="card__overlay" aria-hidden="true"><span class="card__client">{e(p['kunde'])}</span><span class="card__title">{e(p['titel'])}</span></div>
  <span class="card__tags" aria-hidden="true">{e(tags)}</span>
  <div class="card__caption"><span class="c">{e(p['kunde'])}</span><span class="t">{e(p['titel'])}</span></div>
</a>'''


def split_words(text, gold_words=()):
    out = []
    for i, w in enumerate(text.split(' ')):
        cls = 'w gold' if w.strip('.,–') in gold_words else 'w'
        out.append(f'<span class="{cls}" style="--i:{i}">{e(w)}</span>')
    return ' '.join(out)


def lines(*ls):
    return ''.join(f'<span class="line"><span style="--i:{i}">{l}</span></span>' for i, l in enumerate(ls))


def nav(active):
    def a(href, label, key):
        cur = ' aria-current="page"' if key == active else ''
        return f'<a class="nav__link" href="{href}"{cur}>{label}</a>'
    panel = ''.join(f'<a href="{s[3]}">{e(s[1])}<span>{i:02d}</span></a>' for i, s in enumerate(SERVICES, 1))
    lcur = ' aria-current="page"' if active == 'leistungen' else ''
    return f'''<header class="header{' is-solid' if active in ('legal',) else ''}">
  <div class="wrap header__inner">
    {LOGO}
    <nav class="nav" aria-label="Hauptnavigation">
      {a('projekte.html', 'Projekte', 'projekte')}
      <div class="nav__drop">
        <a class="nav__link nav__drop-btn" href="index.html#leistungen"{lcur}>Leistungen {ICON_CHEV}</a>
        <div class="nav__panel">{panel}</div>
      </div>
      {a('agenturen.html', 'Für Agenturen', 'agenturen')}
      {a('kontakt.html', 'Kontakt', 'kontakt')}
      <a class="nav__link" href="https://artandmedia.shop" target="_blank" rel="noopener">Shop ↗</a>
      <a class="btn btn--small" href="kontakt.html#anfrage">Projekt anfragen</a>
    </nav>
    <button class="burger" type="button" aria-expanded="false" aria-controls="menu" aria-label="Menü öffnen"><span></span><span></span></button>
  </div>
</header>
<div class="menu" id="menu">
  <ul class="menu__list">
    <li><a href="index.html" style="--i:0">Home</a></li>
    <li><a href="projekte.html" style="--i:1">Projekte</a></li>
    <li><a href="index.html#leistungen" style="--i:2">Leistungen</a>
      <div class="menu__sub">{''.join(f'<a href="{s[3]}" style="--i:{i+3}">{e(s[1])}</a>' for i, s in enumerate(SERVICES))}</div></li>
    <li><a href="agenturen.html" style="--i:8">Für Agenturen</a></li>
    <li><a href="kontakt.html" style="--i:9">Kontakt</a></li>
    <li><a href="https://artandmedia.shop" target="_blank" rel="noopener" style="--i:10">Shop ↗</a></li>
  </ul>
  <div class="menu__foot">
    <a href="tel:+491716103816">+49 171 6103816</a>
    <a href="mailto:{site['email']}">{site['email']}</a>
    <span>Gärtringen · Schönaich</span>
  </div>
</div>'''


def footer():
    hq, br = site['standorte']
    svc = ''.join(f'<a href="{s[3]}">{e(s[1])}</a>' for s in SERVICES)
    return f'''<footer class="footer">
  <div class="wrap">
    <div class="footer__grid">
      <div class="footer__col"><h3>Kontakt</h3>
        <a href="tel:+491716103816">+49 171 6103816</a>
        <a href="mailto:{site['email']}">{site['email']}</a>
        <span>Mo – Fr 9:00 – 17:00</span></div>
      <div class="footer__col"><h3>Hauptsitz</h3><span>ART AND MEDIA</span><span>{hq['strasse']}</span><span>{hq['plz']} {hq['ort']}</span>
        <h3 style="margin-top:1.25rem">Niederlassung</h3><span>{br['strasse']}</span><span>{br['plz']} {br['ort']}</span></div>
      <div class="footer__col"><h3>Leistungen</h3>{svc}</div>
      <div class="footer__col"><h3>Mehr</h3><a href="projekte.html">Projekte</a><a href="agenturen.html">Für Agenturen</a><a href="kontakt.html">Kontakt</a>
        <a href="https://artandmedia.shop" target="_blank" rel="noopener">Shop ↗</a><a href="impressum.html">Impressum</a><a href="datenschutz.html">Datenschutz</a></div>
    </div>
    <div class="footer__word" aria-hidden="true">{BRAND["word"].replace('class="logo__word"', 'class="footer__logo"')}</div>
    <div class="footer__claim"><span class="gold">{e(MARKE['claim'])}</span><span>{e(MARKE['unterzeile'])}</span><span class="footer__en">{e(MARKE['englisch'])}</span></div>
    <div class="footer__bottom"><span>2000 – 2026 Copyright © ART AND MEDIA, alle Rechte vorbehalten.</span>
      <nav aria-label="Rechtliches"><a href="sortierung.html">Bildsortierung (Prototyp)</a><a href="impressum.html">Impressum</a><a href="datenschutz.html">Datenschutz</a></nav></div>
  </div>
</footer>
<a class="proto-badge" href="sortierung.html" title="Projektnamen und Texte sind Arbeitstitel – zur Bildsortierung">Prototyp · Bildsortierung</a>'''


def preload_tag(rel, sizes='100vw'):
    m = manifest[rel]
    srcset = ', '.join(f"img/{m['name']}-{w}.webp {w}w" for w in m['sizes'])
    return f'<link rel="preload" as="image" type="image/webp" imagesrcset="{srcset}" imagesizes="{sizes}" fetchpriority="high">'


def page(filename, title, desc, body, active='', og_img=None, preload=None):
    # Vorschaubild beim Teilen: immer das Logo. Absolute URL nötig (WhatsApp, LinkedIn …);
    # die Domain wird beim Vercel-Deploy durch tools/og-base.mjs auf die echte Adresse gesetzt.
    url = f"{SITE_URL}/{'' if filename == 'index.html' else filename}"
    og = f'''<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE_URL}/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="ART AND MEDIA – Werbung, Messe, Event">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE_URL}/og-image.png">'''
    doc = f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="theme-color" content="#0b0b0c">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="ART AND MEDIA">
<meta property="og:locale" content="de_DE">
{og}
<link rel="icon" href="favicon.ico" sizes="32x32">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="preload" href="fonts/inter-tight-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
{preload_tag(preload) if preload else ''}
<link rel="stylesheet" href="css/style.css?v={CSS_V}">
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<a class="skip" href="#main">Zum Inhalt springen</a>
{nav(active)}
<main id="main">
{body}
</main>
{footer()}
<script src="js/main.js?v={JS_V}" defer></script>
</body>
</html>
'''
    open(os.path.join(SITE, filename), 'w', encoding='utf-8').write(doc)
    print('  ', filename)


def cta(title='<br>'.join(MARKE['cta']), text=MARKE['cta_text']):
    return f'''<section class="section">
  <div class="wrap cta">
    <span class="eyebrow eyebrow--gold" data-reveal>Projekt anfragen</span>
    <h2 class="display" data-split>{lines(*title.split('<br>'))}</h2>
    <p class="lead muted" data-reveal style="--d:200;max-width:34ch">{e(text)}</p>
    <div class="cta__actions" data-reveal style="--d:300">
      <a class="btn btn--gold" href="kontakt.html#anfrage">Projekt anfragen</a>
      <a class="btn btn--ghost" href="tel:+491716103816">0171 6103816</a>
    </div>
  </div>
</section>'''


# ---------------------------------------------------------------------------
# Seiten
# ---------------------------------------------------------------------------
def build_index():
    hero_rel = BY_SLUG['amg-petronas-f1']['bilder'][0]
    featured = ['amg-petronas-f1', 'mercedes-trophy', 'hugo-rb', 'mercedes-amg-affalterbach', 'mercedes-winterwelt',
                'hugo-boss-awards', 'mercedes-claims', 'westwing', 'tegut']
    cards = '\n'.join(card(BY_SLUG[s], delay=(i % 3) * 90, fly=True) for i, s in enumerate(featured))

    svc_items, svc_frames = [], []
    for i, (key, label, short, href, md, (pslug, pidx)) in enumerate(SERVICES):
        rel = BY_SLUG[pslug]['bilder'][pidx]
        svc_items.append(f'''<div class="svc__item">
      {media(rel, '(max-width: 899px) 66vw, 1px', label, cls='svc__img-inline fly')}
      <span class="svc__num">{i+1:02d}</span>
      <h3 class="h2">{e(label)}</h3>
      <p>{e(TEASER[key])}</p>
      <a class="link-arrow" href="{href}">Mehr erfahren {ICON_ARROW}</a>
    </div>''')
        svc_frames.append(f'<div class="svc__frame">{media(rel, "(max-width: 899px) 1px, 58vw", label)}</div>')

    clients = ['Mercedes-AMG PETRONAS F1 Team', 'Mercedes-Benz', 'Mercedes-AMG', 'HUGO BOSS', 'Westwing', 'tegut…',
               'EDEKA', 'Bosch', 'Global Rent-a-Car', 'MercedesTrophy']
    marquee = ''.join(f'<span>{e(c)}</span>' for c in clients * 2)


    statement = MARKE['statement']
    komp = ''.join(f'<div class="komp__item" data-reveal style="--d:{i*110}"><span class="svc__num">{i+1:02d}</span><h3 class="h3">{e(k["titel"])}</h3><p>{e(k["text"])}</p></div>'
                   for i, k in enumerate(MARKE['kompetenzen']))
    punkte = ''.join(f'<li data-reveal style="--d:{(i % 2) * 70}">{e(x)}</li>' for i, x in enumerate(MARKE['partner_punkte']))
    ziel = ''.join(f'<li data-reveal style="--d:{i * 50}">{e(z)}</li>' for i, z in enumerate(MARKE['zielgruppen']))

    body = f'''
<section class="hero hero--logo-top" aria-label="Einleitung">
  <div class="hero__sticky">
    <div class="hero__text wrap">
      <span class="eyebrow eyebrow--plain eyebrow--gold">{e(MARKE['claim'])}</span>
      <h1 class="display hero__title">{lines(*MARKE['headline'])}</h1>
    </div>
    <div class="hero__frame" aria-hidden="true"><i class="hf hf-t"></i><i class="hf hf-b"></i><i class="hf hf-l"></i><i class="hf hf-r"></i><i class="hc hc-tl"></i><i class="hc hc-tr"></i><i class="hc hc-bl"></i><i class="hc hc-br"></i></div>
    <div class="hero__shade" aria-hidden="true"></div>
    <div class="hero__media">{media(hero_rel, '100vw', 'Leuchtende 3D-Logos von Mercedes-Benz und Mercedes-AMG PETRONAS Formula One Team an einer Gebäudefassade', eager=True)}</div>
    <div class="hero__caption wrap">
      <div class="hero__claim"><p class="h3">{e(MARKE['unterzeile'])}</p><p class="muted">Messebau · Storegestaltung · Möbelbau · Werbetechnik</p></div>
      <a class="btn btn--ghost" href="agenturen.html">Für Agenturen</a>
    </div>
    <span class="hero__scroll" aria-hidden="true"></span>
  </div>
</section>

<section class="section">
  <div class="wrap wrap--text">
    <p class="statement" data-reveal style="--step:calc(42% / {len(statement.split(' '))})">{split_words(statement, MARKE['statement_gold'])}</p>
  </div>
</section>


<section class="section--tight" id="projekte" style="padding-top:0">
  <div class="wrap section-head">
    <div class="section-head__text">
      <span class="eyebrow" data-reveal>Ausgewählte Projekte</span>
      <h2 class="h2" data-split>{lines('Arbeiten, die man', 'nicht übersieht.')}</h2>
    </div>
    <a class="link-arrow" href="projekte.html" data-reveal>Alle {len(PROJECTS)} Projekte {ICON_ARROW}</a>
  </div>
  <div class="grid grid--fly">
{cards}
  </div>
</section>

<section class="section" id="agenturen">
  <div class="wrap partner">
    <div class="section-head__text">
      <span class="eyebrow eyebrow--gold" data-reveal>Für Agenturen</span>
      <h2 class="display" data-split>{lines(*MARKE['partner_titel'])}</h2>
      <p class="lead muted" data-reveal>{e(MARKE['partner_intro'])}</p>
    </div>
    <div>
      <ul class="deliver deliver--single">{punkte}</ul>
      <h3 class="eyebrow eyebrow--plain" style="margin-top:var(--stack-l)" data-reveal>Wir arbeiten für</h3>
      <ul class="audience">{ziel}</ul>
      <a class="link-arrow" style="margin-top:var(--stack-m)" href="agenturen.html" data-reveal>Zusammenarbeit mit Agenturen {ICON_ARROW}</a>
    </div>
  </div>
</section>

<section class="section" id="leistungen" style="padding-top:0">
  <div class="wrap">
    <div class="section-head">
      <div class="section-head__text">
        <span class="eyebrow" data-reveal>Leistungen</span>
        <h2 class="h2" data-split>{lines('Von der ersten Idee', 'bis zum fertigen Produkt.')}</h2>
      </div>
    </div>
    <div class="svc">
      <div class="svc__list">{''.join(svc_items)}</div>
      <div class="svc__stage" aria-hidden="true">{''.join(svc_frames)}</div>
    </div>
  </div>
</section>

<section class="section" aria-label="Kompetenzen">
  <div class="wrap">
    <div class="section-head"><div class="section-head__text">
      <span class="eyebrow" data-reveal>Was uns ausmacht</span>
      <h2 class="h2" data-split>{lines(e(MARKE['claim']))}</h2>
    </div></div>
    <div class="komp">{komp}</div>
  </div>
</section>

<section class="section--tight" style="padding-top:0">
  <div class="wrap">
    <div class="facts">
      <div class="fact" data-reveal><span class="fact__num"><span data-count="26">26</span><small>Jahre</small></span><span class="fact__label">Seit 2000 Partner für Werbetechnik in der Region Stuttgart.</span></div>
      <div class="fact" data-reveal style="--d:100"><span class="fact__num"><span data-count="2">2</span><small>Standorte</small></span><span class="fact__label">Hauptsitz in Gärtringen, Niederlassung in Schönaich.</span></div>
      <div class="fact" data-reveal style="--d:200"><span class="fact__num"><span data-count="6">6</span><small>Disziplinen</small></span><span class="fact__label">Messebau, Storegestaltung, Möbelbau, Lichtwerbung, Gebäude, Leitsysteme.</span></div>
    </div>
  </div>
</section>

<section class="section--tight" aria-label="Kunden">
  <div class="wrap" style="margin-bottom:var(--stack-m)"><span class="eyebrow" data-reveal>Umgesetzt für Marken wie</span></div>
  <div class="marquee"><div class="marquee__track">{marquee}</div></div>
</section>

{cta()}
'''
    page('index.html', f"ART AND MEDIA – {MARKE['claim']}",
         'Kreativer Ideen- und Produktionspartner für Agenturen: Messebau, Storegestaltung, Möbelbau, Lichtwerbung und Werbetechnik – diskret im Hintergrund, von der Idee bis zum fertigen Produkt.',
         body, og_img=full_src(hero_rel), preload=hero_rel)


def build_agenturen():
    rel = BY_SLUG['mercedes-claims']['bilder'][0]
    komp = ''.join(f'<div class="komp__item" data-reveal style="--d:{i*110}"><span class="svc__num">{i+1:02d}</span><h3 class="h3">{e(k["titel"])}</h3><p>{e(k["text"])}</p></div>'
                   for i, k in enumerate(MARKE['kompetenzen']))
    punkte = ''.join(f'<li data-reveal style="--d:{(i % 2) * 70}">{e(x)}</li>' for i, x in enumerate(MARKE['partner_punkte']))
    ziel = ''.join(f'<li data-reveal style="--d:{i * 50}">{e(z)}</li>' for i, z in enumerate(MARKE['zielgruppen']))
    mt = MARKE['markentext']
    leist = ''.join(f'<a href="{s[3]}"><span>{i:02d}</span><strong>{e(s[1])}</strong></a>' for i, s in enumerate(SERVICES, 1))
    body = f'''
<section class="p-hero p-hero--service p-hero--spot">
  {media(rel, '100vw', 'Bühne einer Konferenz, umgesetzt von ART AND MEDIA', eager=True)}
  <div class="p-hero__text wrap">
    <span class="eyebrow eyebrow--gold">Für Agenturen</span>
    <h1 class="display" data-split>{lines(*MARKE['rampenlicht'])}</h1>
    <p class="lead p-hero__lead" data-reveal style="--d:300">{e(MARKE['rampenlicht_text'])}</p>
  </div>
</section>
<section class="section wrap">
  <div class="l-text">
    <p class="eyebrow eyebrow--gold" data-reveal>{e(MARKE['claim'])}</p>
    <div>
      <p class="lead" data-reveal>{e(mt[0])}</p>
      {''.join(f'<p class="prose" style="margin-top:var(--stack-m)" data-reveal>{e(t)}</p>' for t in mt[1:])}
      <p class="lead gold" style="margin-top:var(--stack-l)" data-reveal>ART AND MEDIA. {e(MARKE['claim'])}</p>
    </div>
  </div>
</section>
<section class="section--tight wrap" style="padding-top:0">
  <div class="section-head"><div class="section-head__text">
    <span class="eyebrow" data-reveal>Drei Kompetenzen</span>
    <h2 class="h2" data-split>{lines(*MARKE['headline'])}</h2>
  </div></div>
  <div class="komp">{komp}</div>
</section>
<section class="section wrap">
  <div class="partner">
    <div class="section-head__text">
      <span class="eyebrow" data-reveal>Unsere Rolle</span>
      <h2 class="display" data-split>{lines(*MARKE['partner_titel'])}</h2>
      <p class="lead muted" data-reveal>{e(MARKE['partner_intro'])}</p>
    </div>
    <div>
      <ul class="deliver deliver--single">{punkte}</ul>
      <h3 class="eyebrow eyebrow--plain" style="margin-top:var(--stack-l)" data-reveal>Wir arbeiten für</h3>
      <ul class="audience">{ziel}</ul>
    </div>
  </div>
</section>
<section class="section--tight wrap" style="padding-top:0">
  <span class="eyebrow" data-reveal style="margin-bottom:var(--stack-m)">Was wir für Sie umsetzen</span>
  <nav class="l-nav" data-reveal aria-label="Leistungen">{leist}</nav>
</section>
{cta()}
'''
    page('agenturen.html', 'Für Agenturen – ART AND MEDIA', f"{MARKE['unterzeile']} {MARKE['dreiklang']} Diskret im Hintergrund, kompromisslos in der Qualität.", body, 'agenturen', preload=rel)


def build_projekte():
    chips = ['<button class="chip" type="button" data-key="alle" aria-pressed="true">Alle<sup>%d</sup></button>' % len(PROJECTS)]
    for key, label, *_ in SERVICES:
        n = sum(key in p['leistung_keys'] for p in PROJECTS)
        chips.append(f'<button class="chip" type="button" data-key="{key}" aria-pressed="false">{e(label)}<sup>{n}</sup></button>')
    cards = '\n'.join(card(p, delay=(i % 3) * 90) for i, p in enumerate(PROJECTS))
    body = f'''
<section class="page-head wrap">
  <span class="eyebrow" data-reveal>Projekte</span>
  <h1 class="display" data-split>{lines('Arbeiten, die', 'man sieht.')}</h1>
  <p class="lead" data-reveal style="--d:200">Eine Auswahl aus Store, Lichtwerbung, Gebäude, Leitsystemen, Messe und Event – für Marken, die gesehen werden wollen.</p>
</section>
<div class="filter">
  <div class="wrap filter__inner">
    <div class="filter__chips" role="group" aria-label="Nach Leistung filtern">{''.join(chips)}</div>
    <span class="filter__count" aria-live="polite">{len(PROJECTS)} Projekte</span>
  </div>
</div>
<section style="padding-bottom:var(--section)">
  <div class="grid">
{cards}
  </div>
</section>
{cta()}
'''
    page('projekte.html', 'Projekte – ART AND MEDIA', 'Referenzen von ART AND MEDIA: Messebau, Storegestaltung, Möbelbau, 3D- und LED-Buchstaben, Gebäudegestaltung und Leitsysteme.', body, 'projekte')


def build_project(i, p):
    nxt = PROJECTS[(i + 1) % len(PROJECTS)]
    # Weitere Projekte: die drei mit den meisten gemeinsamen Leistungen (ohne aktuelles und nächstes Projekt)
    keys = set(p['leistung_keys'])
    pool = [q for q in PROJECTS if q['slug'] not in (p['slug'], nxt['slug'])]
    related = sorted(pool, key=lambda q: (-len(keys & set(q['leistung_keys'])), q['kunde'] == 'Verschiedene Kunden',
                                          (PROJECTS.index(q) - i) % len(PROJECTS)))[:3]
    main_key = p['leistung_keys'][0]
    more_cards = '\n'.join(card(q, sizes='(max-width: 767px) 55vw, 33vw', fly=False) for q in related)
    imgs = p['bilder']
    hero = imgs[0]
    # Galerie: Querformate breit/voll im Wechsel, Hochformate paarweise nebeneinander
    rest = imgs[1:]
    portrait = lambda r: manifest[r]['h'] > manifest[r]['w'] * 1.05
    rows, queue = [], list(rest)
    while queue:
        r = queue.pop(0)
        if portrait(r):
            partner = next((q for q in queue if portrait(q)), None)
            if partner:
                queue.remove(partner); rows.append(('half', [r, partner]))
            else:
                rows.append(('narrow', [r]))
        else:
            rows.append(('wide' if sum(k != 'half' for k, _ in rows) % 2 == 0 else 'full', [r]))
    gal, j = [], 0
    for kind, rels in rows:
        for n, rel in enumerate(rels):
            m = manifest[rel]
            cls = 'gallery__item' + ('' if kind == 'full' else f' gallery__item--{kind}')
            sizes = {'half': '(max-width: 767px) 66vw, 50vw', 'narrow': '(max-width: 767px) 60vw, 50vw'}.get(kind, '(max-width: 767px) 66vw, 85vw')
            alt = f"{p['kunde']} – {p['titel']}, Bild {j+2}"
            ar = f"--ar:{m['w']} / {m['h']}"
            gal.append(f'<figure class="{cls} fly" role="button" tabindex="0" aria-label="Bild vergrößern" data-full="{full_src(rel)}">'
                       f'{media(rel, sizes, alt, style=ar)}</figure>')
            j += 1
    # Lightbox enthält auch das Hero-Bild nicht – bewusst: Galerie = Detailbilder
    leistungen = ', '.join(f'<a href="{SVC[k][3]}">{e(SVC[k][1])}</a>' for k in p['leistung_keys'])
    body = f'''
<section class="p-hero">
  {media(hero, '100vw', f"{p['kunde']} – {p['titel']}", eager=True)}
  <div class="p-hero__text wrap">
    <span class="eyebrow eyebrow--gold">{e(p['kunde'])}</span>
    <h1 class="h1" data-split>{lines(e(p['titel']).replace(' – ', '\u00a0– '))}</h1>
  </div>
</section>
<div class="wrap">
  <dl class="p-meta">
    <div data-reveal><dt>Kunde</dt><dd>{e(p['kunde'])}</dd></div>
    <div data-reveal style="--d:80"><dt>Leistungen</dt><dd>{leistungen}</dd></div>
    <div data-reveal style="--d:160"><dt>Ort</dt><dd>{e(p['ort'] or 'folgt')}</dd></div>
    <div data-reveal style="--d:240"><dt>Jahr</dt><dd>{e(str(p['jahr'] or 'folgt'))}</dd></div>
  </dl>
</div>
<section class="p-intro wrap wrap--text">
  <p class="lead" data-reveal>{e(p['text_entwurf'])}</p>
</section>
{'<section class="wrap" style="padding-bottom:calc(var(--section) * 0.5)"><div class="gallery">' + ''.join(gal) + '</div></section>' if len(imgs) > 1 else ''}
<section class="more" aria-label="Weitere Projekte">
  <div class="wrap">
    <div class="more__head">
      <div><span class="eyebrow" data-reveal>Weitere Projekte</span>
      <h2 class="h3" style="margin-top:.75rem" data-reveal>Mehr aus {e(SVC[main_key][1])}</h2></div>
      <a class="link-arrow" href="projekte.html?leistung={main_key}" data-reveal>Alle anzeigen {ICON_ARROW}</a>
    </div>
    <div class="more__row">{more_cards}</div>
  </div>
</section>
<a class="next" href="projekt-{nxt['slug']}.html">
  {media(nxt['cover'], '100vw', '')}
  <span class="next__text"><span class="eyebrow eyebrow--plain">Nächstes Projekt</span><span class="h1">{e(nxt['titel'])}</span><span class="eyebrow eyebrow--gold eyebrow--plain">{e(nxt['kunde'])}</span></span>
</a>
<div class="wrap" style="padding-block:var(--stack-l);text-align:center"><a class="link-arrow" href="projekte.html">Alle Projekte {ICON_ARROW}</a></div>

<div class="lb" role="dialog" aria-modal="true" aria-label="Bildansicht">
  <div class="lb__bg"></div>
  <img class="lb__img" alt="" decoding="async">
  <button class="lb__btn lb__close" type="button" aria-label="Schließen"><svg viewBox="0 0 16 16" fill="none"><path d="m3 3 10 10M13 3 3 13" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button>
  <button class="lb__btn lb__prev" type="button" aria-label="Vorheriges Bild"><svg viewBox="0 0 16 16" fill="none"><path d="M10 3 5 8l5 5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
  <button class="lb__btn lb__next" type="button" aria-label="Nächstes Bild"><svg viewBox="0 0 16 16" fill="none"><path d="m6 3 5 5-5 5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
  <span class="lb__count"></span>
</div>
'''
    page(f"projekt-{p['slug']}.html", f"{p['kunde']} – {p['titel']} | ART AND MEDIA", p['text_entwurf'], body, 'projekte', og_img=full_src(hero), preload=hero)


def build_leistung(svc):
    key, label, short, href, md, (pslug, pidx) = svc
    info = INFO[key]
    text = (read_md(md) if md else []) + info['intro']
    rel = BY_SLUG[pslug]['bilder'][pidx]
    projs = [p for p in PROJECTS if key in p['leistung_keys']]
    cards = '\n'.join(card(p, delay=(i % 3) * 90) for i, p in enumerate(projs))
    first, rest = text[0], text[1:]
    others = ''.join(f'<a href="{s[3]}"><span>{i:02d}</span><strong>{e(s[1])}</strong></a>'
                     for i, s in enumerate(SERVICES, 1) if s[0] != key)
    body = f'''
<section class="p-hero p-hero--service">
  {media(rel, '100vw', label, eager=True)}
  <div class="p-hero__text wrap">
    <span class="eyebrow eyebrow--gold">Leistung {SERVICES.index(svc)+1:02d}</span>
    <h1 class="display" data-split>{lines(e(label))}</h1>
    <p class="lead p-hero__lead" data-reveal style="--d:300">{e(info['teaser'])}</p>
  </div>
</section>
<section class="section wrap">
  <div class="l-text">
    <p class="eyebrow eyebrow--gold" data-reveal>{e(short)}</p>
    <div>
      <p class="lead" data-reveal>{e(first)}</p>
      {''.join(f'<p class="prose" style="margin-top:var(--stack-m)" data-reveal>{e(t)}</p>' for t in rest)}
      <h2 class="eyebrow eyebrow--plain" style="margin-top:var(--stack-l)" data-reveal>Das liefern wir</h2>
      <ul class="deliver">{''.join(f'<li data-reveal style="--d:{(i % 2) * 70}">{e(x)}</li>' for i, x in enumerate(info['liefern']))}</ul>
      <div style="margin-top:var(--stack-l);display:flex;gap:.75rem;flex-wrap:wrap" data-reveal>
        <a class="btn btn--gold" href="kontakt.html#anfrage">Projekt anfragen</a>
        <a class="btn btn--ghost" href="projekte.html?leistung={key}">Alle Projekte dieser Leistung</a>
      </div>
    </div>
  </div>
</section>
<section style="padding-bottom:var(--section)">
  <div class="wrap section-head"><div class="section-head__text">
    <span class="eyebrow" data-reveal>Projekte</span>
    <h2 class="h2" data-split>{lines(e(short) + ' in der Praxis.')}</h2>
  </div></div>
  <div class="grid">
{cards}
  </div>
</section>
<section class="section--tight wrap">
  <span class="eyebrow" data-reveal style="margin-bottom:var(--stack-m)">Weitere Leistungen</span>
  <nav class="l-nav" data-reveal aria-label="Weitere Leistungen">{others}</nav>
</section>
{cta()}
'''
    page(href, f'{label} – ART AND MEDIA', ' '.join(text)[:155], body, 'leistungen', og_img=full_src(rel), preload=rel)


def build_kontakt():
    text = read_md('07-kontakt.md')
    intro = text[1]
    hq, br = site['standorte']
    topics = ''.join(f'<input type="checkbox" id="t-{s[0]}" name="thema" value="{e(s[1])}"><label for="t-{s[0]}">{e(s[1])}</label>' for s in SERVICES)
    maps = lambda a: 'https://www.google.com/maps/search/?api=1&query=' + re.sub(r'\s+', '+', f"{a['strasse']}, {a['plz']} {a['ort']}")
    body = f'''
<section class="page-head wrap">
  <span class="eyebrow" data-reveal>Kontakt</span>
  <h1 class="display" data-split>{lines('Ihr Kontakt', 'zu uns.')}</h1>
</section>
<section class="wrap" style="padding-bottom:var(--section)">
  <div class="contact">
    <div class="contact__info">
      <p class="lead muted" data-reveal>{e(intro)}</p>
      <div class="contact__block" data-reveal><h3>Direkt</h3>
        <a class="contact__big" href="tel:+491716103816">+49 171 6103816</a>
        <a class="contact__big" href="mailto:{site['email']}">{site['email']}</a></div>
      <div class="contact__block" data-reveal><h3>Hauptsitz</h3><span>ART AND MEDIA</span><span>{hq['strasse']}</span><span>{hq['plz']} {hq['ort']}, Germany</span>
        <a class="link-arrow" style="margin-top:.5rem" href="{maps(hq)}" target="_blank" rel="noopener">Route planen {ICON_EXT}</a></div>
      <div class="contact__block" data-reveal><h3>Niederlassung</h3><span>ART AND MEDIA</span><span>{br['strasse']}</span><span>{br['plz']} {br['ort']}, Germany</span>
        <a class="link-arrow" style="margin-top:.5rem" href="{maps(br)}" target="_blank" rel="noopener">Route planen {ICON_EXT}</a></div>
      <div class="contact__block" data-reveal><h3>Bürozeiten</h3><div class="hours"><span>Mo – Fr</span><span>9:00 – 17:00 Uhr</span><span>Sa – So</span><span>Geschlossen</span></div></div>
    </div>
    <form class="form" id="anfrage" novalidate data-reveal style="--d:150">
      <h2 class="h3">Kontaktieren Sie uns bitte</h2>
      <div class="form__row">
        <div class="field"><input id="f-name" name="name" type="text" autocomplete="name" placeholder=" " required><label for="f-name">Name*</label><span class="field__err">Bitte geben Sie Ihren Namen an.</span></div>
        <div class="field"><input id="f-tel" name="telefon" type="tel" autocomplete="tel" placeholder=" "><label for="f-tel">Telefon</label></div>
      </div>
      <div class="field"><input id="f-mail" name="email" type="email" autocomplete="email" placeholder=" " required><label for="f-mail">E-Mail*</label><span class="field__err">Bitte geben Sie eine gültige E-Mail-Adresse an.</span></div>
      <fieldset><legend>Sie sind (optional)</legend><div class="topics">{''.join(f'<input type="radio" id="r-{i}" name="absender" value="{x}"><label for="r-{i}">{x}</label>' for i, x in enumerate(['Agentur', 'Inhouse-Marketing', 'Unternehmen']))}</div></fieldset>
      <fieldset><legend>Worum geht es? (optional)</legend><div class="topics">{topics}</div></fieldset>
      <div class="field"><textarea id="f-msg" name="nachricht" placeholder=" " required></textarea><label for="f-msg">Nachricht*</label><span class="field__err">Bitte schreiben Sie uns kurz, worum es geht.</span></div>
      <label class="check"><input type="checkbox" name="datenschutz"><span>Ich habe die <a href="datenschutz.html">Datenschutzerklärung</a> gelesen und bin mit der Verarbeitung meiner Angaben zur Beantwortung der Anfrage einverstanden.*</span></label>
      <button class="btn btn--gold" type="submit">Anfrage senden</button>
      <p class="form__note">* Pflichtfelder · Prototyp: Das Formular sendet noch nicht.</p>
      <div class="form__success" role="status">
        <svg viewBox="0 0 64 64" fill="none" aria-hidden="true"><circle cx="32" cy="32" r="30" stroke="currentColor" stroke-width="2"/><path d="m20 33 8 8 16-17" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <h2 class="h3">Vielen Dank!</h2><p class="muted">Wir setzen uns zeitnah mit Ihnen in Verbindung.</p>
      </div>
    </form>
  </div>
</section>
'''
    page('kontakt.html', 'Kontakt – ART AND MEDIA', 'Kontakt zu ART AND MEDIA in Gärtringen und Schönaich: Telefon +49 171 6103816, mail@artand.media.', body, 'kontakt')


def legal_html(lines_):
    out, para = [], []
    url = re.compile(r'(https?://[^\s]+)')

    def flush():
        if para:
            sep = '<br>' if all(len(x) < 60 for x in para) else ' '
            txt = sep.join(e(x) for x in para)
            out.append('<p>' + url.sub(lambda m: f'<a href="{m.group(1).rstrip(".")}" rel="noopener">{m.group(1)}</a>', txt) + '</p>')
            para.clear()
    for l in lines_:
        is_head = (len(l) < 70 and not l.endswith(('.', ',', ';')) and not l.startswith(('T ', 'M ', 'Ust', 'ART AND', 'Tilo', 'Seestr', '71', 'Nelly', 'Finanzamt', 'mail@', 'http'))) or l.endswith(':')
        if is_head and len(l) < 90:
            flush()
            out.append(f'<h3>{e(l.rstrip(":"))}</h3>')
        else:
            para.append(l)
            if l.endswith(('.', ':')) or len(l) > 90:
                flush()
    flush()
    return '\n'.join(out)


def build_legal():
    imp = read_md('08-impressum.md')[1:]  # erste Zeile "Impressum" ist der Seitentitel
    ds = read_md('09-datenschutz.md')
    ds = ds[:ds.index('Kontakt')] if 'Kontakt' in ds else ds
    note = '<p class="note">Hinweis Prototyp: Texte 1:1 von der bisherigen Website übernommen. Vor dem Livegang rechtlich aktualisieren (u. a. DDG statt TMG, aktuelle Dienste).</p>'
    for fn, title, ls in [('impressum.html', 'Impressum', imp), ('datenschutz.html', 'Datenschutz', ds)]:
        body = f'''
<section class="page-head wrap wrap--text"><span class="eyebrow" data-reveal>Rechtliches</span><h1 class="h1" data-split>{lines(title)}</h1></section>
<section class="legal section"><div class="wrap wrap--text"><div class="prose">{note}{legal_html(ls)}</div></div></section>
'''
        page(fn, f'{title} – ART AND MEDIA', f'{title} von ART AND MEDIA.', body)


def build_sortierung():
    badge = {'hoch': ('#30d158', 'sicher'), 'mittel': ('#ffd60a', 'wahrscheinlich'), 'niedrig': ('#ff9f0a', 'unsicher')}
    blocks = []
    for i, p in enumerate(PROJECTS, 1):
        col, lab = badge[p['zuordnung_sicherheit']]
        thumbs = ''.join(f'<a href="{full_src(r)}" target="_blank" class="media" style="--c:{manifest[r]["color"]};aspect-ratio:1;border-radius:8px">{img_tag(r, "160px", r)}</a>' for r in p['bilder'])
        leist = ' · '.join(SVC[k][1] for k in p['leistung_keys'])
        blocks.append(f'''<article class="sort" data-reveal>
  <header><span class="svc__num">{i:02d}</span><div><h2 class="h3">{e(p['kunde'])} – {e(p['titel'])}</h2>
  <p class="muted" style="font-size:.9375rem;margin-top:.35rem">{e(leist)} · {len(p['bilder'])} Bilder · <a href="projekt-{p['slug']}.html" style="color:var(--gold)">Projektseite ansehen</a></p></div>
  <span class="pill" style="--pc:{col}">Zuordnung {lab}</span></header>
  <div class="thumbs">{thumbs}</div>
  <p class="muted" style="font-size:.9375rem">Bitte prüfen: Kundenname korrekt und freigegeben? Projekttitel, Ort, Jahr, 1–3 Sätze Text. Gehören alle Bilder dazu?</p>
</article>''')
    stock = data.get('vermutlich_stockfotos', [])
    st_thumbs = ''.join(f'<a href="{full_src(r)}" target="_blank" class="media" style="--c:{manifest[r]["color"]};aspect-ratio:1;border-radius:8px">{img_tag(r, "160px", r)}</a>' for r in stock)
    body = f'''
<style>
.sort{{display:grid;gap:1.25rem;padding-block:2.5rem;border-top:1px solid var(--line)}}
.sort header{{display:grid;grid-template-columns:auto 1fr auto;gap:1.25rem;align-items:start}}
.thumbs{{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:.5rem}}
.thumbs a{{transition:transform .5s var(--ease)}} .thumbs a:hover{{transform:scale(1.04)}}
.pill{{font-size:.75rem;font-weight:600;padding:.35rem .7rem;border-radius:999px;color:var(--pc);box-shadow:inset 0 0 0 1px var(--pc);white-space:nowrap}}
@media (max-width:639px){{.sort header{{grid-template-columns:auto 1fr}} .pill{{grid-column:2;justify-self:start}}}}
</style>
<section class="page-head wrap"><span class="eyebrow" data-reveal>Arbeitsstand</span>
  <h1 class="h1" data-split>{lines('Bildsortierung', 'zur Prüfung.')}</h1>
  <p class="lead" data-reveal>{len(PROJECTS)} Projektgruppen aus {sum(len(p['bilder']) for p in PROJECTS)} Bildern. Kundennamen sind aus sichtbaren Logos abgeleitet – bitte bestätigen oder korrigieren.</p>
</section>
<section class="wrap" style="padding-bottom:var(--section)">
{''.join(blocks)}
<article class="sort"><header><span class="svc__num">!</span><div><h2 class="h3">Vermutlich Stock- oder Musterfotos</h2>
<p class="muted" style="font-size:.9375rem;margin-top:.35rem">Im Prototyp nicht verwendet. Falls doch eigene Arbeiten: bitte Bescheid geben.</p></div></header>
<div class="thumbs">{st_thumbs}</div></article>
</section>'''
    page('sortierung.html', 'Bildsortierung – ART AND MEDIA Prototyp', 'Arbeitsstand der Bildsortierung.', body)


def build_404():
    body = f'''
<section class="page-head wrap" style="min-height:70vh;display:grid;align-content:center">
  <span class="eyebrow" data-reveal>Fehler 404</span>
  <h1 class="display" data-split>{lines('Diese Seite', 'gibt es nicht.')}</h1>
  <p class="lead" data-reveal style="--d:200">Vielleicht wurde sie verschoben. Hier geht es weiter:</p>
  <div class="cta__actions" style="justify-content:start;margin-top:var(--stack-m)" data-reveal>
    <a class="btn btn--gold" href="/index.html">Zur Startseite</a><a class="btn btn--ghost" href="/projekte.html">Projekte ansehen</a>
  </div>
</section>'''
    page('404.html', 'Seite nicht gefunden – ART AND MEDIA', 'Diese Seite gibt es nicht.', body)
    # 404 kann unter beliebigen Pfaden ausgeliefert werden → absolute Pfade
    f = os.path.join(SITE, '404.html')
    doc = open(f, encoding='utf-8').read()
    doc = re.sub(r'(href|src)="(?!https?:|mailto:|tel:|/|#)', r'\1="/', doc)
    open(f, 'w', encoding='utf-8').write(doc)


if __name__ == '__main__':
    print('Baue site/ …')
    build_index()
    build_projekte()
    build_agenturen()
    for i, p in enumerate(PROJECTS):
        build_project(i, p)
    for s in SERVICES:
        build_leistung(s)
    build_kontakt()
    build_legal()
    build_sortierung()
    build_404()
    print('fertig.')
