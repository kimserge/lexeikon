# Full OCR of every scan (two halves, 2x), word boxes in 1240-px page coordinates -> g/<scan>.words.json
import glob, json, os, subprocess, tempfile
from multiprocessing import Pool
from PIL import Image
def run(p):
    scan = int(os.path.basename(p)[:-4]); out = 'g/%d.words.json' % scan
    if os.path.exists(out): return
    im = Image.open(p); W, H = im.size; res = []
    for x0, x1 in ((0, W // 2), (W // 2, W)):
        c = im.crop((x0, 0, x1, H)); c = c.resize((c.width * 2, c.height * 2))
        f = tempfile.NamedTemporaryFile(suffix='.png', delete=False).name; c.save(f)
        t = subprocess.run(['tesseract', f, '-', '-l', 'rus', '--psm', '4', 'tsv'], capture_output=True, text=True).stdout
        os.unlink(f)
        for l in t.splitlines()[1:]:
            a = l.split('\t')
            if len(a) == 12 and a[11].strip():
                res.append([a[11], x0 + int(a[6]) // 2, int(a[7]) // 2, int(a[8]) // 2, int(a[9]) // 2, float(a[10])])
    json.dump(res, open(out, 'w'), ensure_ascii=False)
if __name__ == '__main__':
    with Pool(os.cpu_count()) as pool: pool.map(run, sorted(glob.glob('g/*.png')), chunksize=4)
    print('done')
