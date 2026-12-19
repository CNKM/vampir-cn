"""Check Chinese translations: missing rows, length overflow, control markers, unique chars.

    python tools/zh_check.py                 # whole zh/rows
    python tools/zh_check.py M0_C_M0_STC_003 # check done/<slice>.json for the given slices
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TR = os.path.join(ROOT, 'work', 'translation', 'zh')
ROWS = os.path.join(TR, 'rows')
SLICES = os.path.join(TR, 'slices')
DONE = os.path.join(TR, 'done')
MARK = re.compile(r'\{[A-Z_]+\}|▼|\[[^\]]*\]')


def cells(s):
    return len(s)


def markers(s):
    return sorted(MARK.findall(s))


def check_pairs(pairs, label):
    over, marks, missing, bad = [], [], 0, []
    for rid, jp, en, zh in pairs:
        if zh is None:
            missing += 1
            continue
        if cells(zh) > cells(jp):
            over.append((cells(zh) - cells(jp), rid, jp, zh))
        if markers(zh) != markers(jp):
            marks.append((rid, jp, zh, markers(jp), markers(zh)))
        for ch in zh:
            if ord(ch) < 0x20 and ch not in '\n\r\t':
                bad.append((rid, zh))
                break
    print('== %s: rows %d, missing %d, over-length %d, marker-mismatch %d' %
          (label, len(pairs), missing, len(over), len(marks)))
    over.sort(reverse=True)
    for d, rid, jp, zh in over[:25]:
        print('  OVER +%d %s | jp=%r | zh=%r' % (d, rid, jp, zh))
    for rid, jp, zh, a, b in marks[:15]:
        print('  MARK %s | jp=%r | zh=%r | %r -> %r' % (rid, jp, zh, a, b))
    return over, marks


def main():
    args = sys.argv[1:]
    if args:
        for s in args:
            sp = os.path.join(SLICES, s + '.json')
            dp = os.path.join(DONE, s + '.json')
            sl = json.load(open(sp, encoding='utf8'))
            if not os.path.exists(dp):
                print('== %s: NOT DONE (%d rows)' % (s, len(sl['rows'])))
                continue
            d = {t['id']: t.get('zh', '') for t in json.load(open(dp, encoding='utf8'))}
            pairs = [(r['id'], r['jp'], r.get('en', ''), d.get(r['id'])) for r in sl['rows']]
            check_pairs(pairs, s)
            for r in sl['rows']:
                for v in (r.get('en_variants') or []):
                    pass
        return
    allpairs = []
    for p in sorted(glob.glob(os.path.join(ROWS, '*.json'))):
        if p.endswith('.en.json'):
            continue
        rows = json.load(open(p, encoding='utf8'))
        pairs = [(r['id'], r['jp'], r.get('en', ''), r.get('zh') if r.get('zh_done') else None) for r in rows]
        check_pairs(pairs, os.path.basename(p))
        allpairs += [(os.path.basename(p),) + x for x in pairs]
    done = [x for x in allpairs if x[4] is not None]
    chars = {}
    for fn, rid, jp, en, zh in done:
        for ch in zh:
            chars[ch] = chars.get(ch, 0) + 1
    print('done rows %d / %d; unique zh chars %d' % (len(done), len(allpairs), len(chars)))
    for ch, n in sorted(chars.items(), key=lambda kv: -kv[1])[:10]:
        print('  %r x%d' % (ch, n))


if __name__ == '__main__':
    main()
