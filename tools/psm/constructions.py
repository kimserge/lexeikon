#!/usr/bin/env python3
"""Payne Smith (b-psm): move «with + Syriac» constructions out of the glosses of tools/psm/src
into C lines (once; idempotent). «with ܡܶܢ to be deprived of, miss, lose» opens a construction when
it begins a clause (start of the gloss or after ; : . ,) and is followed by its own English meaning;
grammatical notes («with ܕ prefixed», «with ܒ of the wage», «with ܠ or ܕ preceding …») stay in the gloss.

  G … to be lost; with ܡܶܢ to be deprived of, miss, lose. Pass. part. …
  ->
  G … to be lost
  C with ܡܶܢ | to be deprived of, miss, lose
  G Pass. part. …

usage: python3 tools/psm/constructions.py
"""
import re, glob, os

SY = r'[ܐ-ݏ̀-ͯ]+'
PAT = re.compile(r'(?:^|(?<=[;:.,]\s))([Ww]ith\s+' + SY + r'(?:[\s,—]+(?:or\s+)?' + SY + r')*)\s+([^;:]+?)(?=[;:]|\.\s+[A-Z_]|\.?$)')
NOTE = re.compile(r'^(?:prefixed|of\b|and\b|or\b|preceding|following|suffixed|in\b|as\b|for\b|the\b)')


def split(text):
    out, pos = [], 0
    for m in PAT.finditer(text):
        gloss = m.group(2).strip().rstrip('.')
        if NOTE.match(gloss) or len(gloss.split()) < 1:
            continue
        before = text[pos:m.start()].strip().rstrip(';:,').strip()
        if before:
            out.append(('G', before))
        out.append(('C', m.group(1).strip() + ' | ' + gloss))
        pos = m.end()
    rest = text[pos:].strip().lstrip(';:.,').strip()
    if rest:
        out.append(('G', rest))
    return out


def main():
    n = 0
    for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'src', 'p*.txt'))):
        lines, new = open(f, encoding='utf-8').read().split('\n'), []
        for ln in lines:
            tag, _, rest = ln.partition(' ')
            if tag.startswith('G') and 'ith ' in rest:
                parts = split(rest)
                if any(t == 'C' for t, _ in parts):
                    n += sum(t == 'C' for t, _ in parts)
                    first = True
                    for t, r in parts:
                        if t == 'G' and first:
                            new.append(tag + ' ' + r); first = False
                        elif t == 'G':
                            new.append('G+ ' + r)        # continuation of the same sense
                        else:
                            if first:                    # the gloss begins with the construction
                                new.append(tag + ' ' if tag != 'G' else 'G '); first = False
                                new[-1] = new[-1].rstrip()
                            new.append('C ' + r)
                    continue
            new.append(ln)
        open(f, 'w', encoding='utf-8').write('\n'.join(new))
    print(f'{n} constructions -> C lines')


if __name__ == '__main__':
    main()
