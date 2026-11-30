import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C9454 = 0x9454; C1805A = 0x1805a; C9124 = 0x9124; C90B0 = 0x90b0; C18110 = 0x18110; C13D48 = 0x13d48
G925 = 0x2000C925   # flags byte (read as gx, written as a5&0xff, re-read as gc)
G926 = 0x2000C926   # rotating index, cleared to 0
ARM = 0x1805A       # auipc targets
STOPS = {C9454, C1805A, C9124, C90B0, C18110, C13D48, DONE}


def drive(entry, a0, a1, a2, gx, a5arg):
    mem = {G925: gx & 0xff, G926: random.randrange(1, 256)}
    ev = []
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": a1, "a2": a2, "a5": a5arg}
    pc = entry
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ("ret",), ev, mem
        if pc == C13D48:
            ev.append(("13d48",)); return ("tail13d48",), ev, mem
        if pc == C9454:
            ev.append(("9454", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C1805A:
            ev.append(("1805a", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C9124:
            ev.append(("9124", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C90B0:
            ev.append(("90b0", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C18110:
            ev.append(("18110",)); regs = dict(r, a0=0); pc = r["ra"]


def model(entry, a0, a1, a2, gx, a5arg):
    if entry == 0x1811a:
        a5 = ((~a1 & M) & (gx & 0xff)) | a0
    else:
        a5 = a5arg
    a5 = (a5 | a0) & M
    byte = a5 & 0xff
    ev = []
    if a1 != 0:
        ev.append(("9454", 2))
    elif a0 != 0:
        ev.append(("9454", 300))
    if byte == 0:
        ev.append(("90b0", ARM)); ev.append(("18110",))
    else:
        ev.append(("1805a", 0)); ev.append(("9124", ARM, 1, 0x1F40, 0))
    if a2 != 0:
        ev.append(("13d48",))
        end = ("tail13d48",)
    else:
        end = ("ret",)
    return end, ev, byte


random.seed(0x1811a & 0xffff)
n = 0
for _ in range(20000):
    a0 = random.choice([0, random.randrange(1, 1 << 32)])
    a1 = random.choice([0, random.randrange(1, 1 << 32)])
    a2 = random.choice([0, random.randrange(1, 1 << 32)])
    gx = random.randrange(256)
    a5arg = random.randrange(1 << 32)
    entry = random.choice([0x1811a, 0x18128])
    g_end, g_ev, mem = drive(entry, a0, a1, a2, gx, a5arg)
    e_end, e_ev, e_byte = model(entry, a0, a1, a2, gx, a5arg)
    assert g_end == e_end and g_ev == e_ev, (hex(entry), hex(a0), hex(a1), a2, gx, g_ev, e_ev)
    assert mem.get(G925, 0) == e_byte, (mem.get(G925), e_byte)
    assert mem.get(G926, 0xff) == 0, mem.get(G926)
    n += 1

res = {"cases": n,
       "0x1811A": "a5=(~a1 & [0x2000C925]) | a0; (0x18128 takes a5 as arg)",
       "body": "[0x2000C925]=a5.b; [0x2000C926]=0; 9454(2|300|skip); if a5.b==0 90b0(0x1805A)+18110 else 1805a(0)+9124(0x1805A,1,8000,0); if a2 tailcall 13d48"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
