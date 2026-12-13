"""Timeline pictures for tense cards: mint lines on black, 400x200 coords -> 800x400 PNG.

Spec is a ';'-separated list of commands. x is a position on the axis from -1 (past) to 1 (future),
0 is the moment of speaking ("сейчас").
  seg a b [label]    solid bar: the action in progress / the period it covers
  soft a b [label]   dim bar: a temporary or surrounding period
  dot x [label]      filled point: a finished single action
  dots a b n         n small points: repeated actions / habits
  ring x [label]     hollow point: planned, possible, not real
  cross x [label]    X: did not happen
  bolt x [label]     lightning: decision taken at that moment
  arrow a b [label]  curved arrow above the axis from a to b (connection, result, plan)
  brace a b label    bracket above the axis: duration ("2 часа", "since 2015")
  tick x label       tick with a label under the axis (a time reference)
  nonow              do not draw the "сейчас" line
  hnow label         label for the now line instead of "сейчас"
  mode scale         certainty scale instead of time: ends are "точно нет" / "точно да", no now line
"""
import cairosvg

LINE, FILL, BG, DIM = '#7FE3BF', '#1E3F35', '#000000', '#3E7A66'
W, H, AX, X0, X1 = 400, 200, 118, 28, 372
FONT = "DejaVu Sans, sans-serif"


def px(x):
    return X0 + (float(x) + 1) / 2 * (X1 - X0)


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def text(x, y, s, size=13, anchor='middle', color=LINE, weight='normal'):
    base = (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" ')
    return (base + f'fill="{BG}" stroke="{BG}" stroke-width="6" stroke-linejoin="round">{esc(s)}</text>'
            + base + f'fill="{color}" stroke="none">{esc(s)}</text>')


def build(spec):
    cmds = [c.strip() for c in spec.split(';') if c.strip()]
    body, top, under, bars = [], [], [], []
    show_now, now_label = True, 'сейчас'
    for c in cmds:
        if c == 'nonow':
            show_now = False
        elif c.startswith('hnow '):
            now_label = c[5:]
    scale = 'mode scale' in cmds
    if scale:
        show_now = False
    # axis
    body.append(f'<line x1="{X0-10}" y1="{AX}" x2="{X1+6}" y2="{AX}" stroke="{DIM}" stroke-width="3"/>')
    body.append(f'<path d="M{X1+6} {AX-7} L{X1+16} {AX} L{X1+6} {AX+7} Z" fill="{DIM}" stroke="none"/>')
    body.append(text(X0 - 4, H - 10, 'точно нет' if scale else 'прошлое', 11, 'start', DIM))
    body.append(text(X1 + 8, H - 10, 'точно да' if scale else 'будущее', 11, 'end', DIM))
    if scale:
        body.append(text(W / 2, 24, 'насколько уверен', 13, weight='bold'))
    if show_now:
        body.append(f'<line x1="{px(0):.1f}" y1="34" x2="{px(0):.1f}" y2="{AX+18}" stroke="{LINE}" '
                    f'stroke-width="2" stroke-dasharray="5 5"/>')
        body.append(text(px(0), 24, now_label, 13, weight='bold'))
    body.append('{BARS}')
    for c in cmds:
        p = c.split(None, 3)
        k, a = p[0], p[1:]
        if k in ('nonow', 'hnow', 'mode'):
            continue
        if k in ('seg', 'soft'):
            x1, x2 = px(a[0]), px(a[1])
            col = LINE if k == 'seg' else FILL
            hgt = 16 if k == 'seg' else 26
            bars.append(f'<rect x="{x1:.1f}" y="{AX-hgt/2}" width="{x2-x1:.1f}" height="{hgt}" rx="5" '
                           f'fill="{col}" stroke="none"/>')
            if len(a) > 2 and k == 'soft':
                top.append((x1 + 4, AX - hgt / 2 - 6, a[2], 'start'))
            elif len(a) > 2:
                top.append(((x1 + x2) / 2, AX - 16, a[2]))
        elif k in ('dot', 'ring', 'cross', 'bolt'):
            x = px(a[0])
            if k == 'dot':
                body.append(f'<circle cx="{x:.1f}" cy="{AX}" r="10" fill="{LINE}" stroke="{BG}" stroke-width="3.5"/>')
            elif k == 'ring':
                body.append(f'<circle cx="{x:.1f}" cy="{AX}" r="9" fill="{BG}" stroke="{LINE}" stroke-width="3" '
                            f'stroke-dasharray="4 3"/>')
            elif k == 'cross':
                body.append(f'<path d="M{x-9} {AX-9} L{x+9} {AX+9} M{x+9} {AX-9} L{x-9} {AX+9}" '
                            f'stroke="{LINE}" stroke-width="4" stroke-linecap="round"/>')
            else:
                body.append(f'<path d="M{x+4} {AX-30} L{x-6} {AX-6} L{x+2} {AX-6} L{x-4} {AX+14} L{x+10} {AX-12} '
                            f'L{x+2} {AX-12} L{x+8} {AX-30} Z" fill="{LINE}" stroke="none"/>')
            if len(a) > 1:
                under.append((x, a[1] if len(a) == 2 else a[1] + ' ' + a[2]))
        elif k == 'dots':
            x1, x2, n = px(a[0]), px(a[1]), int(a[2])
            for i in range(n):
                x = x1 + (x2 - x1) * i / max(n - 1, 1)
                body.append(f'<circle cx="{x:.1f}" cy="{AX}" r="5.5" fill="{LINE}" stroke="none"/>')
        elif k == 'arrow':
            x1, x2 = px(a[0]), px(a[1])
            mid, hgt = (x1 + x2) / 2, AX - 30 - min(abs(x2 - x1) / 6, 22)
            d = 1 if x2 > x1 else -1
            body.append(f'<path d="M{x1:.1f} {AX-12} Q{mid:.1f} {hgt-14:.1f} {x2-d*3:.1f} {AX-14}" fill="none" '
                        f'stroke="{LINE}" stroke-width="2.5" stroke-linecap="round"/>')
            body.append(f'<path d="M{x2-d*12:.1f} {AX-22} L{x2:.1f} {AX-12} L{x2-d*14:.1f} {AX-10}" fill="none" '
                        f'stroke="{LINE}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
            if len(a) > 2:
                top.append((mid, hgt - 18, a[2]))
        elif k == 'brace':
            x1, x2 = px(a[0]), px(a[1])
            y = AX - 26
            body.append(f'<path d="M{x1:.1f} {y+8} L{x1:.1f} {y} L{x2:.1f} {y} L{x2:.1f} {y+8}" fill="none" '
                        f'stroke="{LINE}" stroke-width="2"/>')
            top.append(((x1 + x2) / 2, y - 8, ' '.join(a[2:])))
        elif k == 'tick':
            x = px(a[0])
            body.append(f'<line x1="{x:.1f}" y1="{AX-17}" x2="{x:.1f}" y2="{AX+17}" stroke="{BG}" stroke-width="8"/>'
                        f'<line x1="{x:.1f}" y1="{AX-15}" x2="{x:.1f}" y2="{AX+15}" stroke="{LINE}" stroke-width="3"/>')
            under.append((x, ' '.join(a[1:])))
    for t in top:
        body.append(text(t[0], t[1], t[2], 13, t[3] if len(t) > 3 else 'middle'))
    used = []
    for x, s in under:
        y = AX + 32
        w = len(s) * 7.2
        while any(abs(x - ux) < (w + uw) / 2 + 6 and uy == y for ux, uy, uw in used):
            y += 16
        used.append((x, y, w))
        body.append(text(x, y, s, 12))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W*2}" height="{H*2}">'
            f'<rect width="{W}" height="{H}" fill="{BG}"/>' + ''.join(body).replace('{BARS}', ''.join(bars)) + '</svg>')


def render(spec, png_path):
    cairosvg.svg2png(bytestring=build(spec).encode(), write_to=png_path)


if __name__ == '__main__':
    import sys
    render(sys.argv[1], sys.argv[2])
