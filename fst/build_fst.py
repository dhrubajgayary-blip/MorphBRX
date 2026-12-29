#!/usr/bin/env python3
"""Write the lexc sources of the FST analyser and generator from the same data and rules as ../analyser.py.

  python3 build_fst.py      then ./build.sh compiles them (see README.md)

Nothing about Bodo is written here: words come from core.json, ranking from weights.json, suffix order from
allowed / after, spellings from joinings, and joins from ../joins.py. Change those, then rebuild.

How it works: a lexc lexicon is a state (slot state, last letter, last suffix). The last letter is held back and only written
once the next suffix is known, so join() can change it (ं -> ङ) and no separate sound rules are needed.
"""
import argparse, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import analyser as an
from joins import join
P = argparse.ArgumentParser(); P.add_argument('--core'); P.add_argument('--out', default=os.path.join(HERE, 'build')); a = P.parse_args()
os.makedirs(a.out, exist_ok=True)
A = an.Analyser(core=a.core); W = A.w; KIND = A.KIND
APOS = {'N': 'n', 'PROPN': 'np', 'V': 'vblex', 'ADJ': 'adj', 'ADV': 'adv', 'PRO': 'prn', 'NUM': 'num', 'CONJ': 'cnjcoo', 'INTJ': 'ij', 'ADP': 'post', 'PART': 'mod'}
ATAG = {'NOM': 'nom', 'ACC': 'acc', 'GEN': 'gen', 'DAT': 'dat', 'ESS': 'loc', 'ABL': 'abl', 'ALL': 'all', 'INS': 'ins', 'PL': 'pl', 'PST': 'past', 'PRS': 'pres', 'FUT': 'fut', 'PROG': 'prog', 'NEG': 'neg',
        'INF': 'inf', 'IMP': 'imp', 'COND': 'cni', 'CVB': 'gna', 'CAUS': 'caus', 'NMLZ': 'ger', 'HAB': 'hab', 'FEM': 'f', 'MASC': 'm', '1': 'p1', '2': 'p2', '3': 'p3', 'SG': 'sg',
        'AGT': 'agnt', 'TERM': 'term', 'DISTR': 'dis', 'ASSOC': 'com', 'INTERR': 'itg', 'INCH': 'ingr'}
WORDY = {'MOD'}                                               # tags shared by many endings: the Apertium tag names the ending
esc = lambda s: re.sub(r'([^ऀ-ॿʼA-Za-z1-9])', r'%\1', s)
rom = {(x['d'], x['tag']): re.sub('[^a-z]', '', x['rom'].lower()) for x in A.sufs + A.prefix}

def own_pos(p): return [esc('+' + p)]
def own_suf(d, t): return [esc('+' + t), esc('/' + d)]
def ap_pos(p): return [esc('<%s>' % APOS.get(p, p.lower()))]
def ap_suf(d, t):
    if set(t.split(';')) & WORDY or t in ('CMPD', 'CMPDV'): return [esc('<%s_%s>' % (t.split(';')[0].lower(), rom.get((d, t)) or 'x'))]
    return [esc('<%s>' % ATAG.get(x, x.lower())) for x in t.split(';')]
def hold(s): return s[-2:] if s[-1] == an.TAG and len(s) > 1 else s[-1]     # letters that the next suffix may still change

class Lexc:
    def __init__(self, name, pos, suf, strict=False, plain=False):
        self.name, self.pos, self.suf, self.strict, self.plain = name, pos, suf, strict, plain
        self.ids = {}; self.todo = []; self.lex = {}; self.syms = set()
    def u(self, syms): self.syms.update(syms); return ''.join(syms)
    def node(self, *k):
        if k not in self.ids: self.ids[k] = 'L%d' % len(self.ids); self.todo.append(k)
        return self.ids[k]
    def line(self, up, low, to, w): return '%s:%s %s "weight: %.3f" ;' % (up or '0', esc(low) or '0', to, w)
    def roots(self):
        out = []; stems = dict(A.stems)
        if self.strict:                                       # रांखावरि is listed under रां खावरि: build that spelling
            for s, L in A.stems.items():
                for l, pos, k in L:
                    if ' ' in l and not any(x[0] == l and x[1] == pos for x in A.stems.get(l, ())): stems[l] = sorted(set(stems.get(l, [])) | {(l, pos, 'main')})
        for s, L in stems.items():
            for l, pos, k in L:
                e = A.pro_endings.get(s) if pos in ('PRO', 'ADV', 'CONJ') else None
                if self.strict and not (l == s or e and pos == 'PRO'): continue
                w = KIND[k] + W['stem'].get(l + '\t' + pos, W['stem_unk']); prev = pos if pos in W['ctx'] else 'N'
                ends = [tuple(x) for x in e or ()]; jn = ends.pop() if ends and ends[-1][1] == 'JOIN' else None
                if jn and pos != 'PRO': continue
                up = esc(l) + self.u(self.pos(pos)) + ''.join(self.u(self.suf(d, t)) for d, t, _ in ends)
                h = hold(s); st = an.START(pos)
                out.append(self.line(up, s[:len(s) - len(h)], self.node(st, h, prev, False, jn and jn[0]), w))
                if pos == 'V':                                # दा- + verb
                    for p in A.prefix: out.append(self.line(up + self.u(self.suf(p['d'], p['tag'])), p['d'] + s[:len(s) - len(h)], self.node(st, h, prev, True, None), w + 2.0))
        n = self.node('S_N', '1', 'NUM', False, None)         # 2004आव: digits, then a letter class like the digits themselves
        digits = '0123456789०१२३४५६७८९'
        num = [self.line(esc(c), c, 'Digits', 0) for c in digits + '.,:/%-'] + [self.line(self.u(self.pos('NUM')), '', n, W['stem_unk'])]
        return out + [self.line(esc(c), c, 'Digits', 0) for c in digits], num
    def expand(self, st, h, prev, pre, jn):
        out = []; low = '' if h == '1' else h; cut = 1 if h == '1' else 0
        if not jn and (not pre or st in ('S_V', 'V12', 'NP', 'P')):
            end = A._t(prev, '#'); out.append(self.line('', low, '#', end))
            if h == 'ं' and not self.strict: out.append(self.line('', 'ङ', '#', end + 1.0))     # दङ ~ दं
        for i, ns, f, fc, _ in A.next[st]:
            x = A.sufs[i]; d, t = x['d'], x['tag']
            if self.strict and f != d: continue
            if jn and not (d[:2] == 'नि' or d == 'नाव'): continue
            key = '%s:%s' % (d, t); c = fc + A._t(prev, key)
            up = self.suf(jn + d, 'PL;' + t) if jn else self.suf(d, t); ups = {self.u(up)}
            if self.plain and len(up) > 1: ups.add(self.u(up[:1]))
            for s, jc in ([(join(h, f), 0.0)] if self.strict else an.joinings(h, f)):
                if s == h: continue
                h2 = hold(s)
                for o in sorted(ups): out.append(self.line(o, s[cut:len(s) - len(h2)], self.node(ns, h2, key, pre, None), c + jc))
        return out
    def write(self):
        roots, num = self.roots(); body = ['LEXICON Root'] + roots + ['', 'LEXICON Digits'] + num; n = len(roots) + len(num)
        while self.todo:
            k = self.todo.pop(); e = self.expand(*k); n += len(e); body += ['', 'LEXICON ' + self.ids[k]] + e
        if self.name.startswith('apertium'):                   # sentence marks, as Apertium's tools expect them
            for c, t in ('।', '<sent>'), ('.', '<sent>'), ('?', '<sent>'), ('!', '<sent>'), (',', '<cm>'): body.insert(1, '%s%s:%s # ;' % (esc(c), self.u([esc(t)]), esc(c)))
        with open(os.path.join(a.out, self.name + '.lexc'), 'w', encoding='utf-8') as f:
            f.write('! made by build_fst.py, do not edit\nMultichar_Symbols ' + ' '.join(sorted(self.syms)) + '\n\n' + '\n'.join(body) + '\n')
        print(self.name, len(self.ids), 'states', n, 'entries')

def seen(name, pos, suf):
    """words seen in the UD training text: all their readings in full, because the ranking has learned the reading for the whole word"""
    X = Lexc(name, pos, suf); out = []
    for w in W['forms']:
        if not re.fullmatch('[ऀ-ॿʼ]+', w): continue
        best = {}
        for r in A.readings(w):
            if not an.whole(r, A.pro_endings): continue
            r['word'] = w; sc = A.score(r); e = [tuple(x) for x in A.pro_endings.get(r['stem'], ())] if r['pos'] in ('PRO', 'ADV', 'CONJ') else []; s = [x[:2] for x in r['suffixes']]
            if e and e[-1][1] == 'JOIN': d = e.pop()[0]; s[0] = (d + s[0][0], 'PL;' + s[0][1])
            up = esc(r['base']) + X.u(pos(r['pos'])) + ''.join(X.u(suf(d, t)) for d, t in ([(p['d'], p['tag']) for p in A.prefix if p['d'] == r['prefix']] + [x[:2] for x in e] + s))
            best[up] = min(sc, best.get(up, 999))
        out += [X.line(u, w, '#', sc) for u, sc in best.items()]
    with open(os.path.join(a.out, name + '.lexc'), 'w', encoding='utf-8') as f: f.write('! made by build_fst.py, do not edit\nMultichar_Symbols ' + ' '.join(sorted(X.syms)) + '\n\nLEXICON Root\n' + '\n'.join(out) + '\n')
    print(name, len(out), 'entries')

Lexc('analyser', own_pos, own_suf).write(); seen('seen', own_pos, own_suf)
Lexc('generator', own_pos, own_suf, strict=True, plain=True).write()
Lexc('apertium', ap_pos, ap_suf).write(); seen('apertium-seen', ap_pos, ap_suf)
Lexc('apertium-gen', ap_pos, ap_suf, strict=True).write()
