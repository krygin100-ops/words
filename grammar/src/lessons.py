"""Topic cards: one screen that explains the topic. lessons_*.txt -> dict for JSON + PNG in img/topics."""
import glob, os, re
import cairosvg
from PIL import ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
L, D, F = '#7FE3BF', '#5FAF94', '#1E3F35'
W, H = 896, 672
FONTS = {}


def width(s, z, b=0):
    f = FONTS.setdefault(b, ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if b else ""}.ttf', 200))
    return f.getlength(s) * z / 200


def plain(s):
    return re.sub(r'_([^_]+)_|\[([^\]]+)\]', lambda m: m[1] or m[2], s)


def load():
    out = {}
    for fn in sorted(glob.glob(os.path.join(HERE, 'lessons_*.txt'))):
        for l in open(fn, encoding='utf-8'):
            l = l.rstrip()
            if not l or l.startswith('//'): continue
            if l[0] == '@':
                t, form = l[1:].split(' = ', 1); cur = out[t] = dict(form=form, idea='', rows=[], trap=None)
            elif l[0] == '~': cur['idea'] = l[2:]
            elif l[0] == '!':
                text, _, ex = l[2:].partition(' | '); en, _, ru = ex.partition(' ~ ')
                cur['trap'] = dict(text=plain(text), text_marked=text, en=plain(en) or None, marked=en or None, ru=ru or None)
            else:
                for r in l.split('; '):
                    k, lab = r.split(':', 1); cur['rows'].append((k[0], int(k[1:] or 0), lab.strip()))
    return out


def pick(card, n):
    """Example for a row: the given one or the shortest clean one; comparisons are cut to one half."""
    ex = card['examples']
    good = [e for e in ex if not re.search(r'[✗→=/]', e['en'])] or [e for e in ex if '✗' not in e['en']]
    e = ex[n - 1] if n else min(good, key=lambda e: len(e['en']))
    en, ru = e['marked'], e['ru']
    for sep, i in ((' → ', -1), (' = ', 0), (' / ', 0)):
        if sep in en:
            en = en.split(sep)[i]
            if sep in ru: ru = ru.split(sep)[i]
    en = re.sub(r'\s*\([^()]*[а-яё/][^()]*\)', '', en, flags=re.I).strip()
    if len(ru) > 58: ru = re.sub(r'\s*\([^()]*\)', '', ru)
    return dict(en=plain(en), marked=en, ru=ru)


def resolve(tid, raw, title, cards):
    by = {c['letter'].lower(): c for c in cards}; rows = []
    for k, n, lab in raw['rows']:
        assert k in by and n <= len(by[k]['examples']), f'{tid} {k}{n}'
        rows.append(dict(label=lab, card=by[k]['id'], **pick(by[k], n)))
    return dict(id=tid, kind='topic', title=title, form=raw['form'], idea=raw['idea'], rows=rows, trap=raw['trap'])


class Pic:
    def __init__(s): s.o = []

    def t(s, x, y, v, z, c=L, b=0):
        v = v.replace('&', '&amp;').replace('<', '&lt;').replace(' ', '&#160;')
        s.o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="DejaVu Sans" font-size="{z}" fill="{c}" font-weight="{"bold" if b else "normal"}">{v}</text>')

    def rich(s, x, y, v, z, b, c, maxw, lh, draw=True):
        """Text with accents, wrapped by words. Returns the number of lines."""
        x0, lines = x, 1
        for p in re.findall(r'_[^_]+_|\[[^\]]+\]|[^_\[]+', v):
            k = p[0] if p[0] in '_[' else ''
            bits = [plain(p)] if k == '[' else re.findall(r'\S+\s*|\s+', plain(p))
            for q in bits:
                w = width(q, z, b or bool(k)); vis = width(q.rstrip(), z, b or bool(k))
                if x + vis > x0 + maxw and x > x0 and re.search(r'\w', q): x = x0; lines += 1; y += lh; q = q.lstrip()
                if draw:
                    if k == '[':
                        s.o.append(f'<rect x="{x + 1:.1f}" y="{y - z * .88:.1f}" width="{w + z * .5:.1f}" height="{z * 1.22:.1f}" rx="{z * .26:.1f}" fill="{L}"/>')
                        s.t(x + z * .29, y, q, z, '#000', 1)
                    else:
                        s.t(x, y, q, z, c, b or bool(k))
                        if k == '_': s.o.append(f'<rect x="{x:.1f}" y="{y + z * .2:.1f}" width="{w:.1f}" height="{max(2, z * .11):.1f}" fill="{L}"/>')
                x += w + (z * .58 if k == '[' else 0)
        return lines


def fit(v, z, b, maxw, lo):
    while z > lo and width(plain(v), z, b) + v.count('[') * z * .58 > maxw: z -= .5
    return z


def render(les, path):
    p = Pic(); warn = []
    z = fit(les['title'], 33, 1, 806, 24); p.t(45, 62, les['title'], z, L, 1)
    z = fit(les['form'], 25, 0, 806, 18); p.t(45, 104, les['form'], z)
    n = p.rich(45, 140, les['idea'], 24, 0, D, 806, 30); y = 140 + (n - 1) * 30 + 52
    tr = les['trap']; top = H - 30
    if tr:
        tl = p.rich(58, 0, tr['text_marked'], 23, 0, L, 780, 32, False); h = 26 + tl * 32 + (42 if tr['en'] else 4); top -= h
        p.o.append(f'<rect x="34" y="{top}" width="828" height="{h}" rx="20" fill="{F}"/>')
        p.rich(58, top + 36, tr['text_marked'], 23, 0, L, 780, 32)
        if tr['en']:
            zz = fit(tr['marked'] + '   ' + tr['ru'], 26, 1, 770, 18); yy = top + 36 + tl * 32 + 6
            p.rich(58, yy, tr['marked'], zz, 1, L, 790, 32)
            x = 58 + width(tr['en'], zz, 1) + tr['marked'].count('[') * zz * .58 + 24; p.t(x, yy, tr['ru'], fit(tr['ru'], 22, 0, 846 - x, 14))
        if tl > 2: warn.append('trap long')
    k = len(les['rows']); step = min(86, (top - 12 - y + 27) / k)
    if step < 62: warn.append(f'tight {step:.0f}')
    big = 27 if step > 74 else 25; gap = 34 if step > 74 else 29
    for r in les['rows']:
        p.t(45, y, r['label'], fit(r['label'], 23, 0, 178, 16), D)
        ze = fit(r['marked'], big, 1, 610, 18); p.rich(235, y, r['marked'], ze, 1, L, 640, 30)
        zr = fit(r['ru'], 22 if big == 27 else 21, 0, 625, 16); p.t(235, y + gap, r['ru'], zr, D)
        if ze <= 18.5 or zr <= 16.5: warn.append('row long: ' + r['en'])
        y += step
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#000"/>{"".join(p.o)}</svg>'
    cairosvg.svg2png(svg.encode(), write_to=path, output_width=W)
    return warn
