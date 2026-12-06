"""Jastrow, A Dictionary of the Targumim, the Talmud Babli and Yerushalmi, and the Midrashic Literature
(London/New York 1903) -> data/jas.json

Source: Sefaria digitization ("London, Luzac, 1903", digitized by Sefaria, Public Domain), fetched entry by
entry from the Sefaria API (/api/v3/texts/Jastrow, <hw>) into RAW/NN.jsonl ({ref, text, next}).
Usage: python3 tools/jas/build.py RAW_DIR
Card markup: \x02label\x03 (grammar, stems), \x0b…\x0c (source references), X ↗ (cross-reference to Jastrow),
senses '1) …' on own lines, stems (Pi., Hif., Ithpa. …) on own lines.  e[3].tg = 'arc' (ch.) / 'mix' (h. a. ch.).
"""
import glob, html, json, re, sys

RAW = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/jas/raw3'
ROM = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10}
SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789')
STEM = r'(?:Pi|Pa|Po|Pu|Pil|Pilp|Nif|Nithpa|Nithpol|Hif|Hof|Hithpa|Hithpol|Hithpalp|Hithpe|Ithpa|Ithpe|Ithpol|Ithpalp|Itpa|Ittaf|Af|Shaf|Ishtaf|Pe|Peal|Ethpa|Ethpe|Pass|Part|Polel|Pilpel|Ithp|Hithp|Nithp)\.?'


def hw_key(ref):
    h = ref.split(', ', 1)[1].strip()
    n = None
    m = re.match(r'^(.*?)\s+([IVX]+)\s*$', h)
    if m and m.group(2) in ROM:
        h, n = m.group(1), ROM[m.group(2)]
    m = re.match(r'^(.*?)\s*([⁰¹²³⁴⁵⁶⁷⁸⁹]+)$', h)
    sup = None
    if m:
        h, sup = m.group(1), int(m.group(2).translate(SUP))
        m = re.match(r'^(.*?)\s+([IVX]+)\s*$', h)
        if m and m.group(2) in ROM:
            h, n = m.group(1), ROM[m.group(2)]
    h = h.lstrip('*').strip()
    return h, n, sup


def conv(t, srcs=None):
    """Sefaria HTML of one entry -> card text (headword dropped); srcs collects the Sefaria refs of the
    source references in order of appearance"""
    srcs = [] if srcs is None else srcs
    t = t.replace('\n', ' ')
    t = re.sub(r'^\s*\*?\s*<strong[^>]*>.*?</strong>\s*,?\s*', '', t, count=1)
    t = re.sub(r'<strong[^>]*>\s*</strong>\s*,?', '', t)
    t = re.sub(r'<br\s*/?>(?:\s|&nbsp;|\u00a0)*', '\n', t)
    # stems written <strong>Ithpa.</strong> - <strong>form</strong>
    t = re.sub(r'<strong>\s*([A-Z][a-z]+\.(?:\s*[a-z]+\.)?)\s*</strong>\s*[-–—]?\s*', lambda m: '\x02' + m.group(1) + '\x03 ', t)
    # cross-references to Jastrow: <a … data-ref="Jastrow, X 1">label</a>
    def jref(m):
        lab = re.sub(r'<[^>]+>', '', m.group(2)).strip()
        h, n, _ = hw_key('Jastrow, ' + re.sub(r'\s+\d+$', '', m.group(1)))
        sup = '¹²³⁴⁵⁶⁷⁸⁹'[n - 1] if n and n <= 9 else ''
        if re.search(r'[א-ת]', lab):
            m2 = re.match(r'^(.*?)\s+([IVX]+)$', lab)
            if m2 and m2.group(2) in ROM:
                lab = m2.group(1) + '¹²³⁴⁵⁶⁷⁸⁹'[ROM[m2.group(2)] - 1]
            return lab + ' ↗'
        return lab + ' (' + h + sup + ' ↗)'
    t = re.sub(r'<a[^>]*data-ref="Jastrow, ([^"]*)"[^>]*>(.*?)</a>', jref, t)
    def sref(m):
        lab = re.sub(r'<[^>]+>', '', m.group(2))
        srcs.append(html.unescape(m.group(1)))
        return '\x0b' + lab + '\x0c'
    t = re.sub(r'<a[^>]*?data-ref="([^"]*)"[^>]*>(.*?)</a>', sref, t)
    t = re.sub(r'<a[^>]*>(.*?)</a>', r'\1', t)
    t = re.sub(r'<strong[^>]*>(.*?)</strong>', r'\1', t)
    # senses: <b>1)</b>, <b>—2)</b>
    t = re.sub(r'\s*<b>\s*[—–-]?\s*(\d{1,2}\))\s*</b>\s*', r'\n\1 ', t)
    # verb stems: <i>—Pi.</i>, <i>—Hithpa.</i>
    t = re.sub(r'\s*<i>\s*[—–]\s*(' + STEM + r')\s*</i>\s*', lambda m: '\n\x02' + m.group(1) + '\x03 ', t)
    t = re.sub(r'<b>(.*?)</b>', r'\1', t)
    t = re.sub(r'<i>(.*?)</i>', r'\1', t)
    t = re.sub(r'<sup>(.*?)</sup>', r'\1', t)
    t = re.sub(r'<[^>]+>', '', t)
    t = html.unescape(t)
    t = re.sub(r'[ \t ]+', ' ', t)
    t = '\n'.join(l.strip() for l in t.split('\n'))
    t = re.sub(r'\n{2,}', '\n', t).strip()
    # grammar labels in the head line (before the first gloss)
    first, _, rest = t.partition('\n')
    first = re.sub(r'^[\s,]+', '', first)
    first = re.sub(r'(?<![\w\x02])((?:pr\. n\.(?: [mfp]l?\.)?|b\. h\.|ch\.|h\.|m\.|f\.|pl\.|adj\.|adv\.|part\.|prep\.|conj\.|interj\.|denom\.)(?:\s*(?:a\.|=)?\s*(?:ch\.|h\.|m\.|f\.|pl\.))*)(?![\w])',
                   lambda m: '\x02' + m.group(1) + '\x03', first)
    return first + ('\n' + rest if rest else '')


def lang_tag(t):
    """language code: text between the headword(s) and the first gloss"""
    head = re.sub(r'^\s*(<strong[^>]*>.*?</strong>[\s,]*)+', '', t.replace('\n', ' '))
    head = re.split(r'<i>|<b>|<br', head, maxsplit=1)[0]
    head = re.sub(r'<[^>]+>', '', head)[:160]
    ch = re.search(r'(?<![a-z])ch\.', head)
    h = re.search(r'(?<![a-z])h\.', head)
    if ch and h:
        return 'mix'
    if ch:
        return 'arc'
    return None


XR = re.compile(r'([\u05D0-\u05EA][\u05D0-\u05EA\u0591-\u05C7\u05F3¹²³⁴⁵⁶⁷⁸⁹]*)\s↗')
LAB = re.compile(r'\x02([^\x03]*)\x03')
POS = {'m.': ('noun', 'masculine'), 'f.': ('noun', 'feminine'), 'adj.': ('adjective', None), 'adv.': ('adverb', None),
       'prep.': ('preposition', None), 'conj.': ('conjunction', None), 'interj.': ('interjection', None),
       'pr. n.': ('properNoun', None), 'pr. n. m.': ('properNoun', 'masculine'), 'pr. n. f.': ('properNoun', 'feminine'),
       'pr. n. pl.': ('properNoun', None)}


def clean(s):
    return re.sub(r'\s+', ' ', re.sub(r'[\x02\x03\x0b\x0c]', '', s)).strip()


def struct(hw, lemma, alts, card, srcs, tg, ref):
    """Chubinov/Künzle-style structure of a card: header (forms, labels, root/etymology) and senses
    (number or verbal stem, definition, sources with Sefaria refs, cross-references)"""
    lines = card.split('\n')
    head, body = lines[0], lines[1:]
    k = 0
    def take(line):
        nonlocal k
        n = line.count('\x0b')
        r = srcs[k:k + n]; k += n
        return r
    labels = [l.strip() for l in LAB.findall(head)]
    pos, gen = [], []
    for l in labels:
        if l in POS:
            p, g = POS[l]
            pos.append(p)
            if g: gen.append(g)
    root = re.findall(r'√\s*([א-ת֑-ׇ]+)', head)
    E = {'hw': hw, 'lemma': lemma, 'alt': alts, 'lang': {'arc': ['arc'], 'mix': ['arc', 'he']}.get(tg, ['he']),
         'labels': labels, 'pos': pos, 'gender': gen, 'root': root[0] if root else '',
         'header': clean(head), 'headSrc': take(head), 'xrefs': XR.findall(clean(head)),
         'senses': [], 'sefaria': ref}
    # the head line already holds a gloss when there are no numbered senses / stems
    if not body:
        E['senses'].append({'n': '0', 'stem': '', 'def': E['header'], 'src': E['headSrc'], 'xrefs': E['xrefs']})
    stem = ''; fm = None
    for i, l in enumerate(body):
        m = re.match(r'^(\d{1,2})\)\s*(.*)$', l)
        st = re.match(r'^\x02([^\x03]*)\x03\s*(.*)$', l)
        if st and not m:
            stem = st.group(1).strip(); txt = st.group(2); num = stem
            fm = re.match(r'^([\u05D0-\u05EA][\u05D0-\u05EA\u0591-\u05C7\u05F3]*)', clean(txt))
        elif m:
            num = (stem + ' ' if stem else '') + m.group(1); txt = m.group(2)
        else:
            num = str(i + 1); txt = l
        sf = fm.group(1) if (st and not m and fm) else ''
        E['senses'].append({'n': num, 'stem': stem, 'stemForm': sf, 'def': clean(txt), 'src': take(l), 'xrefs': XR.findall(clean(txt))})
        fm = None
    return E


def main():
    seen, rows, ST = set(), [], []
    for f in sorted(glob.glob(RAW + '/*.jsonl')):
        for line in open(f, encoding='utf-8'):
            r = json.loads(line)
            if r['ref'] in seen or not r.get('text'):
                continue
            seen.add(r['ref'])
            t = r['text'][0] if isinstance(r['text'], list) else r['text']
            if isinstance(t, list):
                t = ' '.join(x for x in t if isinstance(x, str))
            h, n, sup = hw_key(r['ref'])
            lead = re.match(r'^\s*\*?\s*(?:<strong[^>]*>[^<]*</strong>[\s,]*)+', t)
            alts = [a for a in re.findall(r'<strong[^>]*>(.*?)</strong>', lead.group(0))[1:] if a.strip()] if lead else []
            srcs = []
            card = conv(t, srcs)
            num = n if n else (sup if sup else None)
            hw = (f'{num}.' if num else '') + h
            if sup and n:
                hw = f'{n}.{h}'
            meta = {}
            tg = lang_tag(t)
            if tg:
                meta['tg'] = tg
            if alts:
                meta['alt'] = alts
            rows.append([hw, card, None, meta or None])
            ST.append(struct(hw, h, alts, card, srcs, tg, r['ref']))
    # homographs: number all entries of one headword in the order of the book
    import collections
    base = [re.sub(r'^\d+\.', '', r[0]) for r in rows]
    cnt = collections.Counter(base); seq = collections.Counter()
    for r, b, st in zip(rows, base, ST):
        if cnt[b] > 1:
            seq[b] += 1; r[0] = f'{seq[b]}.{b}'; st['n'] = seq[b]
        else:
            r[0] = b; st['n'] = 0
        st['hw'] = r[0]
    json.dump(ST, open('data/jas-struct.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    out = {'id': 'b-jas', 'name': 'Jastrow, A Dictionary of the Targumim, the Talmud Babli and Yerushalmi, and the Midrashic Literature',
           'lang': 'he', 'entries': rows}
    json.dump(out, open('data/jas.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(rows), 'entries -> data/jas.json')


if __name__ == '__main__':
    main()
