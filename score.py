#!/usr/bin/env python3
"""Score the analyser on the UD treebank: python3 score.py [dev|test|train]

Three steps: each word by itself, with the learned sentence context, and with the hand-written rules as well (if vislcg3 is installed).
Counted: all words except punctuation, numbers in digits, foreign words and typos. "all" = base word, class and grammar all right.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'context'), os.path.join(HERE, 'cg')]
import cg
from disambiguate import Tagger
from ud_map import sentences
part = sys.argv[1] if len(sys.argv) > 1 else 'dev'
T = Tagger(); S = list(sentences(part)); O = [T.order(s) for s, _ in S]
try: R = cg.apply(O)
except SystemExit as e: print('without the rules:', e); R = None
def line(name, first):
    c = [0, 0, 0]; n = listed = 0
    for i, (s, G) in enumerate(S):
        for j, g in enumerate(G):
            if g is None: continue
            n += 1
            if not g: continue
            r = first(i, j); x = next(x for x, q in zip(g, s[j][1]) if q is r); c[0] += x[0]; c[1] += x[0] and x[1]; c[2] += all(x); listed += any(map(all, g))
    print('%-28s base %.1f   base + class %.1f   all %.1f' % (name, *(100 * x / n for x in c))); return n, 100 * listed / n
n, listed = line('word by itself', lambda i, j: S[i][0][j][1][0]); line('with sentence context', lambda i, j: O[i][j][1][0])
if R: line('with context and rules', lambda i, j: cg.order(O[i][j][1], R[i][j])[0])
print('%s: %d words; the right reading is somewhere in the list for %.1f%%' % (part, n, listed))
