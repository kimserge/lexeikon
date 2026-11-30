set -e
python3 fixfull.py
python3 dashmerge.py
bash all.sh | grep -E "total|new"
python3 tkpass.py write /home/claude/work/tkx/ex | tail -1
python3 tkpass.py write /home/claude/work/tkx2/ex | tail -1
python3 orphans.py write | tail -1
CUR=1 python3 strict.py | tail -1
python3 align.py write 0.5 | tail -1
python3 relax.py write 0.55 | tail -1
python3 shared.py write | tail -1
python3 parent.py write | tail -1
python3 wordpass.py write | tail -1
python3 orphans.py write | tail -1
python3 homonyms.py write | tail -1
python3 orphans.py write | tail -1
python3 newfilter.py write | tail -1
python3 homorder.py write | tail -1
python3 manual.py
python3 greek.py
