import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
AFIO = 0x40010000
PWR_CR = 0x40007000
RCC_CFGR = 0x40021004


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def call(entry, a0, a1, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": a1},
                   mem, stops={DONE}, limit=500)
    assert pc == DONE, hex(pc)


random.seed(0x1904a & 0xffff)
n = 0
for _ in range(20000):
    # 0x1904A(port, line): AFIO EXTICR field select
    port = random.randrange(16)
    line = random.choice([random.randrange(16), random.randrange(256)])
    addr = (AFIO + (line & 0xFC) + 8) & M
    old = random.randrange(1 << 32)
    mem = {}; wr(mem, addr, old)
    call(0x1904a, port, line, mem)
    sh = (line & 3) * 4
    exp = ((old & ~(0xF << sh)) | ((port << sh) & M)) & M
    assert rw(mem, addr) == exp, ("exti", port, line, hex(rw(mem, addr)), hex(exp))

    # 0x19076(enable): PWR_CR DBP bit8
    en = random.choice([0, random.randrange(1, 1 << 32)])
    old = random.randrange(1 << 32)
    mem = {}; wr(mem, PWR_CR, old)
    call(0x19076, en, 0, mem)
    exp = (old | 0x100) if en else (old & ~0x100)
    exp &= M
    assert rw(mem, PWR_CR) == exp, ("pwr", en, hex(rw(mem, PWR_CR)), hex(exp))

    # 0x1908C(value): RCC_CFGR bits 15:14
    val = random.randrange(1 << 32)
    old = random.randrange(1 << 32)
    mem = {}; wr(mem, RCC_CFGR, old)
    call(0x1908c, val, 0, mem)
    exp = ((old & 0xFFFF3FFF) | val) & M
    assert rw(mem, RCC_CFGR) == exp, ("rcc", hex(val), hex(rw(mem, RCC_CFGR)), hex(exp))
    n += 1

res = {"cases": n,
       "0x1904A": "AFIO EXTICR[line>>2] (base 0x40010000+8) field at (line&3)*4 <- port",
       "0x19076": "PWR_CR [0x40007000] bit8 (DBP) set if enable else clear",
       "0x1908C": "RCC_CFGR [0x40021004] &= ~0xC000; |= value"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
