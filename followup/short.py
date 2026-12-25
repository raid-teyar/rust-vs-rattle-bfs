"""Makes a short copy of every build in out/full/: the same bytes, with the 60000 that main counts its searches to changed to 6000.
They still print "runs 60000", because that word is text. Their checksum is another one, the same for all of them."""
import os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(here, "out")); os.makedirs("short", exist_ok=True)
MAIN = ("main::main", "main_nogrow::main", "bfs_o3::main", "bfs::main")

def code_segment(path):      # file offset, address and size of the segment that holds the code
    for line in subprocess.run(["readelf", "-lW", path], capture_output=True, text=True, check=True).stdout.splitlines():
        f = line.split()
        if f and f[0] == "LOAD" and "E" in f[6:-1]: return int(f[1], 16), int(f[2], 16), int(f[4], 16)

said = {}
for name in sorted(os.listdir("full")):
    path = "full/" + name
    text = subprocess.run(["objdump", "-d", "-M", "intel", "--demangle", path], capture_output=True, text=True, check=True).stdout
    inside, hits = False, []
    for line in text.splitlines():
        m = re.match(r"[0-9a-f]+ <(.*)>:$", line)
        if m: inside = m[1] in MAIN
        m = re.match(r"\s*([0-9a-f]+):\t([0-9a-f ]+)\t(cmp .*,0xea60)$", line)
        if inside and m: hits.append((int(m[1], 16), bytes.fromhex(m[2].replace(" ", ""))))
    assert len(hits) == 1, f"{path} compares with 60000 in {len(hits)} places"
    data = bytearray(open(path, "rb").read()); offset, address, _ = code_segment(path)
    at, code = hits[0]; end = at - address + offset + len(code)
    assert bytes(data[end - len(code):end]) == code and code.endswith((60000).to_bytes(4, "little")), path
    data[end - 4:end] = (6000).to_bytes(4, "little")
    to = "short/" + name; open(to, "wb").write(data); os.chmod(to, 0o755)
    said.setdefault(subprocess.run([to], capture_output=True, text=True, check=True).stdout.strip(), []).append(name)
for line, who in said.items(): print(len(who), "short builds print:", line)
sys.exit(len(said) != 1)
