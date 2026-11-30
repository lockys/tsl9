import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
STATUS = 0x40002804    # bit4 (0x10) lock bit, halfword
HI = 0x40002818        # data high halfword
LO = 0x4000281C        # data low halfword


def wrh(mem, a, v):
    mem[a] = v & 0xff
    mem[a + 1] = (v >> 8) & 0xff


def rh(mem, a):
    return (mem.get(a, 0) | (mem.get(a + 1, 0) << 8)) & 0xFFFF


def call(entry, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=80)
    assert pc == DONE, hex(pc)
    return r


random.seed(0x1919c & 0xffff)
n = 0
for _ in range(20000):
    # 0x1919C: set bit4 at 0x40002804
    s = random.randrange(1 << 16)
    mem = {}; wrh(mem, STATUS, s)
    call(0x1919c, mem)
    assert rh(mem, STATUS) == (s | 0x10), ("1919c", hex(s))

    # 0x191AE: clear bit4 at 0x40002804
    s = random.randrange(1 << 16)
    mem = {}; wrh(mem, STATUS, s)
    call(0x191ae, mem)
    assert rh(mem, STATUS) == (s & ~0x10 & 0xFFFF), ("191ae", hex(s))

    # 0x191C6: rollover-safe 32-bit read -> (HI<<16)|LO  (static mem: debounce loops settle immediately)
    h = random.randrange(1 << 16); l = random.randrange(1 << 16)
    mem = {}; wrh(mem, HI, h); wrh(mem, LO, l)
    r = call(0x191c6, mem)
    assert r["a0"] == (((h << 16) | l) & M), ("191c6", hex(h), hex(l), hex(r["a0"]))
    n += 1

res = {"cases": n,
       "0x1919C": "[0x40002804] |= 0x10 (lock)",
       "0x191AE": "[0x40002804] &= ~0x10 (unlock)",
       "0x191C6": "return (([0x40002818]<<16) | [0x4000281C]) with consistency re-reads"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
