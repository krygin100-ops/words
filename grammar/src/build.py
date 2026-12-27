"""Build the grammar section: card sources (src/cards/*.txt) -> JSON per topic, images, index, CSV.

Card source format (one block per card):
  @gu1                       start of a unit (gu = blue book, adv = green book)
  #a | Title | B1            card letter, title, level
  = am / is / are + V-ing    form (optional, may repeat)
  - rule text                rule (may repeat; lines are joined)
  > English ~ Русский        example (2-4)
  ! note                     common mistake / contrast (optional, may repeat)
  tl: spec                   timeline picture (optional, see timeline.py)
"""
import csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from structure import SECTIONS, GU, ADV
import timeline
import icons
import lessons

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BASE = 'https://krygin100-ops.github.io/words/grammar/'


def parse(path):
    units, cur, card = {}, None, None
    for n, raw in enumerate(open(path, encoding='utf-8'), 1):
        line = raw.rstrip('\n').strip()
        if not line or line.startswith('//'):
            continue
        where = f'{os.path.basename(path)}:{n}'
        if line.startswith('@'):
            m = re.fullmatch(r'@(gu|adv)(\d+)', line)
            assert m, where
            cur = (m.group(1), int(m.group(2)))
            units.setdefault(cur, [])
            card = None
        elif line.startswith('#'):
            p = [x.strip() for x in line[1:].split('|')]
            assert len(p) == 3 and cur, where
            card = dict(n=p[0].upper(), title=p[1], level=p[2], form=[], rule=[], examples=[], note=[], tl=None)
            units[cur].append(card)
        else:
            assert card is not None, where
            k, v = line[:1], line[1:].strip()
            if line.startswith('tl:'):
                card['tl'] = line[3:].strip()
            elif k == '=':
                card['form'].append(v)
            elif k == '-':
                card['rule'].append(v)
            elif k == '>':
                assert ' ~ ' in v, where
                en, ru = [x.strip() for x in v.split(' ~ ', 1)]
                card['examples'].append(dict(en=en, ru=ru))
            elif k == '!':
                card['note'].append(v)
            else:
                raise AssertionError(f'bad line {where}: {line}')
    for u, cards in units.items():
        for c in cards:
            assert c['rule'] and 2 <= len(c['examples']) <= 4, f'{u} {c["n"]}'
        letters = [c['n'] for c in cards]
        assert len(letters) == len(set(letters)), u
    return units


def load_images(path):
    """images.txt -> {card id: memory image}. One icon stands for one idea and is shared by many cards."""
    out = {}
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('//'):
            continue
        cid, icon, text, anchor = [x.strip() for x in line.split(' | ')]
        en, ru = [x.strip() for x in anchor.split(' ~ ')]
        assert cid not in out and icon in icons.ICONS, f'images.txt:{n}'
        out[cid] = dict(icon=BASE + f'icons/{icon}.png', name=icons.ICONS[icon][0], idea=icons.ICONS[icon][1],
                        text=text, anchor=dict(en=en, ru=ru))
    return out


def prompts(examples):
    """Front of the card: say the Russian phrase in English. Skips examples that compare forms or show errors."""
    out = []
    for e in examples:
        if re.search(r'[✗/=→]', e['en'] + e['ru']) or e['ru'].startswith('То же'):
            continue
        hints = re.findall(r'\(([^()]*[а-яё][^()]*)\)', e['en'], re.I)
        en = re.sub(r'\s*\([^()]*[а-яё][^()]*\)', '', e['en'], flags=re.I).strip()
        hints = [h for h in hints if not re.search(r'[a-z]', h, re.I) and h.lower() not in e['ru'].lower()]
        ru = re.sub(r'\s*\([^()]*[a-z][^()]*\)', '', e['ru'], flags=re.I)  # no answers on the front
        out.append(dict(ru=ru + (f' ({"; ".join(hints)})' if hints else ''), en=en))
    return out


def load_prompts(path):
    out = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('//'):
            cid, rest = line.split(' | ')
            ru, en = rest.split(' ~ ')
            out[cid] = [dict(ru=ru.strip(), en=en.strip())]
    return out


def load_repeats(path):
    """repeats.txt -> {card id: id of the card that already teaches the same rule}"""
    out = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('//'):
            cid, base = [x.strip() for x in line.split('=')]
            assert cid not in out, cid
            out[cid] = base
    assert not set(out) & set(out.values()), 'chain in repeats.txt'
    return out


def load_accents():
    """{card id: {example: the same example with accents}}. accents_manual.txt overrides accents.txt"""
    out = {}
    for fn in ('accents.txt', 'accents_manual.txt'):
        for line in open(os.path.join(ROOT, 'src', fn), encoding='utf-8'):
            if ' | ' in line and not line.startswith('//'):
                cid, m = line.rstrip('\n').split(' | ', 1)
                out.setdefault(cid, {})[lessons.plain(m)] = m
    return out


def main():
    accents = load_accents()
    lesson_src = lessons.load()
    deck, warnings = [], []
    units = {}
    repeats = load_repeats(os.path.join(ROOT, 'src', 'repeats.txt'))
    manual = load_prompts(os.path.join(ROOT, 'src', 'prompts.txt'))
    images = load_images(os.path.join(ROOT, 'src', 'images.txt'))
    used = set()
    os.makedirs(os.path.join(ROOT, 'icons'), exist_ok=True)
    for key in icons.ICONS:
        icons.render(key, os.path.join(ROOT, 'icons', key + '.png'))
    srcdir = os.path.join(ROOT, 'src', 'cards')
    for fn in sorted(os.listdir(srcdir)):
        if fn.endswith('.txt'):
            for k, v in parse(os.path.join(srcdir, fn)).items():
                units.setdefault(k, []).extend(v)
    for k, v in units.items():
        letters = [c['n'] for c in v]
        assert len(letters) == len(set(letters)), (k, letters)
        v.sort(key=lambda c: c['n'])
    os.makedirs(os.path.join(ROOT, 'img', 'topics'), exist_ok=True)
    index, rows, total = [], [], 0
    for sid, folder, ru, en, gu, adv in SECTIONS:
        os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
        topics = []
        for book, nums, names in (('gu', gu, GU), ('adv', adv, ADV)):
            for u in nums:
                slug, title, label = names.get(u, (f'adv_{u:03d}', f'Углубление (Advanced, урок {u})', ''))
                tid = f'{book}{u:03d}'
                rel = f'{folder}/{tid}_{slug.replace(book + "_", "", 1) if book == "adv" else slug}.json'
                cards = []
                for c in units.get((book, u), []):
                    cid = f'{tid}{c["n"].lower()}'
                    for e in c['examples']:
                        e['marked'] = accents.get(cid, {}).get(e['en'], e['en'])
                    img = None
                    if c['tl']:
                        timeline.render(c['tl'], os.path.join(ROOT, 'img', cid + '.png'))
                        img = BASE + 'img/' + cid + '.png'
                    card = dict(id=cid, kind='card', topic=tid, letter=c['n'], title=c['title'], level=c['level'],
                                form=' · '.join(c['form']) or None, rule=' '.join(c['rule']),
                                examples=c['examples'], note=' '.join(c['note']) or None, image=img,
                                prompts=manual.get(cid) or prompts(c['examples']), memory=images.get(cid),
                                repeats=repeats.get(cid))
                    assert card['prompts'], cid
                    used.add(cid)
                    cards.append(card)
                    e = c['examples'] + [dict(en='', ru='')] * 4
                    rows.append([cid, sid, tid, title, c['n'], card['title'], card['level'], card['form'] or '',
                                 card['rule']] + [v for x in e[:4] for v in (x['en'], x['ru'])] +
                                [card['note'] or '', img or ''] +
                                [card['prompts'][0][k] if card['prompts'] else '' for k in ('ru', 'en')] +
                                ([m['icon'], m['name'], m['text'], m['anchor']['en'], m['anchor']['ru']]
                                 if (m := card['memory']) else [''] * 5))
                total += len(cards)
                lesson = lessons.resolve(tid, lesson_src[tid], title, cards)
                lesson['image'] = BASE + f'img/topics/{tid}.png'
                warnings += [f'{tid}: {w}' for w in lessons.render(lesson, os.path.join(ROOT, 'img', 'topics', tid + '.png'))]
                deck.append(dict(lesson, topic=tid, section=sid, position=0))
                deck += [dict(c, section=sid, position=i) for i, c in enumerate(cards, 1)]
                topic = dict(id=tid, book=book, unit=u, title=title, en=label, section=sid,
                             file=rel, lesson=lesson, cards=cards)
                json.dump(topic, open(os.path.join(ROOT, rel), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                topics.append(dict(id=tid, book=book, unit=u, title=title, en=label, file=rel, count=len(cards),
                                   order=[tid] + [c['id'] for c in cards]))
        index.append(dict(id=sid, folder=folder, title=ru, en=en, count=sum(t['count'] for t in topics), topics=topics))
    assert not (set(repeats) | set(repeats.values())) - used, 'unknown id in repeats.txt'
    json.dump(dict(base=BASE, total=total, sections=index), open(os.path.join(ROOT, 'index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump(deck, open(os.path.join(ROOT, 'deck.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('\n'.join(warnings))
    with open(os.path.join(ROOT, 'cards.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['id', 'section', 'topic', 'topic_title', 'letter', 'title', 'level', 'form', 'rule'] +
                   [f'ex{i}_{l}' for i in range(1, 5) for l in ('en', 'ru')] + ['note', 'image', 'prompt_ru', 'prompt_en', 'icon', 'memory_name', 'memory_text',
                                                                       'anchor_en', 'anchor_ru'])
        w.writerows(rows)
    written = {t['file'] for sec in index for t in sec['topics']}
    for sid, folder, *_ in SECTIONS:
        for fn in os.listdir(os.path.join(ROOT, folder)):
            if f'{folder}/{fn}' not in written:
                os.remove(os.path.join(ROOT, folder, fn))
                print('removed', folder, fn)
    assert set(images) <= used, set(images) - used
    imgs = {fn for fn in (r[18].rsplit('/', 1)[-1] for r in rows) if fn}
    for fn in os.listdir(os.path.join(ROOT, 'img')):
        if fn == 'topics': continue
        if fn not in imgs:
            os.remove(os.path.join(ROOT, 'img', fn))
            print('removed img', fn)
    known = {(b, u) for _, _, _, _, gu, adv in SECTIONS for b, nums in (('gu', gu), ('adv', adv)) for u in nums}
    stray = set(units) - known
    assert not stray, stray
    print('cards', total, 'topics with cards', sum(1 for k in units if units[k]))


if __name__ == '__main__':
    main()
