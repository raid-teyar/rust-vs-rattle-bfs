"""Medians of a CSV from time_quiet.py, and what moving the same code does.
  python3 -I summarize.py ../results/2026-12-25-full.csv
  python3 -I summarize.py ../results/2026-12-25-full.csv abort_020 abort_030     two builds compared inside each round"""
import csv, statistics as st, sys
by = {}
for x in csv.DictReader(open(sys.argv[1])):
    if x["counts"] == "1": by.setdefault(x["build"], {})[int(x["round"])] = float(x["wall_ms"])
if len(sys.argv) > 3:
    a, b = by[sys.argv[2]], by[sys.argv[3]]; q = [a[n] / b[n] for n in a if n in b]
    print(f"{sys.argv[2]} took {st.median(q):.3f}x the time of {sys.argv[3]}, and was slower in {sum(x > 1 for x in q)} of {len(q)} rounds"); sys.exit()
med = {b: st.median(v.values()) for b, v in by.items()}
print("| As built | runs | median ms |\n|---|---:|---:|")
for b in sorted(b for b in med if b.startswith("bfs_") or b.endswith("unwind")): print(f"| {b} | {len(by[b])} | {med[b]:.1f} |")
print("\n| Same code, moved | addresses | fastest ms | slowest ms | apart | mean ms |\n|---|---:|---:|---:|---:|---:|")
for k in ("o3", "ovf", "abort", "both", "nogrow", "nogrow_ovf"):
    m = [med[b] for b in med if b.rsplit("_", 1)[0] == k and b.rsplit("_", 1)[1].isdigit()]
    if m: print(f"| {k} | {len(m)} | {min(m):.1f} | {max(m):.1f} | {(max(m) / min(m) - 1) * 100:.1f}% | {st.mean(m):.1f} |")
