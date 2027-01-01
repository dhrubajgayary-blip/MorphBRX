// IPA with tone, browser version. A line-by-line port of ../ipa.py: change the Python first, then this file, then run ../test_js.sh.
const zip = (a, b) => Object.fromEntries(a.split(' ').map((x, i) => [x, b.split(' ')[i]]));
const CONS = zip('क ख ग घ ङ च छ ज झ ञ ट ठ ड ढ ण त थ द ध न प फ ब भ म य र ल व श ष स ह', 'k kʰ g gʱ ŋ tɕ tɕʰ z zʱ ɲ t tʰ d dʱ n t tʰ d dʱ n p pʰ b bʱ m j r l w ʃ ʃ s h');
const SIGN = zip('ा ि ी ु ू े ै ो ौ ृ ॉ', 'a i i u u e ɯi ɯ ɯu ri ɔ'), FULL = zip('अ आ इ ई उ ऊ ऋ ए ऐ ओ औ ऑ', 'ɔ a i i u u ri e ɯi ɯ ɯu ɔ');
const HIGH = ['थि', 'थाइ', 'मा', 'सा', 'खां', 'था', 'लां'], NEVER = ['थाय', 'गिरि', 'सालि', 'आरि'];
function units(d) {
  const out = []; d = d.replace(/'/g, TAG);
  for (let i = 0; i < d.length;) {
    const ch = d[i++];
    if (CONS[ch]) {
      if (d[i] === '़') i++;
      let sign = null, tone = false;
      if (SIGN[d[i]] || d[i] === '्') sign = d[i++];
      if (d[i] === TAG) { tone = true; i++; }
      out.push(['C', ch, sign, tone]);
    } else if (FULL[ch]) out.push(['V', ch, null, false]);
    else if (INDEP[ch]) out.push(['V', INDEP[ch], null, false]);
    else if (has('ंँ', ch)) out.push(['N', ch, null, false]);
    else if (has(' -', ch)) out.push(['S', ch, null, false]);
    else if (!has('ʼः', ch)) return null;
  }
  return out;
}
function hidden(us) {
  const out = [], word = i => i >= 0 && i < us.length && us[i][0] !== 'S';
  us.forEach(([k, , sign, tone], i) => {
    if (k !== 'C' || sign !== null) return out.push(false);
    if (tone) return out.push(true);
    if (!word(i + 1)) return out.push(!word(i - 1));
    const [nk, , ns, nt] = us[i + 1], p = us[i - 1];
    const prev = word(i - 1) && (p[0] === 'V' || p[0] === 'C' && (!!SIGN[p[2]] || out[i - 1]));
    out.push(!(prev && nk === 'C' && (!!SIGN[ns] || nt || word(i + 2))));
  });
  return out;
}
function sound(us, inh) {
  return us.map(([k, ch, sign], i) => {
    if (k !== 'C') return k === 'V' ? FULL[ch] : k === 'N' ? 'ŋ' : ch;
    const p = us[i - 1], pv = !!p && (p[0] === 'V' || p[0] === 'C' && (!!SIGN[p[2]] || inh[i - 1])), bare = sign === null && !inh[i];
    return (ch === 'य' && bare && pv ? 'i' : ch === 'व' && bare && pv ? 'u' : CONS[ch]) + (SIGN[sign] || (inh[i] ? 'ɔ' : ''));
  }).join('');
}
function nuclei(ipa) {
  const o = []; let prev = false;
  [...ipa].forEach((ch, k) => {
    if (!has('aeiouɯɔ', ch)) { prev = false; return; }
    if (prev && has('iu', ch) && o.length) { prev = false; return; }
    o.push(k); prev = true;
  });
  return o;
}
function mark(ipa, tone) {
  const n = nuclei(ipa);
  for (let j = Math.min(n.length, tone.length) - 1; j >= 0; j--) if (tone[j] === '1') ipa = ipa.slice(0, n[j] + 1) + '\u0301' + ipa.slice(n[j] + 1);
  return ipa.normalize('NFC');
}
function spread(stem, sufs, total) {
  const left = total - stem.length;
  if (left < 0) return null;
  if (left === 0 || !sufs.length) return left === 0 ? stem : null;
  if (sufs.reduce((n, s) => n + s[1], 0) !== left) {
    if (sufs.some(s => HIGH.includes(s[0]))) return null;
    sufs = [[sufs[0][0], left]];
  }
  let out = '', pv = stem.endsWith('1');
  for (const [f, n] of sufs) {
    if (!n) continue;
    const h = HIGH.includes(f) || pv && !NEVER.includes(f);
    out += (h ? '1' : '0') + '0'.repeat(n - 1); pv = h && n === 1;
  }
  return (stem.length > 1 ? stem : '0') + out;
}
class Speaker {
  constructor(analyser, data) { this.A = analyser; this.tone = data.tone; this.letters = data.hidden; }
  flags(f, us, suffix) { const h = this.letters[suffix ? '-' + f : f]; return h ? [...h].map(x => x === '1') : hidden(us); }
  listed(f, pos) {
    const t = this.tone[f] || {}, s = t[pos] || t['*'] || '';
    return s ? s.split(' ').map(x => [x.replace('~', ''), x.endsWith('~') ? 'inferred' : 'listed']) : [];
  }
  base(f, pos, kind) {
    const us = units(f); if (!us) return null;
    const inh = this.flags(f, us), n = nuclei(sound(us, inh)).length;
    let out = this.listed(f, pos).filter(x => x[0].length === n);
    if (!out.length) out = this.fromParts(f, pos, n) || [];
    if (!out.length && (kind === 'loan' || kind === 'loanvar') && !this.tone[f]) out = [['0'.repeat(n), 'inferred']];
    return [us, inh, out.length ? out : [[null, 'unknown']]];
  }
  fromParts(f, pos, n) {
    const p = this.A.derived[f + '\t' + pos], e = this.A.proEndings[f]; let b, bp, sufs;
    if (p) { [b, bp] = p[0].split('|'); sufs = p.slice(1).map(x => x.split('|')[0].replace(/^-+/, '')); }
    else if (e && pos === 'PRO' && e[e.length - 1][1] !== 'JOIN') {
      sufs = e.map(x => x[0]); bp = pos; b = ((this.A.stems.get(f) || []).find(x => x[1] === 'PRO' && x[0] !== f) || [])[0];
      if (!b) return null;
    } else return null;
    if (b === f || sufs.some(d => !(units(d) || []).length)) return null;
    const sl = sufs.map(d => [d, this.size(d)]), out = [];
    for (const [t] of this.base(b, bp)[2]) { const x = t ? spread(t, sl, n) : null; if (x && !out.some(o => o[0] === x)) out.push([x, 'inferred']); }
    return out;
  }
  size(d) { const us = units(d); return nuclei(sound(us, this.flags(d, us, true))).length; }
  blocks(r) {
    if (r.parts && r.path.length && !r.base.includes(' ') && r.path.some(i => ['CMPD', 'CMPDV'].includes(this.A.sufs[i].tag))) return [r.stem, r.suffixes.map(s => s[0])];
    return [r.stem, r.path.map(i => this.A.sufs[i].d)];
  }
  say(r) {
    const word = r.word || '', us = word ? units(word) : null; if (!us) return [];
    const cls = r.class || r.pos;
    if ((r.path.length || r.prefix) && (this.tone[word] || {})[cls]) {
      const b = this.base(word, cls);
      if (b && b[2].every(x => x[1] === 'listed')) return b[2].map(([t, s]) => [mark(sound(b[0], b[1]), t), s]);
    }
    const [stem, sufs] = this.blocks(r), b = this.base(stem, r.pos, r.kind); if (!b) return [];
    const [, binh, tones] = b, pre = r.prefix ? units(r.prefix) : [];
    let flags = [...pre.map(() => false), ...binh], cur = r.prefix + stem;
    for (const d of sufs) {
      cur = join(cur, d); const cu = units(cur); if (!cu) return [];
      const sh = this.flags(d, units(d), true), k = cu.length - flags.length;
      flags = flags.concat(k > 0 && k <= sh.length ? sh.slice(-k) : Array(Math.max(k, 0)).fill(false));
    }
    if (flags.length !== us.length) { const m = Math.min(flags.length, us.length); flags = [...flags.slice(0, m), ...hidden(us).slice(m)]; }
    us.forEach(([k, , sign, tone], i) => { if (k !== 'C' || sign !== null) flags[i] = false; else if (tone) flags[i] = true; });
    const ipa = sound(us, flags), total = nuclei(ipa).length, np = pre.length ? nuclei(sound(pre, pre.map(() => false))).length : 0;
    if (!sufs.length && !pre.length) return tones.map(([t, s]) => [t ? mark(ipa, t) : ipa, t && t.length === total ? s : 'unknown']);
    const sl = sufs.map(d => [d, this.size(d)]), out = [];
    for (const [t] of tones) {
      const x = t && !r.prefix ? spread(t, sl, total - np) : null, y = x ? [mark(ipa, '0'.repeat(np) + x), 'inferred'] : [ipa, 'unknown'];
      if (!out.some(o => o[0] === y[0] && o[1] === y[1])) out.push(y);
    }
    return out;
  }
}
if (typeof module !== 'undefined') module.exports = {Speaker};
