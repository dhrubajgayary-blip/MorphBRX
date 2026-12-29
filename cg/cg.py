#!/usr/bin/env python3
"""Run and test the Constraint Grammar in bodo.cg3 (needs vislcg3, see README.md). list, test and score also need the UD treebank.

  python3 cg.py show 'बा मिनिटसोलʼ जादों।'      what the rules see, and which rule removed what
  python3 cg.py list बा                          training sentences with this word, and its right reading in each
  python3 cg.py test                             every rule on the training sentences: how often it was right and wrong
  python3 cg.py test बा                          the same, only for one word
  python3 cg.py score dev                        first readings right without and with the rules
  python3 cg.py run 'sentence'                   the final reading of each word: rules first, then the learned ranking
"""
import collections, glob, json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.join(HERE, '..'); sys.path[:0] = [UP, os.path.join(UP, 'context')]
GRAMMAR = os.path.join(HERE, 'bodo.cg3'); WORK = os.path.join(HERE, 'work')
def find_cg():
    for p in (os.environ.get('VISLCG3'), shutil.which('vislcg3'), '/opt/homebrew/bin/vislcg3', '/usr/local/bin/vislcg3', *sorted(glob.glob(os.path.expanduser('~/Downloads/cg3*/**/vislcg3'), recursive=True))):
        if p and os.path.isfile(p): return p
    sys.exit('vislcg3 not found. See "Installing vislcg3" in README.md')
def tagline(r, n):
    """one reading as CG tags: base, class, each ending as TAG and -ending, asN/asV... = class after the endings, <W:n> = place in the learned order"""
    t = [r['pos']] + (['PRE_IMP_NEG', 'दा-'] if r['prefix'] else [])
    for d, g, *_ in r['suffixes']: t += [g.replace(';', '_').replace('.', '_'), '-' + d]
    return '\t"%s" %s' % (r['base'].replace('"', "'"), ' '.join(t + ['as' + r['class'], '<W:%d>' % n]))
def stream(sents):
    from disambiguate import is_punct
    out = []
    for sent in sents:
        for w, R in sent:
            out.append('"<%s>"' % w)
            if is_punct(w): out.append('\t"%s" PUNCT%s' % (w.replace('"', "''"), ' CLB' if w in '।.?!' else ''))
            elif not R: out.append('\t"%s" UNKNOWN' % w)
            else: out += [tagline(r, n) for n, r in enumerate(R)]
        out += ['"<¶>"', '\t"¶" END', '']
    return '\n'.join(out) + '\n'
def apply(sents, grammar=GRAMMAR):
    """for each word: {reading number: the rule that removed it}"""
    p = subprocess.run([find_cg(), '-g', grammar, '--trace'], input=stream(sents), capture_output=True, text=True)
    if p.returncode or 'Error' in p.stderr: sys.exit(p.stderr.strip() or 'vislcg3 failed')
    words = []
    for l in p.stdout.split('\n'):
        if l.startswith('"<'): words.append({})
        elif l.startswith(';'):
            m = re.search(r'<W:(\d+)>', l); k = re.findall(r'(?:REMOVE|SELECT|IFF)(?:\([^)]*\))?:(\d+)(?::(\S+))?', l)
            if m: words[-1][int(m.group(1))] = int(k[-1][0]) if k else 0
    it = iter(words); out = []
    for s in sents: out.append([next(it) for _ in s]); next(it)
    return out
def order(R, gone): return [r for n, r in enumerate(R) if n not in gone] + [r for n, r in enumerate(R) if n in gone]
def gold(part):
    """[(sentence, right)] with the readings in the learned order; kept in work/ until the analyser changes"""
    import ud_map
    f = os.path.join(WORK, part + '.json'); src = [os.path.join(UP, x) for x in ('analyser.py', 'core.json', 'weights.json', 'ud_map.py', 'context/context.json', 'context/disambiguate.py')] + ud_map.files(part)
    if os.path.exists(f) and all(os.path.getmtime(f) > os.path.getmtime(x) for x in src): return json.load(open(f, encoding='utf-8'))
    print('reading the %s sentences (only after the analyser or the treebank changes) ...' % part, file=sys.stderr)
    from ud_map import sentences; from disambiguate import Tagger
    T = Tagger(); out = []
    for sent, G in sentences(part):
        o = T.order(sent); L = []
        for (w, R0), (_, R), g in zip(sent, o, G):
            at = {id(r): x for r, x in zip(R0, g or [])}
            L.append([w, [dict(base=r['base'], pos=r['pos'], prefix=r['prefix'], suffixes=[list(x[:2]) for x in r['suffixes']], **{'class': r['class']}) for r in R], None if g is None else [int(all(at[id(r)])) for r in R]])
        out.append(L)
    os.makedirs(WORK, exist_ok=True); json.dump(out, open(f, 'w', encoding='utf-8'), ensure_ascii=False); return out
def text(s, i, n=7): return ('... ' if i > n else '') + ' '.join('[%s]' % w if j == i else w for j, (w, *_) in enumerate(s) if abs(j - i) <= n) + (' ...' if i + n + 1 < len(s) else '')
def name(r): return ' '.join([(r['prefix'] + '- ' if r['prefix'] else '') + r['base'], r['pos']] + ['-%s %s' % tuple(x[:2]) for x in r['suffixes']])
def rules(): return open(GRAMMAR, encoding='utf-8').read().split('\n')
def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    cmd, arg = sys.argv[1], ' '.join(sys.argv[2:])
    if cmd in ('show', 'run'):
        from disambiguate import Tagger
        s = Tagger().sentence(arg); g = apply([s])[0]; L = rules()
        for (w, R), x in zip(s, g):
            if cmd == 'run': print(w, name(order(R, x)[0]) if R else '', sep='\t'); continue
            print(w)
            for n, r in enumerate(R): print('  %s%s%s' % ('✗ ' if n in x else '  ', tagline(r, n).strip(), '      removed by line %d: %s' % (x[n], L[x[n] - 1].strip()[:70]) if n in x else ''))
    elif cmd == 'list':
        n = 0
        for s in gold('train'):
            for i, (w, R, g) in enumerate(s):
                if not g or not any(g): continue
                ok = [name(r) for r, y in zip(R, g) if y]
                if w == arg: n += 1; print('%-22s %s' % (' / '.join(ok), text(s, i)))
        print(n, 'sentences')
    elif cmd == 'test':
        S = gold('train'); G = apply([[(w, R) for w, R, _ in s] for s in S]); c = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list)
        for s, g in zip(S, G):
            for i, ((w, R, ok), x) in enumerate(zip(s, g)):
                if not x or not ok or not any(ok) or arg and w != arg: continue
                lost = all(n in x for n, y in enumerate(ok) if y)
                for k in set(x.values()):
                    bad = lost and any(ok[n] for n in x if x[n] == k); c[k]['wrong' if bad else 'right'] += 1
                    if bad: ex[k].append('%s   should be %s' % (text(s, i), name(R[ok.index(1)])))
        L = rules()
        for k in sorted(c): print('line %d: %s\n   right %d, wrong %d' % (k, L[k - 1].strip(), c[k]['right'], c[k]['wrong'])); [print('   ✗', x) for x in ex[k][:5]]
        used = set(c); idle = [n for n, l in enumerate(L, 1) if re.match(r'\s*(REMOVE|SELECT|IFF)\b', l) and n not in used]
        if idle: print('never used on these sentences: line', ', '.join(map(str, idle)))
    elif cmd == 'score':
        S = gold(arg or 'dev'); G = apply([[(w, R) for w, R, _ in s] for s in S]); n = a = b = f = k = 0
        for s, g in zip(S, G):
            for (w, R, ok), x in zip(s, g):
                if ok is None: continue
                n += 1
                if not ok: continue
                new = order(ok, x)[0]; a += ok[0]; b += new; f += new > ok[0]; k += new < ok[0]
        print('%s, %d words: everything right %.1f%% without the rules, %.1f%% with them (fixed %d, broke %d)' % (arg or 'dev', n, 100 * a / n, 100 * b / n, f, k))
    else: sys.exit(__doc__)
if __name__ == '__main__': main()
