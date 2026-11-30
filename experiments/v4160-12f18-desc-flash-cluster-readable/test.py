import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P72 = PROV + 72; P76 = PROV + 76; P72FN = 0x50072; P76FN = 0x50076
C12EE6 = 0x12ee6; C9C0A = 0x9c0a
B30C = 0x2000C30C; B594 = 0x2000C594
PADDR = {P72: P72FN, P76: P76FN}
STOPS = {P72FN, P76FN, C12EE6, C9C0A, DONE}


def run_fn(entry, stops):
    mem = dict(PADDR)
    ev = []
    pc, regs = entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a5": PROV}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=stops, limit=200)
        if pc == DONE:
            ev.append(("ret",)); return ev, mem
        if pc == P72FN:
            dst, val, ln = r["a0"], r["a1"], r["a2"]
            ev.append(("p72", dst, val, ln))
            for i in range(ln):
                mem[(dst + i) & M] = val & 0xff
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == P76FN:
            ev.append(("p76", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == C12EE6:
            ev.append(("12ee6",)); return ev, mem
        elif pc == C9C0A:
            ev.append(("9c0a", r["a0"], r["a1"])); return ev, mem


# 0x12F18
ev, mem = run_fn(0x12f18, STOPS)
assert ev == [("p72", B30C, 0, 256), ("12ee6",)], ev
assert mem.get(B30C + 255, 0) == 90, mem.get(B30C + 255)

# 0x12EE6
ev2, _ = run_fn(0x12ee6, {P76FN, C9C0A, DONE})
dst = SP - 272
assert ev2 == [("p76", dst, B30C, 256), ("9c0a", 0x8077800, dst)], ev2

# 0x12F48
ev3, _ = run_fn(0x12f48, {P76FN, C9C0A, DONE})
dst3 = SP - 272
assert ev3 == [("p76", dst3, B594, 256), ("9c0a", 0x8077700, dst3)], ev3

res = {"0x12F18": "provider+72(0x2000C30C,0,256); [+255]=90; tail 0x12EE6",
       "0x12EE6": "provider+76(buf, 0x2000C30C, 256); 0x9C0A(0x8077800, buf)",
       "0x12F48": "provider+76(buf, 0x2000C594, 256); 0x9C0A(0x8077700, buf)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
