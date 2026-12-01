#!/usr/bin/env python3
"""Künzle (b-kun): derive a structured model from data/kun.json.

The display strings in kun.json carry the structure implicitly:
  first line            header (headword + paradigm)
  'n) ...'              start of sense n (1, 2, 2a ...)
  \x04⁠\x02lab:\x03 forms\x05   form line (grammatical label + attestations)
  \x0b...\x0c           grey text (references after a Greek equivalent; page)
  [↗ x] / ↗ x           cross references
This script turns each entry into
  {id, hw, header, page, notes[], greek[], xrefs[], senses[{n, def{fr,de}, notes[], greek[], forms[]}]}
where forms[] = {label, morph{}, att[{text, loci[], var[{ms,text}], note}]}.

usage: python3 tools/kun/kunstruct.py [--out data/kun-struct.json] [hw ...]
"""
import json, re, sys, unicodedata

ARM = re.compile(r'[Ա-և]')
GRK = re.compile(r'[Ͱ-Ͽἀ-῿]')
BOOK = r'(?:Mt|Mk|Lk|Jh)'
VERSE = r'\d+(?:[a-d]|E|M|mg)*(?:-\d+)?'
LOCUS = re.compile(r'(?:(' + BOOK + r')\s*)?(\d+),(' + VERSE + r'(?:[.]' + VERSE + r')*)')
REFSTART = re.compile(r'(?<![\wԱ-և])' + BOOK + r'\s*\d+,\d')
SENSE = re.compile(r'^(\d{1,2}[a-d]?)\)\s+')
PAGE = re.compile(r'\n*\x0bp\. (\d+)(?:[–-](\d+))?\x0c\s*$')
XREF_ONLY = re.compile(r'^\s*\[?\s*(?:cf\.\s*)?↗')
CTRL = re.compile(r'[\x01-\x08\x0b-\x1f⁠-]')


def clean(s):
    s = s.replace('', '').replace('', '')
    s = re.sub(r'\x02([^\x03]*)\x03', r'\1', s)
    return CTRL.sub('', s).strip()


def split_top(s, sep=';'):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch in '([':
            depth += 1
        elif ch in ')]':
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]


def expand_loci(s, book=None):
    """'Mt 5,18.20; 6,2 Mk 1,3' -> ['Mt 5,18','Mt 5,20','Mt 6,2','Mk 1,3']"""
    out = []
    for m in LOCUS.finditer(s):
        b = m.group(1) or book
        book = b
        ch = m.group(2)
        for v in m.group(3).split('.'):
            if v:
                out.append(f'{b} {ch},{v}' if b else f'{ch},{v}')
    return out, book


VAR = re.compile(r'\(\s*(M|E|E\.mg|M\.mg|mg|D|Θ|D\.Θ)\s*:\s*([^()]*(?:\([^()]*\)[^()]*)*)\)')


def parse_chunk(c, book):
    """one ';'-separated piece of a form line -> attestation dict or loci continuation"""
    sense = None
    m = SENSE.match(c)
    if m:
        sense, c = m.group(1), c[m.end():]
    var = [{'ms': v.group(1), 'text': clean(v.group(2))} for v in VAR.finditer(c)]
    body = VAR.sub('', c)
    k = REFSTART.search(body)
    if k is None:
        # bare continuation of loci ("13,41" or "12,2.4") or text without book
        lm = re.search(r'(?<![\wԱ-և])\d+,\d', body)
        if lm and not ARM.search(body[lm.start():]):
            text, locs = body[:lm.start()], body[lm.start():]
        else:
            text, locs = body, ''
    else:
        text, locs = body[:k.start()], body[k.start():]
    loci, book = expand_loci(locs, book)
    note = None
    rest = LOCUS.sub('', locs)
    rest = re.sub(r'\b' + BOOK + r'\b', '', rest)
    rest = clean(rest).strip(' ;,.')
    if rest:
        note = rest
    t = clean(text).rstrip(' :')
    xr = xrefs_of(t)
    t = re.sub(r'\s*\[↗[^\]]*\]', '', t).strip()
    a = {'sense': sense, 'text': t, 'loci': loci, 'var': var, 'note': note}
    if xr: a['xref'] = xr
    return a, book


MORPH = [
    (r'^(1|2|3)\.', 'person', {'1': 'first', '2': 'second', '3': 'third'}),
    (r'\b(sg|pl)\b', 'number', {'sg': 'singular', 'pl': 'plural'}),
    (r'\b(ind|coni|ipv|exhort)\b', 'mood', {'ind': 'indicative', 'coni': 'subjunctive', 'ipv': 'imperative', 'exhort': 'exhortative'}),
    (r'\b(prs|aor|ipf)\b', 'tense', {'prs': 'present', 'aor': 'aorist', 'ipf': 'imperfect'}),
    (r'\.(a|p)(?:\.|\*|$)', 'voice', {'a': 'active', 'p': 'mediopassive'}),
    (r'\b(n|g|d|ac|ab|istr|loc|voc)\.(?:sg|pl)', 'case', {'n': 'nominative', 'g': 'genitive', 'd': 'dative', 'ac': 'accusative', 'ab': 'ablative', 'istr': 'instrumental', 'loc': 'locative', 'voc': 'vocative'}),
]


def morph(label):
    m = {}
    for rx, key, vals in MORPH:
        x = re.search(rx, label)
        if x:
            m[key] = vals[x.group(1)]
    if label.startswith('inf'):
        m['verbForm'] = 'infinitive'
    if re.match(r'ptz\s*I', label):
        m['verbForm'] = 'participle'
        p = re.match(r'ptz\s*(I{1,3})', label)
        m['participle'] = p.group(1)
    if '*' in label:
        m['variantOnly'] = True   # Künzle '*': form listed for the other manuscript
    if 'unfl' in label:
        m['uninflected'] = True
    return m


AV = {'ա': 'a', 'բ': 'b', 'գ': 'c', 'դ': 'd'}


def fixv(s):
    # verse sub-letters that build.py transliterated by mistake: 13,9Mա.բ -> 13,9Ma.b
    s = re.sub(r'(\d+,\d+[EM]?)((?:\.?[աբգդ])+)(?![\u0531-\u0587])',
               lambda m: m.group(1) + ''.join(AV.get(c, c) for c in m.group(2)), s)
    return s.replace('Ձհ.', 'Jh.')


def parse_form_line(line, book=None):
    lm = re.match(r'\x04⁠?\x02([^\x03]*?):?\x03\s*(.*?)\x05?$', line, re.S)
    if not lm:
        return None
    label, body = lm.group(1).strip().rstrip(':'), fixv(lm.group(2))
    atts, book = [], None
    for c in split_top(body):
        a, book = parse_chunk(c, book)
        if atts and not a['text'] and not a['var'] and a['loci'] and a['sense'] is None:
            atts[-1]['loci'] += a['loci']          # "…Mt 12,2; 13,41" continuation
            continue
        atts.append(a)
    for a in atts:
        if not a['var']: del a['var']
        if not a['note']: del a['note']
        if a['sense'] is None: del a['sense']
    return {'label': label, 'morph': morph(label), 'att': atts}


def greek_line(fr):
    """'GREEK.\x0bMt 1,2\x0c' or 'GREEK: refs' -> {gr, loci}"""
    g = re.match(r'^([^\x0b]*?)\s*[:.]?\s*\x0b([^\x0c]*)\x0c\s*\.?$', fr)
    if g and GRK.search(g.group(1)) and not ARM.search(g.group(1)):
        loci, _ = expand_loci(g.group(2))
        return {'gr': clean(g.group(1)).rstrip(':. '), 'loci': loci, 'raw': clean(fr)}
    return None


def xrefs_of(s):
    out = []
    for m in re.finditer(r'↗\s*((?:\d\.)?-?[Ա-և][Ա-և՚-՟\-]*-?)(?:\.(\d+[a-z]?)\.?)?', s):
        out.append({'to': m.group(1), 'sense': m.group(2)} if m.group(2) else {'to': m.group(1)})
    for m in re.finditer(r'(-?[Ա-և][Ա-և՚-՟\-]*)(?:\.(\d+[a-z]?)\.?)?\s*↗', s):
        d = {'to': m.group(1)}
        if m.group(2): d['sense'] = m.group(2)
        if d not in out: out.append(d)
    return out


def struct_entry(i, e):
    hw, fr = e[0], e[1]
    de = (e[3] or {}).get('de') if len(e) > 3 and isinstance(e[3], dict) else None
    pg = PAGE.search(fr)
    page = [int(pg.group(1)), int(pg.group(2) or pg.group(1))] if pg else None
    frl = PAGE.sub('', fr).split('\n')
    del_ = PAGE.sub('', de).split('\n') if de else frl
    if len(del_) != len(frl):
        del_ = frl
    ent = {'id': i, 'hw': hw, 'header': clean(frl[0]), 'page': page,
           'notes': [], 'greek': [], 'xrefs': [], 'senses': []}
    cur = None     # current sense dict or None (= general part)

    def tgt():
        return cur if cur is not None else ent

    for ln_fr, ln_de in zip(frl[1:], del_[1:]):
        if not ln_fr.strip():
            continue
        if ln_fr.startswith('\x04'):
            f = parse_form_line(ln_fr)
            if f:
                tgt().setdefault('forms', []).append(f)
            continue
        m = SENSE.match(ln_fr)
        if m:
            md = SENSE.match(ln_de)
            cur = {'n': m.group(1),
                   'def': {'fr': clean(ln_fr[m.end():]), 'de': clean(ln_de[md.end():] if md else ln_de)},
                   'notes': [], 'greek': [], 'forms': []}
            ent['senses'].append(cur)
            continue
        if XREF_ONLY.match(ln_fr):
            ent['xrefs'] += [x for x in xrefs_of(ln_fr) if x not in ent['xrefs']]
            continue
        g = greek_line(ln_fr)
        if not g and GRK.search(ln_fr) and not ARM.search(ln_fr) and not re.search(r"'", ln_fr):
            g = {'gr': clean(ln_fr).rstrip('. '), 'loci': expand_loci(ln_fr)[0], 'raw': clean(ln_fr)}
        if g:
            tgt()['greek'].append(g)
            continue
        note = {'fr': clean(ln_fr)}
        if ln_de != ln_fr:
            note['de'] = clean(ln_de)
        tgt()['notes'].append(note)
    # first general note = definition when there are no senses
    if not ent['senses'] and ent['notes']:
        ent['def'] = ent['notes'].pop(0)
    for s in ent['senses']:
        for k in ('notes', 'greek', 'forms'):
            if not s[k]: del s[k]
    for k in ('notes', 'greek', 'xrefs', 'senses'):
        if not ent[k]: del ent[k]
    return ent


def main():
    a = sys.argv[1:]
    out = None
    if a[:1] == ['--out']:
        out, a = a[1], a[2:]
    E = json.load(open('data/kun.json'))['entries']
    res = [struct_entry(i, e) for i, e in enumerate(E) if not a or e[0] in a]
    if out:
        json.dump({'id': 'b-kun', 'source': 'B. O. Künzle, Das altarmenische Evangelium, Teil II: Lexikon (Bern 1984)',
                   'entries': res}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
        print(len(res), 'entries ->', out)
    else:
        print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
