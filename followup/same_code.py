"""Checks that each moved build is, instruction for instruction, the code of the build it was made from, at another address."""
import os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(here, "out", "full"))
REF = {"o3": "bfs_rustc_o3", "ovf": "bfs_rustc_o3_ovf", "abort": "bfs_rustc_o3_abort", "both": "bfs_rustc_o3_ovf_abort",
       "nogrow": "nogrow_o3_unwind", "nogrow_ovf": "nogrow_o3_ovf_unwind"}

def code(path):
    """[address, bytes, instruction] of every instruction of main (the search is inlined into it)"""
    name = "main_nogrow::main" if "nogrow" in path else "main::main"
    text = subprocess.run(["objdump", "-d", "-M", "intel", "--demangle", "--disassemble=" + name, path], capture_output=True, text=True, check=True).stdout
    out = []
    for line in text.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\t([0-9a-f ]+)\t?(.*)", line)
        if not m: continue
        if not m[3].strip() and out: out[-1][1] += m[2].replace(" ", ""); continue      # a long instruction goes on in a second line
        out.append([int(m[1], 16), m[2].replace(" ", ""), m[3].strip()])
    assert out, f"no code of {name} in {path}"
    return out

bad = 0
for kind, ref in REF.items():
    a = code(ref)
    print(f"{kind:11s} main at {a[0][0]:#x} (mod 64 = {a[0][0] % 64}), {len(a)} instructions")
    for f in sorted(x for x in os.listdir(".") if x.rsplit("_", 1)[0] == kind and x != ref):
        b = code(f)
        diff = [(x[2], y[2]) for x, y in zip(a, b) if x[1] != y[1]]
        other = [d for d in diff if "rip" not in d[0] and "call" not in d[0]]          # distances to data and to other functions change
        ok = len(a) == len(b) and not other and [x[0] - a[0][0] for x in a] == [y[0] - b[0][0] for y in b]
        bad += not ok
        print(f"  {f:15s} main at {b[0][0]:#x} (mod 64 = {b[0][0] % 64:2d})  {'same code' if ok else 'NOT THE SAME'}")
print("RESULT:", "FAIL" if bad else "PASS: every moved build holds the same instructions")
sys.exit(bool(bad))
