import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
P76 = 0x40000 + 76
S76 = 0xC0076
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


def model(idbytes):
    crc = 0x5AA5
    s = 0
    for i in range(12):
        b = idbytes[i]
        s = (s + b) & 0xFF
        crc = crc16(crc, b)
        crc = crc16(crc, s)
        crc = crc16(crc, crc & 0xFF)
    return crc


def run_9334(factory):
    mem = {}
    wr(mem, P76, S76)
    for a, b in factory.items():
        mem[a & M] = b & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {S76, DONE}
    pc = 0x9334
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=20000)
        guard += 1; assert guard < 20
        if pc == DONE:
            return regs["a0"] & M
        if pc == S76:
            dst = regs["a0"] & M; src = regs["a1"] & M; ln = regs["a2"] & M
            for i in range(ln):
                mem[(dst + i) & M] = mem.get((src + i) & M, 0)
            regs["a0"] = 0
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


def expected_id(factory):
    out = [factory[(FA + i) & M] for i in range(8)]
    out += [factory[(FB + i) & M] for i in range(6)]
    return out


random.seed(0x9334)
n = 0
for _ in range(20000):
    factory = {}
    for i in range(14):
        factory[(FB + i) & M] = random.randrange(256)
    for i in range(8):
        factory.setdefault((FA + i) & M, random.randrange(256))
    idb = expected_id(factory)
    got = run_9334(factory)
    exp = model(idb)
    assert got == exp, (idb, hex(got), hex(exp))
    n += 1

res = {"cases": n,
       "0x9334": "sig: crc=0x5AA5,sum=0; for 12 id bytes: sum+=b; crc=crc16(crc,b); "
                 "crc=crc16(crc,sum); crc=crc16(crc,crc&0xFF); return crc  (crc16 = CRC-16/CCITT)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
