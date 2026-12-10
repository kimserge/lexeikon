#!/usr/bin/env python3
"""Durand – Cheikho 1897 (b-che): parse the cards of data/che.json into the structured
model data/che-struct.json (input of tools/che/rdf.py).

Card (Latin text, entries[i][1]; English text, entries[i][3]['en'] has the same layout):
  line 1        قَتَلَ (o) قَتْلًا occidit; …       verb: perfect, (vowel of the imperfect), masdars, imp.
                هَيْكَل pl. هَيَاكِل templum …        noun: the headword itself, its plural …
  II … X        II Deum unum esse dixit: …          derived verbal stems = senses of their own
  other lines   تَوْحِيد monotheismus; وَاحِد …      derived words of the root = forms (pl., f., comp., n. unit.)
  segments      «; »-separated; Arabic multiword phrase + gloss = phrase (MWE)
  Ch. 220, 3 / Gr. 157, 8° / p. 328    references to the Chrestomathy / Grammar of the volume
  v. وحد        cross reference to another root
  \\x0bp. N\\x0c page, \\x12cPAGE:x0,y0,x1,y1;…\\x13 scan fragments

usage: python3 tools/che/build.py [-v]   (-v: print entries whose English glosses could not be aligned)
"""
import json, re, sys, os, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DATA = os.path.join(ROOT, 'data')
AR = r'[ء-يً-ْٰٱ-ۓـ]+'
STEMS = ['II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
VOWEL = re.compile(r'^\((?:[aio](?:, ?[aio])*)\)$')
PRE = {'pl.', 'f.', 'fem.', 'n. unit.', 'dual.', 'imp.', 'fem. pl.', 'it. pl.', 'comp. pl.', 'pl. f.',
       'f. pl.', 'pass.'}
POST = {'comp.': 'comp.', 'n. coll.': 'n. coll.', 'coll.': 'n. coll.', 'nom. coll.': 'n. coll.', 'dim.': 'dim.',
        'it. comp.': 'comp.'}
AND = {'et', 'vel', 'seu', 'and', 'or', 'etc.'}
REF = re.compile(r'\x02(Ch\.|Gr\.|p\.)\x03\s*([\dIVX][\w°]*(?:,\s*(?:\x02l\.\x03\s*)?[\w°]+\)?)*)')


def tokens(s):
    """markup line -> [('ar'|'lab'|'it'|'txt', text)]"""
    out, i = [], 0
    for m in re.finditer(r'\x02⁣([^\x03]*)\x03|\x02([^\x03]*)\x03|(' + AR + r'(?: ' + AR + r')*)', s):
        if m.start() > i:
            out.append(('txt', s[i:m.start()]))
        if m.group(1) is not None:
            out.append(('it', m.group(1)))
        elif m.group(2) is not None:
            out.append(('lab', m.group(2).strip()))
        else:
            out.append(('ar', m.group(3)))
        i = m.end()
    if i < len(s):
        out.append(('txt', s[i:]))
    return out


def plain(toks):
    s = ''.join(f'{v}' for k, v in toks)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'[;,]?\s*\b(in the|in)$', '', s)
    return s.strip(' ,;:.').strip() if not s.endswith('etc.') else s.strip(' ,;:')


def split_top(s, sep):
    """split on sep outside parentheses"""
    out, depth, cur, i = [], 0, '', 0
    while i < len(s):
        c = s[i]
        depth += (c == '(') - (c == ')')
        if depth <= 0 and s.startswith(sep, i):
            out.append(cur); cur = ''; i += len(sep); continue
        cur += c; i += 1
    out.append(cur)
    return [x for x in out if x.strip()]


def paren_var(toks, i):
    """toks[i] = '(' : ( qualifier… ARABIC ) -> (qualifier, arabic, index of the ')' token, text after ')') or None"""
    w = [j for j in range(i + 1, min(len(toks), i + 9)) if not (toks[j][0] == 'txt' and not toks[j][1].strip())]
    q = []
    while w and toks[w[0]][0] in ('it', 'lab'):
        q.append(toks[w.pop(0)][1])
    if not q or len(w) < 2 or any(x in ('c.', 'cum') or x.startswith('c. ') for x in q):
        return None
    b, c = w[:2]
    if toks[b][0] == 'ar' and toks[c][0] == 'txt' and toks[c][1].lstrip().startswith(')'):
        return ' '.join(q), toks[b][1], c, toks[c][1].lstrip()[1:]
    return None


def head_and_gloss(toks):
    """leading run of Arabic words and form labels -> (items, gloss tokens)
    items: [{'ar', 'label'}] in order; a POST label goes to the preceding item."""
    items, pend, i, inh = [], None, 0, False
    while i < len(toks):
        k, v = toks[i]
        if k == 'ar':
            items.append({'ar': v, 'label': pend or ''})
            if pend and inh:
                items[-1]['inh'] = 1
            pend, inh = None, False
        elif k == 'lab' and (v in PRE or v in AND or VOWEL.match(v)):
            if VOWEL.match(v):
                if items:
                    items[-1]['vowel'] = v.strip('()').replace(' ', '')
            elif v in AND:
                prev = [x for x in items if not x.get('paren')]
                pend = (prev[-1]['label'] if prev else '') or 'et'
                inh = pend != 'et'
                if v == 'etc.':
                    pend = None
            else:
                pend = v
        elif k == 'lab' and v in POST and items and not items[-1]['label']:
            items[-1]['label'] = POST[v]
        elif k == 'txt' and not re.search(r'[^\s,]', v):
            pass
        elif k == 'txt' and v.strip() == '(' and items and paren_var(toks, i):
            # مَلِك (in poesi مَلْك) et مَلِيك: a variant spelling in parentheses, with its qualifier
            q, ar, j, rest = paren_var(toks, i)
            items.append({'ar': ar, 'label': 'sing.', 'paren': 1} if q in ('s.', 'sing.') else   # نِسَاء (s. اِمْرَأَة)
                         {'ar': ar, 'label': 'var', 'note': q, 'paren': 1})
            toks = toks[:j] + ([('txt', rest)] if rest.strip() else []) + toks[j + 1:]
            i = j
            continue
        elif k == 'lab' and v in ('it.', 'also'):   # item «also»: it. جَوْهَر n. unit. جَوْهَرَة margarita
            pass
        else:
            break
        i += 1
    for j, it in enumerate(items):   # وَاحِد f. وَاحِدَة et أَحَد f. إِحْدَى: أَحَد is a variant, not a feminine
        if it.pop('inh', 0) and j + 1 < len(items) and items[j + 1]['label'] == it['label']:
            it['label'] = 'et'
    return items, toks[i:]


def split_gloss(toks):
    """'Deum unum esse dixit: تَوْحِيد monotheismus' -> parts; an Arabic word outside parentheses and not
    governed by a label (c. على) starts a new item; a PRE label (fem. pl. عَوَالٍ) goes with it"""
    parts, cur, depth = [], [], 0
    for j, (k, v) in enumerate(toks):
        prev = next((t for t in reversed(cur) if not (t[0] == 'txt' and not t[1].strip())), None)
        if k == 'ar' and depth == 0 and cur and (prev is None or prev[0] != 'lab' or prev[1] in PRE):
            new = []
            if prev and prev[0] == 'lab' and prev[1] in PRE:
                while cur and cur[-1] != prev:
                    cur.pop()
                new = [cur.pop()]
                while cur and (cur[-1][0] == 'txt' and not cur[-1][1].strip() or
                               cur[-1][0] == 'it' and len(cur[-1][1].split()) == 1):   # 'in' fem. pl. …
                    cur.pop()
            parts.append(cur)
            cur = new
        cur.append((k, v))
        if k == 'txt':
            depth += v.count('(') - v.count(')')
    parts.append(cur)
    return parts


ELANG = {'heb': 'he', 'syr': 'syc', 'gr': 'grc', 'lat': 'la', 'greek': 'grc', 'syriac': 'syc'}


def etymon(raw):
    """\x0e{ex} {heb.} \x10גי בני הנם\x11 vallis filiorum Hinnom\x0f -> {type, sources:[{lang, form}], gloss, raw}"""
    plain_ = re.sub(r'[\x02\x03\u2063\x10\x11()]', '', raw).strip()
    typ = 'cognate' if re.search(r'\bcfr?\.', plain_) else 'borrowing' if re.search(r'^(ex|from|vox|v\.)(\s|$)|word', plain_) else ''
    src, lang = [], ''
    for m in re.finditer(r'\x02\u2063?([^\x03]*)\x03|\x10([^\x11]*)\x11', raw):
        if m.group(1) is not None:
            w = re.findall(r'(heb|syr|gr|lat|greek|syriac)', m.group(1).lower())
            if w:
                lang = ELANG[w[-1]]
        else:
            src.append({'lang': lang or ('grc' if re.match('[\u0370-\u03ff\u1f00-\u1fff]', m.group(2)) else ''),
                        'form': m.group(2)})
    src = [{**x, 'root': 1} if i and re.search(r'(rad\.|root)\x03\s*\x10' + re.escape(x['form']), raw) else x
           for i, x in enumerate(src)]
    for x in src:
        x.pop('root', None) if not x.get('root') else None
    gl = re.sub(r'.*\x11', '', raw) if src else ''
    gl = re.sub(r'[\x02\x03\u2063()]', '', gl).strip(' ,.')
    return {'type': typ, 'lang': lang, 'sources': src, 'gloss': gl, 'raw': re.sub(r'[\x02\x03\u2063\x10\x11]', '', raw)}


def refs_of(s):
    r = [(a + ' ' + re.sub(r'\x02|\x03', '', b)).strip(' ,') for a, b in REF.findall(s)]
    return r, REF.sub('', s)


def parse(text):
    """card text -> dict (one language)"""
    lines = [l for l in text.split('\n')]
    page, scan = [], []
    body = []
    for l in lines:
        for m in re.finditer(r'\x0bp\. (\d+)(?:–(\d+))?\x0c', l):   # Omissa: a second page
            page += [int(m.group(1)), int(m.group(2) or m.group(1))]
        for m2 in re.finditer(r'\x12([^\x13]*)\x13', l):
            scan += m2.group(1).split(';')
        l = re.sub(r'\x0b[^\x0c]*\x0c|\x12[^\x13]*\x13', '', l).strip()
        if l:
            body.append(l)
    R = {'page': page, 'scan': scan, 'lemma': '', 'conj': [], 'pos': '', 'senses': [], 'forms': [],
         'phrases': [], 'xrefs': [], 'refs': [], 'etym': []}

    def sense(stem, form=''):
        sid = 's0' if not stem else 's-' + stem
        for s in R['senses']:
            if s['id'] == sid:
                return s
        s = {'id': sid, 'stem': stem, 'stemForm': form, 'def': [], 'refs': []}
        R['senses'].append(s)
        return s

    last_ctx = {'sense': 's0'}
    for li, line in enumerate(body):
        for m in re.finditer(r'\x04\x06([^\x07]*)\x07([^\x05]*)\x05', line):   # example of the book
            R['phrases'].append({'ar': m.group(1).strip(), **last_ctx, 'example': 1,
                                 'gloss': plain(tokens(refs_of(m.group(2))[1]))})
        line = re.sub(r'\x04[^\x05]*\x05', '', line).strip()
        if not line:
            continue
        m = re.match(r'^\x02(' + '|'.join(STEMS) + r')\x03\s*', line)
        stem = m.group(1) if m else ''
        if m:
            line = line[m.end():]
            R['pos'] = 'verb'
        last_ctx = {'sense': 's-' + stem} if stem else {'sense': 's0'} if li == 0 else \
            {'form': len(R['forms']) + 1}   # the first word of this line
        cur_sense = None
        cur_form = None
        for si, seg in enumerate(split_top(line, '; ')):
            sety = [{'raw': m.group(1)} for m in re.finditer(r'\x0e(.*?)\x0f', seg)]   # etymology (as in Tchubinov)
            seg = re.sub(r'\s*\x0e.*?\x0f', '', seg)
            srefs, seg = refs_of(seg)
            R['refs'] += srefs
            nf, nph = len(R['forms']), len(R['phrases'])
            toks = tokens(seg)
            if toks and toks[0] == ('lab', 'v.'):
                R['xrefs'] += [v for k, v in toks if k == 'ar']
                continue
            items0, gl0 = head_and_gloss(toks)
            gp = split_gloss(gl0)
            parts = [(items0, gp[0])] + [head_and_gloss(x) for x in gp[1:]]
            for pi, (items, gl) in enumerate(parts):
              if not items and not plain(gl) and pi:
                  continue
              gloss = plain(gl)
              first_seg = si == 0 and pi == 0
              if first_seg and li == 0 and not stem and items and items[0].get('vowel') is not None:
                  # verb: perfect (vowel) masdar(s) imp. …
                  R['lemma'], R['pos'] = items[0]['ar'], 'verb'
                  R['conj'] = items[0]['vowel'].split(',')
                  for it in items[1:]:
                      R['forms'].append({'ar': it['ar'], 'label': it['label'] if it['label'] not in ('', 'et') else 'masdar',
                                         'sense': 's0', 'gloss': ''})
                  cur_sense = sense('')
                  if gloss:
                      cur_sense['def'].append(gloss)
                  continue
              if first_seg and stem:
                  cur_sense = sense(stem, items[0]['ar'] if items else '')
                  for it in items[1:]:
                      R['forms'].append({'ar': it['ar'], 'label': it['label'] or 'masdar', 'sense': cur_sense['id'], 'gloss': ''})
                  if gloss:
                      cur_sense['def'].append(gloss)
                  continue
              if not items:
                  if first_seg and li == 0:
                      cur_sense = sense('')
                  if cur_form is not None and cur_sense is None:
                      cur_form['gloss'] = (cur_form['gloss'] + '; ' + gloss).strip('; ')
                  elif cur_sense is not None:
                      cur_sense['def'].append(gloss) if gloss else None
                  else:
                      sense('')['def'].append(gloss) if gloss else None
                  continue
              if len(items) == 1 and (' ' in items[0]['ar'] and gloss or not gloss and pi == len(parts) - 1 and
                                       not (li == 0 and first_seg and not R['lemma']) and
                                       any(r.startswith('Ch.') for r in srefs)):   # passage of the Chrestomathy = example
                  ctx = {'sense': cur_sense['id']} if cur_sense else \
                      {'form': R['forms'].index(cur_form) + 1} if cur_form is not None else \
                      {'sense': 's-' + stem if stem else 's0'}
                  R['phrases'].append({'ar': items[0]['ar'], **ctx, 'gloss': gloss})
                  continue
              # forms of a derived word (or of the headword itself on line 1 of a noun)
              if li == 0 and first_seg and not R['lemma']:
                  R['lemma'] = items[0]['ar']
                  for it in items[1:]:
                      R['forms'].append({'ar': it['ar'], 'label': it['label'], 'of': 0, 'sense': 's0', 'gloss': '',
                                         **({'note': it['note']} if it.get('note') else {})})
                  cur_sense = sense('')
                  if gloss:
                      cur_sense['def'].append(gloss)
                  continue
              base = len(R['forms'])
              in_sense = 's-' + stem if stem else ''
              last = base                  # last word of the segment that is not a form of another
              for j, it in enumerate(items):
                  f = {'ar': it['ar'], 'label': it['label'], 'gloss': ''}
                  if it.get('note'):
                      f['note'] = it['note']
                  if j and it['label'] in ('var', 'sing.') and it.get('paren'):
                      k = max(x for x in range(j) if not items[x].get('paren'))
                      f['of'] = base + k + 1     # مَلِك (in poesi مَلْك): of مَلِك; زُرُوع (per licent. زِرَاع): of زُرُوع
                  elif j and it['label'] == 'et' and items[j - 1].get('note'):
                      f['label'], f['of'] = 'var', base + 1        # مَلِك (in poesi مَلْك) et مَلِيك: 2nd spelling
                  elif j and it['label'] == 'et':
                      if items[j - 1]['label'] not in ('', 'et'):
                          f['label'], f['of'] = 'var', base + 1    # وَاحِد f. وَاحِدَة et أَحَد: variant of وَاحِد
                      else:
                          f['same'] = base + 1                     # زِيَادَة, مَزِيد … et مُسْتَزَاد augmentum
                      last = len(R['forms'])
                  elif j and it['label']:
                      f['of'] = last + 1           # 1-based index of the form it belongs to
                  elif j:
                      f['same'] = base + 1
                      last = len(R['forms'])
                  if in_sense:
                      f['sense'] = in_sense
                  R['forms'].append(f)
              R['forms'][base]['gloss'] = gloss
              cur_form, cur_sense = R['forms'][base], None
              if stem:
                  cur_sense = None
            for et in sety:   # the word the etymology follows: the last form of the segment, else the lemma
                tgt = next((f for f in R['forms'][nf:] if 'of' not in f and 'same' not in f), None)   # دِرْهَم, not its pl.
                (tgt.setdefault('etym', []) if tgt is not None else R['etym']).append(etymon(et['raw']))
            if srefs:   # جَهْدَهُمْ, Ch. 246, 14: the passage of the Chrestomathy where the word occurs
                if len(R['phrases']) > nph and not R['phrases'][-1].get('gloss'):
                    R['phrases'][-1]['example'] = 1
                tgt = R['phrases'][-1] if len(R['phrases']) > nph else R['forms'][-1] if len(R['forms']) > nf else \
                    cur_sense
                if tgt is not None:
                    tgt.setdefault('refs', []).extend(srefs)
    R['page'] = sorted(set(R['page']))
    for f in R['forms']:
        if f.get('same'):
            f['gloss'] = R['forms'][f['same'] - 1]['gloss']
    return R


def gloss_slots(R):
    out = []
    for s in R['senses']:
        out.append(('s', s['id'], len(s['def'])))
    for f in R['forms']:
        out.append(('f', f['ar'], bool(f['gloss'])))
    for p in R['phrases']:
        out.append(('p', p['ar'], 1))
    return out


def main(argv):
    D = json.load(open(os.path.join(DATA, 'che.json'), encoding='utf-8'))
    S, bad, cnt = [], [], collections.Counter()
    seen = collections.Counter()
    for e in D['entries']:
        hw, la, en = e[0], e[1], ((e[3] if len(e) > 3 else None) or {}).get('en', '')
        L, N = parse(la), parse(en)
        seen[hw] += 1
        x = {'hw': hw, 'n': seen[hw], 'lemma': L['lemma'] or hw, 'page': L['page'], 'pos': L['pos'],
             'conj': L['conj'], 'senses': [], 'forms': [], 'phrases': L['phrases'], 'xrefs': L['xrefs'],
             'refs': sorted(set(L['refs']), key=L['refs'].index), 'etym': L['etym'], 'scan': L['scan']}
        ok = gloss_slots(L) == gloss_slots(N)
        if not ok:
            bad.append(hw)
        for s in L['senses']:
            d = {'la': s['def']}
            t = next((t for t in N['senses'] if t['id'] == s['id']), None)
            if t and (ok or len(t['def']) == len(s['def'])):
                d['en'] = t['def']
            x['senses'].append({**s, 'def': d})
        for i, f in enumerate(L['forms']):
            g = {'la': f['gloss']}
            if f['gloss'] and (ok or i < len(N['forms']) and N['forms'][i]['ar'] == f['ar'] and N['forms'][i]['gloss']):
                g['en'] = N['forms'][i]['gloss']
            x['forms'].append({**f, 'gloss': g})
        for i, p in enumerate(L['phrases']):
            q = N['phrases'][i] if i < len(N['phrases']) else {}
            p['gloss'] = {'la': p['gloss'], **({'en': q['gloss']} if ok or q.get('ar') == p['ar'] else {})}
        miss = sum(1 for y in x['senses'] if y['def']['la'] and 'en' not in y['def']) + \
            sum(1 for y in x['forms'] + x['phrases'] if y['gloss']['la'] and 'en' not in y['gloss'])
        cnt['miss'] += miss
        cnt['senses'] += len(x['senses']); cnt['forms'] += len(x['forms']); cnt['phrases'] += len(x['phrases'])
        S.append(x)
    for x in S:   # homonyms
        if seen[x['hw']] < 2:
            x.pop('n')
    json.dump(S, open(os.path.join(DATA, 'che-struct.json'), 'w', encoding='utf-8'), ensure_ascii=False,
              separators=(',', ':'))
    print(f'{len(S)} entries, {cnt["senses"]} senses, {cnt["forms"]} forms, {cnt["phrases"]} phrases; '
          f'cards with a different English layout: {len(bad)}, glosses without English: {cnt["miss"]}')
    if '-v' in argv:
        print(' '.join(bad))


if __name__ == '__main__':
    main(sys.argv[1:])
