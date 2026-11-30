import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
PORT = 0x40010800   # a GPIO port base
CFG = 0x20010000
CRL = PORT + 0; CRH = PORT + 4; BSRR = PORT + 16; BRR = PORT + 20


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def wrh(mem, a, v):
    mem[a & M] = v & 0xff
    mem[(a + 1) & M] = (v >> 8) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def model(crl0, crh0, bsrr0, brr0, pins, speed, mode):
    """Exact reference matching the asm, including BSRR/BRR store sequence."""
    cm = mode & 0x0F
    if mode & 0x10:
        cm = (cm | speed) & M
    crl, crh, bsrr, brr = crl0, crh0, bsrr0, brr0
    if pins & 0xFF:
        for pos in range(8):
            pinpos = 1 << pos
            if (pins & pinpos) != pinpos:
                continue
            sh = pos * 4
            crl = ((crl & ~(0xF << sh)) | ((cm << sh) & M)) & M
            if mode == 40:
                brr = pinpos
            elif mode == 72:
                bsrr = pinpos
    if pins > 0xFF:
        for pos in range(8, 16):
            pinpos = 1 << pos
            if (pins & pinpos) != pinpos:
                continue
            sh = pos * 4 - 32
            crh = ((crh & ~(0xF << sh)) | ((cm << sh) & M)) & M
            if mode == 40:
                brr = pinpos
            elif mode == 72:
                bsrr = pinpos
    return crl, crh, bsrr, brr


random.seed(0x18f88 & 0xffff)
# canonical STM32 modes + random fuzz
MODES = [0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x28, 0x48]
n = 0
for _ in range(20000):
    pins = random.randrange(1 << 16)
    speed = random.choice([1, 2, 3, random.randrange(1 << 8)])
    mode = random.choice(MODES) if random.random() < 0.6 else random.randrange(1 << 8)
    crl0 = random.randrange(1 << 32); crh0 = random.randrange(1 << 32)
    bsrr0 = random.randrange(1 << 32); brr0 = random.randrange(1 << 32)

    mem = {}
    wr(mem, CRL, crl0); wr(mem, CRH, crh0)
    wr(mem, BSRR, bsrr0); wr(mem, BRR, brr0)
    wrh(mem, CFG + 0, pins); wr(mem, CFG + 4, speed); wr(mem, CFG + 8, mode)

    pc, r, _ = run(0x18f88, {"sp": SP, "gp": GP, "ra": DONE, "a0": PORT, "a1": CFG},
                   mem, stops={DONE}, limit=20000)
    assert pc == DONE, hex(pc)

    e_crl, e_crh, e_bsrr, e_brr = model(crl0, crh0, bsrr0, brr0, pins, speed, mode)
    assert rw(mem, CRL) == e_crl, ("CRL", hex(pins), hex(mode), hex(rw(mem, CRL)), hex(e_crl))
    assert rw(mem, CRH) == e_crh, ("CRH", hex(pins), hex(mode), hex(rw(mem, CRH)), hex(e_crh))
    assert rw(mem, BSRR) == e_bsrr, ("BSRR", hex(pins), hex(mode), hex(rw(mem, BSRR)), hex(e_bsrr))
    assert rw(mem, BRR) == e_brr, ("BRR", hex(pins), hex(mode), hex(rw(mem, BRR)), hex(e_brr))
    n += 1

res = {"cases": n,
       "0x18F88": "STM32-style GPIO_Init: per-pin 4-bit mode nibble into CRL(0..7)/CRH(8..15); "
                  "currentmode = (mode&0xF) | (mode&0x10 ? speed : 0); "
                  "mode 0x28(IPD)->BRR=pin, 0x48(IPU)->BSRR=pin"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
