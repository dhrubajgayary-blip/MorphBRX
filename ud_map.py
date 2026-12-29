"""UD gold <-> analyser readings (used by score.py and cg/cg.py)"""
import glob, os, re
from analyser import DERIV, clean, final_class, fold, joinings
HERE = os.path.dirname(os.path.abspath(__file__))
UP = {'NOUN': {'N'}, 'PROPN': {'PROPN', 'N'}, 'VERB': {'V'}, 'AUX': {'V'}, 'ADJ': {'ADJ'}, 'ADV': {'ADV'}, 'PRON': {'PRO'}, 'NUM': {'NUM'}, 'ADP': {'ADP', 'SFX'},
      'CCONJ': {'CONJ'}, 'SCONJ': {'CONJ'}, 'INTJ': {'INTJ'}, 'DET': {'PRO', 'ADJ', 'NUM'}, 'PART': {'PART', 'SFX'}}
TREE = os.environ.get('UD_BODO', os.path.join(HERE, 'UD_Bodo-BDT'))
def files(part):
    """git clone -b dev https://github.com/UniversalDependencies/UD_Bodo-BDT    here, or anywhere else with UD_BODO=/path/to/it"""
    f = glob.glob(os.path.join(TREE, '*-ud-%s.conllu' % part))
    if not f: raise SystemExit('no %s file in %s. Get the treebank: git clone -b dev https://github.com/UniversalDependencies/UD_Bodo-BDT, or set UD_BODO' % (part, TREE))
    return f
def tokens(part, roman=False):
    """(sent_id, form, lemma, upos, feats) of the Bodo words in a part: no punctuation, digits, Latin, foreign words, typos; roman=True adds the Translit column"""
    for f in files(part):
        sid = None
        for l in open(f, encoding='utf-8'):
            if l.startswith('# sent_id = '): sid = l[12:].strip()
            p = l.rstrip('\n').split('\t')
            if len(p) < 10 or not p[0].isdigit(): continue
            if p[3] in ('PUNCT', 'SYM', 'X') or not re.match('[ऀ-ॿ]', p[1]) or 'Foreign' in p[5] or 'Typo' in p[5]: continue
            if p[1] == p[2] or clean(p[1]) in ('दङ', 'गैयै'): p[5] = re.sub(r'(Tense=Pres|Polarity=Neg)\|?', '', p[5]).strip('|') or '_'    # दं, गैया: the tense is in the word itself
            fe = {} if p[5] == '_' else dict(x.split('=') for x in p[5].split('|'))
            t = (sid, clean(p[1]), clean(p[2]), p[3], fe)
            yield t + (dict(x.split('=', 1) for x in p[9].split('|') if '=' in x).get('Translit', ''),) if roman else t
CASE = {'NOM': 'Nom', 'ACC': 'Acc', 'GEN': 'Gen', 'DAT': 'Dat', 'ESS': 'Loc', 'ABL': 'Abl', 'ALL': 'All', 'APPRX': 'Lat', 'INS': 'Ins', 'COMPV': 'Cmp', 'ASSOC': 'Com', 'TERM': 'Ter', 'DISTR': 'Dis'}
def grams(r):
    """the grammatical features a reading claims, in UD terms, only those that the suffixes show"""
    g = set(); tags = [t for _, t, _ in r['suffixes']]
    for t in tags:
        if t in ('PL;GEN', 'PL;ESS'): g.add('Number=Plur'); t = t[3:]          # -सिनि, -सिनाव
        if t in CASE: g = {x for x in g if x[:4] != 'Case'} | {'Case=' + CASE[t]}
        if t == 'PL;NOM': g |= {'Case=Nom', 'Number=Plur'}
        if t == 'PL': g.add('Number=Plur')
        if t == 'PRS': g.add('Tense=Pres')
        if t == 'PST': g.add('Tense=Past')
        if t == 'FUT': g.add('Tense=Fut')
        if t == 'PROG': g.add('Aspect=Prog')
        if t == 'NEG': g.add('Polarity=Neg')
        if t == 'INF': g.add('VerbForm=Inf')
        if t == 'NMLZ': g.add('VerbForm=NMLZ')
        if t == 'CVB': g.add('VerbForm=Conv')
        if t == 'PASS': g.add('Voice=Pass')
        if t == 'CAUS': g.add('Voice=Cau')
        if t in ('CMPR', 'SPRL'): g.add('Degree=Cmp')
    if r['prefix']: g.add('Polarity=Neg')
    return g
KEEP = {'Tense=Pres', 'Tense=Past', 'Tense=Fut', 'Aspect=Prog', 'Polarity=Neg', 'VerbForm=Inf', 'VerbForm=Conv', 'Voice=Pass', 'Voice=Cau', 'Degree=Cmp'}
def gold_grams(up, fe):
    g = set()
    for k, v in fe.items():
        x = k + '=' + v
        if k == 'Case': g.add(x)
        elif x == 'Number=Plur' and up != 'PRON': g.add(x)
        elif x in ('VerbForm=Part', 'VerbForm=Vnoun') and fe.get('Polarity') != 'Neg': g.add('VerbForm=NMLZ')
        elif x == 'Tense=Pqp': g.add('Tense=Past')
        elif x in KEEP: g.add(x)
    if 'Mood' in fe and 'Cnd' in fe['Mood']: g.discard('VerbForm=Conv')
    return g
def same_grams(r, up, fe):
    a, b = grams(r), gold_grams(up, fe)
    if up == 'PRON':                                 # bare pronouns count as Case=Nom; plural sits in the stem
        a = {x for x in a if x not in ('Number=Plur', 'Case=Nom')}; b.discard('Case=Nom')
    if 'Cnd' in fe.get('Mood', ''): a.discard('VerbForm=Conv')
    if up not in ('VERB', 'AUX'): a = {x for x in a if x.split('=')[0] != 'VerbForm'}
    return a == b
def lemma_ok(r, lemma):
    """same base word; or the gold lemma is our base plus its first word-building suffixes (महरै = महर + -ऐ, भारतारि = भारत + -आरि)"""
    if lemma in (r['base'], r['stem']) or r['note'] == 'spelling' and fold(lemma) == fold(r['base']): return True
    cur = {r['stem']}
    for d, t, _ in r['suffixes']:
        if t not in DERIV or t == 'NMLZ': return False
        cur = {s for c in cur for s, _ in joinings(c, d)}
        if lemma in cur: return True
    return False
def pos_ok(r, up, lemma=None):
    p = UP.get(up, ()); return r['pos'] in p or lemma not in (r['base'], r['stem']) and final_class(r['pos'], [t for _, t, _ in r['suffixes']]) in p
def sentences(part):
    """(readings per word, and for each scored word which readings are right)"""
    from analyser import Analyser; from disambiguate import is_punct
    A = Analyser(); want = {}
    for sid, w, l, up, fe in tokens(part): want.setdefault(sid, []).append((w, l, up, fe))
    for f in files(part):
        sid = None; S = {}
        for l in open(f, encoding='utf-8'):
            if l.startswith('# sent_id = '): sid = l[12:].strip()
            p = l.rstrip('\n').split('\t')
            if len(p) == 10 and p[0].isdigit(): S.setdefault(sid, []).append(p)
        for sid, P in S.items():
            sent = []; gold = []; it = iter(want.get(sid, []))
            for p in P:
                w = clean(p[1]); R = [] if p[3] == 'PUNCT' or is_punct(w) else A.analyse(w); sent.append((w, R)); g = None
                if not (p[3] in ('PUNCT', 'SYM', 'X') or not re.match('[ऀ-ॿ]', p[1]) or 'Foreign' in p[5] or 'Typo' in p[5]):      # the same words as tokens
                    fw, l, up, fe = next(it); assert fw == w
                    g = [(lemma_ok(r, l), pos_ok(r, up, l), same_grams(r, up, fe)) for r in R]
                gold.append(g)
            yield sent, gold
