import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP167 = GP + 167
P76 = 0x40000 + 76
S76 = 0xC0076
A9E84 = 0x9e84
FA = 0x1FFFF7EC
FB = 0x1FFFF7E8


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def crc16(crc, byte):
    crc = (crc ^ ((byte & 0xff) << 8)) & 0xFFFF
    for _ in range(8):
        crc = (((crc << 1) ^ 0x1021) & 0xFFFF) if (crc & 0x8000) else ((crc << 1) & 0xFFFF)
    return crc


def model_sig(idb):
    crc = 0x5AA5; s = 0
    for i in range(12):
        b = idb[i]
        s = (s + b) & 0xFF
        crc = crc16(crc, b)
        crc = crc16(crc, s)
        crc = crc16(crc, crc & 0xFF)
    return crc


def expected_id(factory):
    return [factory[(FA + i) & M] for i in range(8)] + [factory[(FB + i) & M] for i in range(6)]


def run_937e(factory, stored_word):
    mem = {}
    wr(mem, P76, S76)
    for a, b in factory.items():
        mem[a & M] = b & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE}
    stops = {S76, A9E84, DONE}
    pc = 0x937e
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=40000)
        guard += 1; assert guard < 30
        if pc == DONE:
            return mem.get(GP167 & M, 0)
        if pc == S76:
            dst = regs["a0"] & M; src = regs["a1"] & M; ln = regs["a2"] & M
            for i in range(ln):
                mem[(dst + i) & M] = mem.get((src + i) & M, 0)
            regs["a0"] = 0
            pc = regs["ra"]
        elif pc == A9E84:
            regs["a0"] = stored_word & M
            regs["a1"] = 0
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


random.seed(0x937e)
n = 0
for _ in range(15000):
    factory = {}
    for i in range(14):
        factory[(FB + i) & M] = random.randrange(256)
    for i in range(8):
        factory.setdefault((FA + i) & M, random.randrange(256))
    sig = model_sig(expected_id(factory))
    match = random.random() < 0.5
    chk = sig if match else (sig ^ (1 + random.randrange(0xFFFF))) & 0xFFFF
    stored_word = (chk << 16) | random.randrange(0x10000)   # low 16 bits irrelevant
    got = run_937e(factory, stored_word)
    exp = 1 if (chk & 0xFFFF) == sig else 0
    assert got == exp, (hex(sig), hex(chk), got, exp)
    n += 1

res = {"cases": n,
       "0x937E": "fetch_9e84 -> word; stored = word>>16; sig = 0x9334(); gp[167] = (stored==sig)?1:0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
