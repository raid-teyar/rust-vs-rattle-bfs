"""Times the builds of build.sh in undisturbed moments, so that it also works on a computer that is doing other things.

  python3 -I time_quiet.py full 15 my-full.csv      the main builds and four addresses of each, 60,000 searches
  python3 -I time_quiet.py short 30 my-short.csv    every build, 6,000 searches
  CORE=n for another core than 2. Stop it whenever you like: the same command goes on where it stopped.

A run counts when its core was its own: the core's other thread did next to nothing meanwhile, and the run was hardly
put aside. A run that does not count is done again. Every round has every build once, each time in another order, so what
the rest of the computer does to the clock speed falls on all builds alike."""
import csv, os, random, subprocess, sys, time
kind, rounds, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", kind))
CORE = int(os.environ.get("CORE", 2))

def cpus(said):      # "2,18" and "2-3" both occur
    return [n for part in said.strip().split(",") for a, _, b in [part.partition("-")] for n in range(int(a), int(b or a) + 1)]
SIBLINGS = [c for c in cpus(open(f"/sys/devices/system/cpu/cpu{CORE}/topology/thread_siblings_list").read()) if c != CORE]
FULL = ["bfs_rustc_o3", "bfs_rustc_o3_ovf", "bfs_rustc_o3_abort", "bfs_rustc_o3_ovf_abort", "bfs_rattle_proved_o3", "bfs_rattle_unproved_o3"] + \
       [f"{k}_{o}" for k in ("o3", "abort", "both", "nogrow") for o in ("000", "010", "020", "030")]
BUILDS = sorted(os.listdir(".")) if kind == "short" else [b for b in FULL if os.path.exists(b)]
WANT = "checksum 209242662 " if kind == "full" else "checksum 727869428 "
TICKS, ASIDE = (1.5, .005) if kind == "full" else (1, .01)      # work of the other thread in 10 ms ticks, and time put aside

def ticks():
    r = {}
    for line in open("/proc/stat"):
        f = line.split()
        if f[0].startswith("cpu"): v = list(map(int, f[1:9])); r[f[0]] = (sum(v) - v[3] - v[4], sum(v))
        else: break
    return r
def others(a, b): return sum(b[f"cpu{c}"][0] - a[f"cpu{c}"][0] for c in SIBLINGS)
def quiet():
    a = ticks(); time.sleep(0.03); b = ticks()
    return others(a, b) == 0 and b[f"cpu{CORE}"][0] == a[f"cpu{CORE}"][0]
def run(name):
    a = ticks(); r, w = os.pipe(); t = time.perf_counter()
    p = subprocess.Popen(["./" + name], stdout=w, preexec_fn=lambda: os.sched_setaffinity(0, {CORE}))
    os.close(w); said = os.read(r, 4096).decode(); _, code, use = os.wait4(p.pid, 0); wall = time.perf_counter() - t
    os.close(r); p.returncode = code; b = ticks()
    assert code == 0 and said.startswith(WANT), (name, said)
    return wall * 1000, (use.ru_utime + use.ru_stime) * 1000, others(a, b), (b["cpu"][0] - a["cpu"][0]) / max(1, b["cpu"][1] - a["cpu"][1])

have, tried = {}, 0
if os.path.exists(out):
    for x in csv.DictReader(open(out)):
        if x["counts"] == "1": have.setdefault(int(x["round"]), set()).add(x["build"])
new = not os.path.exists(out); f = open(out, "a", newline=""); w = csv.writer(f)
if new: w.writerow(["time", "core", "round", "build", "wall_ms", "cpu_ms", "sibling_ticks", "computer_busy", "counts"])
kept = sum(map(len, have.values()))
for n in range(rounds):
    order = list(BUILDS); random.Random(n).shuffle(order)
    for b in order:
        since = time.time()
        while b not in have.get(n, ()):
            if time.time() - since > 15:
                print(f"core {CORE} is busy, still waiting for {b}. Another core: CORE=n", file=sys.stderr); since = time.time()
            if not quiet(): continue
            wall, cpu, busy, total = run(b); tried += 1; ok = busy <= TICKS and wall - cpu < wall * ASIDE + 1.0
            w.writerow([time.strftime("%F %T"), CORE, n, b, f"{wall:.2f}", f"{cpu:.2f}", busy, f"{total:.3f}", int(ok)]); f.flush()
            if ok: have.setdefault(n, set()).add(b)
    print(f"round {n + 1} of {rounds} done", file=sys.stderr)
print("kept", sum(map(len, have.values())) - kept, "of", tried, "runs")
