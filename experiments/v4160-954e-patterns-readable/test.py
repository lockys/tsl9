"""Parse the generated patterns.c and compare every pattern with an independent execution of the original builder under the RV32
interpreter (fresh sentinel: unwritten fields must stay at the sentinel, written ones must equal the table)."""
import re, sys, pathlib, json
here = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(here))
import gen_patterns as g
src = (here/"patterns.c").read_text()
tabs = {int(m[1], 16): [(int(a), int(b)) for a, b in re.findall(r"\{(\d+), (\d+)\}", m[2])]
        for m in re.finditer(r"pat_([0-9A-F]{4})_f\[\] = \{(.*?)\};", src)}
assert set(tabs) == set(g.FUNCS), (set(tabs), set(g.FUNCS))
n = 0
for addr, fields in tabs.items():
    for sentinel in (0xA5A5, 0x1234, 0xFFFF):
        asked, got, started = g.exec_fn(addr, sentinel)
        exp = [sentinel] * (g.FUNCS[addr] * 3)
        for i, v in fields: exp[i] = v
        assert asked == g.FUNCS[addr] * 6 and started and got == exp, (hex(addr), sentinel)
    n += 1
res = {"patterns": n}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
