import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CASES = [(0xf746, 0x2000BFA4), (0xf78c, 0x2000BF9C), (0xf7d2, 0x2000BF9B)]

random.seed(0xf746)
n = 0
for _ in range(10000):
    for entry, addr in CASES:
        v = random.randrange(256)
        pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {addr & M: v}, stops={DONE}, limit=200)
        assert pc == DONE and (r["a0"] & M) == v, (hex(entry), v, r["a0"])
        n += 1

res = {"cases": n,
       "0xF746": "(uint8)[0x2000BFA4]", "0xF78C": "(uint8)[0x2000BF9C]", "0xF7D2": "(uint8)[0x2000BF9B]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
