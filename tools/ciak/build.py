"""Ciakciak, Dizionario armeno-italiano (Venezia 1837) -> data/ciak.json, data/ciak-struct.json, data/lod/ciak.ttl

Source: tools/ciak/src/pNNNN.txt (NNNN = printed page), one block per entry:
    = headword | a 865-5410 ; b 240-550 [| cont | cont-next]
    main line (as printed, abbreviations expanded)
    — sub-sense / phrase line …
Columns a/b/c, y = pixel rows of the page scan (4099 px wide). Italian = Latin-script runs.

usage: python3 tools/ciak/build.py            (all pages)
"""
import glob, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
BASE = 'https://kimserge.github.io/lexeikon/lod/ciak'
SCAN = 'https://kimserge.github.io/lexeikon/data/ciak-scan'
PAGE_W = 4099
COLX = {'a': (280, 1450), 'b': (1440, 2625), 'c': (2615, 3800)}
# ---- abbreviations: {X} in the source = abbreviation as printed (tools/ciak/abbr.tsv) -> one placeholder char U+F000+i
ABBR = {}
for ln in open(os.path.join(HERE, 'abbr.tsv'), encoding='utf-8'):
    if ln.startswith('#') or not ln.strip():
        continue
    f = ln.rstrip('\n').split('\t')
    ABBR[f[0]] = {'hy': f[1], 'it': f[2], 'ru': f[3], 'en': f[4], 'de': f[5], 'fr': f[6]}
PH = []          # placeholder index -> printed form


def ph(x):
    if x not in PH:
        PH.append(x)
        if x not in ABBR:
            print('  ! abbreviation not in abbr.tsv:', x)
    return chr(0xF000 + PH.index(x))


PHR = '[\uf000-\uf0ff]'
TITLO = {'կմ̃', 'կամ', 'ք̃', 'ը̃ս', 'ա̃', 'զր̃', 'աշ̃', 'ա̃ծ', 'Ա̃ծ', 'Ա̃յ', 'զՏր̃', 'զԱ̃ծ', 'յԱ̃յ', 'Քն̃', 'սբ̃', 'ատմ̃', 'տրու̃թի', 'տրու̃է', 'պէ̃պս', 'թբ̃', 'ուբ̃', 'թե̃', 'թէ̃', 'թի̃', 'վրդ̃պետ', 'վ̃', 'ի̃', 'է̃', 'ե̃', 'տր̃', 'ժմ̃կ', 'Իսրյէլի̃', 'բզմ̃', 'քղքի̃', 'ժբ̃', 'երկդ̃', 'վր̃', 'բ̃'}   # word abbreviations (expanded in normalised text)
TITLO |= {k for k in ABBR if '\u0303' in k}
GRAMSET = None  # every placeholder in a head counts as a label
LAT = re.compile("[A-Za-z\u00c0-\u00ff][A-Za-z\u00c0-\u00ff'\u2019 ,;:.!?\\-\uf000-\uf0ff]*[A-Za-z\u00c0-\u00ff.!?]|[A-Za-z\u00c0-\u00ff]")


def pr(c):
    return PH[ord(c) - 0xF000]


def t_printed(t):
    return re.sub(PHR, lambda m: pr(m.group(0)), t)


def t_it(t):
    """Italian literal: Armenian «or» -> o, other marks as printed"""
    return re.sub(PHR, lambda m: 'o' if pr(m.group(0)) in ('կմ̃', 'կամ') else pr(m.group(0)), t).replace('\ue07c', '').replace('\ue07d', '')


KEEP = {'ա̃', 'զր̃', 'կմ̃', 'կամ', 'ը̃', 'բզմ̃'}   # signs / technical abbreviations kept as printed in the app


def _exp(t, m):
    x = pr(m.group(0))
    if x in ('է̃', 'թէ̃', 'ե̃', 'թե̃'):     # -ութեան (gen./dat.) or, after յ / 'ի, -ութենէ (abl.)
        pre = t[:m.start()]
        w = re.search(r"(\S*)$", pre).group(1)
        abl = w.startswith('յ') or re.search(r"'ի\s+\S*$", pre)
        return 'թենէ' if abl else 'թեան'
    e = ABBR[x]['hy']
    return e[0].lower() + e[1:] if x[0].islower() and x not in ('ա̃յ', 'ա̃ծ') else e


def t_hy(t):
    """Armenian literal: titlo words expanded, labels as printed"""
    return re.sub(PHR, lambda m: _exp(t, m) if pr(m.group(0)) in TITLO and pr(m.group(0)) in ABBR else pr(m.group(0)), t)


def t_app(t):
    """app text: word-internal / word abbreviations expanded, technical signs and labels marked"""
    def f(m):
        x = pr(m.group(0))
        if x in TITLO and x not in KEEP and x in ABBR:
            return _exp(t, m)
        return '\ue07a' + x + '\ue07b'
    return re.sub(PHR, f, t)


GRAM = {k: v['hy'] for k, v in ABBR.items()}


LEGACY_COLX = {'a': (280, 1450), 'b': (1440, 2625), 'c': (2615, 3800)}   # p. 263 (numeric y ranges)


def page_layout(page):
    f = os.path.join(HERE, 'pages', 'p%04d.json' % page)
    if not os.path.exists(f):
        return None
    return json.load(open(f))


def blocks():
    raw = []
    for f in sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt'))):
        page = int(re.search(r'p(\d+)', os.path.basename(f)).group(1))
        lay = page_layout(page)
        cur = None
        pb = []
        for ln in open(f, encoding='utf-8'):
            ln = ln.rstrip('\n')
            if ln.startswith('#'):
                continue
            if ln.startswith('= '):
                hw, pos, *flags = [x.strip() for x in ln[2:].split('|')]
                segs = []
                for sg in pos.split(';'):
                    sg = sg.strip()
                    m = re.match(r'([abc])\s*(\d+)-(\d+)$', sg)
                    if m:
                        segs.append([page, m.group(1), int(m.group(2)), int(m.group(3))])
                    else:
                        m = re.match(r'([abc])(\d+)$', sg)
                        segs.append([page, m.group(1), int(m.group(2)), None])
                cur = {'hw': hw, 'page': page, 'segs': segs, 'flags': flags, 'lines': []}
                pb.append(cur)
            elif ln.strip() and cur:
                cur['lines'].append(re.sub(r'\{([^{}]+)\}', lambda m: ph(m.group(1)), ln.strip()))
        if lay:   # line indices -> y ranges: a segment ends where the next one in the same column starts
            L = lay['lines']
            starts = {c: sorted(sg[2] for b in pb for sg in b['segs'] if sg[1] == c and sg[3] is None) for c in 'abc'}
            for b in pb:
                for sg in b['segs']:
                    if sg[3] is None:
                        c, i = sg[1], sg[2]
                        nxt = [j for j in starts[c] if j > i]
                        sg[2] = L[c][i][0]
                        sg[3] = L[c][nxt[0]][0] if nxt else lay['bot']
        for b in pb:
            b['colx'] = {c: tuple(v) for c, v in lay['cols'].items()} if lay else LEGACY_COLX
            for sg in b['segs']:
                sg.append(b['colx'][sg[1]])
        raw += pb
    # merge page-crossing entries: '| cont' block continues the previous one
    out = []
    for b in raw:
        if 'cont' in b['flags'] and out and 'cont-next' in out[-1]['flags'] and out[-1]['hw'] == b['hw']:
            p = out[-1]
            p['segs'] += b['segs']
            p['flags'] = [f for f in p['flags'] if f != 'cont-next'] + [f for f in b['flags'] if f != 'cont']
            p['page_to'] = b['page']
            if b['lines']:
                first = b['lines'][0]
                if first.startswith('— ') or not p['lines']:
                    p['lines'] += b['lines']
                else:
                    last = p['lines'][-1]
                    p['lines'][-1] = (last[:-1] + first) if last.endswith('-') else (last + ' ' + first)
                    p['lines'] += b['lines'][1:]
            continue
        out.append(b)
    return out


def scanref(b):
    out = []
    for page, col, y0, y1, (x0, x1) in b['segs']:
        k = 1000 / PAGE_W
        out.append('q%04d:%d,%d,%d,%d' % (page, x0 * k, max(0, y0 - 20) * k, x1 * k, (y1 + 4) * k))
    return ';'.join(out)


def split_line(t):
    """Armenian / Italian runs of one printed line."""
    parts, last = [], 0
    for m in LAT.finditer(t):
        a = t[last:m.start()]
        if a.strip():
            parts.append(('hy', a.strip()))
        parts.append(('it', m.group(0).strip()))
        last = m.end()
    if t[last:].strip():
        parts.append(('hy', t[last:].strip()))
    # merge runs: "(…)" etc.
    out = []
    for k, v in parts:
        if out and out[-1][0] == k:
            out[-1] = (k, out[-1][1] + ' ' + v)
        else:
            out.append((k, v))
    return out


GRX = re.compile(PHR)
NOLABEL = TITLO | {'ը̃', 'Տ.', 'տ.', 'S.', 'SS.', 'G. C.'}


def take_labels(t):
    g = [pr(c) for c in GRX.findall(t) if pr(c) not in NOLABEL]
    t = re.sub(PHR, lambda m: '' if pr(m.group(0)) not in NOLABEL else m.group(0), t)
    return g, t


def is_example(hy, hw):
    """Ciakciak prints the headword with a capital inside quotations (յԱւելորդաց, Աւելորդն …)."""
    k = hw[0] + hw[1:3].lower()
    return k in hy


def chunks(runs, hw):
    """(hy, it) runs -> senses; an Armenian run containing the capitalised headword is an example of the current sense."""
    out = []
    i = 0
    while i < len(runs):
        k, v = runs[i]
        it = runs[i + 1][1] if k == 'hy' and i + 1 < len(runs) and runs[i + 1][0] == 'it' else ''
        if k == 'it':
            hy, it, i = '', v, i + 1
        else:
            hy, i = v, i + (2 if it else 1)
        hy, it = hy.strip(' ։.'), it.rstrip('.').strip()
        if hy.endswith('⁑'):   # 'Armenian ⁑ Italian': editorial translation where the author gives none
            hy, it = hy[:-1].strip(' ։.'), '\ue07c' + it.strip(' ։.') + ' (tr. Lê)\ue07d'
        m0 = re.match(re.escape(hw) + r'\s*։\s*', hy)
        if out and m0:   # 'Headword ։ …' inside the article: a new sense of the same word
            out.append({'def': hy[m0.end():], 'it': it, 'ex': []})
        elif out and hy.startswith('—') and it:   # '— usage ։ translation' after a sense: an example (— = the headword)
            out[-1]['ex'].append({'hy': hy, 'it': it})
        elif out and hy.startswith('»'):   # explicit example mark in the source
            out[-1]['ex'].append({'hy': hy[1:].strip(), 'it': it})
        elif out and hy and is_example(hy, hw):
            out[-1]['ex'].append({'hy': hy, 'it': it})
        elif out and not hy:
            if it.strip(' ։.;'):
                out[-1]['it'] = (out[-1]['it'] + '; ' + it) if out[-1]['it'] else it
        else:
            out.append({'def': hy, 'it': it, 'ex': []})
    return out


def split_def(d):
    """'definition ։ — collocations [։ more definition ։ — more collocations]' -> (definition, [collocations])"""
    x, dash, c = d.partition('—')
    if not dash:
        return x.strip(' ։.'), []
    x, co = [x.strip(' ։.')], []
    for k, seg in enumerate(re.split(r'\s*։\s*', c)):
        seg = seg.strip(' .')
        if not seg:
            continue
        if k == 0 or seg.startswith('—'):
            co += [y.strip(' ։.—') for y in seg.lstrip('— ').split(',') if y.strip(' ։.—')]
        else:   # text after the usages that is not a usage: it belongs to the definition
            x.append(seg)
    return ' ։ '.join(y for y in x if y), co


TESW = r"[\u0531-\u0556][\u0561-\u0587\u0531-\u0556]*(?:\s+(?:բային|ամիս|անուն))?"


def _tes(m):
    words = re.sub(r"(?<![↗\w])(" + TESW + ")", r"↗ \1", m.group(2))
    return m.group(1) + words


def labels(t):
    """Տ. (Տես, vedi) X -> Տ. ↗ X; printed 'տես [եւ|'ի|ստորեւ|ըստ բային] X, Y կամ Z' -> links too"""
    t = re.sub(PHR + r'\s*(?!↗)', lambda m: (m.group(0).rstrip() + ' ↗ ') if pr(m.group(0)[0]) == 'Տ.' else m.group(0), t).replace('  ', ' ')
    return re.sub(r"(\b[Տտ]ես(?:\s+(?:եւ|'ի|ստորեւ|'ի\s+բառն|" + '|'.join(re.escape(ph(k)) for k in ('ը̃',) if k in ABBR) + r"(?:\s+\S+)?))?\s+)((?:" + TESW + r")(?:\s*(?:,|եւ|կամ|" + '|'.join(re.escape(ph(k)) for k in ('կմ̃',) if k in ABBR) + r")\s*(?:" + TESW + r"))*)", _tes, t)


def green(t):
    """Armenian text in the green (secondary) colour; cross-reference targets stay outside the span so they link."""
    if not t:
        return t
    t = '\ue002' + t + '\ue003'
    t = re.sub(r'(↗ [^\s,;()։.\ue002\ue003]+(?: [^\s,;()։.\ue002\ue003]+)*)', '\ue003\\1\ue002', t)
    return t.replace('\ue002\ue003', '')


def ph_(k):
    return ph(k)


def parse(b):
    """-> {hw, head, gram, senses:[{def,coll,it,ex,gram,phrases:[{phrase,gram,parts:[{def,coll,it,ex}]}]}]}
    A line '— Headword [labels] ։ …' (the bare headword) opens a new numbered sense; any other '— phrase' line
    is a phrase/idiom under the current sense."""
    hw = b['hw'].rstrip('¹²³⁴⁵⁶⁷⁸⁹')
    L, notes = [], []

    def note(m):   # '⁂ Armenian ⁑ Italian (editorial translation) [⁂]': grammatical note of the author
        h, _, i = m.group(1).partition('⁑')
        notes.append({'hy': h.strip(' ։.'), 'it': i.strip()})
        return ' \ue0f1%d\ue0f2 ' % (len(notes) - 1)
    for ln in b['lines']:
        ln = re.sub(r'⁂([^⁂]*)(?:⁂|$)', note, ln).rstrip()
        if re.fullmatch(r'[—\s]*(\ue0f1\d+\ue0f2\s*)+', ln) and L:   # a line holding only a note
            L[-1] += ' ' + ln.strip(' —')
        elif ln.strip():
            L.append(ln)
    runs = split_line(L[0])
    head = hw
    if runs and runs[0][0] == 'hy' and not L[0].startswith('…'):
        h, colon, rest = runs[0][1].partition('։')
        head = h.strip(' ,')
        runs = ([('hy', rest)] if rest.strip(' ։.') else []) + runs[1:]
    head = re.sub('(' + PHR + r') եւ (?=' + PHR + ')', r'\1 ', head)
    gram, head = take_labels(head)
    hd = re.sub(r'\s+', ' ', re.sub(r'\s*,\s*,', ',', head)).strip(' ,')
    senses = chunks(runs, hw)
    for s in senses:
        s['def'], s['coll'] = split_def(s['def'])
        s['gram'], s['phrases'] = [], []
    for ln in L[1:]:
        t = ln[2:] if ln.startswith('— ') else ln
        r = split_line(t)
        ph = ''
        if r and r[0][0] == 'hy':
            h, colon, rest = r[0][1].partition('։')
            if colon:
                ph = h.strip(' ,')
                r = ([('hy', rest)] if rest.strip(' ։.') else []) + r[1:]
            else:
                ph = h.strip(' ։.')
                r = r[1:]
        cs = chunks(r, hw) or [{'def': '', 'it': '', 'ex': []}]
        stem = hw.lstrip('-').lower()[:3]
        for c in cs:
            c['def'], c['coll'] = split_def(c['def'])
            # 'definition ։ [ա̃] usage-phrase' + Italian: the Italian translates the usage, not the definition
            if c['it'] and ' ։ ' in c['def']:
                head_, tail = c['def'].rsplit(' ։ ', 1)
                t0 = tail.strip()
                lead = t0[:1] and re.match(PHR, t0[:1]) and pr(t0[0]) in ('ա̃', 'զր̃')
                if lead or stem in t0.lower():
                    t0 = t0[1:].strip() if lead else t0
                    c['ex'].insert(0, {'hy': t0, 'it': c['it']})
                    c['def'], c['it'] = head_.strip(' ։.'), ''
        ph = re.sub('(' + PHR + r') եւ (?=' + PHR + ')', r'\1 ', ph)
        g, ph = take_labels(ph) if colon else ([], ph)
        ph = re.sub(r'\s+', ' ', ph).strip(' ,')
        if ph.startswith(ph_('զր̃')) and senses and not g:   # '— զր̃ …': an example (per esempio), not a locution
            senses[-1]['ex'].append({'hy': ph, 'it': cs[0]['it']})
            continue
        if ph.lower() == hw.lower():
            s = cs[0]
            s['gram'], s['phrases'] = g, []
            s['more'] = cs[1:]
            senses.append(s)
        else:
            if not senses:
                senses.append({'def': '', 'it': '', 'ex': [], 'coll': [], 'gram': [], 'phrases': []})
            senses[-1]['phrases'].append({'phrase': ph, 'gram': g, 'parts': cs})
    tok = re.compile(r'\s*\ue0f1(\d+)\ue0f2\s*')

    def strip(o, acc):
        if isinstance(o, str):
            acc += [int(k) for k in tok.findall(o)]
            return tok.sub(' ', o).strip() if tok.search(o) else o
        if isinstance(o, list):
            return [strip(x, acc) for x in o]
        if isinstance(o, dict):
            return {k: strip(v, acc) for k, v in o.items()}
        return o
    used = []

    def own(d, keys):   # strip note tokens from d's own fields; the note is shown right after d's line
        acc = []
        for k in keys:
            if k in d:
                d[k] = strip(d[k], acc)
        d['notes'] = d.get('notes', []) + acc
        used.extend(acc)
    for x in senses:
        own(x, ('def', 'it', 'coll'))
        for m in x.get('more', []):
            own(m, ('def', 'it', 'coll'))
            x['notes'] += m.pop('notes')
        for e in x['ex'] + [e for m in x.get('more', []) for e in m['ex']]:
            own(e, ('hy', 'it'))
        for ph in x['phrases']:
            own(ph, ('phrase',))
            for q in ph['parts']:
                own(q, ('def', 'it', 'coll'))
                ph['notes'] += q.pop('notes')
                for e in q['ex']:
                    own(e, ('hy', 'it'))
    for i in range(len(senses) - 1, 0, -1):   # a chunk holding only a note belongs to the sense before it
        x = senses[i]
        if not (x['def'] or x['it'] or x['ex'] or x['phrases'] or x.get('more')):
            senses[i - 1]['notes'] += x['notes']
            del senses[i]
    hd = strip(hd, [])
    return {'hw': hw, 'head': hd, 'gram': gram, 'senses': senses, 'notes': notes,
            'enotes': [k for k in range(len(notes)) if k not in used]}


def chip(g):
    return ' '.join('\x02' + ph(x) + '\x03' for x in g)


def _chip_old(g):
    return ' '.join('\x02%s\x03' % x for x in g)


AREX = re.compile(r'\.?\s*\((?=' + re.escape(ph('ա̃')) + ')')
KMRE = re.compile('((?:' + '|'.join(re.escape(ph(k)) for k in ('կմ̃', 'կամ') if k in ABBR) + r')\s+)?(.*)', re.S)


LOW = set()


ACC = {'A': 'Á', 'E': 'É', 'I': 'Í', 'O': 'Ó', 'U': 'Ú'}


def oacc(t):
    """1837 typography prints an accented capital as O' (O'cchio): show it as Ó"""
    return re.sub(r"\b([AEIOU])'(?=[a-zàèéìíòóùú])", lambda m: ACC[m.group(1)], t)


def lc(t):
    """sense text starts in lower case, unless its first word is a proper name"""
    t = oacc(t)
    m = re.match(r"[^\W\d_]+", t)
    if m and m.group(0)[0].isupper() and m.group(0).lower() in LOW:
        return t[0].lower() + t[1:]
    return t


def _usages(coll):
    """split '— a, կմ̃ b. c' into single usages (outside brackets);
    a plain enumeration of single words ('ջուր, կերակուր, տեղի') stays on one line"""
    out = []
    for k, c in enumerate(coll):
        d, cur, sep, parts = 0, '', (',' if k else None), []
        for i, ch in enumerate(c):
            d += ch in '('; d -= ch in ')'
            if d == 0 and ch in ',.;' and c[i + 1:i + 2] == ' ':
                if cur.strip():
                    parts.append((cur.strip(), sep))
                cur, sep = '', ch
                continue
            cur += ch
        if cur.strip():
            parts.append((cur.strip(), sep))
        word = lambda t: ' ' not in t and not KMRE.match(t).group(1)
        for t, sp in parts:
            if out and sp == ',' and word(t) and all(word(x) for x in out[-1][1]):
                out[-1][1].append(t)
            else:
                out.append((sp, [t]))
    return [', '.join(x) for _, x in out]


PLACE = r"(?:առ\s+)?(?:'ի\s+)?(?:" + '|'.join(re.escape(ph(k)) + r'\s*' for k in ('վր̃',) if k in ABBR) + r")?(?:զ?ոք|ումեք|յումեքէ|ուրուք|իմիք|յիմիքէ|յիմիք|յինչ|յինն|զինչ|ինչ|ինն|իրիք)"


def phbase(p):
    """the locution itself without its alternatives and argument placeholders ('Ակն ածել յումեքէ, կմ̃ իմիք' -> 'Ակն ածել')"""
    p = re.split(r'\s*[,.։¦]\s*', p.replace('\u00a0', ' '))[0]
    p = re.sub(r'^—\s*', '~ ', p)
    p = re.sub(r'(?:\s+' + PLACE + r')+\s*$', '', p)
    return re.sub(r'^' + PLACE + r'\s+', '', p).strip()


KM = '|'.join(re.escape(ph(k)) for k in ('կմ̃', 'կամ') if k in ABBR)
XRE = re.compile(r"^\*?\s*(?:[Տտ]ես\b|" + re.escape(ph('Տ.')) + ')')


GRAM_IT = {'ա.': 'adj', 'ած.': 'adj', 'գ.': 's', 'գոյ.': 's', 'մ.': 'adv', 'մկ.': 'adv', 'ն.': 'tr', 'չ.': 'intr',
           'ձ.': 'medp', 'յ': 'medp', 'կ.': 'pass', 'կր.': 'pass', 'մջ.': 'interj', "մջ''": 'interj',
           'նխ.': 'prep', 'յք.': 'pl', 'յ.': 'gr', 'յն.': 'gr', 'ե.': 'ebr', 'եբ.': 'ebr', 'լտ.': 'lat',
           'տ.': 'turc', 'տճ.': 'turc', 'ռ.': 'volg', 'ռմկ.': 'volg', 'գառ.': 'prov', 'տաղաչ.': 'poet',
           'փլս.': 'filos', 'քեր.': 'gramm', 'այլազգ.': 'forest', 'հ.': 'com', 'նշ.': 'signif', 'կմ̃': 'or', 'կամ': 'or'}   # label -> key of GABR in index.html


def it_gram(t):
    """grammatical labels shown as Italian abbreviations (printed Armenian label kept for the tooltip)"""
    return re.sub('\ue07a([^\ue07b]*)\ue07b', lambda m: '\ue07a' + m.group(1) + '\ue070' + GRAM_IT[m.group(1)] + '\ue07b' if m.group(1) in GRAM_IT else m.group(0), t)


def render(P, mode):
    """mode: it (default, black) | hy (Armenian only, green) | bo (Italian, then Armenian in green)"""
    g = green if mode in ('hy', 'bo') else (lambda x: x)

    note_lines = lambda n: _note_lines(n, mode, g)
    st = P['hw'].lstrip('-').lower()
    st = st[:max(3, len(st) - 2)]

    base = ['']

    def til(u):   # '— …' stands for the headword (or, under a locution, for the locution itself)
        if st in t_app(u).lower():
            return ''
        return base[0] + ' ' if base[0] else '~ '

    def one(s, alone):
        hy = labels(s['def'])
        it = s['it']
        if s['coll'] and s['coll'][0].startswith('»') and it and mode != 'hy':   # the Italian translates the usage
            us = '~ ' + g(labels(', '.join(c.lstrip('» ') for c in s['coll'])))
            it = us + ' ‘' + it + '’'
        if mode == 'hy':
            return g(hy) or (it if alone else '')
        if mode == 'it' and not alone and P['hw'].startswith('-') and hy and it:
            return hy + ' ‘' + it + '’'
        if mode == 'it':
            refs = [m.group(0) for m in re.finditer(PHR + r' (?:↗ )?[^\s,;()։.]+(?: [^\s,;()։.\uf000-\uf0ff]+)*', hy)
                    if pr(m.group(0)[0]) in ('Տ.', 'տ.')]
            return (it + ('; ' + '; '.join(refs) if refs else '')) if it else hy
        if hy and it:
            return it + ' / ' + g(hy)
        return it or g(hy)

    def uline(items, ind=''):   # usages without translation: one compact line, the head (~ or the locution) once
        if not items:
            return []
        parts = []
        for i, u in enumerate(items):
            m = KMRE.match(u)
            parts.append((m.group(1) or '') + til(m.group(2)) + g(labels(m.group(2))))
        return ['\u2063' + ind + '\u2061' + ' · '.join(parts)]

    def exs(s, coll=False):
        out = []
        if coll and s['coll'] and not (s['coll'][0].startswith('»') and s['it'] and mode != 'hy'):   # '— …' usages after the definition: examples without translation
            out += uline(_usages([c.lstrip('» ') for c in s['coll']]))
        for x in s['ex']:
            hy, us = x['hy'], []
            m = re.search(r'\s*։\s*—\s*', hy)
            if m:   # '… ։ — a, b' inside the example: usages on their own lines
                hy, us = hy[:m.start()], _usages([hy[m.end():]])
            ex, ds = hy, ''
            ms = [k for k in (re.search(r'\s*։\s*', hy), AREX.search(hy)) if k]
            m = min(ms, key=lambda k: k.start()) if ms else None
            if m and x['it']:   # 'phrase ։ Armenian explanation' / 'phrase. (ա̃ explanation ։)' + Italian translation
                ex, ds = hy[:m.start()], hy[m.end():]
                ds = re.sub(r'\s*։?\s*\)\s*', ' ։ ', ds).strip(' ։')
            if mode == 'hy':
                gl = g(labels(ds)) if ds else ''
            elif mode == 'bo' and ds:
                gl = x['it'] + ' / ' + g(labels(ds))
            else:
                gl = x['it']
            vs = [v.strip() for v in ex.split('¦')]
            if len(vs) > 1:   # variants sharing one translation: a bracketed group, translation on its own line
                out += ['\u2063\u2062' + labels(v) for v in vs]
                if gl:
                    out.append('\u2063\u2062‘' + gl + '’')
            else:
                out.append('\u2063' + labels(ex) + (' ‘' + gl + '’' if gl else ''))
            pb = phbase(ex)
            b0, base[0] = base[0], ('' if re.fullmatch(r'(?:Եւ\s+)?\S{1,5}\.?', re.sub(r'[\ue07a\ue07b]', '', t_app(pb))) else '\ue07e' + pb + '\ue07f')
            out += uline(us, '\u00a0\u00a0')
            base[0] = b0
            for k in x.get('notes', []):
                out += note_lines(P['notes'][k])
        return out

    out = [P['hw'] + (', ' + P['head'][len(P['hw']):].lstrip(' ,') if P['head'].startswith(P['hw']) and P['head'] != P['hw'] else '')]
    if P['gram']:
        out.append(chip(P['gram']))
    XR = lambda s: not s['it'] and not s['ex'] and not s.get('more') and XRE.match(s['def'])
    S = [s for s in P['senses'] if (s['def'] or s['it'] or s['ex'] or s.get('more')) and not XR(s)]
    many = len(S) > 1
    loc = []
    n = 0
    for s in P['senses']:
        if s in S:
            n += 1
            parts = [s] + s.get('more', [])
            t = '; '.join(x for x in (one(dict(p, it=lc(p['it']), **{'def': lc(p['def'])}), True) for p in parts) if x)
            if s['gram']:
                t = chip(s['gram']) + ' ' + t
            if t or many:
                out.append(('%d) ' % n if many else '') + t)
        if XR(s):   # a bare cross-reference: unnumbered line
            out.append(g(labels(s['def'])) if mode == 'hy' else labels(s['def']))
        for k in s.get('notes', []):
            out += note_lines(P['notes'][k])
        if s in S:
            for p in parts:
                out += exs(p, True)
        o0 = len(out)
        for ph in s['phrases']:
            t = one(ph['parts'][0], False)
            pre, us = ph['phrase'], []
            pb = phbase(pre)
            base[0] = '' if re.fullmatch(r'(?:Եւ\s+)?\S{1,5}\.?', re.sub(r'[\ue07a\ue07b]', '', t_app(pb))) else '\ue07e' + pb + '\ue07f'
            m = re.search(r'\s*։\s*—\s*', pre)
            if m:   # '… ։ — a, b' inside the phrase: usages on their own lines
                pre, us = pre[:m.start()], _usages([pre[m.end():]])
            pre += ' ' + chip(ph['gram']) if ph['gram'] else ''
            t = t.replace('‘', '«').replace('’', '»')
            if not pre:
                out.append('\u2063' + t)
            else:
                out.append('\u2063' + pre + (' ‘' + t + '’' if t else ''))
            out += uline(us, '\u00a0\u00a0')
            out += ['\u2063\u00a0\u00a0' + x[1:] if x[0] == '\u2063' else x for x in exs(ph['parts'][0], True)]
            for p in ph['parts'][1:]:   # further usages of the same phrase: own lines, Armenian + translation
                hy = labels(p['def'])
                it = p['it']
                if mode == 'hy':
                    line = g(hy) if hy else ''
                else:
                    line = (hy + (' ‘' + it + '’' if it else '')) if hy else it
                if line:
                    out.append('\u2063\u00a0\u00a0' + line)
                out += ['\u2063\u00a0\u00a0' + x[1:] if x[0] == '\u2063' else x for x in exs(p, True)]
            for k in ph.get('notes', []):   # after the whole locution with its usages
                out += note_lines(P['notes'][k])
            base[0] = ''
        loc += out[o0:]
        del out[o0:]
    if loc:   # locutions: a block of their own after the senses
        out.append('\u2065%d' % sum(1 for ph in P['senses'] for ph in ph['phrases']))
        out += loc
    for k in P.get('enotes', []):
        out += note_lines(P['notes'][k])
    def undash(l):   # a leftover printed dash standing for the headword
        m = re.match(r'([\u2061-\u2066\u00a0]*)—\s*(.*)', l, re.S)
        if m:
            l = m.group(1) + ('' if st in t_app(m.group(2)).lower() else '~ ') + m.group(2)
        if '~' in l:
            l = re.sub(r'(?<=\S) — (' + KM + r') ', r' \1 ~ ', l)
            l = re.sub(r'(?<=\S) — (?=\S)', ' ~ ', l)
        return l
    out = [undash(l) for l in out]
    # '~' spelled out: the headword itself (verbs in the infinitive), muted
    hwf = P['hw'].lstrip('-')
    hwf = hwf[0] + hwf[1:].lower()
    hwf = hwf[0].lower() + hwf[1:]
    gtxt = [t_printed(x) if isinstance(x, str) else '' for x in P.get('gram', [])]
    isverb = any(x.strip() in ('ն.', 'չ.', 'ձ.', 'կր.', 'յ') for x in gtxt) or re.search(r'(եմ|իմ|ամ|ում)$', hwf) and not P['hw'].isupper()
    if isverb:
        hwf = re.sub(r'եմ$', 'ել', re.sub(r'իմ$', 'իլ', re.sub(r'ամ$', 'ալ', re.sub(r'ում$', 'ուլ', hwf))))
    out = [re.sub(r'(?<![^\s\u2061-\u2066\u00a0])~(?= )', '\ue07e' + hwf + '\ue07f', l) for l in out]
    r = t_app(oacc('\n'.join(out)).replace('(?)', '⟨?⟩'))
    return r if mode == 'hy' else it_gram(r)


def _note_lines(n, mode, g):
    if True:
        out = []
        hy, it = labels(n['hy']), n['it']
        if mode == 'hy' or not it:
            out.append('\u2064' + g(hy))
        elif mode == 'bo':   # editorial (LexEikôn) translations: \ue07c…\ue07d, shown in header blue
            out.append('\u2064\ue07c' + it + ' (tr. Lê)\ue07d / ' + g(hy))
        else:
            out.append('\u2064\ue07c' + it + ' (tr. Lê)\ue07d')
        return out


SUPS = '¹²³⁴⁵⁶⁷⁸⁹'


def homkey(h):
    return h.rstrip(SUPS).lstrip('-').lower()


def app_entries(bs):
    E = []
    Ps = [parse(b) for b in bs]
    grp = {}
    for P in Ps:
        grp.setdefault(homkey(P['hw']), []).append(P)
    for b, P in zip(bs, Ps):
        hs = grp[homkey(P['hw'])]
        foot, sup = '', ''
        if len(hs) > 1:   # homonyms: numbered, each card points to the others
            k = hs.index(P)
            sup = SUPS[k]
            foot = '\n\u2066' + ', '.join('↗ ' + h['hw'] + SUPS[i] for i, h in enumerate(hs) if i != k)
        p0 = b['page'] - 1 if 'cont' in b['flags'] else b['page']
        p1 = b.get('page_to', b['page']) + (1 if 'cont-next' in b['flags'] else 0)
        tail = '\n\n\x0bp. %d' % p0 + ('–%d' % p1 if p1 != p0 else '') + '\x0c\x12' + scanref(b) + '\x13'
        R = {m: render(P, m) for m in ('it', 'hy', 'bo')}
        if sup:
            R = {m: (P['hw'] + sup + v[len(P['hw']):] if v.startswith(P['hw']) else v) + foot for m, v in R.items()}
        E.append([P['hw'], R['it'] + tail, None,
                  {'pair': ['It', 'Hy'], 'two': 1, 'de': R['hy'] + tail, 'bo': R['bo'] + tail}])
    return E


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"')
    return '"%s"%s' % (s, '@' + lang if lang else '')


def iri(*p):
    return '<' + BASE + '/' + '/'.join(re.sub(r'[\s/]+', '_', x) for x in p) + '>'


def rdf(structs):
    out = ['@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .',
           '@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .',
           '@prefix lime: <http://www.w3.org/ns/lemon/lime#> .',
           '@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .',
           '@prefix skos: <http://www.w3.org/2004/02/skos/core#> .',
           '@prefix dct: <http://purl.org/dc/terms/> .',
           '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .',
           '@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .',
           '@prefix ciak: <' + BASE + '/vocab#> .', '']
    ids = [iri('e', e['id']) for e in structs]
    out.append('<%s> a lime:Lexicon ;\n  lime:language "xcl" ;\n  dct:title "Dizionario armeno-italiano / Բառգիրք ի բարբառ հայ եւ իտալական" ;\n'
               '  dct:creator "Emmanuele Ciakciak (Մանուէլ Ջախջախեան)" ;\n  dct:publisher "Tipografia di S. Lazzaro, Venezia 1837" ;\n'
               '  dct:source "OCR LexEikôn" ;\n%s .\n' % (BASE, ' ;\n'.join('  lime:entry ' + i for i in ids)))
    POS = {'ա.': 'adjective', 'գ.': 'noun', 'գոյ.': 'noun', 'մ.': 'adverb', 'ն.': 'verb', 'չ.': 'verb'}
    VOICE = {'ն.': 'ciak:active', 'չ.': 'ciak:neuter'}

    def sense_rdf(ms, s, phrase=None, gram=()):
        t = [ms + ' a ontolex:LexicalSense ;']
        if phrase:
            t.append('  ciak:phrase ' + lit(t_hy(phrase), 'xcl') + ' ;')
        for g in gram:
            t.append('  ciak:grammar ' + lit(GRAM.get(g, g), 'hy') + ' ;')
        if s['def']:
            t.append('  skos:definition ' + lit(t_hy(s['def']), 'xcl') + ' ;')
            if t_printed(s['def']) != t_hy(s['def']):
                t.append('  ciak:printedText ' + lit(t_printed(s['def'])) + ' ;')
        if s['it']:
            t.append('  skos:definition ' + lit(t_it(s['it']), 'it') + ' ;')
            if t_printed(s['it']) != t_it(s['it']):
                if '\ue07c' not in s['it']:
                    t.append('  ciak:printedText ' + lit(t_printed(s['it'])) + ' ;')
        for c in s['coll']:
            t.append('  ciak:collocation ' + lit(t_hy(c), 'xcl') + ' ;')
        for x in s['ex']:
            parts = ['rdf:value ' + lit(t_hy(x['hy']).replace(' ¦ ', '; '), 'xcl')]
            if x['it']:
                parts.append('ciak:translation ' + lit(t_it(x['it']), 'it'))
                if t_printed(x['it']) != t_it(x['it']):
                    parts.append('ciak:printedText ' + lit(t_printed(x['it'])))
            t.append('  lexicog:usageExample [ a lexicog:UsageExample ; ' + ' ; '.join(parts) + ' ] ;')
        t[-1] = t[-1][:-2] + ' .'
        return '\n'.join(t)

    for e in structs:
        me = iri('e', e['id'])
        t = [me + ' a ontolex:LexicalEntry ;', '  rdfs:label ' + lit(e['hw'], 'xcl') + ' ;',
             '  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep ' + lit(e['hw'], 'xcl') + ' ] ;']
        if e['head'] != e['hw']:
            t.append('  ciak:headLine ' + lit(e['head'], 'xcl') + ' ;')
        for p in sorted({POS[g] for g in e['gram'] if g in POS}):
            t.append('  lexinfo:partOfSpeech lexinfo:' + p + ' ;')
        for g in e['gram']:
            t.append('  ciak:grammar ' + lit(GRAM.get(g, g), 'hy') + ' ;')
        t.append('  ciak:page %d ;' % e['page'])
        for sc in e['scan']:
            t.append('  ciak:scan <%s> ;' % sc)
        S = []
        for i, s in enumerate(e['senses']):
            base = iri('e', e['id'], 's%d' % (i + 1))
            if s['def'] or s['it'] or s['ex']:
                S.append((base, s, None, s['gram']))
            for k, m in enumerate(s.get('more', [])):
                S.append((iri('e', e['id'], 's%d_%d' % (i + 1, k + 2)), m, None, s['gram']))
            for j, ph in enumerate(s['phrases']):
                for k, p in enumerate(ph['parts']):
                    S.append((iri('e', e['id'], 's%d' % (i + 1), 'p%d' % (j + 1) + ('_%d' % (k + 1) if k else '')), p, ph['phrase'], ph['gram']))
        for ms, *_ in S:
            t.append('  ontolex:sense ' + ms + ' ;')
        for n in e.get('notes', []):
            t.append('  skos:note ' + lit(t_hy(n['hy']), 'xcl') + (', ' + lit(n['it'], 'it') if n['it'] else '') + ' ;')
        t[-1] = t[-1][:-2] + ' .'
        out.append('\n'.join(t))
        for x in S:
            out.append(sense_rdf(*x))
    return '\n\n'.join(out) + '\n'


def main():
    bs = list(blocks())
    for b in bs:   # vocabulary of words printed in lower case (to tell common words from proper names)
        LOW.update(w for w in re.findall(r"[^\W\d_]+", ' '.join(b['lines'])) if w == w.lower())
    E = app_entries(bs)
    json.dump({'id': 'b-ciak', 'name': 'Ciakciak, Dizionario armeno-italiano (1837)', 'lang': 'hy', 'entries': E,
               'abbr': {x: ABBR[x] for x in PH if x in ABBR}},
              open(os.path.join(ROOT, 'data', 'ciak.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    S, seen = [], {}
    for b in bs:
        hw = b['hw']
        n = seen[hw] = seen.get(hw, 0) + 1
        sid = hw.rstrip('¹²³⁴⁵⁶⁷⁸⁹') + ('_%d' % n if n > 1 or hw[-1] in '¹²³⁴⁵⁶⁷⁸⁹' else '')
        S.append({'id': sid, 'hw': hw.rstrip('¹²³⁴⁵⁶⁷⁸⁹'), 'page': b['page'],
                  'scan': ['%s/q%04d.webp#xywh=%d,%d,%d,%d' % (SCAN, pg, x0, y0, x1 - x0, y1 - y0)
                           for pg, c, y0, y1, (x0, x1) in b['segs']],
                  **parse(b)})
    def norm_it(o, key=None):
        if isinstance(o, dict):
            r = {}
            for k, v in o.items():
                r[k] = norm_it(v, k)
                if isinstance(v, str) and re.search(PHR, v):
                    r[k + 'Printed'] = t_printed(v)
            return r
        if isinstance(o, list):
            return [norm_it(x, key) for x in o]
        if isinstance(o, str):
            return t_it(o) if key == 'it' else t_hy(o)
        return o
    open(os.path.join(ROOT, 'data', 'lod', 'ciak.ttl'), 'w').write(rdf(S))
    S = norm_it(S)
    json.dump({'source': 'Ciakciak 1837', 'entries': S}, open(os.path.join(ROOT, 'data', 'ciak-struct.json'), 'w'),
              ensure_ascii=False, indent=0)
    print(len(E), 'entries;', sum(len(s['senses']) for s in S), 'senses')


if __name__ == '__main__':
    main()
