#!/bin/bash
# Makes the builds of the follow-up in followup/out/: the rustc builds as they come, the same without Vec::push
# (main_nogrow.rs), and copies of all of them linked at other addresses, 16 bytes apart. It then checks that the
# moved copies hold the same instructions, and makes the short copies (6,000 searches instead of 60,000).
# Needs x86-64 Linux, rustc, Python 3 and objdump (binutils). The two Rattle builds come along when ../build.sh made them.
set -eu
cd "$(dirname "$0")"
OUT=out/full
rm -rf out; mkdir -p $OUT
O3="-C opt-level=3"; OVF="-C overflow-checks=on"; ABORT="-C panic=abort"
rustc --version

# as they come from the linker
rustc $O3             ../src/main.rs -o $OUT/bfs_rustc_o3
rustc $O3 $OVF        ../src/main.rs -o $OUT/bfs_rustc_o3_ovf
rustc $O3 $ABORT      ../src/main.rs -o $OUT/bfs_rustc_o3_abort
rustc $O3 $OVF $ABORT ../src/main.rs -o $OUT/bfs_rustc_o3_ovf_abort
rustc $O3             main_nogrow.rs -o $OUT/nogrow_o3_unwind
rustc $O3 $OVF        main_nogrow.rs -o $OUT/nogrow_o3_ovf_unwind
for b in bfs_rattle_proved_o3 bfs_rattle_unproved_o3; do
  if [ -f ../out/$b ]; then cp ../out/$b $OUT/; else echo "no ../out/$b: going on without it"; fi
done

# the same code, starting at 0x20000, 0x20010, 0x20020 ...
moved() { # name, source, offsets, flags
  local name=$1 src=$2 offsets=$3; shift 3
  for off in $offsets; do rustc "$@" -C link-arg=-Wl,-Ttext=0x200$off "$src" -o "$OUT/${name}_0$off"; done
}
FOUR="00 10 20 30"; EIGHT="00 10 20 30 40 50 60 70"
moved o3         ../src/main.rs "$FOUR"  $O3
moved ovf        ../src/main.rs "$FOUR"  $O3 $OVF
moved abort      ../src/main.rs "$EIGHT" $O3 $ABORT
moved both       ../src/main.rs "$EIGHT" $O3 $OVF $ABORT
moved nogrow     main_nogrow.rs "$FOUR"  $O3
moved nogrow_ovf main_nogrow.rs "$FOUR"  $O3 $OVF

python3 -I same_code.py
python3 -I short.py
