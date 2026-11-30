import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
S6A = 0x2000BF6A; S6B = 0x2000BF6B; S6C = 0x2000BF6C; S6D = 0x2000BF6D
S6E = 0x2000BF6E
SETTERS = [(0xd7a4, 20), (0xd7b0, 21), (0xd7bc, 22), (0xd7c8, 23)]


random.seed(0xd76c)
n = 0
# --- 0xD76C ---
for _ in range(30000):
    vals = {}
    for addr in (S6A, S6B, S6C, S6D):
        vals[addr] = random.choice([2, 0, 1, random.randrange(256)])
    mem = {(a) & M: v for a, v in vals.items()}
    pc, r, _ = run(0xd76c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=300)
    assert pc == DONE
    exp = 1 if (vals[S6A] == 2 and vals[S6C] == 2 and vals[S6B] == 2 and vals[S6D] == 2) else 0
    assert (r["a0"] & M) == exp, (vals, r["a0"], exp)
    n += 1

# --- setters ---
for _ in range(5000):
    for entry, val in SETTERS:
        mem = {}
        run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
        assert mem.get(S6E & M) == val, (hex(entry), mem.get(S6E & M), val)
        n += 1

res = {"cases": n,
       "0xD76C": "([0x2000BF6A]==2 && [0x6C]==2 && [0x6B]==2 && [0x6D]==2)?1:0",
       "0xD7A4/B0/BC/C8": "[0x2000BF6E] = 20/21/22/23"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
