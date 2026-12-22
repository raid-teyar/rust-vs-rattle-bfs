# One maze solver, timed in Rust and in Rattle

The same `.rs` file, built with `rustc` and with [Rattle](https://github.com/anthropics/rattle),
Anthropic's new programming language (a research preview). Rattle reads a file that ends in `.rs` as
Rust, so both compilers get [src/main.rs](src/main.rs) with no changes.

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

## What I can't explain

Overflow checks alone made Rust slower (1555.0 ms). Aborting on a panic alone made it faster (1398.8).
Both together were faster still (1352.2). I haven't read the machine code. If you know why, open an
issue. I'd like to know.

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

## What this is worth

- **One program.** Breadth-first search over 64 mazes of 64×64 cells, with its memory reused between
  runs. A program that allocates or hashes a lot could come out the other way.
- **One machine.** Ryzen 9 7950X3D, pinned to one core, but the clock speed wasn't fixed and the
  desktop was in use. rustc 1.95.0, Rattle commit `3237c1496bb7`.
- **Whole processes.** Each timing includes starting and ending the program.
- **Not tried:** `codegen-units=1`, LTO or PGO for Rust, `--profile` for Rattle.
- **"With proofs on"** means Rattle proved that the program has no undefined behaviour, as far as
  Rattle itself can be trusted. It does not prove that the paths it finds are the shortest.

Every timing is in [results/](results): two sessions on 19 December 2026, with a rebuild in between.
The table is session 2. The rows that are in both sessions agree within 0.5%.

License: Apache 2.0.
