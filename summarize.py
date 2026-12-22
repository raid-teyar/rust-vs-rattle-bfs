# Summarises the CSV from bench.sh: min, median, max per binary (ms), and the ratio to rustc -O3.
# Usage: python3 -I bfs/summarize.py bench.csv
import csv, sys, statistics
rows = {}
order = []
lines = [l for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
for r in csv.DictReader(lines):
    rows.setdefault(r["binary"], []).append(int(r["nanoseconds"]) / 1e6)
    if r["binary"] not in order:
        order.append(r["binary"])
base = statistics.median(rows["bfs_rustc_o3"])
print("| binary | runs | min ms | median ms | max ms | median / rustc -O3 median |")
print("|---|---|---|---|---|---|")
for b in order:
    v = rows[b]
    med = statistics.median(v)
    print(f"| {b} | {len(v)} | {min(v):.1f} | {med:.1f} | {max(v):.1f} | {med / base:.3f} |")
