"""Erzeugt aus den Original-PDFs (upload/logos) saubere SVGs, Favicons und das Vorschaubild.
Voraussetzung: pdftocairo/pdftoppm (poppler) und Pillow.  Aufruf: python3 tools/logos.py"""
import os, re, subprocess, tempfile, json
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UP = os.path.join(ROOT, 'upload', 'logos')
SITE = os.path.join(ROOT, 'site')
BRAND = os.path.join(SITE, 'brand')
os.makedirs(BRAND, exist_ok=True)
GOLD = '#bfb290'      # aus dem PDF: rgb(74.8%, 69.7%, 56.6%)
GREY = '#4f4c4d'      # aus dem PDF: rgb(31%, 29.7%, 30%)
DARK = '#231f20'      # Kreis im A-Zeichen


def pdf_paths(pdf):
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, 'x.svg')
        subprocess.run(['pdftocairo', '-svg', pdf, out], check=True)
        svg = open(out).read()
    paths = []
    for m in re.finditer(r'<path [^>]*?fill="rgb\(([\d.]+)%, ([\d.]+)%, ([\d.]+)%\)"[^>]*? d="([^"]+)"', svg):
        r, g, b = (float(x) for x in m.groups()[:3])
        d = re.sub(r'\s+', ' ', m.group(4)).strip()
        nums = [float(n) for n in re.findall(r'-?\d+\.?\d*', d)]
        xs, ys = nums[0::2], nums[1::2]
        paths.append({'rgb': (r, g, b), 'd': d, 'box': (min(xs), min(ys), max(xs), max(ys))})
    return paths


def fmt(v):
    return ('%.2f' % v).rstrip('0').rstrip('.')


def shorten(d):
    return re.sub(r'-?\d+\.\d+', lambda m: fmt(float(m.group())), d)


# ---- A-Zeichen ----
a = pdf_paths(os.path.join(UP, 'A.pdf'))
circle = next(p for p in a if p['rgb'][0] < 50)['d']
letter = next(p for p in a if p['rgb'][0] > 90)['d']
VB_A = '0 0 98.43 98.43'
mark_inline = (f'<svg class="logo__mark" viewBox="{VB_A}" aria-hidden="true">'
               f'<path fill="currentColor" d="{shorten(circle)}"/><path fill="var(--mark-inner, #0b0b0c)" d="{shorten(letter)}"/></svg>')
mark_orig = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VB_A}">'
             f'<path fill="{DARK}" d="{shorten(circle)}"/><path fill="#fff" d="{shorten(letter)}"/></svg>')
open(os.path.join(BRAND, 'a-zeichen.svg'), 'w').write(mark_orig)
open(os.path.join(SITE, 'favicon.svg'), 'w').write(mark_orig)

# ---- Schriftzug ----
w = pdf_paths(os.path.join(UP, 'logoaam.pdf'))
# Zeile "WERBUNG I MESSE I EVENT" liegt unterhalb der großen Buchstaben
main = [p for p in w if p['box'][1] < 100]
tag = [p for p in w if p['box'][1] >= 100]


def bbox(ps, pad=1):
    x0 = min(p['box'][0] for p in ps) - pad; y0 = min(p['box'][1] for p in ps) - pad
    x1 = max(p['box'][2] for p in ps) + pad; y1 = max(p['box'][3] for p in ps) + pad
    return x0, y0, x1 - x0, y1 - y0


def word_svg(ps, inline, cls=''):
    x, y, ww, hh = bbox(ps)
    body = ''
    for p in ps:
        gold = p['rgb'][2] > 50
        fill = ('var(--logo-gold, %s)' % GOLD if gold else 'currentColor') if inline else (GOLD if gold else GREY)
        body += f'<path fill="{fill}" d="{shorten(p["d"])}"/>'
    vb = f'{fmt(x)} {fmt(y)} {fmt(ww)} {fmt(hh)}'
    if inline:
        return f'<svg class="{cls}" viewBox="{vb}" aria-hidden="true">{body}</svg>', ww / hh
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{body}</svg>', ww / hh


word_inline, word_ratio = word_svg(main, True, 'logo__word')
word_full_inline, full_ratio = word_svg(w, True, 'footer__logo')
open(os.path.join(BRAND, 'schriftzug.svg'), 'w').write(word_svg(w, False)[0])
open(os.path.join(BRAND, 'schriftzug-ohne-claim.svg'), 'w').write(word_svg(main, False)[0])
json.dump({'mark': mark_inline, 'word': word_inline, 'word_full': word_full_inline,
           'word_ratio': word_ratio, 'full_ratio': full_ratio},
          open(os.path.join(BRAND, 'inline.json'), 'w'))

# ---- Raster: Favicon-PNG, Apple-Icon, Vorschaubild ----
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['pdftoppm', '-png', '-r', '1200', '-singlefile', os.path.join(UP, 'A.pdf'), os.path.join(t, 'a')], check=True)
    subprocess.run(['pdftoppm', '-png', '-r', '600', '-singlefile', os.path.join(UP, 'logoaam.pdf'), os.path.join(t, 'w')], check=True)
    A = Image.open(os.path.join(t, 'a.png')).convert('RGB')
    W = Image.open(os.path.join(t, 'w.png')).convert('RGB')

def trim(im):
    from PIL import ImageChops
    bg = Image.new('RGB', im.size, (255, 255, 255))
    return im.crop(ImageChops.difference(im, bg).getbbox())

A, W = trim(A), trim(W)
A.resize((32, 32), Image.LANCZOS).save(os.path.join(SITE, 'favicon-32.png'))
A.resize((32, 32), Image.LANCZOS).save(os.path.join(SITE, 'favicon.ico'), sizes=[(16, 16), (32, 32)])
icon = Image.new('RGB', (180, 180), 'white'); ia = A.resize((140, 140), Image.LANCZOS); icon.paste(ia, (20, 20))
icon.save(os.path.join(SITE, 'apple-touch-icon.png'), optimize=True)

og = Image.new('RGB', (1200, 630), 'white')
am = A.resize((230, 230), Image.LANCZOS)
wh = round(W.height * 760 / W.width); wm = W.resize((760, wh), Image.LANCZOS)
top = (630 - (230 + 56 + wh)) // 2
og.paste(am, ((1200 - 230) // 2, top)); og.paste(wm, ((1200 - 760) // 2, top + 230 + 56))
og.save(os.path.join(SITE, 'og-image.png'), optimize=True)
print('Logos erzeugt:', os.listdir(BRAND))
