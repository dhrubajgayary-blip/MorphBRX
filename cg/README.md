# Constraint Grammar for Bodo

`bodo.cg3` has hand-written rules that use the sentence to choose between the readings of a word. `cg.py` runs them on the analyser's output, before the learned order of `../context`. A reading that a rule removes goes to the end of the word's list, so nothing is lost.

    python3 cg.py run 'आं बिजाब फरायदों।'       the final reading of each word
    python3 cg.py show 'बा मिनिटसोलʼ जादों।'    every reading, and which rule removed what

With the UD treebank in `../UD_Bodo-BDT` (or `UD_BODO=/path/to/it`):

    python3 cg.py list जेरै          training sentences with a word, and its right reading in each
    python3 cg.py test जेरै          how often each rule was right and wrong for that word (without a word: all rules)
    python3 cg.py score dev         first readings right without and with the rules

To improve the grammar, write a rule, run `test`, and check `score dev`. Please don't write rules from the test sentences.

## Installing vislcg3
Debian or Ubuntu: `apt install cg3`. macOS and Windows: builds are at https://apertium.projectjj.com. If `cg.py` doesn't find it: `export VISLCG3=/path/to/vislcg3`.
vislcg3 is GPL 3 software and is not included here. Manual: https://edu.visl.dk/cg3/

## Tags in the rules
The base word is `"थां"`, the word as written `"<थांदोंमोन>"`. After it come the class (`V`), each ending as a tag and as itself (`PROG -दों PST -मोन`), the class after the endings (`asN` for a verb made into a noun), and the place in the learned order (`<W=0>` is the likeliest). The sets are at the top of `bodo.cg3`.
