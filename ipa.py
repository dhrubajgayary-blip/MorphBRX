#!/usr/bin/env python3
"""IPA with tone for the readings of analyser.py. An extra step: the analyser and its output are the same with or without it.

  python3 ipa.py बारदोंमोन गोग्लैनाय
  from ipa import Speaker; S = Speaker()
  for r in S.A.analyse('बारदोंमोन'): print(r['base'], S.say(r))       -> [(ipa, tone), ...]

High tone is written with an acute (á); a syllable without it is plain. tone is
  listed     the tone of this very word is known
  inferred   worked out from the base and the suffixes, or from the word's parts
  unknown    no tone is written, which does NOT mean that the word is plain
More than one answer: words that are spelled alike and have different tones.
"""
import json, os, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from joins import join

CONS = dict(zip('क ख ग घ ङ च छ ज झ ञ ट ठ ड ढ ण त थ द ध न प फ ब भ म य र ल व श ष स ह'.split(),
                'k kʰ g gʱ ŋ tɕ tɕʰ z zʱ ɲ t tʰ d dʱ n t tʰ d dʱ n p pʰ b bʱ m j r l w ʃ ʃ s h'.split()))
SIGN = dict(zip('ािीुूेैोौृॉ', 'a i i u u e ɯi ɯ ɯu ri ɔ'.split())); INDEP = dict(zip('अआइईउऊऋएऐओऔऑ', 'ɔ a i i u u ri e ɯi ɯ ɯu ɔ'.split()))
S2I = dict(zip('ािीुूेैोौ', 'आइईउऊएऐओऔ')); V = 'aeiouɯɔ'; ACUTE = '\u0301'
HIGH = {'थि', 'थाइ', 'मा', 'सा', 'खां', 'था', 'लां'}                # suffixes that are always high
NEVER = {'थाय', 'गिरि', 'सालि', 'आरि'}                            # and never high

def units(d):
    """[letter, sign, ʼ?] per letter"""
    out = []; i = 0; d = d.replace("'", 'ʼ')
    while i < len(d):
        ch = d[i]; i += 1
        if ch in CONS:
            if d[i:i + 1] == '़': i += 1
            sign = None; tone = False
            if d[i:i + 1] in SIGN or d[i:i + 1] == '्': sign = d[i]; i += 1
            if d[i:i + 1] == 'ʼ': tone = True; i += 1
            out.append(('C', ch, sign, tone))
        elif ch in INDEP: out.append(('V', ch, None, False))
        elif ch in S2I: out.append(('V', S2I[ch], None, False))
        elif ch in 'ंँ': out.append(('N', ch, None, False))
        elif ch in ' -': out.append(('S', ch, None, False))
        elif ch == 'ʼ' or ch == 'ः': pass
        else: return None
    return out
def hidden(us):
    """which consonants without a vowel sign are said with ɔ, by rule (ipa.json lists the words where this is wrong)"""
    out = []; n = len(us); word = lambda i: 0 <= i < n and us[i][0] != 'S'
    for i, (k, ch, sign, tone) in enumerate(us):
        if k != 'C' or sign is not None: out.append(False); continue
        if tone: out.append(True); continue
        if not word(i + 1): out.append(not word(i - 1)); continue                        # only a word of one letter ends in ɔ
        nk, _, ns, nt = us[i + 1]
        prev = word(i - 1) and (us[i - 1][0] == 'V' or us[i - 1][0] == 'C' and (us[i - 1][2] in SIGN or out[i - 1]))
        out.append(not (prev and nk == 'C' and (ns in SIGN or nt or word(i + 2))))
    return tuple(out)
def sound(us, inh):
    out = []
    for i, (k, ch, sign, tone) in enumerate(us):
        if k == 'C':
            p = us[i - 1] if i else None
            pv = bool(p and (p[0] == 'V' or p[0] == 'C' and (p[2] in SIGN or inh[i - 1])))
            bare = sign is None and not inh[i]
            out.append('i' if ch == 'य' and bare and pv else 'u' if ch == 'व' and bare and pv else CONS[ch])
            out.append(SIGN[sign] if sign in SIGN else 'ɔ' if inh[i] else '')
        else: out.append(INDEP[ch] if k == 'V' else 'ŋ' if k == 'N' else ch)
    return ''.join(out)
def nuclei(ipa):
    """end of the first vowel of every syllable; a second i/u belongs to the vowel before it"""
    o = []; prev = False
    for k, ch in enumerate(ipa):
        if ch in V:
            if prev and ch in 'iu' and o: prev = False; continue
            o.append(k); prev = True
        else: prev = False
    return o
def mark(ipa, tone):
    for k, h in reversed(list(zip(nuclei(ipa), tone))):
        if h == '1': ipa = ipa[:k + 1] + ACUTE + ipa[k + 1:]
    return unicodedata.normalize('NFC', ipa)

def spread(stem, sufs, total):
    """tones of stem + suffixes. stem: '01' per syllable; sufs: [(form, syllables)].
    A suffix has no tone of its own: the first one is high after a stem that ends high, and the high carries on through one-syllable suffixes.
    A one-syllable stem passes its high on and is then plain itself; a longer stem keeps it. Returns None when it can't be told."""
    left = total - len(stem)
    if left < 0: return None
    if left == 0 or not sufs: return stem + '0' * left if left == 0 else None
    if sum(n for _, n in sufs) != left:                       # an ending that melts into the stem
        if any(f in HIGH for f, _ in sufs): return None
        sufs = [(sufs[0][0], left)]
    out = ''; pv = stem[-1] == '1'
    for f, n in sufs:
        if not n: continue
        h = f in HIGH or pv and f not in NEVER
        out += ('1' if h else '0') + '0' * (n - 1); pv = h and n == 1
    return (stem if len(stem) > 1 else '0') + out

class Speaker:
    def __init__(self, analyser=None, data=None):
        if analyser is None: from analyser import Analyser; analyser = Analyser()
        self.A = analyser
        d = json.load(open(data or os.path.join(HERE, 'ipa.json'), encoding='utf-8'))
        self.tone = d['tone']                                 # {form: {class: '01 00~'}}: one digit per syllable, 1 = high, ~ = inferred
        self.letters = d['hidden']                            # {form: '010'}: letters said with ɔ, where the rule is wrong
    def flags(self, f, us, suffix=False):
        h = self.letters.get('-' + f if suffix else f)
        return tuple(x == '1' for x in h) if h else hidden(us)
    def listed(self, f, pos):
        t = self.tone.get(f, {}); return [(x.rstrip('~'), 'inferred' if x[-1] == '~' else 'listed') for x in (t.get(pos) or t.get('*') or '').split()]
    def base(self, f, pos, kind=''):
        """(letters, ɔ, [(tones, source)]) of a base word"""
        us = units(f)
        if us is None: return None
        inh = self.flags(f, us); n = len(nuclei(sound(us, inh)))
        out = [x for x in self.listed(f, pos) if len(x[0]) == n] or self.from_parts(f, pos, n)
        if not out and kind in ('loan', 'loanvar') and f not in self.tone: out = [('0' * n, 'inferred')]      # loanwords have no high tone
        return us, inh, out or [(None, 'unknown')]
    def from_parts(self, f, pos, n):
        """a listed word of unknown tone, worked out from its own base + suffixes: महरै = महर + -ऐ, बिसोर = बि + -सोर"""
        p = self.A.derived.get(f + '\t' + pos)
        if p: (b, _, bp), sufs = p[0].partition('|'), [x.split('|')[0].lstrip('-') for x in p[1:]]
        elif f in self.A.pro_endings and pos == 'PRO' and self.A.pro_endings[f][-1][1] != 'JOIN':
            sufs = [x[0] for x in self.A.pro_endings[f]]; bp = pos; b = next((l for l, q, _ in self.A.stems.get(f, ()) if q == 'PRO' and l != f), None)
            if not b: return None
        else: return None
        if b == f or any(not units(d) for d in sufs): return None
        sl = [(d, self.size(d)) for d in sufs]; out = []
        for t, _ in self.base(b, bp)[2]:
            x = spread(t, sl, n) if t else None
            if x and (x, 'inferred') not in out: out.append((x, 'inferred'))
        return out
    def size(self, d):
        """syllables of a suffix"""
        us = units(d); return len(nuclei(sound(us, self.flags(d, us, True))))
    def blocks(self, r):
        """[(form, class)] of the base and [suffix] as the word is built"""
        if 'parts' in r and r['path'] and ' ' not in r['base']:
            if any(self.A.sufs[i]['tag'] in ('CMPD', 'CMPDV') for i in r['path']): return r['stem'], [d for d, _, _ in r['suffixes']]
        return r['stem'], [self.A.sufs[i]['d'] for i in r['path']]
    def say(self, r):
        word = r.get('word') or ''
        us = units(word) if word else None
        if us is None: return []
        cls = r.get('class') or r['pos']
        if r['path'] or r['prefix']:                          # the whole word may be listed in its own right
            b = self.base(word, cls) if cls in self.tone.get(word, ()) else None
            if b and all(s == 'listed' for _, s in b[2]): return [(mark(sound(b[0], b[1]), t), s) for t, s in b[2]]
        stem, sufs = self.blocks(r)
        b = self.base(stem, r['pos'], r['kind'])
        if b is None: return []
        bus, binh, tones = b; pre = units(r['prefix']) if r['prefix'] else []
        # ɔ: the base letters as listed, the suffix letters one suffix at a time
        flags = [False] * len(pre) + list(binh); cur = r['prefix'] + stem
        for d in sufs:
            cur = join(cur, d); cu = units(cur)
            if cu is None: return []
            su = units(d); sh = self.flags(d, su, True)
            k = len(cu) - len(flags); flags += (list(sh)[-k:] if 0 < k <= len(sh) else [False] * max(k, 0))
        if len(flags) != len(us):                             # written another way than the standard join
            g = list(hidden(us)); m = min(len(flags), len(us)); flags = flags[:m] + g[m:]
        for i, (k, ch, sign, tone) in enumerate(us):
            if k != 'C' or sign is not None: flags[i] = False
            elif tone: flags[i] = True
        ipa = sound(us, flags); total = len(nuclei(ipa)); np = len(nuclei(sound(pre, [False] * len(pre)))) if pre else 0
        if not sufs and not pre: return [(mark(ipa, t) if t else ipa, s if t and len(t) == total else 'unknown') for t, s in tones]
        sl = [(d, self.size(d)) for d in sufs]
        out = []
        for t, s in tones:
            x = spread(t, sl, total - np) if t else None
            if r['prefix']: x = None                          # tone after दा- is not settled
            y = (mark(ipa, '0' * np + x), 'inferred') if x else (ipa, 'unknown')
            if y not in out: out.append(y)
        return out

if __name__ == '__main__':
    from analyser import show
    S = Speaker()
    for w in sys.argv[1:] or sys.stdin.read().split():
        print(w)
        for r in S.A.analyse(w)[:6]: print('   %6.2f  %-46s %s' % (r['score'], show(r), ' / '.join('%s (%s)' % x if x[1] != 'unknown' else '%s (tone unknown)' % x[0] for x in S.say(r))))
