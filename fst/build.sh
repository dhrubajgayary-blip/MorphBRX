#!/usr/bin/env bash
# data -> lexc -> compiled analyser and generator, under a minute. Needs HFST (hfst-lexc ...) on the PATH.
set -euo pipefail; cd "$(dirname "$0")"
command -v hfst-lexc >/dev/null || { echo "HFST is not on the PATH"; exit 1; }
python3 build_fst.py "$@"
cd build
for x in analyser seen generator apertium apertium-seen apertium-gen; do hfst-lexc $x.lexc -o $x.hfst > $x.log 2>&1 & p="${p:-} $!"; done
for i in $p; do wait $i; done
ana() { hfst-invert $1.hfst -o $1.inv; hfst-invert $2.hfst -o $2.inv; hfst-priority-disjunct -1 $2.inv -2 $1.inv -o $3.hfst; hfst-fst2fst -w $3.hfst -o ../$3.hfstol; }   # words seen in training win over the general rules
ana analyser seen bodo-analyser & a=$!; ana apertium apertium-seen bodo-apertium & b=$!
hfst-fst2fst -w generator.hfst -o ../bodo-generator.hfstol; hfst-fst2fst -w apertium-gen.hfst -o ../bodo-apertium-gen.hfstol
wait $a; wait $b; ls -la ../*.hfstol
