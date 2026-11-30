# A block where either OCR reading starts with a dash is a sense line, never an entry start: merge it into the
# block above (or make it a continuation at the top of a column). Works on the cached blocks, no OCR.
import glob, json
n = 0
for f in glob.glob('g/[0-9][0-9][0-9][0-9].json'):
    B = json.load(open(f)); M = []
    for b in B:
        hs = [h.strip().lstrip('‘’\'"`,.*«»„“”|^:;! ') for h in (b.get('head'), b.get('head2')) if h]
        if not b.get('cont') and any(h[:1] in '—-–' for h in hs):
            if M and M[-1]['col'] == b['col']: M[-1]['y1'] = b['y1']; n += 1; continue
            b['cont'] = 1; n += 1
        M.append(b)
    if len(M) != len(B) or any(b.get('cont') for b in M): json.dump(M, open(f, 'w'), ensure_ascii=False)
print('dash blocks merged', n)
