# MorphBRX: a morphological analyser for Bodo

MorphBRX takes a word or a sentence in **Bodo** (Boro, ISO 639-3 `brx`) and gives the base word, part of speech and endings of each word, with the likeliest reading first. It works on Devanagari, and on single words in Standard Roman.

**[Try it in your browser](https://dhrubajgayary-blip.github.io/MorphBRX/page/)** (it reads each word by itself, without the sentence step and the rules).

```
$ python3 analyser.py दैखांनाय
दैखांनाय
     9.42  दैखां  V  -नाय NMLZ
    12.20  दैखांनाय  N
    14.36  दै  V  -खां MOD  -नाय NMLZ
```

Bodo is a Tibeto-Burman language spoken mainly in Assam, India. Its verbs and nouns can take several endings in a row, so a word list alone misses most of the forms people actually write.

## What is in it

| | licence | what it is |
|---|---|---|
| `analyser.py`, `joins.py`, `translit.py` | MIT | the analyser: suffix order, spelling joins, roman input |
| `core.json` | CC BY-SA 4.0 | about 33,000 base words, their spellings, and 325 suffixes with their tags and positions |
| `weights.json` | CC BY-SA 4.0 | learned weights that rank the readings of a word |
| `context/` | MIT, `context.json` CC BY-SA 4.0 | picks the reading that fits the sentence, learned from the UD treebank |
| `cg/` | MIT, `bodo.cg3` CC BY-SA 4.0 | a Constraint Grammar: 141 hand-written rules for words the ranking gets wrong |
| `fst/` | MIT, `.hfstol` files CC BY-SA 4.0 | the same analyser compiled with HFST, a generator that builds words, and both again with Apertium-style tags |
| `page/` | MIT, `data.json` CC BY-SA 4.0 | a web page to try the analyser in a browser |
| `score.py`, `ud_map.py` | MIT | scoring against the UD treebank |

There are no glosses. I made the word list for analysing text, so it also holds loanwords, names and spelling variants.

## Use

Python 3.8 or later. The analyser and the sentence step need nothing else.

```
git clone https://github.com/dhrubajgayary-blip/MorphBRX
cd MorphBRX
```

```
python3 analyser.py दैखांनाय मावदोंमोन habphwinai        every reading of each word
python3 context/disambiguate.py 'आं बिजाब फरायदों।'       one reading per word, chosen by the sentence
python3 cg/cg.py run 'आं बिजाब फरायदों।'                  the same, with the hand-written rules first
python3 -m http.server -d page                            then open http://localhost:8000
```

`cg/` needs `vislcg3` and `fst/` needs HFST. Their README files say how to use them.

From Python:

```python
from analyser import Analyser
A = Analyser()
for r in A.analyse('थांदोंमोन'):
    print(r['base'], r['pos'], [(form, tag) for form, tag, _ in r['suffixes']], r['score'])
```

`score` is a cost, so lower is likelier. `note` is `spelling` when the word was read through a different spelling, and `guess` when its base is not in the word list.

## Tags

Classes: N noun, PROPN name, V verb, ADJ adjective, ADV adverb, PRO pronoun, NUM number, ADP postposition, CONJ conjunction, PART particle, INTJ interjection, SFX a suffix written as its own word, X phrase.

Endings use UniMorph-style tags where there is one (`ACC`, `GEN`, `ESS`, `PL`, `PROG`, `PST`, `NMLZ` ...). `MOD` marks the many endings that change the meaning of a verb, and `ELEV` the respectful forms.

## Scores

On the [UD_Bodo-BDT](https://github.com/UniversalDependencies/UD_Bodo-BDT) test set: 8,676 words, without punctuation, digits, foreign words and typos. The test sentences were not used for learning or for writing rules.

| first reading | base word | base + class | base + class + grammar |
|---|---|---|---|
| word by itself | 94.4% | 90.1% | 89.0% |
| with the sentence | 94.8% | 91.0% | 90.3% |
| with the sentence and the rules | 94.8% | 91.2% | 90.4% |

The fully right reading is somewhere in the list for 93.2% of the words (oracle recall). A base also counts as right when it is the treebank's lemma without a word-building suffix (महर + -ऐ for महरै).

To repeat this:

```
git clone -b dev https://github.com/UniversalDependencies/UD_Bodo-BDT
python3 score.py test
```

### Coverage of other text

These texts have no marked answers, so this is **not accuracy**. It shows how many running words the analyser can read, leaving out punctuation, digits and Latin letters.

| text | words | read from the word list | guessed | no reading |
|---|---|---|---|---|
| FLORES+ (dev and devtest) | 36,316 | 93.3% | 6.5% | 0.2% |
| IndicVoices-R, spontaneous speech | 1,036,624 | 97.0% | 2.4% | 0.6% |
| IndicVoices-R, read aloud | 11,773 | 93.6% | 5.1% | 1.2% |

Repeated lines are counted once in IndicVoices-R. Some words that were missing in these texts have since been added to the word list, so completely new text may score a little lower.

## Known limits

- The rules only cover words that came up in the treebank's training sentences and in a check on other text. Expect more mistakes in speech written down without punctuation.
- Words that are not in the list get a guessed reading, marked `guess`.
- Roman input takes Standard Roman and its simplified spelling (without the extra h), not every spelling used in chat. The [Bodo Roman Lexicon](https://doi.org/10.5281/zenodo.25650991) has those.
- The scripts that learned `weights.json` and `context.json` are not included, because they need corpus counts and a lexicon that are not part of this release.

## Sources

- My own Bodo lexicon, which draws on Bihung (bihung.org, CC BY-SA 4.0) and, for spellings, on Moniram Mochari's *Bodo-Roman Dictionary* (1985) and the Bodo Sahitya Sabha *Bodo-English-Hindi Dictionary* (4th ed., 2022)
- [UniMorph Bodo](https://github.com/unimorph/brx), for how derived words are built
- The training part of UD_Bodo-BDT (CC BY-SA 4.0), whose sentences come from IN22 by AI4Bharat (CC BY 4.0)
- Loanwords partly from Aksharantar by AI4Bharat, and from the FrequencyWords list by Hermit Dave (CC BY-SA 4.0)
- For checking only, no text included: FLORES+ (Open Language Data Initiative, CC BY-SA 4.0) and IndicVoices-R (AI4Bharat, CC BY 4.0)
- Word counts only, for the ranking: the Bodo Monolingual Dataset and Sangraha by AI4Bharat

## Licence

Code: MIT, see `LICENSE`. Data, rules and compiled FST files: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), see `LICENSE-DATA`. The table above says which is which.

## Citation

Dhruba J. Gayary. *MorphBRX: a morphological analyser for Bodo*, v1.0, 2026. https://doi.org/10.5281/zenodo.25754830

```bibtex
@software{gayary2026morphbrx,
  author  = {Gayary, Dhruba J.},
  title   = {{MorphBRX}: a morphological analyser for {Bodo}},
  version = {1.0},
  year    = {2026},
  doi     = {10.5281/zenodo.25754830},
  url     = {https://github.com/dhrubajgayary-blip/MorphBRX}
}
```
