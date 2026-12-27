"""Builds src/accents.txt: every example with accents. _form_ = underline, [word] = filled plate.
Needs spaCy + en_core_web_sm; build.py only reads the ready file. Corrections live in accents_manual.txt."""
import json, os, re, spacy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
nlp = spacy.load('en_core_web_sm')
UNIT = r'(?:second|minute|hour|day|night|week|weekend|month|year|morning|afternoon|evening|summer|winter|spring|autumn|time)s?'
DAY = r'(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|January|February|March|April|May|June|July|August|September|October|November|December)s?'
NUM = r'(?:a|an|one|two|three|four|five|six|ten|twenty|\d+|few|several|a few|many|the last|the next)'
TIME = rf"""\b(?:right\ now|just\ now|now|nowadays|these\ days|at\ the\ moment|today|tonight|tomorrow|yesterday|last\ night|
 (?:last|next|this|that|every|each|all)\ (?:few\ )?(?:{UNIT}|{DAY})|(?:the\ day\ before|the\ next\ day)|(?:once|twice|three\ times|four\ times|five\ times)(?:\ an?\ {UNIT})?|
 how\ often|how\ long|how\ many\ times|{NUM}\ (?:{NUM}\ )?{UNIT}\ ago|an\ hour\ ago|ages\ ago|ago|ever|never|just|already|yet|so\ far|recently|lately|always|usually|often|sometimes|rarely|
 for\ (?:ages|years|hours|days|weeks|months|{NUM}\ (?:{NUM}\ )?{UNIT})|since(?:\ (?:{DAY}|\d{{4}}|then|school|breakfast|morning|last\ {UNIT}))?|(?:in|on)\ (?:the\ )?(?:{DAY}|\d{{4}})|on\ the\ \d+th|
 in\ {NUM}\ (?:{NUM}\ )?{UNIT}|by\ the\ time|by\ (?:{DAY}|six|five|now|then|tomorrow|next\ year)|at\ (?:midnight|noon|\d[\d:]*(?:\ [ap]\.m\.)?|seven|eight|nine|six|five)|when|while|until|as\ soon\ as|before|after|the\ minute|the\ moment|
 (?:the\ )?(?:first|second|third)\ time|all\ my\ life|all\ her\ life|all\ their\ lives|still|constantly|forever|soon|one\ day|this\ time\ \w+(?:\ \w+)?)\b"""
COND = r"\b(?:only if|if only|even if|as if|as though|if|unless|as long as|provided that|provided|whether|suppose|imagine|on condition that|in case|but for|wish|hope)\b"
CONJ = r"\b(?:although|even though|even if|even so|though|in spite of|despite|just in case|in case of|in case|unless|as long as|provided that|provided|providing|just as|because of|because|since|such as|as if|as though|like|for fear of|for fear that|so as not|so as|in order that|in order not|in order|so that|due to|owing to|thanks to|therefore|as a result|that's why|seeing that|inasmuch as|by the time|until|by|during|while|whereas|however|on the other hand|nevertheless|besides|what's more|in addition|first|then|after that|finally|in other words|in short|for example|otherwise|after all|anyway|instead|in the meantime|no matter how|once|as soon as|before|after|no sooner|than|hardly|when|so|but|still|as|for)\b"
PRON = r"\b(?:myself|yourself|himself|herself|itself|ourselves|yourselves|themselves|each other|one another|on (?:my|your|his|her) own|(?:my|your|his|her|our) own|(?:of|by) (?:mine|yours|his|hers|ours|theirs)|mine|yours|hers|ours|theirs|there's|there|it's|it takes|it took|it won't take|any longer|quite a few|a great deal of|a good many|many a|far too (?:many|much)|(?:too|so|as) (?:much|many)|a few|a little|a lot of|a lot|lots of|plenty of|every single|not a single|a single|not all|not everyone|only a few|very little|very few|either|neither|nor|both|some|any|no one|none|nobody|nothing|nowhere|no|someone|somebody|something|anyone|anybody|anything|everyone|everybody|everything|every one of|every other|every|each of|each|all of|all|the whole|whole|most of|most|half of|half|much|many|few|little|fewer|less|ones|one|so|such a|such|too)\b"
REL = r"\b(?:whoever|whatever|wherever|whenever|no matter what|most of whom|none of which|two of whom|both of whom|three of which|(?:at|with|to|in|about|of) (?:whom|which)|who|which|that|whose|whom|where|what|the way|the last time|the day|the reason|why|namely|that is|left)\b"
ADJ = r"\b(?:even|still|yet|already|any more|no longer|any longer|not even|enough|too|so much|so many|such a lot of|such a|such|so|no such|the same|as well|as soon as possible|nowhere near|not nearly|almost|just|as|than|much|far|way|a bit|a little|a lot|by far|easily|pretty|quite|rather|fairly|very|absolutely|really|totally|completely|hardly any|hardly ever|hardly|lately|always|often|never|probably|definitely|certainly|also|both|all|only|twice|three times|first two|next few|last ten|nice and|more and more|not too|not that|as far as|as for)\b"
ART = r"\b(?:a|an|the|some|one|two|three)\b"
PREP = 'in on at to for of about with by from into out off over under above below across through along past round around towards between among beside besides during until within throughout except but after before since inside behind near next against as up down away back'.split()
AGREE = r"\b(?:is|are|was|were|has|have|does|do|isn't|aren't|wasn't)\b"
GOV = {'go', 'use', 'have', 'get', 'suppose', 'able', 'need', 'bind', 'due', 'about', 'likely', 'sure', 'set', 'say', 'believe', 'think', 'manage', 'allow', 'ought', 'expect', 'know', 'mean'}


def find(rx, s, x=False):
    return [(m.start(), m.end()) for m in re.finditer(rx, s, re.I | (re.X if x else 0))]


def verbs(doc, only=None):
    """Verb groups without the subject: 've lost, is being repaired, 'm going to buy."""
    keep = set()
    for t in doc:
        if t.pos_ not in ('VERB', 'AUX') or t.dep_ in ('aux', 'auxpass', 'amod', 'compound'):
            continue
        if t.dep_ in ('xcomp', 'ccomp', 'pcomp', 'advcl') and t.tag_ in ('VB', 'VBG') and not any(c.dep_ in ('aux',) and c.tag_ == 'MD' for c in t.children) and t.head.lemma_ not in GOV:
            continue
        grp = [t] + [c for c in t.children if c.dep_ in ('aux', 'auxpass', 'neg') and c.lower_ != 'never']
        if t.dep_ == 'xcomp' and t.head.lemma_ in GOV:
            grp += [t.head]
        keep.update(g.i for g in grp)
        for c in t.children:
            if c.dep_ in ('acomp', 'advmod') and c.lower_ in ('able', 'better', 'about', 'bound', 'due', 'likely', 'sure'):
                keep.add(c.i)
    return spans(doc, keep)


def spans(doc, keep):
    out = []
    for i in sorted(keep):
        t = doc[i]; a, b = t.idx, t.idx + len(t)
        if not re.search('[A-Za-z]', t.text): continue
        if out and not doc.text[out[-1][1]:a].strip():
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


def ing(doc):
    keep, pl = set(), set()
    for t in doc:
        if t.tag_ == 'VBG' and t.dep_ not in ('ROOT', 'amod', 'compound') and not any(c.lemma_ == 'be' and c.dep_ == 'aux' for c in t.children):
            keep.add(t.i)
            if t.i and doc[t.i - 1].tag_ in ('IN', 'TO', 'RP') and doc[t.i - 1].lower_ in PREP + ['without', 'instead', 'like']:
                pl.add(t.i - 1)
        if t.lower_ == 'to' and t.i + 1 < len(doc) and doc[t.i + 1].tag_ == 'VB':
            keep.update((t.i, t.i + 1))
    return spans(doc, keep), spans(doc, pl)


def particles(doc):
    v, p = set(), set()
    for t in doc:
        if t.dep_ in ('prt', 'advmod', 'prep') and t.lower_ in PREP and t.head.pos_ in ('VERB', 'AUX', 'NOUN') and t.i > t.head.i and t.i - t.head.i <= 4:
            p.add(t.i)
            if t.head.pos_ == 'VERB': v.add(t.head.i)
    return spans(doc, v), spans(doc, p)


def words(card):
    """English words from the title and the form: what this card is about."""
    s = card['title'] + ' ' + (card['form'] or '')
    return {w.lower() for w in re.findall(r"[A-Za-z']+", s)}


def mark(tid, sid, card, en):
    doc = nlp(en); u, p = [], []; w = words(card); n = int(tid[-3:]); gu = tid[0] == 'g'
    if sid in ('present', 'perfect', 'future'):
        u, p = verbs(doc), find(TIME, en, True) + (find(r'\bif\b', en) if tid in ('gu025', 'adv009', 'adv010', 'adv012') else [])
    elif sid in ('modals', 'if', 'passive', 'reported', 'questions'):
        u = verbs(doc)
        p = find(COND, en) if sid == 'if' else find(r'\bby\b', en) if tid == 'gu042' else []
        if sid == 'reported': p = find(r"\b(?:tell|told|if|whether|that|to me|to us)\b", en)
        if sid == 'questions': p = find(r"\b(?:so|neither|whose|which|how come|why not|if|whether)\b", en) if tid not in ('gu049',) else []
    elif sid == 'verbforms':
        u, p = ing(doc)
        p += find(r"\b(?:so that|rather than|than|not|let|made?)\b", en) if tid in ('gu064', 'gu059', 'gu053', 'gu054', 'gu055') else []
    elif sid.startswith('art') or sid == 'nouns':
        p = find(AGREE, en) if tid in ('gu079', 'adv040', 'adv041', 'adv042') else [] if tid in ('gu080', 'adv043') else find(ART, en)
        if tid == 'gu081': p, u = [], find(r"(?<!\bLet)(?<!\bHere)(?<!\bWhere)(?<!\bWhat)(?<!\b[Ii]t)(?<!\bThat)(?<!\b[Hh]e)(?<=\w)'s?\b|(?<=s)'(?=\s)|\bof\b", en)
        if tid in ('gu080', 'adv043'): u = spans(doc, {t.i for t in doc if t.dep_ == 'compound'})
        if tid in ('gu077', 'gu078', 'gu075', 'gu076', 'gu073', 'gu074', 'adv047'): p = find(r"\b(?:the|a|an)\b", en)
    elif sid == 'determiners':
        p = [(a, b) for a, b in find(PRON, en) if en[a:b].lower().endswith(('self', 'selves')) or any(x in w or x.rstrip("s'") in w for x in en[a:b].lower().split())]
    elif sid.startswith('rel'):
        p = [x for x in find(REL, en) if en[x[0]:x[1]] != 'left' or tid == 'gu097']; u = ing(doc)[0] if tid in ('gu097', 'adv057', 'adv058', 'adv059', 'adv056') else []
    elif sid.startswith('adj'):
        p = [(a, b) for a, b in find(ADJ, en) if any(x in w for x in en[a:b].lower().split())]
        u = spans(doc, {t.i for t in doc if t.tag_ in ('JJR', 'JJS', 'RBR', 'RBS') or (t.lower_ in w and t.pos_ in ('ADJ', 'ADV', 'VERB') and t.lower_ not in PREP)
                        or (t.pos_ in ('ADV', 'ADJ') and t.lower_ not in ('home', 'here', 'there', 'then', 'today', 'outside', 'so', 'only', 'late') and tid in ('gu098', 'gu099', 'gu100', 'gu101', 'adv066', 'adv067', 'adv068', 'adv069', 'adv070', 'adv071', 'adv074', 'adv075', 'adv078', 'adv077'))})
    elif sid.startswith('conj'):
        p = [(a, b) for a, b in find(CONJ, en) if any(x in w for x in re.findall(r"[a-z']+", en[a:b].lower()))]
    elif sid.startswith('prep'):
        p = spans(doc, {t.i for t in doc if t.lower_ in PREP and (t.lower_ in w) and t.dep_ != 'aux' and t.tag_ != 'TO' or (t.lower_ == 'to' and 'to' in w and t.dep_ != 'aux')})
    elif sid.startswith('phr'):
        u, p = particles(doc)
        p = [(a, b) for a, b in p if en[a:b].lower() not in ('at', 'until', 'for', 'of', 'from', 'about', 'on the')]
    else:
        p = [(a, b) for a, b in find(r"\b(?:there's|there|it|what|all|here|never|rarely|only|not only|not until|not once|little|under no circumstances|at no time|in no way|so|such|do|did|the very|itself|herself)\b", en) if any(x.rstrip("'s") in w for x in en[a:b].lower().split())]
        u = verbs(doc)
    # cut out Russian hints in brackets and resolve overlaps: plates win
    ban = [(m.start(), m.end()) for m in re.finditer(r'\([^()]*[а-яё/=][^()]*\)', en, re.I)]
    ok = lambda s: not any(s[0] < b and a < s[1] for a, b in ban)
    p = [s for s in p if ok(s)]; res = [(a, b, '[') for a, b in p]
    for a, b in u:
        if not ok((a, b)): continue
        cut = [(a, b)]
        for c, d in p:
            cut = [y for x in cut for y in ([(x[0], min(x[1], c)), (max(x[0], d), x[1])] if x[0] < d and c < x[1] else [x]) if y[1] > y[0]]
        for x, y in cut:
            while x < y and en[x] == ' ': x += 1
            while y > x and en[y - 1] == ' ': y -= 1
            if y > x: res.append((x, y, '_'))
    out, i = '', 0
    for a, b, k in sorted(res):
        if a < i: continue
        out += en[i:a] + ('[' + en[a:b] + ']' if k == '[' else '_' + en[a:b] + '_'); i = b
    return out + en[i:]


if __name__ == '__main__':
    idx = json.load(open(os.path.join(ROOT, 'index.json'))); lines = []; empty = 0; tot = 0
    for s in idx['sections']:
        for t in s['topics']:
            for c in json.load(open(os.path.join(ROOT, t['file'])))['cards']:
                for e in c['examples']:
                    if '✗' in e['en']: continue
                    m = mark(t['id'], s['id'], c, e['en']); tot += 1; empty += m == e['en']
                    lines.append(f"{c['id']} | {m}")
    open(os.path.join(HERE, 'accents.txt'), 'w').write('\n'.join(lines) + '\n'); print(tot, 'examples,', empty, 'without accents')
