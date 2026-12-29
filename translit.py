"""Devanagari word -> Standard Roman by rule: python3 translit.py WORD"""
import re
C={'क':'k','ख':'kh','ग':'g','घ':'gh','ङ':'ng','च':'s','छ':'s','ज':'j','झ':'jh','ञ':'n','ट':'t','ठ':'th','ड':'d','ढ':'dh','ण':'n','त':'t','थ':'th','द':'d','ध':'dh','न':'n','प':'p','फ':'ph','ब':'b','भ':'bh','म':'m','य':'y','र':'r','ल':'l','व':'w','श':'sh','ष':'s','स':'s','ह':'h','ड़':'r','ढ़':'r'}
IV={'ऋ':'ri','अ':'o','आ':'a','इ':'i','ई':'i','उ':'u','ऊ':'u','ए':'e','ऐ':'ai','ओ':'w','औ':'ou','ऑ':'o'}
M={'ा':'a','ि':'i','ी':'i','ु':'u','ू':'u','े':'e','ै':'wi','ो':'w','ौ':'ou','ॉ':'o','ृ':'ri'}
def conv(word):
    out=[];i=0;s=word.replace('ड़','ड़').replace('ढ़','ढ़')
    n=len(s)
    while i<n:
        ch=s[i]
        if ch in C:
            base=C[ch];i+=1
            nxt=s[i] if i<n else ''
            if nxt=='़': i+=1; nxt=s[i] if i<n else ''
            if nxt=='्': out.append(('C',base));i+=1
            elif nxt in M: out.append(('C',base));out.append(('V',M[nxt]));i+=1
            elif nxt=='ʼ': out.append(('C',base));out.append(('V','o'));i+=1
            else:
                out.append(('C',base));out.append(('I','o'))
        elif ch=='अ' and i+1<n and s[i+1]=='ै': out.append(('V','wi'));i+=2
        elif ch in IV:
            v=IV[ch]
            if ch=='उ' and out and out[-1]==('V','a'): v='o'
            out.append(('V',v));i+=1
        elif ch in 'ंँ': out.append(('C','ng'));i+=1
        elif ch=='ʼ': i+=1
        elif ch=='ः': i+=1
        else: out.append(('X',ch));i+=1
    # inherent vowel: drop at word end, and before another C? Bodo: medial consonant without matra -> o unless followed by... keep o except word-final
    res=[]
    for k,(t,v) in enumerate(out):
        if t=='I':
            nt=out[k+1] if k+1<len(out) else None
            if nt is None or nt[0]=='X':
                if sum(1 for tt,_ in out if tt in 'CV')==1: res.append(('V','o'))
                continue
            pv=res[-2] if len(res)>=2 else None
            prev_vowel = pv is not None and pv[0]=='V'
            nn=out[k+2] if k+2<len(out) else None
            next_has_v = nt[0]=='C' and nt[1]!='ng' and nn is not None and (nn[0]=='V' or nn[0]=='C' or (nn[0]=='I' and k+3<len(out) and out[k+3][0]!='X'))
            if nt[0]=='C' and nt[1]=='ng': res.append(('V','o'));continue
            if prev_vowel and next_has_v: continue
            res.append(('V','o'));continue
        res.append((t,v))
    # y after vowel -> i ; w(व) after vowel 'a' -> o (ाव -> ao)
    fin=[]
    for k,(t,v) in enumerate(res):
        prevV = k>0 and res[k-1][0]=='V'
        nxtV = k+1<len(res) and res[k+1][0]=='V'
        prv=res[k-1][1] if prevV else ''
        nxv=res[k+1][1] if nxtV else ''
        if t=='C' and v=='y' and prevV and not nxtV: v='i'
        elif t=='C' and v=='y' and prv=='i' and nxtV: v=''
        if t=='C' and v=='w' and prv in('a','e'): v='o'
        elif t=='C' and v=='w' and prv in('u','o') and nxtV: v=''
        elif t=='C' and v=='w' and prevV and not nxtV: v='o'
        # final aspirate -> plain; aspirate before consonant other than r/l -> plain
        if t=='C' and v in('kh','th','ph'):
            nx=res[k+1] if k+1<len(res) else None
            if nx is None or nx[0]=='X' or (nx[0]=='C' and (nx[1] not in('r','l') or any(tt!='X' for tt,_ in res[:k]))): v=v[0]
        fin.append(v)
    return ''.join(fin)
def roman(d): return ' '.join(conv(w) for w in d.split(' '))
