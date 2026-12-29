"""Bodo join rules in Devanagari: what happens where a suffix meets a stem (थां + -आ = थाङा)."""
MATRA = {'आ':'ा','इ':'ि','ई':'ी','उ':'ु','ऊ':'ू','ए':'े','ऐ':'ै','ओ':'ो','औ':'ौ'}; INDEP = {v:k for k,v in MATRA.items()}
def isC(c): return 'क' <= c <= 'ह'
def join(stem, suf):
    if not suf: return stem
    if 'ʼ' in suf and stem.endswith('ʼ'): stem = stem[:-1]                 # rule 8
    a = stem[-1]; b = suf[0]
    if a == 'ब' and suf.startswith('ब्र'): return stem + suf[1:]            # rule 10
    if b in MATRA:
        s = MATRA[b] + suf[1:]
        if isC(a): return stem + s
        if a == 'ं': return stem[:-1] + 'ङ' + s                             # rule 4
        if a in 'ािीेै' or a in 'आइईएऐ': return stem + 'य' + s                # rule 2
        return stem + suf                                                    # ु ौ ो ʼ others: as written
    if b in INDEP:
        if suf.startswith('ाय') and a == 'ा': return stem + suf[1:]         # rule 3
        if suf == 'ि' and a == 'ा': return stem[:-1] + 'ि'                  # rule 5
        if isC(a): return stem + suf
        if a in 'ोʼ' and b == 'ा': return stem + 'आ' + suf[1:]             # rule 2 / Rule 6 revised
        if a == 'ं': return stem[:-1] + 'ङ' + suf
        if a in 'ुूउऊ' and b in 'ोै': return stem + 'य' + suf                  # नुयो
        if a in 'ुूौउऊऔ': return stem + INDEP[b] + suf[1:]
        return stem + 'य' + suf
    if b == 'य' and len(suf) > 1 and suf[1] in INDEP:
        if isC(a): return stem + suf[1:]
        if a == 'ं': return stem[:-1] + 'ङ' + suf[1:]
        return stem + suf
    return stem + suf
