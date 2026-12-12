#!/usr/bin/env python3
"""
tools/kraken_layout.py — layout analysis for ColLexEikôn via Kraken.

Usage:
  pip install kraken pillow
  python3 tools/kraken_layout.py photo.jpg [-o autolayout.json] [--model path.mlmodel]

Produces (or updates) autolayout.json in the format expected by ColLexEikôn:
  { "filename.jpg": { "c": [[x0, x1, [y0, y1, ...]], ...] } }
"""
import argparse, json, os, subprocess, sys, tempfile
from collections import defaultdict
from PIL import Image

def run_kraken(img_path, model=None):
    """Run kraken baseline segmentation, return list of (baseline_ys, x_min, x_max)."""
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "seg.json")
        cmd = ["kraken", "-i", img_path, out, "segment", "-bl"]
        if model:
            cmd += ["-i", model]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stderr or r.stdout, file=sys.stderr)
            sys.exit(f"kraken failed: {r.returncode}")
        with open(out) as f:
            data = json.load(f)
    lines = []
    for ln in data.get("lines") or data.get("baselines") or []:
        bl = ln.get("baseline") or ln.get("bl") or []
        if not bl:
            continue
        xs = [p[0] for p in bl]
        ys = [p[1] for p in bl]
        lines.append((min(xs), max(xs), sum(ys)/len(ys)))  # x0, x1, y_center
    return lines

def cluster_columns(lines, img_w, gap_ratio=0.15):
    """Simple column clustering by x-overlap / gaps."""
    if not lines:
        return []
    # sort by x0
    lines = sorted(lines, key=lambda t: t[0])
    cols = []
    cur = [lines[0]]
    for ln in lines[1:]:
        # if significant gap from previous column's right edge
        prev_right = max(x1 for _, x1, _ in cur)
        if ln[0] > prev_right + img_w * gap_ratio:
            cols.append(cur)
            cur = [ln]
        else:
            cur.append(ln)
    cols.append(cur)
    # for each column: x0, x1, sorted ys
    result = []
    for col in cols:
        x0 = min(x0 for x0, _, _ in col)
        x1 = max(x1 for _, x1, _ in col)
        ys = sorted(y for _, _, y in col)
        result.append([round(x0), round(x1), [round(y) for y in ys]])
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+", help="photo(s) of manuscript pages")
    ap.add_argument("-o", "--output", default="autolayout.json")
    ap.add_argument("--model", help="optional Kraken segmentation model")
    ap.add_argument("--update", action="store_true", help="merge into existing autolayout.json")
    args = ap.parse_args()

    layout = {}
    if args.update and os.path.exists(args.output):
        with open(args.output) as f:
            layout = json.load(f)

    for img_path in args.images:
        name = os.path.basename(img_path)
        print(f"Processing {name} ...", file=sys.stderr)
        im = Image.open(img_path)
        lines = run_kraken(img_path, args.model)
        cols = cluster_columns(lines, im.width)
        layout[name] = {"c": cols}
        print(f"  {len(lines)} lines → {len(cols)} column(s)", file=sys.stderr)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"Wrote {args.output}", file=sys.stderr)

if __name__ == "__main__":
    main()
