#!/bin/bash
# Resumable render queue. PY = python with bpy, OUT = working folder, J = parallel workers (TH threads each)
cd "$(dirname "$0")"; J=${J:-2}; mkdir -p $OUT; Q=$OUT/queue.txt; : > $Q
for s in 3 13 7 4 6 2 5 8 9 17 18; do echo "$s mode=still scale=1.05 spp=${SPP:-32}" >> $Q; done
for s in 14 1 15 16; do echo "$s mode=plate scale=1 spp=32" >> $Q; done
for a in "1 90" "16 180 1" "14 240" "15 180"; do set -- $a; for ((f=0; f<$2; f+=30)); do echo "$1 mode=motion scale=.6 spp=12 step=${3:-2} from=$f to=$((f+30))" >> $Q; done; done
for a in "10 300" "11 360" "12 240"; do set -- $a; for ((f=0; f<$2; f+=60)); do echo "$1 mode=motion scale=.6 spp=10 from=$f to=$((f+60))" >> $Q; done; done
one() { s=$1; shift; d=$OUT/s$(printf %02d $s); mkdir -p $d; k=$(echo "$s $*" | tr ' =' '__'); [ -f $d/$k.ok ] && exit; nice -n 5 $PY render.py $s out=$d th=${TH:-2} "$@" > $d/$k.log 2>&1 && grep -q ^ALL $d/$k.log && touch $d/$k.ok; }; export -f one
xargs -a $Q -P $J -L1 bash -c 'one "$0" "$@"'
