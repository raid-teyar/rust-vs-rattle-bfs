#!/bin/bash
# Builds src/main.rs every way that is timed here, into out/, and checks that all of them print the same line.
# Needs rustc, Bazel (or Bazelisk) and a built Rattle checkout beside this folder (README.md).
# RATTLE is the checkout's rattle/ folder.
set -eu
cd "$(dirname "$0")"
RATTLE=${RATTLE:-../rattle/rattle}
OUT=out
mkdir -p $OUT
run() { echo "+ $*"; "$@"; }

echo "## versions"
rustc --version --verbose | grep -v '^host'
echo "Rattle commit: $(git -C "$RATTLE" rev-parse HEAD)"
bazel --version

echo; echo "## rustc"
run rustc src/main.rs -o $OUT/bfs_rustc_debug
run rustc -C opt-level=3 src/main.rs -o $OUT/bfs_rustc_o3
run rustc -C opt-level=3 -C target-cpu=native src/main.rs -o $OUT/bfs_rustc_o3_native
run rustc -C opt-level=3 -C overflow-checks=on src/main.rs -o $OUT/bfs_rustc_o3_ovf
run rustc -C opt-level=3 -C panic=abort src/main.rs -o $OUT/bfs_rustc_o3_abort
run rustc -C opt-level=3 -C overflow-checks=on -C panic=abort src/main.rs -o $OUT/bfs_rustc_o3_ovf_abort

echo; echo "## Rattle, with proofs on"
run bazel build //:bfs //:bfs_o3 2>&1 | grep -v '^Computing\|^Loading\|^Analyzing\|^\['
rm -f $OUT/bfs_rattle_proved_dev $OUT/bfs_rattle_proved_o3   # Bazel's files are read-only, so a second copy needs the old one gone
cp -L bazel-bin/bfs $OUT/bfs_rattle_proved_dev
cp -L bazel-bin/bfs_o3 $OUT/bfs_rattle_proved_o3

echo; echo "## Rattle, --unproved -O3 (its README's \"Building without proofs\")"
CRATES="core os access heap global alloc std"
run bazel build --output_groups=code $(for c in $CRATES; do echo @rattle//library/$c; done) 2>&1 | grep -v '^Computing\|^Loading\|^Analyzing\|^\['
LIB=bazel-bin/external/rattle+/library
run "$RATTLE/build/rattle" build --unproved -O3 --crate-name bfs --output $OUT/bfs_rattle_unproved_o3 \
  --library-crates core,os,access,heap,global,alloc,std $(for c in $CRATES; do echo "$c=$LIB/$c/$c.rti"; done) bfs=src/main.rs,core,std

echo; echo "## the same answer from each"
want=$($OUT/bfs_rustc_o3)
for b in $OUT/*; do
  got=$("$b")
  echo "$b: $got"
  [ "$got" = "$want" ] || { echo "DIFFERENT from bfs_rustc_o3"; exit 1; }
done
echo "RESULT: PASS: every build printed the same line"
