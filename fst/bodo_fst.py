#!/usr/bin/env python3
"""Use the compiled FST from Python, through hfst-lookup.

  python3 bodo_fst.py थांदोंमोन                       all readings, likeliest first
  python3 bodo_fst.py -g 'थां+V+PROG+PST'            build the word
"""
import collections, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
def lookup(fst, items):
    p = subprocess.run(['hfst-lookup', '-q', os.path.join(HERE, fst)], input='\n'.join(items) + '\n', capture_output=True, text=True, check=True)
    out = collections.defaultdict(list)
    for l in p.stdout.split('\n'):
        x = l.split('\t')
        if len(x) == 3 and x[2] != 'inf': out[x[0]].append((x[1], float(x[2])))
    return out
def parse(s, w, score, A):
    """थां+V+PROG/दों+PST/मोन -> the same dict as ../analyser.py; compounds become one base word there (finish)"""
    import analyser as an
    base, pos, *t = s.split('+'); suf = [(x.split('/')[1], x.split('/')[0], '') for x in t]
    pre = ''
    if suf and suf[0][:2] in {(p['d'], p['tag']) for p in A.prefix}: pre = suf.pop(0)[0]
    r = dict(base=base, stem=base, pos=pos, kind='main', prefix=pre, note='', suffixes=suf, path_tags=t, score=round(score, 3), word=w)
    r['class'] = an.final_class(pos, [x[1] for x in suf])
    return an.finish(r, A.compounds, {}, A.derived)
def analyse(ws, A=None):
    if A is None:
        from analyser import Analyser; A = Analyser()
    F = lookup('bodo-analyser.hfstol', ws)
    return {w: [parse(s, w, c, A) for s, c in sorted(F.get(w, []), key=lambda x: x[1])] for w in ws}
if __name__ == '__main__':
    gen = sys.argv[1] == '-g'; items = sys.argv[2 if gen else 1:]
    if not gen:
        from analyser import clean; items = [clean(w) for w in items]
    F = lookup('bodo-generator.hfstol' if gen else 'bodo-analyser.hfstol', items)
    for w in items:
        print(w)
        for s, c in sorted(F.get(w, []), key=lambda x: x[1]): print('   %6.2f  %s' % (c, s))
