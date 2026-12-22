#!/usr/bin/env python3
"""Tchoubinof 1840 (b-tch): build cards from page sources (tools/tch/src/pNNN.txt),
merge them into data/tch.json and the structured model data/tch-struct.json
(input of tools/tch/rdf.py), and print a proofreading report against
b-kac (Чубинашвили 1887) and b-agwb (AGWB).

Source format (blocks separated by blank lines; '#' = comment):
  = <headword> | <page or page–page>     '2.აბზინდა' = homonym 2 (LexEikôn numbering)
  H <header>                 headword, variants, (etymology), grammatical label
  G <gloss>                  general gloss (sense 0)
  G#n <gloss>                numbered sense n; may start with (forms) and _label_
  X <Georgian> | {ru|fr}     phrase / example with translation (under the last G)
  F <label> | <form> | {ru|fr}   derived form (p. p. …) with translation (under the last G)
  R <↗ …>                    cross reference of the book (bottom of the card)
Inline: {ru|fr} = Russian/French pair, _…_ = label (grey italic), [[…]] = locus (grey).
  ⟨W⟩  = W is a link to the card W (month table under თთუ̂ე); the line gets ↗ in front.
  ⟦X⇐Y⟧ = misprint corrected: the book prints Y, the data carry X; the card shows X (coloured)
         and «(Lê, Y Tchoub 1840)»; a label: _⟦adj.⇐adt.⟧_ (in the header the note follows the chip).

usage: build.py [-n] src/p002.txt [...]   (-n: dry run, print cards and report only)
"""
import json, re, sys, os, unicodedata, difflib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DATA = os.path.join(ROOT, 'data')
KA = re.compile(r'[\u10a0-\u10ff\u0302]+(?:-[\u10a0-\u10ff\u0302]+)*')   # \u0302: უ̂ of the book
ETY = re.compile(r'\b(arm|pers|per|grec|gr|lat|hébr|hebr|ar|arab|turc|tat|tatar)\.\s*')
ETYL = {'arm': 'hy', 'pers': 'fa', 'per': 'fa', 'ar': 'ar', 'gr': 'grc', 'grec': 'grc', 'lat': 'la', 'hébr': 'he', 'hebr': 'he', 'arab': 'ar', 'turc': 'tr', 'tat': 'tt', 'tatar': 'tt'}
POS = {'n. s.': 'noun', 'n. act.': 'noun', 'adj.': 'adjective', 'v. a.': 'verb', 'v. act.': 'verb',
       'v. n.': 'verb', 'v. r.': 'verb', 'interj.': 'interjection', 'interj. pop.': 'interjection',
       'adv.': 'adverb', 'pron.': 'pronoun', 'conj.': 'conjunction', 'praep.': 'preposition',
       'v. tr.': 'verb', 'n. s. act.': 'noun', 'inter': 'interjection', 'inter.': 'interjection', 'int.': 'interjection', 'prép.': 'preposition', 'conj.': 'conjunction', 'v.': 'verb', 'n. a.': 'verb', 'p.': 'verb', 'r.': 'verb', 'n.': 'verb', 'part. nég.': 'particle', 'part.': 'particle', 'adj. num.': 'numeral', 'adj. poss.': 'adjective', 'v. imp.': 'verb', 'v. trans.': 'verb', 'v. p.': 'verb', 'prép. insép.': 'preposition'}   # 'v. r. et p.', 'v. n. et r.'


def pair(s, lang):
    def f(m):
        ru, fr = m.group(1), m.group(2)
        return {'ru': ru, 'fr': fr, 'bo': ru + ' / \ue002' + fr + '\ue003'}[lang]
    return re.sub(r'\{([^{}|]*)\|([^{}]*)\}', f, s)


def mark(s, lang):
    s = pair(s, lang)
    s = re.sub(r'_([^_]+)_', '\x02\\1\x03', s)
    s = re.sub(r'\[\[([^\]]+)\]\]', '\x0b\\1\x0c', s)
    return s


def plain(s):
    return re.sub(r'\[\[([^\]]+)\]\]', r'\1', re.sub(r'_([^_]+)_', r'\1', s))


def parse(path):
    blocks, cur = [], None
    for ln in open(path, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if not ln.strip() or ln.startswith('#'):
            continue
        tag, _, rest = ln.partition(' ')
        if tag == '=':
            hw, _, pg = rest.partition('|')
            a, _, b = pg.strip().partition('–')
            cur = {'hw': hw.strip(), 'page': [int(a), int(b or a)], 'lines': []}
            blocks.append(cur)
        else:
            cur['lines'].append((tag, rest))
    return blocks


def forms_of(raw):
    """'ავიბანაკებ, — ბი, ავებანაკები' -> [{'ka': 'ავიბანაკებ'}, {'ka': 'ავიბანაკები', 'abbr': '— ბი'}, …]
    Chubinov's '— X' replaces the end of the preceding form from the last occurrence of X's first letter."""
    out = []
    for part in [x.strip() for x in raw.split(',') if x.strip()]:
        m = re.match(r'^[—–-]\s*([\u10a0-\u10ff]+)$', part)
        if m and out:
            prev, x = out[-1]['ka'], m.group(1)
            i = prev.rfind(x[0])
            out.append({'ka': (prev[:i] if i >= 0 else prev) + x, 'abbr': part})
        else:
            out += [{'ka': w} for w in KA.findall(part)]
    return out


def labels(s):
    return [m.strip() for m in re.findall(r'_([^_]+)_', s)]


def pos_ok(lb):
    return all(x.strip() in POS for x in lb.split(' et '))


def script_lang(form, lang):
    """the etymon's script wins over the book's label (ამაო: «ar.» before Armenian ամայի)"""
    if re.search(r'[\u0531-\u0587]', form): return 'hy'
    if re.search(r'[\u0370-\u03ff\u1f00-\u1fff]', form): return 'grc'
    if re.search(r'[\u0590-\u05ff]', form): return 'he'
    return lang


def etyma(h):
    out = []
    for m in re.finditer(r'\{\{(\w+)\.\s*([^\s]+)', h):   # {{ar. عدل Justitia …}}: first etymon
        if m.group(1) in ETYL:
            out.append({'lang': ETYL[m.group(1)], 'abbr': m.group(1) + '.', 'form': m.group(2)})
    h = re.sub(r'\{\{.*?\}\}', '', h)
    for m in re.finditer(r'\(([^()]*\b(?:arm|pers|per|grec|gr|lat|hébr|hebr|ar|arab|turc|tat|tatar)\.[^()]*)\)', h):
        parts = ETY.split(m.group(1))
        for i in range(1, len(parts) - 1, 2):
            if parts[i + 1].strip(' ,'):
                out.append({'lang': script_lang(parts[i + 1], ETYL[parts[i]]), 'abbr': parts[i] + '.', 'form': parts[i + 1].strip(' ,')})
    return out


SIC = re.compile('_?\u27e6([^\u27e7\u21d0]*)\u21d0([^\u27e7]*)\u27e7_?')   # _⟦corrected⇐printed⟧_
SIC_NOTE = "\ue062corr. Lê\ue066{}\ue067\ue063"   # app: corrected text \ue060…\ue061 coloured; «(corr. Lê)» shows the printed reading (struck through) on click


def unsic(s):
    return SIC.sub(lambda m: m.group(0)[0] * (m.group(0)[0] == '_') + m.group(1) + '_' * m.group(0).endswith('_'), s)


def sic(s):
    def f(m):
        u = '_' if m.group(0).startswith('_') else ''
        return '\ue060' + u + m.group(1) + u + '\ue061 ' + SIC_NOTE.format(m.group(2))
    return SIC.sub(f, s)


LINK = re.compile('⟨([^⟩]*)⟩')


def struct(b):
    links = [w for t, r in b['lines'] for w in LINK.findall(r)]
    b = dict(b, lines=[(t, LINK.sub(r'\1', unsic(r))) for t, r in b['lines']])
    hw = re.sub(r'^\d+\.', '', b['hw'])
    e = {'hw': b['hw'], 'lemma': hw, 'page': b['page'], 'senses': [], 'xrefs': [], 'scan': SCAN.get(b['hw'], [])}
    for tag, rest in b['lines']:
        if tag == 'H':
            e['header'] = plain(re.sub(r'\{\{(.*?)\}\}', r'(\1)', rest))
            head = re.sub(r'\([^()]*\)|\{\{.*?\}\}', '', rest)
            e['variants'] = [w for w in KA.findall(head) if w != hw]
            lb = labels(rest)
            e['plural'] = [w for w in KA.findall(rest.split('_plur._')[1].split('(')[0])] if '_plur._' in rest else []
            e['variants'] = [w for w in e['variants'] if w not in e['plural']]
            e['pos'] = [y.strip() for x in lb if pos_ok(x) for y in x.split(' et ')]
            e['etym'] = etyma(rest)
            fm = re.search(r'\(([^()]*)\)', rest)
            e['forms'] = forms_of(fm.group(1)) if fm and not ETY.search(fm.group(1)) else []
            e['forms_raw'] = fm.group(1) if fm and not ETY.search(fm.group(1)) else ''
        elif tag.startswith('G'):
            n = tag[2:] if tag.startswith('G#') else '0'
            fm = re.match(r'(?:_[^_]+_\s*)*\(([^()]*)\),?\s*', rest)
            s = {'n': n, 'raw': rest, 'pos': [y.strip() for x in labels(rest) if pos_ok(x) for y in x.split(' et ')],
                 'forms_raw': fm.group(1) if fm else '', 'forms': forms_of(fm.group(1)) if fm else [],
                 'def': {}, 'loci': re.findall(r'\[\[([^\]]+)\]\]', rest), 'ex': [], 'der': []}
            body = re.sub(r'\[\[[^\]]+\]\]', '', rest[fm.end():] if fm else rest)
            body = re.sub(r'_[^_]+_', '', body).strip(' .:')
            for lang in ('ru', 'fr'):
                d = pair(body, lang).strip(' :')
                if d.endswith('.') and len(re.split(r'[\s.]+', d.rstrip('.'))[-1]) > 4:
                    d = d[:-1]   # sentence period, not an abbreviation (напр., p. e.)
                s['def'][lang] = d
            e['senses'].append(s)
        if tag in ('X', 'F') and not e['senses']:   # phrase or form after a bare cross-reference
            e['senses'].append({'n': '0', 'raw': '', 'pos': [], 'forms_raw': '', 'forms': [], 'def': {'ru': '', 'fr': ''},
                                'loci': [], 'ex': [], 'der': []})
        if tag == 'X':
            ka, _, g = rest.partition(' | ')
            e['senses'][-1]['ex'].append({'ka': ka.strip(), 'ru': pair(g.strip(), 'ru'), 'fr': pair(g.strip(), 'fr'),
                                          'ka_ru': pair(ka.strip(), 'ru'), 'ka_fr': pair(ka.strip(), 'fr')})
        elif tag == 'F':
            lab, form, g = [x.strip() for x in rest.split('|', 2)]
            e['senses'][-1]['der'].append({'label': lab, 'ka': form, 'ru': pair(g, 'ru'), 'fr': pair(g, 'fr')})
        elif tag == 'M':
            ka, _, g = rest.partition(' | ')
            e.setdefault('members', []).append({'ka': ka.strip(), 'ru': pair(g.strip(), 'ru'), 'fr': pair(g.strip(), 'fr')})
        elif tag == 'R':
            e['xrefs'] += [x.strip() for x in re.sub(r'\[\[[^\]]*\]\]', '', rest).replace('↗', '').split(',') if x.strip()]
    e['xrefs'] += [w for w in links if w not in e['xrefs']]
    return e


SCAN = {}
for _f in sorted(__import__('glob').glob(os.path.join(os.path.dirname(__file__), 'scan', 't*.json'))):
    for _k, _v in json.load(open(_f, encoding='utf-8')).items():
        SCAN.setdefault(_k, []).extend(_v)


def card(b, lang):
    """Card text. Lines: header; POS label alone (shown as a chip, as in Crum); glosses / numbered senses;
    U+2063 + phrase ‘gloss’ (phrases and derived forms, Künzle's constructions); ↗; page + scan."""
    out = []
    for tag, rest in b['lines']:
        notes = [m.group(2) for m in SIC.finditer(rest)] if tag == 'H' else []
        rest = unsic(rest) if tag == 'H' else sic(rest)
        if LINK.search(rest):   # the app links \ue022…\ue023 (as its own ↗ references)
            rest = '↗ ' + LINK.sub('\ue022\\1\ue023', rest)
        if tag == 'H':
            # etymology -> its own grey span (\x0e…\x0f, etymon in \x10…\x11); POS -> chip line (as in Crum)
            ety = []
            def cut(m):
                ety.append(re.sub(r'((?:arm|pers|per|grec|gr|lat|hébr|hebr|ar|arab|turc|tat|tatar)\.)\s*([^,]+?)(?=\s+(?:arm|pers|per|grec|gr|lat|hébr|hebr|ar|arab|turc|tat|tatar)\.|,|$)',
                                  lambda n: n.group(1) + ' \x10' + n.group(2).strip() + '\x11' if n.group(2).strip() else n.group(1), m.group(1)))
                return ''
            h = re.sub(r'\s*\{\{(.*?)\}\}', lambda m: ety.append(re.sub(r'([\u0590-\u06ff][\u0590-\u06ff ]*[\u0590-\u06ff]|[\u0590-\u06ff])', '\x10\\1\x11', m.group(1))) or '', rest)
            h = re.sub(r'\s*\(([^()]*\b(?:arm|pers|per|grec|gr|lat|hébr|hebr|ar|arab|turc|tat|tatar)\.[^()]*)\)', cut, h)
            m = re.search(r',?\s*((?:_[^_]+_\s*)+)$', h)
            pos = ''
            if m and all(pos_ok(x) for x in labels(m.group(1))):
                h, pos = h[:m.start()], m.group(1).strip()
            out.append(mark(h.strip().rstrip(','), lang))
            tail = ' '.join(x for x in [mark(pos, lang) if pos else '', ' '.join(SIC_NOTE.format(n) for n in notes), ('\x0e' + '; '.join(ety) + '\x0f') if ety else ''] if x)
            if tail:
                out.append(tail)
            if b['hw'].endswith(SYN):
                out.append('\x02syn.\x03')
        elif tag.startswith('G'):
            n = tag[2:] if tag.startswith('G#') else ''
            rest = re.sub(r'\}\.(?=\s*(?:\[\[|$))', '}', rest)   # no full stop after a gloss (the card is a list)
            out.append((n + ') ' if n else '') + mark(rest, lang))
        elif tag in ('X', 'M'):
            ka, _, g = rest.partition(' | ')
            loc = ' '.join(re.findall(r'\[\[[^\]]+\]\]', g)); g = re.sub(r'\s*\[\[[^\]]+\]\]', '', g)
            out.append(f'\u2063{mark(ka.strip(), lang)}' + (f' ‘{mark(g.strip(), lang)}’' if g.strip() else '') + (' ' + mark(loc, lang) if loc else ''))
        elif tag == 'F':
            lab, form, g = [x.strip() for x in rest.split('|', 2)]
            out.append(f'\u2063\x02{lab}\x03 {form} ‘{mark(g, lang)}’')
    xr = [mark(sic(rest), lang) for tag, rest in b['lines'] if tag == 'R']
    out += xr
    a, c = b['page']
    sc = ';'.join(SCAN.get(b['hw'], []))   # scan fragments (tools/tch/scan.py), as for Payne Smith
    out += ['', '\x0bp. ' + (str(a) if a == c else f'{a}–{c}') + '\x0c' + (f'\x12{sc}\x13' if sc else '')]
    return '\n'.join(out)


# ---------- proofreading against b-kac (and b-agwb, only where data/agwb.json is present locally) ----------
# AGWB (Sarjveladze–Fähnrich) was removed from the site on 22.12.2026 at the request of the authors' heirs.
REFK = tuple(k for k in ('kac', 'agwb', 'ka') if os.path.exists(os.path.join(DATA, k + '.json')))
def norm(w):
    w = unicodedata.normalize('NFC', w).replace('უ\u0302', 'ვ').replace('ჳ', 'ვ').replace('ჲ', 'ი').replace('ჱ', 'ეი').replace('ჵ', 'ო')
    return w.replace('-', '')


def agwb_key(h):
    """AGWB lemma 'აბანო-ჲ' -> 'აბანო', 'აბედ-ი' -> 'აბედი' (citation form of Chubinov)"""
    h = h.split(',')[0].strip()
    h = re.sub(r'-ჲ$', '', h)
    return norm(h)


def refs():
    R = {}
    for k in REFK:
        E = json.load(open(os.path.join(DATA, k + '.json'), encoding='utf-8'))['entries']
        hw = {}
        for e in E:
            key = agwb_key(e[0]) if k == 'agwb' else norm(re.sub(r'^\d+\.', '', e[0]))
            hw.setdefault(key, []).append(e[0])
        toks = set()
        for e in E:
            toks.update(agwb_key(w) if k == 'agwb' else norm(w) for w in KA.findall(e[0] + ' ' + (e[1] or '')))
        R[k] = (hw, toks)
    R['_all'] = sorted(set().union(*(R[k][1] for k in REFK)))
    return R


def check(e, R):
    cands = [norm(w) for w in [e['lemma']] + e.get('variants', [])]
    res = {k: [h for c in cands for h in R[k][0].get(c, [])] for k in REFK if k != 'ka'}
    res['unknown'] = []
    words = set()
    for w in KA.findall(e.get('header', '')):
        words.add(w)
    for f in e.get('forms', []):
        words.add(f['ka'])
    for s in e['senses']:
        words.update(f['ka'] for f in s['forms'])
        for x in s['ex']:
            words.update(KA.findall(x['ka']))
        for d in s['der']:
            words.add(d['ka'])
    for w in sorted(words):
        n = norm(w)
        if not any(n in R[k][1] or n in R[k][0] for k in REFK):
            res['unknown'].append(w)
            near = difflib.get_close_matches(n, [t for t in R['_all'] if t[:2] == n[:2]], 2, 0.85)
            if near:
                res.setdefault('near', {})[w] = near
    return res


IDRE = re.compile(r',\s*(id|et)\.?\s*(\[\[[^\]]*\]\])?\s*$')


def inherit(blocks):
    """Stubs «X, id.» / «X, et» carry no gloss of their own: give them a ↗ arrow
    to the neighbour they refer to (previous for id., next for et)."""
    def bare(b):
        return not any(t in ('G', 'X', 'F', 'R') or t.startswith('G#') for t, _ in b['lines'])
    def h(b):
        return next((r for t, r in b['lines'] if t == 'H'), '')
    for i, b in enumerate(blocks):
        m = IDRE.search(h(b))
        if not m or not bare(b):
            continue
        d = -1 if m.group(1) == 'id' else 1
        k = i + d
        while 0 <= k < len(blocks) and bare(blocks[k]) and IDRE.search(h(blocks[k])):
            k += d
        if 0 <= k < len(blocks):
            b['lines'] = b['lines'] + [('R', '↗ ' + re.sub(r'^\d+\.', '', blocks[k]['hw']))]

SYN = ' (syn.)'


def syn_links(blocks):
    """Synonym groups (appendix, «X (syn.)»): ↗ from the group to the members found in the
    dictionary, and one «syn. ↗ X · ↗ Y» line in each member's entry linking only to
    its group cards (shown without «(syn.)»)."""
    main = {}
    for b in blocks:
        if not b['hw'].endswith(SYN):
            main.setdefault(re.sub(r'^\d+\.', '', b['hw']), b)
    acc = {}
    for g in blocks:
        if not g['hw'].endswith(SYN):
            continue
        words = []
        for t, r in g['lines']:
            if t == 'H':
                words += KA.findall(re.sub(r'\{\{.*?\}\}|\([^()]*\)|_[^_]*_', '', r))
            elif t == 'M':
                words += KA.findall(r.partition(' | ')[0])
        seen = []
        for w in words:
            if w in main and w not in seen:
                seen.append(w)
        if seen:
            g['lines'] = g['lines'] + [('R', ', '.join('↗ ' + w for w in seen))]
        gk = re.sub(r'^\d+\.', '', g['hw'])
        for w in seen:
            a = acc.setdefault(w, ([], []))
            a[0].extend(x for x in seen if x != w and x not in a[0])
            if gk not in a[1]:
                a[1].append(gk)
    for w, (ws, gs) in acc.items():
        main[w]['lines'] = main[w]['lines'] + [('R', '\x02syn.\x03 ' + ' · '.join('↗ ' + x for x in gs))]

def main(argv):
    dry = '-n' in argv
    files = [a for a in argv if a != '-n']
    blocks = [b for f in files for b in parse(f if os.path.isabs(f) else os.path.join(os.path.dirname(__file__), f)
                                               if not os.path.exists(f) else f)]
    inherit(blocks)
    syn_links(blocks)
    R = refs()
    entries, model, report = [], [], []
    for b in blocks:
        e = struct(b)
        e['check'] = check(e, R)
        ru, fr, bo = card(b, 'ru'), card(b, 'fr'), card(b, 'bo')
        entries.append([b['hw'], ru, None, {'pair': ['Ru', 'Fr'], 'de': fr, 'bo': bo}])
        model.append(e)
        c = e['check']
        report.append(f"{b['hw']:<18} kac:{'+' if c['kac'] else '−'}  agwb:{'+' if c.get('agwb') else '−'}"
                      + (f"  ? {', '.join(w + ('≈' + '/'.join(c['near'][w]) if w in c.get('near', {}) else '') for w in c['unknown'])}"
                         if c['unknown'] else ''))
    if dry:
        for x in entries:
            print('────', x[0]); print(x[3]['bo'].replace('\x0b', '‹').replace('\x0c', '›')
                                    .replace('\x02', '').replace('\x03', '').replace('\x04⁠', '  ').replace('\x05', ''))
    print('\n'.join(report))
    if dry:
        return
    jp, sp = os.path.join(DATA, 'tch.json'), os.path.join(DATA, 'tch-struct.json')
    D = json.load(open(jp, encoding='utf-8')) if os.path.exists(jp) else {
        'id': 'b-tch', 'name': 'Чубинов / Tchoubinof 1840 (груз.–рус.–фр.)', 'lang': 'ka', 'entries': []}
    S = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else []
    new = {(e['hw'], tuple(e['page'])) for e in model}
    keep = [i for i, s in enumerate(S) if (s['hw'], tuple(s['page'])) not in new]
    D['entries'] = [D['entries'][i] for i in keep] + entries
    S = [S[i] for i in keep] + model
    order = sorted(range(len(S)), key=lambda i: (S[i]['page'][0], i))
    D['entries'] = [D['entries'][i] for i in order]
    S = [S[i] for i in order]
    json.dump(D, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(S, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(entries)} entries -> data/tch.json ({len(D["entries"])} total), data/tch-struct.json')


if __name__ == '__main__':
    main(sys.argv[1:])
