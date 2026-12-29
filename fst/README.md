# FST version

The analyser compiled with [HFST](https://hfst.github.io), so it can plug into other tools, and a generator that builds words.

    echo थांदोंमोन | hfst-lookup -q bodo-analyser.hfstol
    python3 bodo_fst.py थांदोंमोन                  all readings, likeliest first
    python3 bodo_fst.py -g 'थां+V+PROG+PST'       थांदोंमोन, थांदोंबाय
    echo थांदोंमोन | hfst-proc bodo-apertium.hfstol

| file | what it is |
|---|---|
| `bodo-analyser.hfstol` | word to base + class + tags; a lower weight is likelier |
| `bodo-generator.hfstol` | base + class + tags to word, in the standard spelling. Takes `+PROG/दों` (this ending) or `+PROG` (every ending with that tag) |
| `bodo-apertium.hfstol`, `bodo-apertium-gen.hfstol` | the same two with Apertium-style tags, for `hfst-proc` and `hfst-proc -g` |
| `build_fst.py`, `build.sh` | make the four files again from `../core.json` and `../weights.json`, in about a minute |

`थांदोंमोन` = `थां+V+PROG/दों+PST/मोन`: base, class, then each ending as tag/ending. The class is that of the base word. The prefix दा- comes after the class: `थां+V+IMP;NEG/दा`. Compounds stay open (`गुन+N+CMPD/गोनां`), and `bodo_fst.py` joins them into one base word.

The Apertium tags follow Apertium's list where it has one. Others, such as `prog`, `foc` and `elev`, are my own, and the endings tagged MOD are named after the ending (`<mod_mwn>`). `hfst-proc` needs a space before `।`.

Not in the FST, only in `../analyser.py`: guessing unknown words, loose spelling, roman input, words with a hyphen, initials, and doubled words (जौजौ). The FST has no limit on the number of endings, so a few long words get extra, very unlikely readings.

Installing HFST: `apt install hfst` on Debian or Ubuntu; for other systems see https://hfst.github.io.
