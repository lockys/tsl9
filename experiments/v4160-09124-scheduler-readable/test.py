import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P104, P80, P556 = PROV + 104, PROV + 80, PROV + 556
P104FN, P80FN, P556FN = 0x50104, 0x50080, 0x50556
TABLE = 0x2000BE08
GP166 = GP + 166
PADDR = {P104: P104FN, P80: P80FN, P556: P556FN}
STOPS = {P104FN, P80FN, P556FN, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(cb, a1, delay, ctx, entries, gp166):
    mem = dict(PADDR)
    mem[GP166] = gp166 & 0xff
    for i, (ecb, ectx) in enumerate(entries):
        wr(mem, TABLE + i * 12 + 4, ecb)
        wr(mem, TABLE + i * 12 + 8, ectx)
    ev = []
    pc, regs = 0x9124, {"sp": SP, "gp": GP, "ra": DONE, "a0": cb, "a1": a1, "a2": delay, "a3": ctx}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=600)
        if pc == DONE:
            return ("ret",), ev, mem
        if pc == P104FN:
            ev.append(("p104", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P80FN:
            ev.append(("p80", r["a0"], r["a1"])); return ("tailp80",), ev, mem
        elif pc == P556FN:
            ev.append(("p556", r["a0"], r["a1"], r["a2"])); return ("tailp556",), ev, mem


random.seed(0x9124 & 0xffff)
n = 0
# Path A: delay==0, there is a free slot (cb==0)
for _ in range(10000):
    free = random.randrange(15)
    entries = []
    for i in range(15):
        if i < free:
            entries.append((random.randrange(1, 1 << 32), random.randrange(1 << 32)))  # occupied
        elif i == free:
            entries.append((0, random.randrange(1 << 32)))  # free (cb==0)
        else:
            entries.append((random.randrange(1 << 32), random.randrange(1 << 32)))
    cb = random.randrange(1, 1 << 32); a1 = random.randrange(1 << 32); ctx = random.randrange(1 << 32)
    end, ev, mem = drive(cb, a1, 0, ctx, entries, random.randrange(256))
    gp166 = mem.get(GP166, 0)
    assert end == ("tailp80",) and ev == [("p80", gp166, (1 << free) & 0xFFFF)], (free, ev)
    assert rw(mem, TABLE + free * 12 + 4) == cb and rw(mem, TABLE + free * 12 + 8) == ctx
    assert mem.get(TABLE + free * 12 + 0, 0xff) == 0
    n += 1

# Path B: delay != 0, entry MATCH has cb==cb, a1 != 0
for _ in range(10000):
    match = random.randrange(15)
    cb = random.randrange(1, 1 << 32)
    entries = []
    for i in range(15):
        if i == match:
            entries.append((cb, random.choice([0, random.randrange(1, 1 << 32)])))
        else:
            c = random.randrange(1, 1 << 32)
            while c == cb:
                c = random.randrange(1, 1 << 32)
            entries.append((c, random.randrange(1 << 32)))
    a1 = random.randrange(1, 1 << 32); delay = random.randrange(1, 1 << 20); ctx = random.randrange(1 << 32)
    gp166 = random.randrange(256)
    end, ev, mem = drive(cb, a1, delay, ctx, entries, gp166)
    old_ctx = entries[match][1]
    exp = []
    if old_ctx != 0:
        exp.append(("p104", old_ctx))
    delay_hw = (delay * 1000) // 625
    exp.append(("p556", gp166, (1 << match) & 0xFFFF, delay_hw & M))
    assert end == ("tailp556",) and ev == exp, (match, old_ctx, delay, ev, exp)
    assert rw(mem, TABLE + match * 12 + 8) == ctx
    assert mem.get(TABLE + match * 12 + 0, 0xff) == (a1 & 0xff)
    n += 1

res = {"cases": n,
       "pathA": "delay==0 & free slot i: entry[i]={cb,ctx,flag0}; tail provider+80(gp166, 1<<i)",
       "pathB": "delay!=0 & match j (a1!=0): free old ctx; entry[j].flag=a1,.ctx=ctx; tail provider+556(gp166, 1<<j, delay*1000/625)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
