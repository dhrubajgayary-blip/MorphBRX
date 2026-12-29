// Bodo morphological analyser, browser version. A line-by-line port of ../analyser.py and ../../fst/joins.py:
// change the Python first, then this file, then run ../test_js.sh, which checks that both give the same readings.
const MATRA = {'आ':'ा','इ':'ि','ई':'ी','उ':'ु','ऊ':'ू','ए':'े','ऐ':'ै','ओ':'ो','औ':'ौ'};
const INDEP = Object.fromEntries(Object.entries(MATRA).map(([a, b]) => [b, a]));
const TAG = 'ʼ', MAX = 6, isC = c => c >= 'क' && c <= 'ह', has = (s, c) => c !== undefined && s.includes(c);
function join(stem, suf) {
  if (!suf) return stem;
  if (suf.includes(TAG) && stem.endsWith(TAG)) stem = stem.slice(0, -1);
  const a = stem[stem.length - 1], b = suf[0], r = suf.slice(1), cut = stem.slice(0, -1);
  if (a === 'ब' && suf.startsWith('ब्र')) return stem + r;
  if (MATRA[b]) {
    const s = MATRA[b] + r;
    if (isC(a)) return stem + s;
    if (a === 'ं') return cut + 'ङ' + s;
    if (has('ािीेैआइईएऐ', a)) return stem + 'य' + s;
    return stem + suf;
  }
  if (INDEP[b]) {
    if (suf.startsWith('ाय') && a === 'ा') return stem + r;
    if (suf === 'ि' && a === 'ा') return cut + 'ि';
    if (isC(a)) return stem + suf;
    if (has('ोʼ', a) && b === 'ा') return stem + 'आ' + r;
    if (a === 'ं') return cut + 'ङ' + suf;
    if (has('ुूउऊ', a) && has('ोै', b)) return stem + 'य' + suf;
    if (has('ुूौउऊऔ', a)) return stem + INDEP[b] + r;
    return stem + 'य' + suf;
  }
  if (b === 'य' && suf.length > 1 && INDEP[suf[1]]) {
    if (isC(a)) return stem + r;
    if (a === 'ं') return cut + 'ङ' + r;
  }
  return stem + suf;
}
const START = p => p === 'V' ? 'S_V' : p === 'ADJ' || p === 'X' ? 'S_VN' : p === 'PRO' ? 'S_PRO' : 'S_N';
const clean = w => w.normalize('NFC').replace(/[\u200b-\u200d\ufeff]/g, '').replace(/ऱ/g, 'र').replace(/र्इ|र्ई/g, 'ई').replace(/ॽ/g, '').replace(/ाे/g, 'ो').replace(/ाै/g, 'ौ').replace(/ं+/g, 'ं').replace(/['’‘ʹ`´ऽ]/g, TAG);
function allowed(st, s, x) {
  const t = x.tag, d = x.d, on = (...a) => a.includes(st), sl = (...a) => a.includes(s);
  if (s === 'PRO') return st === 'S_PRO';
  if (s === 'AFTER_NEG') return st === 'NEG';
  if (s === 'AFTER_NAI') return st === 'B';
  if (s === 'AFTER_V3') return st === 'V3';
  if (s === 'PBA') return on('S_PRO', 'N3', 'NX');
  if (s === 'NSIM') return on('S_N', 'S_VN', 'S_PRO', 'N1', 'N2', 'N3', 'NX', 'B', 'V3', 'NEG');
  if (s === 'NPST') return on('V3', 'S_N', 'S_VN', 'S_PRO', 'N1', 'N2', 'N3', 'NX', 'B');
  if (s === 'NADV') return st === 'S_N';
  if (t === 'NEG.FILL') return st === 'NEG';
  if (st === 'NEG' && (t === 'PST' && d === 'मोन' || t === 'FUT' || d === 'दां')) return true;
  if (st.startsWith('S_')) {
    const z = st.slice(2);
    if (z === 'VN' && d === 'यै' && t === 'NEG') return false;
    if (s === 'P') return true;
    if (s[0] === 'V' || s === 'B') return z.includes('V');
    return z !== 'V';
  }
  if (st === 'NEG' && d === 'ला' && s === 'V1') return true;
  if (st === 'V3' && (d === 'खौ' || d === 'नि') && (t === 'ACC' || t === 'GEN')) return true;
  if (st === 'V12' && t === 'NOM') return false;
  if (st === 'V12') return sl('V1', 'V2', 'V3', 'V4', 'B', 'P');
  if (on('V3', 'NEG')) return sl('V4', 'B', 'P') && t !== 'INF' && t !== 'IMP;1;PL';
  if (st === 'V4') return s === 'P';
  if (st === 'B') return sl('N1', 'N2', 'N3', 'P') || d === 'ब्ला' || d === 'खाय';
  if (st === 'NP' && d === 'ब्ला' && t === 'COND') return true;
  if (st === 'N1') return sl('N1', 'N2', 'N3', 'P');
  if (on('N2', 'N3')) return sl('N3', 'P');
  return s === 'P';
}
function after(st, s, x) {
  if (['V0', 'V1', 'V2'].includes(s)) return 'V12';
  if (s === 'V3') return x.tag === 'NEG' && x.d === 'ा' ? 'NEG' : 'V3';
  if (s === 'N3') return st === 'N3' ? 'NX' : 'N3';
  if (s === 'AFTER_NEG' && (x.d === 'खै' || x.d === 'सै')) return 'V3';
  if (s === 'AFTER_NEG' && x.d === 'खि') return 'NEG';
  if (s === 'NPST') return 'NP';
  if (['PRO', 'AFTER_NEG', 'AFTER_NAI', 'AFTER_V3', 'NADV', 'NSIM', 'PBA'].includes(s)) return 'P';
  return s;
}
const ASIDE = {geminate: 1.5, apart: 1, glide: 1, tone: 1, yi: 2, form: .7};
function joinings(a, d) {
  const out = [[join(a, d), 0]], add = (s, k) => { if (!out.some(o => o[0] === s)) out.push([s, ASIDE[k]]); };
  const b = d[0], r = d.slice(1), z = a[a.length - 1], m = MATRA[b] || (INDEP[b] ? b : null), s0 = out[0][0];
  if (m) {
    add(a + INDEP[m] + r, 'apart');
    if (has('ुूउऊौऔोओʼ', z)) add(a + 'व' + m + r, 'glide');
    if (has('ािीुूेैोौआइईउऊएऐओऔʼ', z) || isC(z)) add(a + 'य' + m + r, 'glide');
    if (z === 'ं') { add(a + m + r, 'apart'); add(a + 'य' + m + r, 'apart'); add(a + 'ङ' + m + r, 'apart'); }
  } else if (d === 'यै') { if (s0.endsWith('ै')) add(s0.slice(0, -1) + 'ि', 'yi'); }
  if (isC(b) && b === z) add(a + '्' + d, 'geminate');
  if (d.includes(TAG)) { const i = s0.lastIndexOf(TAG); add(s0.slice(0, i) + s0.slice(i + 1), 'tone'); }
  return out;
}
function rjoinings(R, D, f, d) {
  const b = d[0], z = D[D.length - 1], y = b === 'य' && !!INDEP[d[1]], cut = R.slice(0, -1);
  if (!(y || MATRA[b] || INDEP[b])) return z === 'ब' && d.startsWith('ब्र') ? [[R + f.slice(1), 0], [R + f, .3]] : [[R + f, 0]];
  const v = y ? f.slice(1) : f; let out;
  if (has('यव', z) && has('io', R[R.length - 1])) { const c = cut + (z === 'य' ? 'y' : 'w') + v; out = z === 'य' ? [c, R + v, R + 'y' + v] : [R + v, c, R + 'y' + v]; }
  else if (has('खथफ', z) && has('ktp', R[R.length - 1])) out = [R + 'h' + v, R + v];
  else if (isC(z) || z === 'ं') out = y ? [R + v, R + 'y' + v] : [R + v];
  else if (d.startsWith('ाय') && z === 'ा') return [[R + f.slice(1), 0]];
  else if (d === 'ि' && z === 'ा') return [[cut + 'i', 0]];
  else if (y || join(D, d)[D.length] === 'य') out = [R + 'y' + v, R + v, R + 'i' + v];
  else out = [R + v, R + 'y' + v];
  return out.map((x, i) => [x, i ? .3 : 0]);
}
const FOLD = [['ी','ि'],['ू','ु'],['ई','इ'],['ऊ','उ'],['श','स'],['ष','स'],['्',''],[TAG,''],['ण','न'],['ाइ','ाय'],['आइ','आय'],['ाउ','ाव'],['आउ','आव'],['़',''],
  ['ङ','ं'],['ठ','थ'],['ट','थ'],['ड','द'],['ढ','द'],['त','थ'],['प','फ'],['क','ख'],['भ','ब'],['ँ','ं']];
const fold = s => FOLD.reduce((s, [a, b]) => s.split(a).join(b), s);
const CLASS = {NMLZ:'N', AGT:'N', PROF:'N', PLACE:'N', ABST:'N', ETHN:'ADJ', ADVZ:'ADV', VBZ:'V', ADJZ:'ADJ', ORD:'ADJ', CMPD:'ADJ', CMPDV:'V', 'MOD;ADJZ':'ADJ'};
const KIND = {main: 0, var: .5, loan: .7, loanvar: 1.2, guess: 0};
const NOGUESS = ['MOD', 'FEM', 'AUG', 'DIM', 'MASC', 'PROF', 'FOC', 'INTERR', 'COMP'];
const rkey = r => [r.prefix + r.base, r.pos, ...r.suffixes.map(s => s[0] + ':' + s[1])].join(' ');
function whole(r, endings) {
  const e = r.pos === 'PRO' && endings[r.stem];
  return !e || e[e.length - 1][1] !== 'JOIN' || r.suffixes.length > 0 && (r.suffixes[0][0].startsWith('नि') || r.suffixes[0][0] === 'नाव');
}
function finish(r, table, endings, derived) {
  if ((r.pos === 'PRO' || r.pos === 'ADV' || r.pos === 'CONJ') && endings[r.stem]) {
    let e = endings[r.stem], s = r.suffixes;
    if (e[e.length - 1][1] === 'JOIN') { const [d, , rom] = e[e.length - 1]; e = e.slice(0, -1); s = [[d + s[0][0], 'PL;' + s[0][1], rom + (s[0][2] || '').replace(/^-+/, '')], ...s.slice(1)]; }
    r = {...r, suffixes: [...e, ...s]};
  }
  const i = r.suffixes.findIndex(s => s[1] === 'CMPD' || s[1] === 'CMPDV');
  if (i >= 0) {
    const a = r.suffixes.slice(0, i).reduce((x, s) => join(x, s[0]), r.base), b = r.suffixes[i][0], base = join(a, b);
    const q = {...r, base, stem: base, pos: CLASS[r.suffixes[i][1]], suffixes: r.suffixes.slice(i + 1)};
    return b === 'नोहा' ? {...q, built: [a + '|V', '-नो|INF', 'हा|V']} : b === 'नाथा' ? {...q, built: [a + '|V', '-ना|CVB', 'था|V']} : {...q, parts: [a, b]};
  }
  if (table[r.base]) r.parts = table[r.base];
  else if (derived[r.base + '\t' + r.pos]) r.built = derived[r.base + '\t' + r.pos];
  return r;
}
class Analyser {
  constructor(data) {
    this.w = data.w; this.sufs = data.suffixes; this.prefix = data.prefixes; this.compounds = data.compounds || {}; this.proEndings = data.pro_endings || {}; this.derived = data.derived || {}; this.stems = new Map(); this.cache = new Map();
    for (const l of data.stems) { const p = l.split('\t'); this.stems.set(p[0], p.slice(1).map(x => { const [b, c, k] = x.split('|'); return [b || p[0], c, k]; })); }
    this.next = this.nexts(this.sufs); this.romSuf = data.roman_suffixes || {}; this.rom = new Map((data.roman || []).map(l => { const p = l.split('\t'); return [p[0], p.slice(1)]; }));
  }
  nexts(sufs) {
    const out = {};
    for (const st of ['S_V', 'S_N', 'S_VN', 'S_PRO', 'V12', 'V3', 'NEG', 'V4', 'B', 'N1', 'N2', 'N3', 'NX', 'NP', 'P']) {
      out[st] = [];
      sufs.forEach((x, i) => {
        const s = x.slots.find(s => allowed(st, s, x)); if (s === undefined) return;
        for (const f of [x.d, ...x.forms]) {
          let core = (INDEP[f[0]] || MATRA[f[0]] || f[0] === 'य' ? f.slice(1) : f).split(TAG)[0].replace(/[ंा]+$/, '');
          if (f === 'यै') core = '';
          out[st].push([i, after(st, s, x), f, f === x.d ? 0 : ASIDE.form, core]);
        }
      });
    }
    return out;
  }
  chains(next, w, cur, st, n, cost, out, path) {
    if (cur === w) out.push([path, cost, st]);
    else if (cur.endsWith('ं') && w === cur.slice(0, -1) + 'ङ') out.push([path, cost + 1, st]);
    if (n === MAX) return;
    const rem = w.slice(Math.max(0, cur.length - 1));
    for (const [i, ns, f, fc, core] of next[st]) {
      if (core && !rem.includes(core)) continue;
      for (const [s, jc] of joinings(cur, f)) {
        if (s.length > w.length + 1 || s === cur) continue;
        if (!(w.startsWith(s) || s.length > 1 && has('ʼंा', s[s.length - 1]) && w.startsWith(s.slice(0, -1)))) continue;
        this.chains(next, w, s, ns, n + 1, cost + fc + jc, out, [...path, i]);
      }
    }
  }
  find(w, stems, next = this.next) {
    const res = [];
    for (let i = 1; i <= w.length; i++) {
      const p = w.slice(0, i), c = [p];
      if (i < w.length) { c.push(p + TAG); if (w[i] === 'ङ') c.push(p + 'ं'); if (w[i] === 'ि') c.push(p + 'ा'); }
      for (const s of c) {
        const L = stems.get(s); if (!L) continue;
        const g = new Map(); for (const x of L) { const k = START(x[1]); g.has(k) ? g.get(k).push(x) : g.set(k, [x]); }
        for (const [st, xs] of g) {
          const out = []; this.chains(next, w, s, st, 0, 0, out, []);
          for (const [path, cost, end] of out) for (const [l, pos, k] of xs) res.push({s, l, pos, k, path, cost, end});
        }
      }
    }
    return res;
  }
  make(r, prefix = '', extra = 0, note = '') {
    return {base: r.l, stem: r.s, pos: r.pos, kind: r.k, prefix, path: r.path, note, cost: r.cost + extra,
      suffixes: r.path.map(i => [this.sufs[i].d, this.sufs[i].tag, this.sufs[i].rom])};
  }
  readings(w) {
    const out = this.find(w, this.stems).map(r => this.make(r));
    for (const p of this.prefix) if (w.startsWith(p.d) && w.length > p.d.length + 1)
      for (const r of this.find(w.slice(p.d.length), this.stems)) if (r.pos === 'V' && ['S_V', 'V12', 'NP', 'P'].includes(r.end)) out.push(this.make(r, p.d));
    return out;
  }
  number(w) {
    const m = w.match(/^[0-9०-९][0-9०-९.,:/%-]*/) || w.match(/^(?:[ऀ-ॿʼ]{1,4}\.)+(?:[ऀ-ॿ]{1,3}(?=(?:नि|आव|खौ|नो|आ|जों|फोर)))?/);
    if (!m) return [];
    return this.find(w, new Map([[m[0], [[m[0], /[0-9०-९]/.test(m[0][0]) ? 'NUM' : 'PROPN', 'main']]]])).map(r => this.make(r));
  }
  loose(w) {
    if (!this.folded) {
      this.folded = new Map();
      for (const [f, L] of this.stems) if (f.length > 2) { const k = fold(f), a = this.folded.get(k) || []; for (const x of L) if (!a.some(y => y.join() === x.join())) a.push(x); this.folded.set(k, a); }
      this.nextF = this.nexts(this.sufs.map(x => ({...x, d: fold(x.d) || x.d, forms: []})));
    }
    return this.find(fold(w), this.folded, this.nextF).map(r => this.make(r, '', 3, 'spelling'));
  }
  guess(w) {
    if (!/^[ऀ-ॿʼ]+$/.test(w) || w.length < 4) return [];
    const res = [];
    for (let i = 2; i <= w.length; i++) {
      const s = w.slice(0, i); if (s.endsWith('्')) continue;
      for (const pos of ['N', 'V']) {
        if (pos === 'V' && i === w.length) continue;
        const out = []; this.chains(this.next, w, s, 'S_' + pos, 0, 0, out, []);
        for (const [path, cost] of out) {
          if (path.length > 3 || path.some(k => NOGUESS.includes(this.sufs[k].tag.split(';')[0]))) continue;
          if (path.length && pos === 'V' && path.map(k => this.sufs[k].d).join('').length < 3) continue;
          res.push(this.make({l: s, s, pos, k: 'guess', path, cost}, '', pos === 'V' ? 2 : 0, 'guess'));
        }
      }
    }
    return res;
  }
  romanIndex() {
    this.rstems = new Map(); this.rnext = {};
    for (const [d, L] of this.rom) if (this.stems.has(d)) for (const x of L) this.rstems.has(x) ? this.rstems.get(x).push(d) : this.rstems.set(x, [d]);
    for (const st in this.next) this.rnext[st] = this.next[st].filter(x => x[2] === this.sufs[x[0]].d).flatMap(([i, ns, f]) => (this.romSuf[f] || []).map(x => [i, ns, x, f]));
  }
  rchains(w, R, D, st, n, cost, out, path) {
    if (R === w) out.push([path, cost, st, D]);
    if (n === MAX) return;
    for (const [i, ns, f, d] of this.rnext[st]) for (const [s, jc] of rjoinings(R, D, f, d)) {
      if (s.length > w.length + 1 || !(w.startsWith(s) || s.length > 1 && has('io', s[s.length - 1]) && w.startsWith(s.slice(0, -1)))) continue;
      this.rchains(w, s, join(D, d), ns, n + 1, cost + jc, out, [...path, i]);
    }
  }
  rreadings(w, pre) {
    const res = [];
    for (let i = 1; i <= w.length; i++) {
      const p = w.slice(0, i), c = [p], z = p[i - 1];
      if (i < w.length && z === 'y') c.push(p.slice(0, -1) + 'i');
      if (i < w.length && z === 'w') c.push(p.slice(0, -1) + 'o');
      for (const x of c) for (const d of this.rstems.get(x) || []) {
        const g = new Map();
        for (const e of this.stems.get(d)) if (e[2] === 'main' || e[2] === 'loan' || e[1] === 'PRO' || e[1] === 'NUM' || e[0] !== d && e[0].includes(' ')) { const k = START(e[1]); g.has(k) ? g.get(k).push(e) : g.set(k, [e]); }
        for (const [st, xs] of g) {
          const out = []; this.rchains(w, x, d, st, 0, 0, out, []);
          for (const [path, cost, end, D] of out) for (const [l, pos, k] of xs) {
            if (pre && (pos !== 'V' || !['S_V', 'V12', 'NP', 'P'].includes(end))) continue;
            res.push({...this.make({l, s: d, pos, k, path, cost}, pre ? pre.d : ''), word: (pre ? pre.d : '') + D});
          }
        }
      }
    }
    return res;
  }
  rguess(w) {
    const m = w.match(/^[0-9][0-9.,:/%-]*/), res = [], no = [...NOGUESS, 'CMPD', 'CMPDV'];
    if (!m && (!/^[a-z]+$/.test(w) || w.length < 4)) return [];
    for (let i = m ? m[0].length : 2; i <= (m ? m[0].length : w.length); i++) {
      const s = w.slice(0, i), z = s[i - 1], D = !has('aeiouw', z) ? 'त' : has('uow', z) ? 'ु' : 'े';
      for (const pos of m ? ['NUM'] : ['N', 'V']) {
        if (pos === 'V' && i === w.length) continue;
        const out = []; this.rchains(w, s, D, pos === 'V' ? 'S_V' : 'S_N', 0, 0, out, []);
        for (const [path, cost] of out) {
          if (!m && (path.length > 3 || path.some(k => no.includes(this.sufs[k].tag.split(';')[0])))) continue;
          if (path.length && pos === 'V' && path.reduce((n, k) => n + this.romSuf[this.sufs[k].d][0].length, 0) < 3) continue;
          res.push({...this.make({l: s, s, pos, k: m ? 'main' : 'guess', path, cost}, '', pos === 'V' ? 2 : 0, m ? '' : 'guess'), word: ''});
        }
      }
    }
    return res;
  }
  roman(w, guess) {
    if (!this.rstems) this.romanIndex();
    let out = this.rreadings(w);
    for (const p of this.prefix) { const r = p.rom.replace(/^-+|-+$/g, ''); if (w.startsWith(r) && w.length > r.length + 1) out.push(...this.rreadings(w.slice(r.length), p)); }
    out = out.filter(r => whole(r, this.proEndings));
    if (!out.length && w.slice(1, -1).includes('-') && /[a-z]/.test(w[0])) {
      const i = w.lastIndexOf('-'), head = w.slice(0, i), h = this.analyse(head, guess)[0]?.word || '';
      return this.analyse(w.slice(i + 1), guess).filter(r => !r.prefix).map(r => {
        if (h && r.word) return {...r, base: h + '-' + r.base, stem: h + '-' + r.stem, word: h + '-' + r.word};
        const b = head + '-' + (this.rom.get(r.base) || [r.base])[0]; return {...r, base: b, stem: b, word: '', note: 'guess'};
      });
    }
    return out.length ? out : guess || /[0-9]/.test(w[0]) ? this.rguess(w) : [];
  }
  analyse(word, guess = true) {
    let w = clean(word); if (!/\../.test(w)) w = w.replace(/^[ .,;:!?।"()“”–]+|[ .,;:!?।"()“”–]+$/g, '');
    if (this.cache.has(w)) return this.cache.get(w);
    if (/[a-zA-Z]/.test(w) && !/[ऀ-ॿ]/.test(w)) return this.rank(w, this.roman(w.toLowerCase().replace(/^-+|-+$/g, ''), guess));
    let out = this.readings(w);
    if (!out.length) out = this.number(w);
    if (!out.length && w.slice(1, -1).includes('-')) {
      const i = w.lastIndexOf('-'), h = w.slice(0, i + 1);
      out = this.analyse(w.slice(i + 1), guess).filter(r => !r.prefix).map(r => ({...r, base: h + r.base, stem: h + r.stem}));
    }
    const h = w.length >> 1;
    if (!out.length && w.length > 3 && w.slice(0, h) === w.slice(h)) out = this.readings(w.slice(0, h)).filter(r => !r.suffixes.length).map(r => ({...r, suffixes: [[w.slice(0, h), 'RDP', '']], cost: r.cost + 1}));
    out = out.filter(r => whole(r, this.proEndings));
    if (!out.length) out = this.loose(w).filter(r => whole(r, this.proEndings));
    if (!out.length && guess) out = this.guess(w);
    for (const r of out) r.word = w;
    return this.rank(w, out);
  }
  rank(w, out) {
    for (const r of out) {
      if (!(r.stem.includes('-') && 'score' in r)) r.score = Math.round(this.score(r) * 1000) / 1000;
      r.class = r.suffixes.reduce((p, s) => CLASS[s[1]] || p, r.pos);
    }
    const best = new Map();
    for (const r of out.map(r => finish(r, this.compounds, this.proEndings, this.derived)).sort((a, b) => a.score - b.score)) {
      const k = JSON.stringify([r.base, r.pos, r.prefix, r.suffixes, r.word]); if (!best.has(k)) best.set(k, r);
      if (r.parts) best.get(k).parts ??= r.parts;
    }
    out = [...best.values()]; this.cache.set(w, out); return out;
  }
  score(r) {
    const W = this.w; let c = r.cost + KIND[r.kind] - 5 * ((W.forms[r.word] || {})[rkey(r)] || 0);
    c += r.kind === 'guess' ? 1.2 * r.stem.length + 12 : W.stem[r.base + '\t' + r.pos] ?? W.stem_unk;
    let prev = W.ctx[r.pos] ? r.pos : 'N'; if (r.prefix) c += 2;
    for (const i of r.path) { const x = this.sufs[i].d + ':' + this.sufs[i].tag; c += this.step(prev, x); prev = x; }
    return c + this.step(prev, '#');
  }
  step(prev, x) { return (this.w.ctx[prev] || {})[x] ?? (this.w.back[prev] ?? .7) + (this.w.suf[x] ?? this.w.suf_unk); }
}
if (typeof module !== 'undefined') module.exports = {Analyser};
