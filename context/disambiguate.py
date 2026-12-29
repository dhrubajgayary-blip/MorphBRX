#!/usr/bin/env python3
"""Order each word's readings by the sentence around it. No reading is removed, only the order changes.

  python3 disambiguate.py 'आं बिजाब फरायदों।'          first reading of each word      (--all: every reading, --fst: readings from ../fst)
  from disambiguate import Tagger; Tagger().sentence('आं बिजाब फरायदों।')   -> [(word, readings, likeliest first), ...]

A log-linear model over the readings of ../analyser.py: its own score, plus what the word, its class and tags, and the words
next to it look like in the UD training sentences. Weights: context.json.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
PUNCT = '।॥.,;:?!"“”‘()[]{}–—…|/-'
def split(text):
    """words and punctuation; ʼ, hyphens inside a word, and dots or commas inside numbers and initials stay"""
    return re.findall(r"[0-9०-९]+(?:[.,:/][0-9०-९]+)*[ऀ-ॣॱ-ॿʼ'’]*|(?:[ऀ-ॣ]{1,4}\.){2,}[ऀ-ॣ]*|[ऀ-ॣॱ-ॿʼA-Za-z'’ʹ`´ऽ]+(?:-[ऀ-ॣॱ-ॿʼA-Za-z0-9०-९'’]+)*|[^\s]", text)
def is_punct(w): return all(c in PUNCT or c in "'’`" for c in w)
def tags(r): return [t for _, t, *_ in r['suffixes']]
def short(r): return r['class'] + '|' + (tags(r) or ['-'])[-1]
def full(r): return r['pos'] + '|' + '+'.join(tags(r)) + ('|da' if r['prefix'] else '')
def view(sent):
    """each word with the tag of its first reading; sent = [(word, readings)], punctuation has no readings"""
    return [w for w, _ in sent], ['PUNCT' if is_punct(w) else short(R[0]) if R else 'NONE' for w, R in sent]
def features(sent, i, W, T):
    w, R = sent[i]; n = len(sent)
    p, q = (W[i - 1], T[i - 1]) if i else ('<s>', '<s>'); nx, nt = (W[i + 1], T[i + 1]) if i + 1 < n else ('</s>', '</s>')
    if nt == 'PUNCT' and nx in '।.?!': nt = '</s>'
    out = []
    for r in R:
        s, g, b = short(r), full(r), r['base'] + '|' + r['pos']
        out.append(['s ' + s, 'g ' + g, 'b ' + b, 'wg ' + w + ' ' + g,                       # the word itself
                    'pt ' + q + ' ' + s, 'nt ' + nt + ' ' + s, 'pn ' + q + ' ' + nt + ' ' + s,       # tags of the neighbours
                    'pw ' + p + ' ' + s, 'nw ' + nx + ' ' + s, 'bpt ' + b + ' ' + q, 'bnt ' + b + ' ' + nt])     # neighbouring words; this base next to a tag
    return out
class Tagger:
    def __init__(self, model=None, fst=False):
        from analyser import Analyser
        m = json.load(open(model or os.path.join(HERE, 'context.json'), encoding='utf-8')); self.w, self.a = m['weights'], m['score']
        self.A = Analyser(); self.fst = fst
    def readings(self, words):
        ws = [w for w in words if not is_punct(w)]; F = {}
        if self.fst:
            sys.path.insert(0, os.path.join(HERE, '..', 'fst')); import bodo_fst; from analyser import clean
            G = bodo_fst.analyse(sorted({clean(w) for w in ws}), self.A); F = {w: G[clean(w)] for w in ws if G[clean(w)]}
        return [(w, [] if is_punct(w) else F.get(w) or self.A.analyse(w)) for w in words]
    def order(self, sent):
        """[(word, readings)] -> the same, readings re-ordered"""
        from analyser import clean
        sent = [(clean(w), R) for w, R in sent]; W, T = view(sent); out = []
        for i, (w, R) in enumerate(sent):
            z = [sum(self.w.get(f, 0) for f in fs) - self.a * r['score'] for fs, r in zip(features(sent, i, W, T), R)]
            out.append((w, [R[j] for j in sorted(range(len(R)), key=lambda j: -z[j])]))
        return out
    def sentence(self, text): return self.order(self.readings(split(text) if isinstance(text, str) else text))
if __name__ == '__main__':
    from analyser import show
    o = [x for x in sys.argv[1:] if x[:2] == '--']; text = ' '.join(x for x in sys.argv[1:] if x[:2] != '--') or sys.stdin.read()
    T = Tagger(fst='--fst' in o)
    for line in text.split('\n'):
        for w, R in T.sentence(line):
            if '--all' in o: print(w); [print('   ', show(r)) for r in R]
            else: print(w, show(R[0]) if R else '', sep='\t')
