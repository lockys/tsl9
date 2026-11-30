import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
B = 0x40022000
STAT = B + 12   # 0x4002200C
CTRL = B + 16   # 0x40022010
STOPS = {DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


random.seed(0x18ef2 & 0xffff)
n = 0
for _ in range(5000):
    # destination page window (use a high, page-aligned base away from MMIO)
    dst = (random.randrange(0x08070000, 0x08080000)) & 0xFFFFFF00
    # addr passed in is any address within/near the page; op must page-align it
    addr_in = dst | random.randrange(0x100)
    buf = 0x20010000

    mem = {}
    # status bits pre-cleared so all polls (bit0 busy, bit1 fifo) exit immediately
    wr(mem, STAT, 0)
    old_ctrl = random.randrange(1 << 32)
    wr(mem, CTRL, old_ctrl)
    # fill the source buffer with 64 random words
    src_words = [random.randrange(1 << 32) for _ in range(64)]
    for i, w in enumerate(src_words):
        wr(mem, buf + 4 * i, w)

    pc, r, _ = run(0x18ef2, {"sp": SP, "gp": GP, "ra": DONE, "a0": addr_in, "a1": buf},
                   mem, stops={DONE}, limit=20000)
    assert pc == DONE, hex(pc)

    # the 256-byte page must be copied verbatim to the page-aligned destination
    for i, w in enumerate(src_words):
        got = rw(mem, dst + 4 * i)
        assert got == w, (i, hex(got), hex(w))
    # final control register: program-enable set then cleared, program-done left set
    exp = ((old_ctrl | 0x10000 | 0x200000) & ~0x10000) & M
    assert rw(mem, CTRL) == exp, (hex(old_ctrl), hex(rw(mem, CTRL)), hex(exp))
    n += 1

res = {"cases": n,
       "0x18EF2": "page-program 256 bytes: [CTRL]|=0x10000; wait !busy & !fifo; "
                  "copy 64 words buf->(addr&~0xFF) with per-word fifo wait; [CTRL]|=0x200000; "
                  "wait !busy; [CTRL]&=~0x10000",
       "CTRL": "0x40022010", "STAT": "0x4002200C (bit0 busy, bit1 fifo-not-ready)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
