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
QUOTE = re.compile(r"(?:(?<=^)|(?<=[\s(,;]))[‘“\"'*„]{1,2}([^‘’“”\"\n*]{1,90}?)[’”\"'!*]{1,2}(?=$|[\s,.;:)!?])")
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
    t = re.sub(r'(?<![\w])6-St', 'o-St', t)
    t = t.replace('‎', '').replace('‏', '')
    t = re.sub(r'(\w)- (?=[a-zäöüß\u03B1-\u03C9\u1F00-\u1FFF\u0561-\u0587])', r'\1', t)
    t = re.sub(r'\s+([,;.:)])', r'\1', t)
    t = re.sub(r'\(\s+', '(', t)
    return re.sub(r'[ \t\n]+', ' ', t).strip(' ')


HE2SY = dict(zip('אבגדהוזחטיכךלמםנןסעפףצץקרשׁשׂשת', 'ܐܒܓܕܗܘܙܚܛܝܟܟܠܡܡܢܢܣܥܦܦܨܨܩܪܫܫܫܬ'))


def clean_words(t):
    return ' '.join(w for w in t.replace('\u202b', ' ').replace('\u202c', ' ').split() if not JUNK.match(w))


def heb2syr(t):
    """Hübschmann prints Syriac in Hebrew square letters: give it in Syriac script"""
    def f(m):
        w = re.sub(r'[\u0591-\u05C7]', '', m.group(0))
        return ''.join(HE2SY.get(c, c) for c in w)
    return re.sub(r'[\u0590-\u05FF]+', f, t)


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


ARMW = None   # set by build.py: (tr2arm, lexicon words, German words)
ARMT = re.compile(r"(?<![\w\u0080-\uFFFF'’])([a-zəžłčšǰṙēōʻ]{3,16})(?![\w\u0080-\uFFFF])")
STOPT = set("""und oder auch nur aus bei mit von für nach dem den der die das des ein eine einer ist sind war
    wird nicht noch als wie vgl. sprich lies var. gen. nom. acc. pl. sg. st. später älteres modern neben
    alt häufig einmal falsch hat haben hatte war waren wird werden kann muss soll sein seine wohl also
    nun dann denn doch schon sehr mehr hier dort wenn weil dass aber wie so wo was wer man sich
    mir mich dir dich uns ihr ihm ihn ihnen sie er es wir lies las vom zum zur beim ins am im an auf
    unter über vor nach seit bis gegen ohne um durch für mit von aus bei zu""".split())


def armdub(t):
    """Armenian words cited in transliteration get their Armenian form: merhem → merhem (մերհեմ)"""
    if not ARMW: return t
    tr2arm, W, G = ARMW
    def f(m):
        w = m.group(1)
        if w in STOPT or w in G: return w
        a, ok = tr2arm(w, W)
        if not ok and a and len(w) >= 4:
            # not in the word lists, but placed as an Armenian form: before a gloss or a locus
            rest = m.string[m.end():]
            ok = bool(re.match(r'\s*(?:[‘"*„“]|$)', rest)) and not re.search(r'[A-Z]', w) \
                and not re.search(r'(?:en|ern|eln|st|te|ten|ung|lich|isch|keit|heit|cht|ht|nd|ig|chen|lein)$', w)
        return a + ' \uE0B4' + w + '\uE0B5' if ok and a and len(a) >= 3 else w
    out = []
    for seg in re.split(r'(‘[^’]*’|\x0b[^\x0c]*\x0c)', t):   # not inside glosses or loci
        out.append(seg if seg[:1] in '‘\x0b' else ARMT.sub(f, seg))
    return ''.join(out)


def topsplit(p):
    """split '…, np. x, arab. y' at language labels outside parentheses"""
    out, d, last = [], 0, 0
    for m in re.finditer(r'[()]|[,;]\s(?=' + LANGS + r'\.\s)', p):
        g = m.group(0)
        if g == '(': d += 1
        elif g == ')': d = max(0, d - 1)
        elif d == 0:
            out.append(p[last:m.start()]); last = m.end()
    out.append(p[last:])
    return out


def card(hw, raw, brk=None, brkp=None, trw=None):
    t = tidy(raw)
    # the book's headword and transliteration (the app shows its own transliteration)
    if trw and not re.match(r'^\S*[Ա-֏]', t):
        k = t.find(trw)
        if 0 <= k < 40:
            t = t[k + len(trw):].lstrip(' ,')
    t = re.sub(r'^\S*[Ա-֏]\S*\s+', '', t, count=1)
    if not t.startswith('(') and not trw:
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
    if hd: lines += [armdub(l) for l in layout(hd)]
    notes = [disc] if disc else []
    for p in parts[1:]:
        for q in topsplit(p):
            q = tidy(q).strip(' ,;')
            lm = re.match(r'(' + LANGS + r'\.)\s*(.*)', q)
            if not lm:
                if q: notes.append(q)
                continue
            lab, body = lm.group(1), clean_words(lm.group(2))
            body, d = split_discussion(body)
            if d: notes.append(d)
            if lab == 'syr.' and brk:
                body = re.sub(r'^[\u0590-\u05FF\s]+', '', body)    # Brockelmann's form instead
                body = brk + ' ' + body
            elif lab == 'syr.':
                m0 = re.match(r'^([\u0590-\u05FF][\u0590-\u05FF\s]*)', body)   # the Syriac word only
                if m0: body = heb2syr(m0.group(1)) + body[m0.end():]
            L = layout(body, lab)
            if lab == 'syr.' and brk:
                L.append('↗ ' + brk)
                brk = None
            lines += L
    if brk:   # matched, but the book's equation was not recognised as 'syr.'
        lines.append('↗ ' + brk)
    for n in notes:
        n = clean_words(n)
        if len(n) > 2:
            lines.append('\x0e' + armdub(QUOTE.sub(lambda m: '‘' + m.group(1).strip() + '’', n)) + '\x0f')
    # 'syr. <Hebrew letters>' anywhere in the text: Syriac script
    lines = [re.sub(r'(syr\.\s+)([\u0590-\u05FF]+)', lambda m: m.group(1) + heb2syr(m.group(2)), l) for l in lines]
    return [l for l in lines if l.strip('\x02\x03\x0b\x0c\x0e\x0f ,;')]


ABBR = re.compile(r"^\(?(?:[1-4]\s?)?[A-ZÄÖÜ][A-Za-zäöüÄÖÜ]{0,7}\.(?:[A-Za-z]{1,4}\.)*[,;:)]?$")
SMALL = re.compile(r"^(?:p|d|u|s|w|f|ff|z|v|v\.u|vgl|ed|var|cap|col|ib|Bd|Nr|Gl|Wb|Hs|Hss)\.[,;)]?$")
NUM = re.compile(r"^\(?(?:\d[\d,.;:)\-–]*|[IVX]{1,4}[,.]?|[IT]{2}[,.]?)$")


NOSRC = set("""lat lw np gr arab syr pers phl arm armen gen nom acc dat abl pl sg vgl vergl var st
    mp ap zd aw skr hebr aram bal afgh kurd oss georg türk osm päz pehl sogd chald assyr mand äth kopt
    franz ital deutsch neuarm altarm modernarm nr cf ib ibid etc bzw""".split())


SRCW = set()     # set by build.py: abbreviations of Hübschmann's list without a period
BIBLE = set("""Josua Richter Ruth Hiob Esther Judith Tobit Daniel Hosea Joel Amos Obadja Jona Micha Nahum
    Habakuk Zephanja Haggai Sacharja Maleachi Psalm Ps Sprüche Prediger Weisheit Sirach Baruch Matth
    Marcus Markus Lucas Lukas Johannes Röm Gal Eph Phil Kol Tit Philem Hebr Jak Apok Offenb Eznik Elische
    Agath Agathang Moses Faustus Lazar Ephrem""".split())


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
        if not inrun and not q and (w.strip('(,;') in SRCW or w.strip('(,') in BIBLE and NUM.match(nx)):
            if txt or not out:
                out.append([' '.join(txt), []]); txt = []
            out[-1][1].append(w); inrun = True; continue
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


ABBRS = {}       # set by build.py: Hübschmann's abbreviations {abbr: expansion}


_ARX = None
_NORM = {}


def abbr_mark(b):
    """mark the book's abbreviations in a source run: \uE07A abbr \uE07B (title from the list);
    spaces after periods are optional (A. M. = A.M.)"""
    global _ARX, _NORM
    if not ABBRS: return b
    if _ARX is None:
        keys = sorted(ABBRS, key=len, reverse=True)
        alt = '|'.join(re.sub(r'\\\.(?:\\ )?', r'\\.\\s?', re.escape(k)) for k in keys)
        _ARX = re.compile(r'(?<![\w.])(' + alt + r')(?![\w])')
        _NORM = {re.sub(r'\s', '', k): k for k in keys}
    def f(m):
        k = _NORM.get(re.sub(r'\s', '', m.group(1)), m.group(1))
        return '\uE07A' + k + '\uE070' + m.group(1) + '\uE07B' if k != m.group(1) else '\uE07A' + k + '\uE07B'
    return _ARX.sub(f, b)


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
            lines.append('\x0b' + abbr_mark(b) + '\x0c')
    if lab and first:
        lines.append('\x02' + lab + '\x03')
    return lines
