# One maze solver, timed in Rust and in Rattle

The same `.rs` file, built with `rustc` and with [Rattle](https://github.com/anthropics/rattle),
Anthropic's new programming language (a research preview). Rattle reads a file that ends in `.rs` as
Rust, so both compilers get [src/main.rs](src/main.rs) with no changes.

The whole story: [Rattle vs Rust: which is faster depends on where code lands](https://raidteyar.com/blog/rattle-vs-rust-which-is-faster-depends-on-where-code-lands/).

| Build | Median ms | Against `rustc -C opt-level=3` |
|---|---|---|
| `rustc`, no flags (a debug build) | 4143.1 | 2.79x the time |
| `rustc -C opt-level=3` | 1483.1 | 1 |
| `rustc -C opt-level=3 -C target-cpu=native` | 1488.7 | 1.00x |
| Rattle, `--unproved -O3` | 1413.6 | 0.95x |
| Rattle with proofs on (`o3 = True`) | 1346.8 | 0.91x |
| `rustc -C opt-level=3 -C overflow-checks=on -C panic=abort` | 1352.2 | 0.91x |

60,000 runs of the solver in each timing, 15 timings a row.

- Against a normal optimised Rust build, Rattle with proofs on was 1.10x faster.
- With no optimisation flags, Rust looks 3x slower. That is a debug build, so it says nothing about Rust.
- Rattle always checks a Rust file for integer overflow and aborts on a panic. An optimised `rustc`
  build does neither unless you ask. With both turned on, the gap was 0.4%.

So before reading a Rust vs Rattle number, ask which flags.

## Why overflow checks looked faster

Overflow checks alone made Rust slower (1555.0 ms). With `panic=abort` already set, the same checks made
it 3.3% faster (1398.8 to 1352.2). I couldn't explain that, so on 25 December I followed it up. Two
things came out of it.

**A call that never runs.** `Vec::push` can grow the queue, and in this program it never does. With
unwinding on, the compiler has to plan for it anyway, and it keeps reloading pointers from the stack
inside the search loop. [followup/main_nogrow.rs](followup/main_nogrow.rs) writes into the queue without
`push`, and with unwinding still on it is about as fast as the `panic=abort` builds.

**Where the code sits in memory.** The same machine code, linked 16 bytes further along, changed its
time by about 4%. That is more than the 3.3%.

| 60,000 searches, 15 runs each, the same code at 4 addresses | Fastest ms | Slowest ms | Mean ms |
|---|---|---|---|
| `rustc -C opt-level=3` | 1523.9 | 1556.5 | 1538.5 |
| `+ panic=abort` | 1384.7 | 1448.2 | 1421.2 |
| `+ panic=abort`, overflow checks | 1379.4 | 1412.5 | 1392.6 |
| no `push`, unwinding on | 1375.3 | 1428.9 | 1390.8 |

At its fastest address the `panic=abort` build is level with the one that also has overflow checks.
Averaged over eight addresses (shorter runs) about 2% is left, and that part I still can't explain. I
didn't measure what in the processor causes the swings, and I didn't move the Rattle builds.

So a gap under about 5% between two builds of this program says nothing until the code has been moved
around. Rattle with proofs on and `rustc` with both flags are level here.

These times are from a later session on a busier computer. Compare them with each other, not with the
first table.

## Run it

You need x86-64 Linux, `rustc`, Bazel (or Bazelisk) and Rattle built from source beside this folder.
Building Rattle is the slow part: its README says four to six hours on 12 cores (it took 1 h 21 min on
my 16-core desktop).

```sh
git clone https://github.com/anthropics/rattle
git -C rattle checkout 3237c1496bb7566637d2bacf51c67d8c984d4e56
(cd rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle/rattle && ./bootstrap.sh)

git clone https://github.com/raid-teyar/rust-vs-rattle-bfs
cd rust-vs-rattle-bfs
./build.sh                                  # every build above, and a check that all print the same line
./bench.sh > my-times.csv                   # about 6 minutes
python3 -I summarize.py my-times.csv
```

If you only have Rust, the `rustc` lines of [build.sh](build.sh) work on their own.

The follow-up needs only `rustc`, Python 3 and binutils. It takes the two Rattle builds along when
`build.sh` has made them.

```sh
followup/build.sh                                            # the builds, the moved copies, and a check that their code is the same
python3 -I followup/time_quiet.py short 30 my-short.csv      # 6,000 searches: every build, eight addresses
python3 -I followup/time_quiet.py full 15 my-full.csv        # 60,000 searches: the main builds, four addresses
python3 -I followup/summarize.py my-full.csv
```

To try it on a small program of your own, add `-C link-arg=-Wl,-Ttext=0x20000` to its `rustc` line, then
`0x20010`, `0x20020` and `0x20030`, and time the four.

## What this is worth

- **One program.** Breadth-first search over 64 mazes of 64×64 cells, with its memory reused between
  runs. A program that allocates or hashes a lot could come out the other way.
- **One machine.** Ryzen 9 7950X3D, pinned to one core, but the clock speed wasn't fixed and the
  desktop was in use. rustc 1.95.0, Rattle commit `3237c1496bb7`.
- **Whole processes.** Each timing includes starting and ending the program.
- **Not tried:** `codegen-units=1`, LTO or PGO for Rust, `--profile` for Rattle.
- **"With proofs on"** means Rattle proved that the program has no undefined behaviour, as far as
  Rattle itself can be trusted. It does not prove that the paths it finds are the shortest.

Every timing is in [results/](results). `2026-12-19-session1.csv` and `session2` are the first two
sessions, with a rebuild in between. The first table is session 2, and the rows that are in both sessions
agree within 0.5%. `2026-12-25-full.csv` and `-short.csv` are the follow-up. In those, `counts` is 0 for a
run that was disturbed and done again, and `both` is `panic=abort` with overflow checks. `bfs_rattle_unproved_o3_wp`
is Rattle `--unproved -O3 --whole-program`, which `build.sh` here doesn't make.
[followup/event_counts.txt](followup/event_counts.txt) counts what the search loop does
([count_events.rs](followup/count_events.rs)): the queue never grows.

License: Apache 2.0.
