#!/usr/bin/env python3
"""Bodo morphological analyser: a word in Devanagari or Standard Roman -> base word, part of speech, suffix tags.

  python3 analyser.py दैखांनाय मावदोंमोन            (all readings, likeliest first)
  from analyser import Analyser; Analyser().analyse('दैखांनाय')

Data: core.json (words, spellings, suffixes) and weights.json (ranking). Joins: joins.py. Suffix order follows the slots of the affix list (see allowed / after).
"""
import collections, json, math, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from joins import join, MATRA, INDEP, isC
MAX = 6                                                       # most suffixes in one word
START = lambda p: 'S_V' if p == 'V' else 'S_VN' if p in ('ADJ', 'X') else 'S_PRO' if p == 'PRO' else 'S_N'
TAG = 'ʼ'

def clean(w):
    w = unicodedata.normalize('NFC', w)
    w = re.sub('[\u200b-\u200d\ufeff]', '', w).replace('ऱ', 'र').replace('र्इ', 'ई').replace('र्ई', 'ई').replace('ॽ', '')      # र्इशोर = ईशोर
    w = w.replace('ाे', 'ो').replace('ाै', 'ौ')                  # जोङाे: ो typed as ा + े
    w = re.sub('ं+', 'ं', w)                                   # बांंसिन
    return re.sub("['’‘ʹ`´ऽ]", TAG, w)

def allowed(st, s, x):
    """may suffix x in slot s follow state st? one table for all suffixes"""
    t = x['tag']
    if s == 'PRO': return st == 'S_PRO'
    if s == 'AFTER_NEG': return st == 'NEG'
    if s == 'AFTER_NAI': return st == 'B'
    if s == 'AFTER_V3': return st == 'V3'                     # हायाखैसै, हमदोंसै
    if s == 'PBA': return st in ('S_PRO', 'N3', 'NX')
    if s == 'NSIM': return st in ('S_N', 'S_VN', 'S_PRO', 'N1', 'N2', 'N3', 'NX', 'B', 'V3', 'NEG')
    if s == 'NPST': return st == 'V3' or st in ('S_N', 'S_VN', 'S_PRO', 'N1', 'N2', 'N3', 'NX', 'B')
    if s == 'NADV': return st == 'S_N'
    if t == 'NEG.FILL': return st == 'NEG'
    if st == 'NEG' and (t == 'PST' and x['d'] == 'मोन' or t == 'FUT' or x['d'] == 'दां'): return True
    if st[:2] == 'S_':
        z = st[2:]
        if z == 'VN' and (x['d'] == 'यै' and t == 'NEG'): return False
        if s == 'P': return True
        if s[0] == 'V' or s == 'B': return 'V' in z
        return z != 'V'
    if st == 'NEG' and x['d'] == 'ला' and s == 'V1': return True
    if st == 'V3' and x['d'] in ('खौ', 'नि') and t in ('ACC', 'GEN'): return True              # जागोनखौ
    if st == 'V12' and t == 'NOM': return False             # फैहाया = फै + हा + -आ NEG
    if st == 'V12': return s in ('V1', 'V2', 'V3', 'V4', 'B', 'P')
    if st in ('V3', 'NEG'): return s in ('V4', 'B', 'P') and x['tag'] not in ('INF', 'IMP;1;PL')
    if st == 'V4': return s == 'P'
    if st == 'B': return s in ('N1', 'N2', 'N3', 'P') or x['d'] in ('ब्ला', 'खाय')
    if st == 'NP' and x['d'] == 'ब्ला' and t == 'COND': return True      # फैनायमोनब्ला, गोनांमोनब्ला: past -मोन after a noun form, then -ब्ला
    if st == 'N1': return s in ('N1', 'N2', 'N3', 'P')
    if st == 'N2': return s in ('N3', 'P')
    if st == 'N3': return s in ('N3', 'P')
    return s == 'P'                                           # NX, P
def after(st, s, x):
    if s in ('V0', 'V1', 'V2'): return 'V12'
    if s == 'V3': return 'NEG' if x['tag'] == 'NEG' and x['d'] == 'ा' else 'V3'
    if s == 'N3': return 'NX' if st == 'N3' else 'N3'
    if s == 'AFTER_NEG' and x['d'] in ('खै', 'सै'): return 'V3'
    if s == 'AFTER_NEG' and x['d'] == 'खि': return 'NEG'
    if s == 'NPST': return 'NP'
    if s in ('PRO', 'AFTER_NEG', 'AFTER_NAI', 'AFTER_V3', 'NADV', 'NSIM', 'PBA'): return 'P'
    return s

ASIDE = {'geminate': 1.5, 'apart': 1.0, 'glide': 1.0, 'tone': 1.0, 'yi': 2.0, 'form': 0.7}
def joinings(a, d):
    """every way the corpus writes stem a + suffix d: [(surface, cost)]; the first is the standard join"""
    out = [(join(a, d), 0.0)]; seen = {out[0][0]}
    def add(s, k):
        if s not in seen: seen.add(s); out.append((s, ASIDE[k]))
    b, z = d[0], a[-1]
    m = MATRA.get(b) or (b if b in INDEP else None)
    if m:
        add(a + INDEP[m] + d[1:], 'apart')                    # पुलिसआ, बिथांआ
        if z in 'ुूउऊौऔोओʼ': add(a + 'व' + m + d[1:], 'glide')
        if z in 'ािीुूेैोौआइईउऊएऐओऔʼ' or isC(z): add(a + 'य' + m + d[1:], 'glide')
        if z == 'ं': add(a + m + d[1:], 'apart'); add(a + 'य' + m + d[1:], 'apart'); add(a + 'ङ' + m + d[1:], 'apart')
    elif d == 'यै':
        s = out[0][0]
        if s[-1] == 'ै': add(s[:-1] + 'ि', 'yi')                # नङि ~ नङै
    if isC(b) and b == z: add(a + '्' + d, 'geminate')          # होन्ना = होन + ना
    if TAG in d:
        s = out[0][0]; i = s.rfind(TAG); add(s[:i] + s[i + 1:], 'tone')
    return out

FOLD = [('ी', 'ि'), ('ू', 'ु'), ('ई', 'इ'), ('ऊ', 'उ'), ('श', 'स'), ('ष', 'स'), ('्', ''), (TAG, ''), ('ण', 'न'), ('ाइ', 'ाय'), ('आइ', 'आय'), ('ाउ', 'ाव'), ('आउ', 'आव'), ('़', ''),
        ('ङ', 'ं'), ('ठ', 'थ'), ('ट', 'थ'), ('ड', 'द'), ('ढ', 'द'), ('त', 'थ'), ('प', 'फ'), ('क', 'ख'), ('भ', 'ब'), ('ँ', 'ं')]
def fold(s):
    for a, b in FOLD: s = s.replace(a, b)
    return s

def rjoinings(R, D, f, d):
    """roman stem R (Devanagari D) + roman suffix f (Devanagari d): [(surface, cost)], the usual spelling first"""
    b, z = d[0], D[-1]; y = b == 'य' and d[1:2] in INDEP and d[1:2] != ''
    if not (y or b in MATRA or b in INDEP):
        return [(R + f[1:], 0.0), (R + f, 0.3)] if z == 'ब' and d.startswith('ब्र') else [(R + f, 0.0)]
    v = f[1:] if y else f                                     # ywi -> wi, ia -> a
    if z in 'यव' and R[-1] in 'io':                             # nai + a = naya, thao + a = thaoa
        c = R[:-1] + ('y' if z == 'य' else 'w') + v; out = [c, R + v, R + 'y' + v] if z == 'य' else [R + v, c, R + 'y' + v]
    elif z in 'खथफ' and R[-1] in 'ktp': out = [R + 'h' + v, R + v]     # mut + a = mutha
    elif isC(z) or z == 'ं': out = [R + v] + ([R + 'y' + v] if y else [])
    elif d.startswith('ाय') and z == 'ा': return [(R + f[1:], 0.0)]
    elif d == 'ि' and z == 'ा': return [(R[:-1] + 'i', 0.0)]
    elif y or join(D, d)[len(D):len(D) + 1] == 'य': out = [R + 'y' + v, R + v, R + 'i' + v]
    else: out = [R + v, R + 'y' + v]
    return [(s, 0.3 if i else 0.0) for i, s in enumerate(out)]

CLASS = {'NMLZ': 'N', 'AGT': 'N', 'PROF': 'N', 'PLACE': 'N', 'ABST': 'N', 'ETHN': 'ADJ', 'ADVZ': 'ADV', 'VBZ': 'V', 'ADJZ': 'ADJ', 'ORD': 'ADJ', 'CMPD': 'ADJ', 'CMPDV': 'V', 'MOD;ADJZ': 'ADJ'}
DERIV = set(CLASS) | {'MOD', 'FEM', 'MASC', 'AUG', 'DIM', 'ITER', 'RECP', 'INCH', 'FEM;MOD', 'HAB', 'CMPR', 'SPRL', 'ASSR;MOD', 'PROSP;MOD', 'CAUS;MOD', 'MOD;NMLZ;ADJZ', 'HAB;ADJZ', 'MASC;HAB', 'FEM;HAB'}
def final_class(pos, tags):
    """word class after the class-changing suffixes: दैखां V + -नाय -> N"""
    for t in tags: pos = CLASS.get(t, pos)
    return pos

def whole(r, endings):
    """नोंसि- and गावसि- only exist with -नि... or -नाव after them (नोंसिनि, नोंसिनाव)"""
    e = endings.get(r['stem']) if r['pos'] == 'PRO' else None
    return not e or e[-1][1] != 'JOIN' or bool(r['suffixes']) and (r['suffixes'][0][0][:2] == 'नि' or r['suffixes'][0][0] == 'नाव')
def finish(r, table, endings, derived):
    """नोंथां = नों + -थां: show the endings that sit inside a pronoun stem (and माब्लाबा = माब्ला + -बा).
    गुन + गोनां is a compound, not base + suffix: make the whole compound the base word and list its parts"""
    if r['pos'] in ('PRO', 'ADV', 'CONJ') and r['stem'] in endings:
        e, s = [tuple(x) for x in endings[r['stem']]], r['suffixes']
        if e[-1][1] == 'JOIN': d, _, rom = e.pop(); s = [(d + s[0][0], 'PL;' + s[0][1], rom + s[0][2].lstrip('-'))] + s[1:]
        r = dict(r, suffixes=e + s)
    tags = [t for _, t, _ in r['suffixes']]
    i = next((n for n, t in enumerate(tags) if t in ('CMPD', 'CMPDV')), None)
    if i is not None:
        a = r['base']
        for d, _, _ in r['suffixes'][:i]: a = join(a, d)
        b = r['suffixes'][i][0]
        r = dict(r, base=join(a, b), stem=join(a, b), pos=CLASS[tags[i]], parts=[a, b], suffixes=r['suffixes'][i + 1:])
        if b == 'नोहा': del r['parts']; r['built'] = [a + '|V', '-नो|INF', 'हा|V']               # जानोहागौ
        if b == 'नाथा': del r['parts']; r['built'] = [a + '|V', '-ना|CVB', 'था|V']              # थांनाथानाय
    elif r['base'] in table: r['parts'] = table[r['base']]
    elif r['base'] + '\t' + r['pos'] in derived: r['built'] = derived[r['base'] + '\t' + r['pos']]      # गेलेमु = गेले|V + -मु|ABST
    return r

def rkey(r): return ' '.join([r['prefix'] + r['base'], r['pos']] + ['%s:%s' % (d, t) for d, t, _ in r['suffixes']])

class Analyser:
    def __init__(self, core=None, weights=None):
        core = json.load(open(core or os.path.join(HERE, 'core.json'), encoding='utf-8'))
        wp = weights or os.path.join(HERE, 'weights.json')
        self.w = json.load(open(wp, encoding='utf-8')) if os.path.exists(wp) else None
        self.pro = core['pro']; self.sufs = core['suffixes']; self.prefix = core['prefixes']; self.compounds = core.get('compounds', {}); self.pro_endings = core.get('pro_endings', {}); self.derived = core.get('derived', {})
        self.stems = collections.defaultdict(list)
        for f, l, p, k in core['stems']: self.stems[f].append((l or f, p, k))
        self.folded = None; self.rom = core.get('roman', {}); self.rom_suf = core.get('roman_suffixes', {}); self.rstems = None
        self._nexts(); self.cache = {}
        if core.get('inflected') and not core.get('pruned'): self._prune(core['inflected'])
    def _nexts(self):
        self.next = {}
        S = ['S_V', 'S_N', 'S_VN', 'S_PRO', 'V12', 'V3', 'NEG', 'V4', 'B', 'N1', 'N2', 'N3', 'NX', 'NP', 'P']
        for st in S:
            L = []
            for i, x in enumerate(self.sufs):
                s = next((s for s in x['slots'] if allowed(st, s, x)), None)
                if s is None: continue
                for f in [x['d']] + x['forms']:
                    core = (f[1:] if f[0] in INDEP or f[0] in MATRA or f[0] == 'य' else f).split(TAG)[0].rstrip('ंा')
                    if f == 'यै': core = ''
                    L.append((i, after(st, s, x), f, 0.0 if f == x['d'] else ASIDE['form'], core))
            self.next[st] = L
    def _prune(self, inflected):
        """drop dictionary entries that are only inflected forms when the rules explain them from another entry"""
        gone = 0
        for k in inflected:
            f, p = k.split('\t')
            old = self.stems.get(f, [])
            keep = [s for s in old if not (s[0] == f and s[1] == p)]
            if len(keep) == len(old): continue
            self.stems[f] = keep
            if any(r['suffixes'] and r['pos'] == p for r in self.readings(f)): gone += 1
            else: self.stems[f] = old
            if not self.stems[f]: del self.stems[f]
        # other spellings of a dropped entry go the same way: मोन्दों is मोन + -दों, not a spelling of मोनदों
        dropped = {k for k in (tuple(k.split('\t')) for k in inflected) if k[1] == 'V' and not any(s[:2] == k for s in self.stems.get(k[0], []))}
        for f, old in list(self.stems.items()):
            keep = [s for s in old if s[:2] not in dropped]
            if len(keep) == len(old): continue
            self.stems[f] = keep
            if not any(r['suffixes'] and r['pos'] == 'V' for r in self.readings(f)): self.stems[f] = old
        self.pruned = gone
    # -------------------------------------------------------------- search
    def _chains(self, w, cur, st, n, cost, out, path):
        if cur == w: out.append((tuple(path), cost, st))
        elif cur[-1] == 'ं' and w == cur[:-1] + 'ङ': out.append((tuple(path), cost + 1.0, st))    # दङ ~ दं
        if n == MAX: return
        rem = w[max(0, len(cur) - 1):]
        for i, ns, f, fc, core in self.next[st]:
            if core and core not in rem: continue
            for s, jc in joinings(cur, f):
                if len(s) > len(w) + 1 or s == cur: continue
                if not (w.startswith(s) or len(s) > 1 and s[-1] in 'ʼंा' and w.startswith(s[:-1])): continue
                self._chains(w, s, ns, n + 1, cost + fc + jc, out, path + [i])
    def _readings(self, w, stems):
        res = []
        for i in range(1, len(w) + 1):
            p = w[:i]; c = [p]
            if i < len(w): c.append(p + TAG)
            if i < len(w) and w[i] == 'ङ': c.append(p + 'ं')
            if i < len(w) and w[i] == 'ि': c.append(p + 'ा')
            for s in c:
                if s not in stems: continue
                groups = collections.defaultdict(list)
                for l, pos, k in stems[s]: groups[START(pos)].append((l, pos, k))
                for st, L in groups.items():
                    out = []; self._chains(w, s, st, 0, 0.0, out, [])
                    for path, cost, end in out:
                        for l, pos, k in L: res.append((s, l, pos, k, path, cost, end))
        return res
    def readings(self, w):
        out = []
        def emit(rs, pre, extra, note=''):
            for s, l, pos, k, path, cost, end in rs:
                if pre and (pos != 'V' or end not in ('S_V', 'V12', 'NP', 'P')): continue
                sufs = [self.sufs[i] for i in path]
                out.append(dict(base=l, stem=s, pos=pos, kind=k, prefix=pre, path=path, note=note,
                                suffixes=[(x['d'], x['tag'], x['rom']) for x in sufs], cost=cost + extra))
        emit(self._readings(w, self.stems), '', 0.0)
        for p in self.prefix:
            if w.startswith(p['d']) and len(w) > len(p['d']) + 1: emit(self._readings(w[len(p['d']):], self.stems), p['d'], 0.0)
        return out
    def _number(self, w):
        """2004आव, बि.एस.इ.नि: digits or initials + suffixes"""
        m = re.match('[0-9०-९][0-9०-९.,:/%-]*', w) or re.match(r'(?:[ऀ-ॿʼ]{1,4}\.)+(?:[ऀ-ॿ]{1,3}(?=(?:नि|आव|खौ|नो|आ|जों|फोर)))?', w)
        if not m: return []
        pos = 'NUM' if m.group(0)[0] in '0123456789०१२३४५६७८९' else 'PROPN'
        return self._readings(w, {m.group(0): [(m.group(0), pos, 'main')]})
    def analyse(self, w, guess=True):
        w = clean(w).strip(' .,;:!?।"()“”–') if not re.search(r'\..', clean(w)) else clean(w)
        if w in self.cache: return self.cache[w]
        if re.search('[a-zA-Z]', w) and not re.search('[ऀ-ॿ]', w): return self._rank(w, self._roman(w.lower().strip('-'), guess))
        out = self.readings(w); note = ''
        if not out:
            for r in self._number(w):
                out.append(dict(base=r[1], stem=r[0], pos=r[2], kind='main', prefix='', path=r[4], note='', suffixes=[(self.sufs[i]['d'], self.sufs[i]['tag'], self.sufs[i]['rom']) for i in r[4]], cost=r[5]))
        if not out and '-' in w[1:-1]:                            # लोगो-लोगो, हाबसन-गोहोथिखौ: the last part carries the suffixes
            head, _, last = w.rpartition('-')
            out = [dict(r, base=head + '-' + r['base'], stem=head + '-' + r['stem']) for r in self.analyse(last, guess) if not r['prefix']]
        h = len(w) // 2
        if not out and len(w) > 3 and w[:h] == w[h:]:              # रोखोमरोखोम: a word said twice
            out = [dict(r, suffixes=[(w[:h], 'RDP', '')], cost=r['cost'] + 1) for r in self.readings(w[:h]) if not r['suffixes']]
        out = [r for r in out if whole(r, self.pro_endings)]
        if not out: out = [r for r in self._loose(w) if whole(r, self.pro_endings)]
        if not out and guess: out = self._guess(w)
        for r in out: r['word'] = w
        return self._rank(w, out)
    def _rank(self, w, out):
        """score the readings, tidy them (finish) and keep the best of each kind; r['word'] is the word in Devanagari"""
        for r in out:
            r['score'] = round(self.score(r), 3) if '-' not in r['stem'] or 'score' not in r else r['score']
            r['class'] = final_class(r['pos'], [t for _, t, _ in r['suffixes']])
        best = {}
        for r in sorted((finish(r, self.compounds, self.pro_endings, self.derived) for r in out), key=lambda r: r['score']):
            b = best.setdefault((r['base'], r['pos'], r['prefix'], tuple(r['suffixes'])) + ((r['word'],) if r['word'] != w else ()), r)
            if 'parts' in r: b.setdefault('parts', r['parts'])
        out = list(best.values()); self.cache[w] = out
        return out
    def _loose(self, w):
        """second try with spelling differences levelled out (halant, ʼ, long vowels, श/स, ट/थ, य/इ)"""
        if self.folded is None:
            self.folded = collections.defaultdict(list)
            for f, L in self.stems.items():
                if len(f) > 2: self.folded[fold(f)] += [x for x in L if x not in self.folded[fold(f)]]
            keep = self.next; self.sufs_f = [dict(x, d=fold(x['d']) or x['d'], forms=[]) for x in self.sufs]
            real, self.sufs = self.sufs, self.sufs_f
            self._nexts(); self.next_f, self.next, self.sufs = self.next, keep, real
        keep, self.next = self.next, self.next_f
        rs = self._readings(fold(w), self.folded); self.next = keep
        return [dict(base=l, stem=s, pos=p, kind=k, prefix='', path=path, note='spelling', suffixes=[(self.sufs[i]['d'], self.sufs[i]['tag'], self.sufs[i]['rom']) for i in path],
                     cost=c + 3.0) for s, l, p, k, path, c, e in rs]
    # -------------------------------------------------------------- roman: the same search, with each reading's Devanagari word built alongside
    def _roman_index(self):
        self.rstems = collections.defaultdict(list)
        for d, L in self.rom.items():
            for x in L if d in self.stems else ():
                self.rstems[x].append(d)
        self.rnext = {st: [(i, ns, x, f) for i, ns, f, _, _ in L if f == self.sufs[i]['d'] for x in self.rom_suf.get(f, ())] for st, L in self.next.items()}
    def _rchains(self, w, R, D, st, n, cost, out, path):
        if R == w: out.append((tuple(path), cost, st, D))
        if n == MAX: return
        for i, ns, f, d in self.rnext[st]:
            for s, jc in rjoinings(R, D, f, d):
                if len(s) > len(w) + 1 or not (w.startswith(s) or len(s) > 1 and s[-1] in 'io' and w.startswith(s[:-1])): continue
                self._rchains(w, s, join(D, d), ns, n + 1, cost + jc, out, path + [i])
    def _rreadings(self, w, pre=None):
        res = []
        for i in range(1, len(w) + 1):
            p = w[:i]; c = [p]
            if i < len(w) and p[-1] == 'y': c.append(p[:-1] + 'i')
            if i < len(w) and p[-1] == 'w': c.append(p[:-1] + 'o')
            for x in c:
                for d in self.rstems.get(x, ()):
                    groups = collections.defaultdict(list)
                    for l, pos, k in self.stems[d]:
                        if k in ('main', 'loan') or pos in ('PRO', 'NUM') or l != d and ' ' in l: groups[START(pos)].append((l, pos, k))
                    for st, L in groups.items():
                        out = []; self._rchains(w, x, d, st, 0, 0.0, out, [])
                        for path, cost, end, D in out:
                            for l, pos, k in L:
                                if pre and (pos != 'V' or end not in ('S_V', 'V12', 'NP', 'P')): continue
                                res.append(self._rmake(l, d, pos, k, path, cost, (pre['d'] if pre else '') + D, pre['d'] if pre else ''))
        return res
    def _rmake(self, base, stem, pos, kind, path, cost, word, prefix='', note=''):
        return dict(base=base, stem=stem, pos=pos, kind=kind, prefix=prefix, path=path, note=note, word=word, cost=cost,
                    suffixes=[(self.sufs[i]['d'], self.sufs[i]['tag'], self.sufs[i]['rom']) for i in path])
    def _rguess(self, w, least=4):
        """digits + endings, or an unknown word: the base stays in roman"""
        m = re.match('[0-9][0-9.,:/%-]*', w); res = []
        if not m and (not re.fullmatch('[a-z]+', w) or len(w) < least): return []
        for i in [m.end()] if m else range(2, len(w) + 1):
            s = w[:i]
            for pos in ('NUM',) if m else ('N', 'V'):
                if pos == 'V' and i == len(w): continue
                out = []; self._rchains(w, s, 'त' if s[-1] not in 'aeiouw' else 'ु' if s[-1] in 'uow' else 'े', 'S_' + ('V' if pos == 'V' else 'N'), 0, 0.0, out, [])
                for path, c, end, _ in out:
                    if not m and (len(path) > 3 or any(self.sufs[k]['tag'].split(';')[0] in ('MOD', 'FEM', 'AUG', 'DIM', 'MASC', 'PROF', 'FOC', 'INTERR', 'COMP', 'CMPD', 'CMPDV') for k in path)): continue
                    if path and pos == 'V' and sum(len(self.rom_suf[self.sufs[k]['d']][0]) for k in path) < 3: continue
                    res.append(self._rmake(s, s, pos, 'main' if m else 'guess', path, c + (2.0 if pos == 'V' else 0.0), '', note='' if m else 'guess'))
        return res
    def _roman(self, w, guess=True):
        if self.rstems is None: self._roman_index()
        out = self._rreadings(w)
        for p in self.prefix:
            r = p['rom'].strip('-')
            if w.startswith(r) and len(w) > len(r) + 1: out += self._rreadings(w[len(r):], p)
        out = [r for r in out if whole(r, self.pro_endings)]
        if not out and '-' in w[1:-1] and w[0].isalpha():        # lwgw-lwgw: the last part carries the suffixes
            head, _, last = w.rpartition('-'); h = self.analyse(head, guess); h = h[0]['word'] if h else ''; res = []
            for r in self.analyse(last, guess):
                if r['prefix']: continue
                if h and r['word']: res.append(dict(r, base=h + '-' + r['base'], stem=h + '-' + r['stem'], word=h + '-' + r['word']))
                else: b = head + '-' + self.rom.get(r['base'], [r['base']])[0]; res.append(dict(r, base=b, stem=b, word='', note='guess'))
            return res
        return out or (self._rguess(w) if guess or w[0].isdigit() else [])
    GUESS = [(('खौ',), 'ACC'), (('नि',), 'GEN'), (('आव',), 'ESS'), (('नि', 'फ्राय'), 'ABL'), (('जों',), 'INS'), (('फोर',), 'PL'), (('आ',), 'NOM'), (('नो',), 'DAT'), (('बो',), 'FOC')]
    def _guess(self, w):
        """unknown word: split off the clearest noun or verb endings and mark the reading as a guess"""
        if not re.match('[ऀ-ॿʼ]+$', w) or len(w) < 4: return []
        res = []
        for i in range(2, len(w) + 1):
            s = w[:i]
            if s[-1] == '्': continue
            for pos in ('N', 'V'):
                if pos == 'V' and i == len(w): continue
                out = []; self._chains(w, s, 'S_' + pos, 0, 0.0, out, [])
                for path, c, end in out:
                    if any(self.sufs[k]['tag'].split(';')[0] in ('MOD', 'FEM', 'AUG', 'DIM', 'MASC', 'PROF', 'FOC', 'INTERR', 'COMP') for k in path) or len(path) > 3: continue
                    if path and pos == 'V' and len(''.join(self.sufs[k]['d'] for k in path)) < 3: continue
                    res.append(dict(base=s, stem=s, pos=pos, kind='guess', prefix='', path=path, note='guess',
                                    suffixes=[(self.sufs[k]['d'], self.sufs[k]['tag'], self.sufs[k]['rom']) for k in path], cost=c + (2.0 if pos == 'V' else 0.0)))
        return res
    # -------------------------------------------------------------- ranking
    KIND = {'main': 0.0, 'var': 0.5, 'loan': 0.7, 'loanvar': 1.2, 'guess': 0.0}
    def score(self, r):
        """cost of a reading (lower = likelier): -log P(base) - log P(each suffix after the previous) + spelling costs"""
        c = r['cost'] + self.KIND[r['kind']]
        if not self.w: return c + 3.0 * len(r['path'])
        c -= 5.0 * self.w.get('forms', {}).get(r.get('word', ''), {}).get(rkey(r), 0)
        W = self.w; c += 1.2 * len(r['stem']) + 12 if r['kind'] == 'guess' else W['stem'].get(r['base'] + '\t' + r['pos'], W['stem_unk'])
        prev = r['pos'] if r['pos'] in W['ctx'] else 'N'
        if r['prefix']: c += 2.0
        for i in r['path']:
            c += self._t(prev, '%s:%s' % (self.sufs[i]['d'], self.sufs[i]['tag'])); prev = '%s:%s' % (self.sufs[i]['d'], self.sufs[i]['tag'])
        return c + self._t(prev, '#')
    def _t(self, prev, x):
        W = self.w; v = W['ctx'].get(prev, {}).get(x)
        return v if v is not None else W['back'].get(prev, 0.7) + W['suf'].get(x, W['suf_unk'])

def show(r):
    s = '  '.join('%s %s' % ('-' + d, t) for d, t, _ in r['suffixes'])
    return '%s%s  %s  %s%s' % (r['prefix'] + '- ' if r['prefix'] else '', r['base'] + (' (%s)' % ' + '.join(x.split('|')[0] for x in r.get('parts') or r['built']) if 'parts' in r or 'built' in r else ''), r['pos'], s, {'': '', 'guess': '  (guess)', 'spelling': '  (other spelling)'}[r['note']])
if __name__ == '__main__':
    A = Analyser()
    for w in sys.argv[1:] or sys.stdin.read().split():
        print(w)
        for r in A.analyse(w)[:6]: print('   %6.2f  %s' % (r['score'], (r['word'] + ' = ' if r['word'] not in ('', clean(w)) else '') + show(r)))
