"""Hübschmann article text -> LexEikôn card lines (rules: tools/hub/RULES.md).

The book's order is kept (an OCR text is too noisy to move glosses away from their words);
only the layout changes, with the codes of b-brk:
  \x02…\x03  mark in a circle: stem (i-St.), source language (syr., np., gr. …)
  \x0b…\x0c  loci, grey sans (Lev. 11, 22 · FB. 242,11 · MX. 30)
  \x0e…\x0f  the book's discussion, grey
Lines: [stem] · Armenian meaning with loci · one line per equation (= syr. …, = np. …) ·
discussion.  Syriac with a Brockelmann match: the OCR of the Hebrew-letter form is replaced by
Brockelmann's headword, with 'Brockelmann p. N' grey.
"""
import re

LANGS = (r'(?:syr|phl|pers|np|mp|ap|gr|arab|zd|aw|skr|lat|hebr|aram|bal|afgh|kurd|oss|georg|'
         r'türk|osm|pehl|päz|sogd|ar|gd|ai|altp|npers|mpers|jüd|chald|assyr|ass|mand|äth|kopt)')
OPEN, CLOSE = '‘“"\'*„', '’”"\''
QUOTE = re.compile(r"(?:(?<=^)|(?<=[\s(,;]))[‘“\"'*„]{1,2}([^‘’“”\"\n]{1,90}?)[’”\"'!]{1,2}(?=$|[\s,.;:)!?])")
LOCUS = re.compile(r"""(?<![\w\u0080-￿])(
    (?:[1-4]\s)?[A-ZÄÖÜ][a-zäöü]{0,8}\.(?:\s?[A-Z][a-z]{0,5}\.)?\s?(?:p\.\s?)?\d{1,4}(?:\s?,\s?\d{1,4}){0,3}(?:\s?f\.)?
  | [A-ZÄÖÜ]{1,4}\.?\s?(?:p\.\s?)?\d{1,4}(?:\s?,\s?\d{1,4}){0,3}
  | p\.\s?\d{1,4}(?:\s?,\s?\d{1,4})?
)(?=$|[\s,;.)])""", re.X)
JUNK = re.compile(r'^(?=.*\d)(?=.*[A-Za-z])[A-Za-z\d$£&]{4,}$|^\d{5,}$|^[$£&%]+$')
HEB = re.compile(r'[֐-׿]')
EQ = re.compile(r'(?:^|\s)(?:=+|—)\s?(?=' + LANGS + r'\.\s)')


def tidy(t):
    t = re.sub(r'\b[ՏS][ԵՒԷ]\b\.?', 'St.', t)
    t = t.replace('‎', '').replace('‏', '')
    t = re.sub(r'(\w)- (?=[a-zäöüß])', r'\1', t)
    t = re.sub(r'\s+([,;.:)])', r'\1', t)
    t = re.sub(r'\(\s+', '(', t)
    return re.sub(r'[ \t\n]+', ' ', t).strip(' ')


def clean_words(t):
    return ' '.join(w for w in t.split() if not JUNK.match(w) and not HEB.search(w))


def mark(t):
    """normalise quotes to ‘…’, wrap loci in \x0b…\x0c"""
    t = QUOTE.sub(lambda m: '‘' + m.group(1).strip() + '’', t)
    out, last = [], 0
    for m in LOCUS.finditer(t):
        # do not touch text inside a gloss
        if t.count('‘', 0, m.start()) > t.count('’', 0, m.start()):
            continue
        out.append(t[last:m.start()]); out.append('\x0b' + m.group(1) + '\x0c'); last = m.end()
    out.append(t[last:])
    t = ''.join(out)
    t = re.sub(r'\x0c([,\s]{1,3})\x0b', r'\1', t)          # join neighbouring loci
    return t


def split_discussion(t):
    """'… ‘gloss’ Lev. 11, 22, arab. … Np. xyz ist …' -> (equation, discussion)"""
    m = re.search(r'(?<=[.’!)\x0c])\s(?=(?:Vgl\.|Vergl\.|Zu |Daraus|Davon|Dazu|Doch|Aber|Ob |Es |Das |Die |Der |Dies|'
                  r'Man |Hierher|Ebenso|Anders|Np\. \S+ ist|[A-ZÄÖÜ][a-zäöü]+ ist ))|\s—\s', t)
    if m and m.start() > 8:
        return t[:m.start()].rstrip(' ,;'), t[m.end():].strip()
    return t, ''


def card(hw, raw, brk=None, brkp=None):
    t = tidy(raw)
    # the book's headword and transliteration (the app shows its own transliteration)
    t = re.sub(r'^\S*[Ա-֏]\S*\s+', '', t, count=1)
    if not t.startswith('('):
        t = re.sub(r"^[^\s(‘“\"*„]+(?:,\s*[^\s(‘“\"*„]+)?\s*", '', t, count=1)
    lines = []
    pm = re.match(r'\(([^)]{1,60}?St\.?[^)]{0,40})\)\s*', t)
    if pm:
        st = re.sub(r'[Ա-֏]+', 'St.', pm.group(1))
        lines.append('\x02' + tidy(st) + '\x03')
        t = t[pm.end():]
    parts = EQ.split(t)
    head = parts[0]
    hd, disc = split_discussion(clean_words(head))
    if hd: lines += layout(hd)
    notes = [disc] if disc else []
    for p in parts[1:]:
        for q in re.split(r'[,;]\s(?=' + LANGS + r'\.\s)', p):
            q = tidy(q).strip(' ,;')
            lm = re.match(r'(' + LANGS + r'\.)\s*(.*)', q)
            if not lm:
                if q: notes.append(q)
                continue
            lab, body = lm.group(1), clean_words(lm.group(2))
            body, d = split_discussion(body)
            if d: notes.append(d)
            if lab == 'syr.' and brk:
                body = brk + ' ' + body
            L = layout(body, lab)
            if lab == 'syr.' and brk:
                L.append('\x0bBrockelmann' + (' p. %d' % brkp if brkp else '') + '\x0c')
                brk = None
            lines += L
    if brk:   # matched, but the book's equation was not recognised as 'syr.'
        lines.append('\x02syr.\x03 ' + brk + ' \x0bBrockelmann' + (' p. %d' % brkp if brkp else '') + '\x0c')
    for n in notes:
        n = clean_words(n)
        if len(n) > 2:
            lines.append('\x0e' + QUOTE.sub(lambda m: '‘' + m.group(1).strip() + '’', n) + '\x0f')
    return [l for l in lines if l.strip('\x02\x03\x0b\x0c\x0e\x0f ,;')]


ABBR = re.compile(r"^\(?(?:[1-4]\s?)?[A-ZÄÖÜ][A-Za-zäöüÄÖÜ]{0,7}\.(?:[A-Za-z]{1,4}\.)*[,;:)]?$")
SMALL = re.compile(r"^(?:p|d|u|s|w|f|ff|z|v\.u|vgl|ed|var|cap|col|ib|Bd|Nr|Gl|Wb|Hs|Hss)\.[,;)]?$")
NUM = re.compile(r"^\(?(?:\d[\d,.;:)\-–]*|[IVX]{1,4}[,.]?|[IT]{2}[,.]?)$")


NOSRC = set("""lat lw np gr arab syr pers phl arm armen gen nom acc dat abl pl sg vgl vergl var st
    mp ap zd aw skr hebr aram bal afgh kurd oss georg türk osm päz pehl sogd chald assyr mand äth kopt
    franz ital deutsch neuarm altarm modernarm nr cf ib ibid etc bzw""".split())


def runs(t):
    """split text into [(text, sources)]: a source run starts at an abbreviation with a period
    (Mt. MGg. Erznk. Leb. FB.) and goes on over numbers, small abbreviations (p. d. u. s. w.)
    and capitalised words of the same title (Leb. d. Väter)"""
    toks = t.split(' ')
    out, txt, src, inrun = [], [], [], False
    for i, w in enumerate(toks):
        bare = w.strip('‘’')
        q = '‘' in w or '’' in w
        nx = toks[i + 1] if i + 1 < len(toks) else ''
        longw = re.match(r'^\(?[A-ZÄÖÜ][a-zäöü]{3,}\.[,;)]?$', w) and not (w.endswith(',') or NUM.match(nx) or SMALL.match(nx) or ABBR.match(nx))
        if not q and (inrun or bare.strip('(),;:.').lower() not in NOSRC) and (ABBR.match(w) and not longw or
                (inrun and (NUM.match(w) or SMALL.match(w) or re.match(r'^[A-ZÄÖÜ][a-zäöü]+[,;.)]?$', w)))):
            if not inrun and (txt or not out):
                out.append([' '.join(txt), []]); txt = []
            out[-1][1].append(w); inrun = True
        else:
            if inrun and not txt and out:
                pass
            inrun = False
            txt.append(w)
    if txt or not out:
        out.append([' '.join(txt), []])
    res = []
    for a, b in out:
        a = a.strip(' ,;'); b = ' '.join(b).strip(' ,;')
        if a or b:
            res.append((a, b))
    return res


def layout(t, lab=''):
    """text with sources -> lines: text line, then its sources as a grey line (as b-brk loci)"""
    t = QUOTE.sub(lambda m: '‘' + m.group(1).strip() + '’', t)
    lines = []
    first = True
    for a, b in runs(t):
        if a:
            lines.append(('\x02' + lab + '\x03 ' if lab and first else '') + a)
            first = False
        elif lab and first:
            lines.append('\x02' + lab + '\x03'); first = False
        if b:
            lines.append('\x0b' + b + '\x0c')
    if lab and first:
        lines.append('\x02' + lab + '\x03')
    return lines
