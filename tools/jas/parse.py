"""Jastrow entry (Sefaria HTML) -> structure: head, senses (gloss first), examples, places, textual notes.

The Sefaria markup is explicit about most of it:
  <i>…</i>                 English translation (gloss) — and stem labels <i>—Pi.</i>
  <a data-ref="Jastrow, X">  cross-reference to another entry
  <a data-ref="Berakhot 18b:14">  passage cited (place)
  <span dir="rtl">…</span>    Hebrew / Aramaic quotation
  <b>1)</b>, <b>—2)</b>       sense numbers;  <br/> + <strong>Ithpa.</strong>  stem sections
  [ … ]                    editorial notes (variant readings, Ar., Ms., ed., read …) -> textual criticism
Only the end of the English rendering of a quotation is not marked: it runs to the next place, '—', or a
'cmp.' / 'v.' tail.
"""
import html, re

ROM = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10}
SUPS = '¹²³⁴⁵⁶⁷⁸⁹'
HEB = re.compile(r'[א-ת]')
STEMS = ('Pi', 'Pa', 'Po', 'Pu', 'Pil', 'Pilp', 'Pilpel', 'Polel', 'Nif', 'Nithpa', 'Nithpol', 'Nithpalp', 'Hif', 'Hof',
         'Hithpa', 'Hithpol', 'Hithpalp', 'Hithpe', 'Ithpa', 'Ithpe', 'Ithpol', 'Ithpalp', 'Ithpalpal', 'Itpa',
         'Ittaf', 'Af', 'Shaf', 'Ishtaf', 'Pe', 'Peal', 'Ethpa', 'Ethpe', 'Pass', 'Part', 'Ithp', 'Hithp', 'Nithp',
         'Pilel', 'Hithpalpal', 'Nithpalpal', 'Palp', 'Pual', 'Nuf', 'Hithpael', 'Ithpaal', 'Pael', 'Afel', 'Shafel')
STEM_RE = re.compile(r'^(?:' + '|'.join(sorted(STEMS, key=len, reverse=True)) + r')\.?(?:\s*(?:pass|part)\.)?$')
TCRIT = re.compile(r'\b(?:Ar\.|Ms\.|Mss\.|ed\.|eds\.|Var\.|read|corr\.|oth\.|Yalk\.|a\. l\.|Rabb\. D\. S\.|editions?|incorr\.|Talm\. ed\.|Koh\. ed\.|v\. l\.)')
LOC = re.compile(r'^\s*(?:top|bot\.|beg\.|end|sq\.|a\. e\.|ib\.|bottom|middle|l\. c\.)(?=[\s,;.]|$)\s*[,;]?')
TAIL = re.compile(r'(?:[;,.]\s*|\s)(?=(?:cmp\.|comp\.|v\.|Ch\. v\.|Ch\.|s\. v\.|v\. also|v\. preced\.|a\. fr\.)(?:\s|$))')


def tokens(t):
    """HTML -> [(kind, text, extra)]: sn, stem, br, gl, heb, xr, src, txt"""
    out = []
    pos = 0
    R = re.compile(r'<br\s*/?>|<b>\s*[—–-]?\s*(\d{1,2}\))\s*</b>|<i>(.*?)</i>|<strong[^>]*>(.*?)</strong>'
                   r'|<span dir="rtl">(.*?)</span>|<a[^>]*?data-ref="([^"]*)"[^>]*>(.*?)</a>|<a[^>]*>(.*?)</a>|<[^>]+>', re.S)
    for m in R.finditer(t):
        if m.start() > pos:
            out.append(('txt', html.unescape(t[pos:m.start()]), None))
        pos = m.end()
        g = m.group(0)
        if g.startswith('<br'):
            out.append(('br', '', None))
        elif m.group(1):
            out.append(('sn', m.group(1), None))
        elif m.group(2) is not None:
            x = html.unescape(re.sub(r'<[^>]+>', '', m.group(2)))
            s = re.sub(r'^\s*[—–]\s*', '', x).strip()
            if STEM_RE.match(s) and re.match(r'^\s*[—–]', x):
                out.append(('stem', s, None))
            elif x.strip():
                out.append(('gl', x, None))
        elif m.group(3) is not None:
            x = html.unescape(re.sub(r'<[^>]+>', '', m.group(3)))
            if not x.strip():
                continue
            if HEB.search(x):
                out.append(('heb', x, 'strong'))
            elif STEM_RE.match(x.strip()):
                out.append(('stem', x.strip(), None))
            else:
                out.append(('txt', x, None))
        elif m.group(4) is not None:
            out.append(('heb', html.unescape(re.sub(r'<[^>]+>', '', m.group(4))), None))
        elif m.group(5) is not None:
            ref = html.unescape(m.group(5)); lab = html.unescape(re.sub(r'<[^>]+>', '', m.group(6)))
            if ref.startswith('Jastrow, '):
                out.append(('xr', lab, re.sub(r'\s+\d+$', '', ref[9:])))
            else:
                out.append(('src', lab, ref))
        elif m.group(7) is not None:
            out.append(('txt', html.unescape(re.sub(r'<[^>]+>', '', m.group(7))), None))
    if pos < len(t):
        out.append(('txt', html.unescape(t[pos:]), None))
    # split text at brackets so that [ … ] groups can be found
    res = []
    for k, x, e in out:
        if k == 'txt':
            for p in re.split(r'([\[\]])', x.replace('\xa0', ' ')):
                if p == '[':
                    res.append(('lb', '[', None))
                elif p == ']':
                    res.append(('rb', ']', None))
                elif p:
                    res.append(('txt', p, None))
        else:
            res.append((k, x, e))
    return res


def xr_text(lab, target):
    """cross-reference as 'X ↗' (homograph number of the target as superscript)"""
    n = None
    m = re.match(r'^(.*?)\s+([IVX]+)$', target.strip())
    if m and m.group(2) in ROM:
        n = ROM[m.group(2)]
    tgt = re.sub(r'\s+[IVX]+$', '', target).lstrip('*').strip()
    lab = lab.strip()
    m2 = re.match(r'^(.*?)\s+([IVX]+)$', lab)
    if m2 and m2.group(2) in ROM:
        lab, n = m2.group(1), ROM[m2.group(2)]
    sup = SUPS[n - 1] if n and n <= 9 else ''
    if HEB.search(lab):
        return lab + sup + ' ↗'
    return lab + ' (' + tgt + sup + ' ↗)'


def flat(toks, refs=None):
    """tokens -> display text; places as \x0blabel\x0c (refs collects their Sefaria refs)"""
    s = ''
    for k, x, e in toks:
        if k == 'xr':
            s += xr_text(x, e)
        elif k == 'src':
            s += '\x0b' + x + '\x0c'
            if refs is not None:
                refs.append(e)
        elif k in ('stem',):
            s += x
        else:
            s += x
    return re.sub(r'\s+', ' ', s)


def tidy(s):
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'\s+([,;.:)])', r'\1', s)
    s = re.sub(r'\(\s+', '(', s)
    return s.strip(' ,;')


def split_brackets(toks):
    """top-level [ … ] groups that are editorial (contain a place or a text-critical word) -> notes"""
    keep, notes, i = [], [], 0
    while i < len(toks):
        if toks[i][0] == 'lb':
            d, j = 1, i + 1
            while j < len(toks) and d:
                if toks[j][0] == 'lb': d += 1
                elif toks[j][0] == 'rb': d -= 1
                j += 1
            grp = toks[i + 1:j - 1]
            txt = flat(grp)
            if any(k == 'src' for k, _, _ in grp) or TCRIT.search(txt) or len(txt) > 40:
                notes.append(grp)
            else:
                keep.extend(toks[i:j])
            i = j
        else:
            keep.append(toks[i]); i += 1
    return keep, notes


def split_parens_tcrit(toks):
    """( … ) groups with text-critical words (ed., Ar., Ms., Var. …) -> notes"""
    keep, notes = [], []
    buf, depth = [], 0
    out = []
    for t in toks:
        if t[0] == 'txt' and ('(' in t[1] or ')' in t[1]) and not depth and '(' in t[1]:
            pass
        out.append(t)
    # work on a char level over txt tokens
    flatlist = []
    for k, x, e in toks:
        if k == 'txt':
            for p in re.split(r'([()])', x):
                if p:
                    flatlist.append(('txt', p, None))
        else:
            flatlist.append((k, x, e))
    i = 0
    while i < len(flatlist):
        k, x, e = flatlist[i]
        if k == 'txt' and x == '(':
            d, j = 1, i + 1
            while j < len(flatlist) and d:
                if flatlist[j][0] == 'txt' and flatlist[j][1] == '(':
                    d += 1
                elif flatlist[j][0] == 'txt' and flatlist[j][1] == ')':
                    d -= 1
                j += 1
            grp = flatlist[i + 1:j - 1]
            txt = flat(grp)
            if TCRIT.search(txt) and not any(kk == 'gl' for kk, _, _ in grp):
                notes.append(grp)
            else:
                keep.extend(flatlist[i:j])
            i = j
        else:
            keep.append(flatlist[i]); i += 1
    return keep, notes


def gloss_split(toks):
    """tokens of a definition part -> (prefix, gloss, note): gloss = from the first <i> to the last <i>"""
    gi = [n for n, (k, _, _) in enumerate(toks) if k == 'gl']
    if not gi:
        return '', '', tidy(flat(toks))
    a, b = gi[0], gi[-1]
    # a long stretch of plain text between two glosses: keep only the first group as the gloss
    dp = depth0(toks)
    for n in range(len(gi) - 1):
        mid = re.sub(r'\([^()]*\)', '', flat(toks[gi[n] + 1:gi[n + 1]]))
        if len(mid) > 45 or any(k == 'src' and dp[q] == 0 for q, (k, _, _) in enumerate(toks) if gi[n] < q < gi[n + 1]):
            b = gi[n]; break
    return tidy(flat(toks[:a])), tidy(flat(toks[a:b + 1])), tidy(flat(toks[b + 1:]))


PLAINREF = re.compile(r"(?<![\w.])((?:Ib\.|(?:[A-Z][A-Za-zḤḥṬṭŠš’']{0,11}\.\s?){1,3})\s?(?:[IVXLC]+,\s*\d+[ᵃᵇᶜᵈ]?|\d+[ᵃᵇᶜᵈ]|s\.\s\d+|\d+(?=[\s.,;]))(?:\s(?:top|bot\.|beg\.|end|sq\.))?)")


def mark_plain_refs(toks):
    """unlinked citations in the text (Y. Sabb. VII, 10ᶜ bot.; Ib. 5) -> ('src', label, None)"""
    out, depth = [], 0
    for k, x, e in toks:
        if k != 'txt':
            out.append((k, x, e)); continue
        pos = 0
        for m in PLAINREF.finditer(x):
            pre = x[pos:m.start()]
            d = depth + pre.count('(') - pre.count(')')
            if d > 0:
                continue
            if pre: out.append(('txt', pre, None))
            out.append(('src', m.group(1).strip(), None))
            depth = 0; pos = m.end()
        if pos < len(x): out.append(('txt', x[pos:], None))
        depth += x[pos:].count('(') - x[pos:].count(')')
        depth = max(depth, 0)
    return out


def depth0(toks):
    """paren depth before each token"""
    d, out = 0, []
    for k, x, e in toks:
        out.append(d)
        if k == 'txt':
            d = max(0, d + x.count('(') - x.count(')'))
    return out


ABBR = {}   # Sefaria book -> Jastrow's abbreviation (filled by build.py from the whole dictionary)
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX',
         'XXI', 'XXII', 'XXIII', 'XXIV', 'XXV', 'XXVI', 'XXVII', 'XXVIII', 'XXIX', 'XXX']


def jloc(ref):
    """Sefaria locator -> Jastrow style: 'Chullin 127b:3' -> 127ᵇ, 'Tosefta Ma'asrot 1:5' -> I, 5"""
    m = re.search(r'\s(\d+)([ab])(?::[\d\-]+)?$', ref)
    if m:
        return m.group(1) + {'a': 'ᵃ', 'b': 'ᵇ'}[m.group(2)]
    m = re.search(r'\s(\d+):(\d+)(?::[\d\-]+)?$', ref)
    if m and int(m.group(1)) < len(ROMAN):
        return ROMAN[int(m.group(1))] + ', ' + m.group(2)
    return re.sub(r'^.*\s', '', ref)


def collect_abbr(t, cnt):
    for m in re.finditer(r'<a[^>]*?data-ref="([^"]*)"[^>]*>(.*?)</a>', t):
        ref = html.unescape(m.group(1)); lab = html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
        if ref.startswith('Jastrow') or lab.startswith(('Ib', 'ib')):
            continue
        mm = re.match(r'^(.*?)\s+(?:[IVXLC]+,|\d)', lab)
        if mm:
            cnt[(book(ref), mm.group(1))] += 1


def book(ref):
    return re.sub(r'\s+[\d:ab\-]+$', '', ref or '')


def example(chunk, src, prev):
    """one place + what follows it -> (label, ref, examples, see-also text, text-critical groups)"""
    lab, ref = src
    m = re.match(r'^(?:Ib\.|ib\.)\s*(.*)$', lab)
    if m:
        if ref and book(ref) != book(prev[1]) and book(ref) in ABBR:
            lab = ABBR[book(ref)] + ' ' + jloc(ref)
        elif prev[0]:
            bk = re.match(r'^(.*?)(?:\s+(?:[IVXLC]+,|\d|s\.\s|to\s).*)?$', prev[0]).group(1)
            lab = (bk + ' ' + m.group(1)).strip()
        elif ref:
            lab = ref
    toks = list(chunk)
    while toks and toks[0][0] == 'txt':
        mm = LOC.match(toks[0][1])
        if not mm:
            break
        lab += ' ' + toks[0][1][:mm.end()].strip(' ,;')
        rest = toks[0][1][mm.end():]
        toks = ([('txt', rest, None)] if rest.strip() else []) + toks[1:]
    toks, tcn = split_parens_tcrit(toks)
    # 'cmp. …', 'v. …' after a quotation: see-also, not part of the translation
    see = ''
    hseen = False; dd = 0
    for n, (k, x, e) in enumerate(toks):
        if k == 'heb':
            hseen = True
        if k == 'txt' and hseen and dd == 0:
            mm = re.search(r'(?:^|[;,.]\s*|\s)((?:cmp\.|comp\.|v\.|Ch\. v\.|s\. v\.)\s)', x)
            if mm and x[:mm.start()].count('(') == x[:mm.start()].count(')'):
                see = tidy(x[mm.start(1):] + flat(toks[n + 1:]))
                toks = toks[:n] + ([('txt', x[:mm.start()], None)] if x[:mm.start()].strip() else [])
                break
        if k == 'txt':
            dd = max(0, dd + x.count('(') - x.count(')'))
    hebs = [n for n, (k, _, _) in enumerate(toks) if k == 'heb']
    if not hebs:
        return lab, ref, [], tidy(tidy(flat(toks)) + (' ' + see if see else '')), tcn
    runs, cur = [], [hebs[0], hebs[0]]
    for n in hebs[1:]:
        between = flat(toks[cur[1] + 1:n])
        if re.fullmatch(r'[\s,;:…\-־]*(?:a\.|or|=)?[\s,;:…\-]*', between) or (len(between) < 8 and not re.search(r'[A-Za-z]{3}', between)):
            cur[1] = n
        else:
            runs.append(cur); cur = [n, n]
    runs.append(cur)
    pre = tidy(flat(toks[:runs[0][0]]))
    exs = []
    for r, (a, b) in enumerate(runs):
        q = tidy(flat(toks[a:b + 1]))
        end = runs[r + 1][0] if r + 1 < len(runs) else len(toks)
        tr = tidy(flat(toks[b + 1:end]))
        if re.fullmatch(r'(?:ed\.|Ar\.|Ms\.|Var\.)?\.?', tr):
            tr = ''
        exs.append([q, tr])
    if pre and not re.fullmatch(r'(?:ed\.|a\. e\.|a\. fr\.)', pre):
        exs[0][1] = (pre.rstrip(' .') + ' … ' + exs[0][1]).strip() if exs[0][1] else pre
    return lab, ref, exs, see, tcn


def split_dash(toks):
    """split at '—' outside parentheses"""
    segs, cur, d = [], [], 0
    for k, x, e in toks:
        if k == 'txt' and '—' in x:
            parts = re.split(r'(—)', x)
            for p in parts:
                if p == '—' and d == 0:
                    segs.append(cur); cur = []
                elif p and p != '—':
                    cur.append(('txt', p, None)); d = max(0, d + p.count('(') - p.count(')'))
                elif p == '—':
                    cur.append(('txt', p, None))
        else:
            cur.append((k, x, e))
            if k == 'txt':
                d = max(0, d + x.count('(') - x.count(')'))
    segs.append(cur)
    return segs


def sense(toks):
    """tokens of one sense -> {'blocks': [...], 'tc': [...]}; a block = one gloss (or form) with its examples"""
    toks, tnotes = split_brackets(toks)
    toks = mark_plain_refs(toks)
    S = {'blocks': [], 'tc': []}
    for g in tnotes:
        r = []
        S['tc'].append([tidy(flat(g, r)), r])
    prev = ('', '')
    for seg in split_dash(toks):
        if not tidy(flat(seg)):
            continue
        dp = depth0(seg)
        si = [n for n, (k, _, _) in enumerate(seg) if k == 'src' and dp[n] == 0]
        head = seg[:si[0]] if si else seg
        pre, gl, note = gloss_split(head)
        note = note.lstrip('.,; ')
        if not gl and not pre and note:
            # a phrase: Hebrew/Aramaic words followed by their English rendering
            mm = re.match(r'^((?:[\u05D0-\u05EA][\u05D0-\u05EA\u0591-\u05C7\u05F3\u05BE]*[\s,]*(?:…\s*)?)+)\s*([A-Za-z(].*)$', note)
            if mm and not re.match(r'^(?:v\.|cmp\.|a\.|q\. v\.)', mm.group(2)):
                pre, gl, note = mm.group(1).strip(' ,'), mm.group(2).strip(), ''
        B = {'prefix': pre, 'gloss': gl, 'note': note, 'ex': [], 'places': [], 'see': []}
        if not gl and not pre and S['blocks'] and not note:
            B = S['blocks'][-1]
        elif not gl and not pre and S['blocks'] and re.match(r'^(?:a\. fr\.|a\. e\.|a\. v\. fr\.)', note):
            B = S['blocks'][-1]
        elif not gl and re.match(r'^(?:cmp\.|comp\.|v\.|Ch\. v\.|Ch\.|s\. v\.)', note + pre) and S['blocks']:
            S['blocks'][-1]['see'].append(tidy(pre + ' ' + note)); B = S['blocks'][-1]
            if not si:
                continue
        else:
            S['blocks'].append(B)
        for c, n in enumerate(si):
            end = si[c + 1] if c + 1 < len(si) else len(seg)
            lab, ref, exs, see, tcn = example(seg[n + 1:end], seg[n][1:], prev)
            prev = (lab, ref or prev[1])
            for g in tcn:
                r = []
                S['tc'].append([tidy(lab + ': ' + flat(g, r)), ([ref] if ref else []) + r])
            if exs:
                for q, tr in exs:
                    B['ex'].append([q, tr, lab, ref or '']); lab = ''; ref = ''
            else:
                tail = see if see and len(see) < 25 and not re.match(r'^(?:cmp|comp|v\.|Ch)', see) else ''
                pl = tidy(lab + (' ' + tail if tail else ''))
                B['places'].append([pl[:-1] if re.search(r'[\dᵃᵇᶜᵈIVX]\.$', pl) else pl, ref or ''])
                if see and not tail:
                    B['see'].append(see)
                see = ''
            if see:
                B['see'].append(see)
    return S


def parse(t):
    """whole entry -> {head:[tokens text], general:sense|None, sections:[{stem, form, senses:[…]}]}"""
    t = t.replace('\n', ' ')
    t = re.sub(r'^\s*\*?\s*<strong[^>]*>.*?</strong>\s*,?\s*', '', t, count=1)
    t = re.sub(r'<strong[^>]*>\s*</strong>\s*,?', '', t)
    toks = tokens(t)
    # sections: split at stem markers
    secs, cur, stem = [], [], ''
    for k, x, e in toks:
        if k == 'stem':
            secs.append((stem, cur)); cur, stem = [], x
        elif k == 'br':
            continue
        else:
            cur.append((k, x, e))
    secs.append((stem, cur))
    # head of the entry = tokens before the first gloss / sense number / place of the first section
    first = secs[0][1]
    h = next((n for n, (k, _, _) in enumerate(first) if k in ('gl', 'sn', 'src')), len(first))
    head = first[:h]
    secs[0] = ('', first[h:])
    out = {'head': tidy(flat(head)), 'sections': []}
    for stem, ts in secs:
        if not ts and not stem:
            continue
        form = ''
        if stem:
            # the form(s) of the stem: Hebrew right after the label
            n = 0
            while n < len(ts) and ts[n][0] in ('heb', 'txt') and (ts[n][0] == 'heb' or re.fullmatch(r'[\s,\-–—]*', ts[n][1])):
                n += 1
            form = tidy(flat(ts[:n])).strip(' -–—,'); ts = ts[n:]
        # senses
        sn = [n for n, (k, _, _) in enumerate(ts) if k == 'sn']
        senses = []
        if not sn:
            senses.append(['', sense(ts)])
        else:
            if any(k in ('gl', 'src', 'heb') or (k == 'txt' and x.strip(' ,.;')) for k, x, _ in ts[:sn[0]]):
                senses.append(['', sense(ts[:sn[0]])])
            for c, n in enumerate(sn):
                end = sn[c + 1] if c + 1 < len(sn) else len(ts)
                senses.append([ts[n][1], sense(ts[n + 1:end])])
        out['sections'].append({'stem': stem, 'form': form, 'senses': senses})
    return out


# ---- card text (rendered by jasCard() in index.html) ----
F = ''   # field separator
L_SENSE, L_MORE, L_EX, L_STEM, L_PLACES, L_SEE, L_TC, L_GEN = '', '', '', '', '', '', '', ''


def card(P, head_line):
    lines = [head_line]
    for sec in P['sections']:
        if sec['stem']:
            lines.append(L_STEM + sec['stem'] + F + sec['form'])
        for num, S in sec['senses']:
            for b, B in enumerate(S['blocks']):
                pre, nm = B['prefix'], (num if b == 0 else '')
                mm = re.match(r'^(\d{1,2}\))\s*(.*)$', pre)
                if mm and b > 0:
                    nm, pre = mm.group(1), mm.group(2)
                lines.append((L_SENSE if nm or b == 0 else L_MORE) + nm + F + pre + F + B['gloss'] + F + B['note'])
                for q, tr, lab, ref in B['ex']:
                    lines.append(L_EX + q + F + tr + F + lab + F + ref)
                if B['places']:
                    lines.append(L_PLACES + F.join(l + '\x1f' + r for l, r in B['places']))
                for x in B['see']:
                    lines.append(L_SEE + x)
            if not S['blocks'] and num:
                lines.append(L_SENSE + num + F + F + F)
            for txt, refs in S['tc']:
                lines.append(L_TC + txt)
    return '\n'.join(lines)
