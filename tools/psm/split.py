#!/usr/bin/env python3
"""Payne Smith (b-psm): split the dictionary into the open part (public repository) and the full one
(private repository kimserge/collexeikon, folder lexeikon/, served to signed-in users by the Worker:
GET /priv/psm.json, /priv/psm-scan/pNNNN.webp — see server/projects-worker.js and psmLoad/psmImg in index.html).

Open pages (proofread, published before the archive.org scans): 1–33, 98–118, 553–561. Pages entered later
are first readings; they stay private until proofread, then their numbers are added to OPEN below.

usage: python3 tools/psm/split.py COLLEXEIKON_DIR
  runs build.py on all sources, then writes
  COLLEXEIKON/lexeikon/psm.json.gz          the whole dictionary
  COLLEXEIKON/lexeikon/psm-scan/pNNNN.webp  page images of the private pages (moved out of data/psm-scan)
  (reads the sources of the private pages from COLLEXEIKON/lexeikon/psm-src/pNNN.txt; the open ones from tools/psm/src)
  data/psm.json, data/psm-struct.json       open pages only
"""
import gzip, glob, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OPEN = set(range(1, 34)) | set(range(98, 119)) | set(range(553, 562))


def main(a):
    col = os.path.join(a[0], 'lexeikon')
    src = sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt')) + glob.glob(os.path.join(col, 'psm-src', 'p*.txt')), key=os.path.basename)
    subprocess.run([sys.executable, os.path.join(HERE, 'build.py')] + src, check=True, env={k: v for k, v in os.environ.items() if k != 'SYR_REF'})
    jp, sp = os.path.join(ROOT, 'data', 'psm.json'), os.path.join(ROOT, 'data', 'psm-struct.json')
    D, S = json.load(open(jp, encoding='utf-8')), json.load(open(sp, encoding='utf-8'))
    assert len(D['entries']) == len(S)
    os.makedirs(os.path.join(col, 'psm-scan'), exist_ok=True); os.makedirs(os.path.join(col, 'psm-src'), exist_ok=True)
    with gzip.GzipFile(os.path.join(col, 'psm.json.gz'), 'wb', 9, mtime=0) as g:
        g.write(json.dumps(D, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    keep = [i for i, s in enumerate(S) if s['page'][0] in OPEN]
    n = len(S)
    D['entries'] = [D['entries'][i] for i in keep]; S = [S[i] for i in keep]
    json.dump(D, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(S, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for f in glob.glob(os.path.join(ROOT, 'data', 'psm-scan', 'p*.webp')):
        if int(os.path.basename(f)[1:5]) not in OPEN:
            shutil.move(f, os.path.join(col, 'psm-scan', os.path.basename(f)))
    print(f'open: {len(S)} articles; private (full): {n} articles')


if __name__ == '__main__':
    main(sys.argv[1:])
