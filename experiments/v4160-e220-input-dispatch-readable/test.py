"""0xE220 dispatcher: original instructions (rv.py, real ROM jump tables) vs an independent table-driven model.
Also cross-checks the `case N: e->event(M)` pairs written in input_dispatch.c against the model tables."""
import random, json, pathlib, sys, re
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
ROM = {a: IMG[a - 0x8000] for a in range(0x1a13c, 0x1a430)}
EV, TMR = 0x167a6, 0x9124
NARGS = {0x8202: 0, 0xb664: 0, 0xb6a8: 0, 0x180f0: 1, EV: 1, TMR: 4, 0x101de: 1, 0xcd44: 0, 0xa9e8: 0, 0xccc2: 0, 0xc364: 0,
         0xac78: 1, 0xccf6: 0, 0xd052: 0, 0x18430: 1, 0xadb8: 1, 0xa6aa: 0, 0xaaa0: 0, 0xbd00: 1, 0xda36: 1, 0xd668: 1,
         0x171de: 0, 0xd662: 0, 0x10402: 0, 0xabfc: 0, 0xd05c: 3, 0xab02: 1, 0xcc60: 0, 0x8440: 0, 0x17344: 2,
         0x1316a: 0, 0x12e86: 0, 0x12f18: 0, 0x94ee: 3, 0x9334: 0, 0x9ef0: 0, 0x96a2: 1, 0x9fc8: 0, 0x155d0: 1}
GETTERS = [0x8202, 0xb664, 0xb6a8, 0xcd44, 0xa9e8, 0xd052, 0xd662, 0x10402, 0xabfc, 0x8440]

P0_A = {43: 8, 44: 4, 45: 0x800, 46: 0x400, 47: 0x8000, 48: 0x4000, 49: 0x40, 50: 0x80}
P0_B_EV = {19: 50, 20: 51, 21: 52, 22: 53, 23: 54, 24: 55, 25: 56, 26: 57}
P0_B_101DE = {1: 2, 3: 3, 8: 1, 68: 1, 56: 0}
P0_B_180F0 = {35: 2, 36: 1, 37: 0x200, 38: 0x100, 39: 0x2000, 40: 0x1000, 41: 0x10, 42: 0x20}
P0_GUARD = {9: 4, 10: 19, 11: 5, 12: 18}
P2_1 = {14: 26, 15: 21, 51: 180, 52: 184, 53: 188, 54: 192, 56: 60}
P2_2 = {5: 2, 8: 77, 14: 27, 15: 22, 19: 38, 21: 39, 23: 58, 25: 59, 27: 30, 28: 31, 29: 32, 30: 33, 31: 200, 32: 201,
        33: 202, 34: 203, 51: 181, 52: 185, 53: 189, 54: 193, 56: 61, 68: 71, 71: 9, 72: 8, 73: 7, 74: 6}
P2_3 = {8: 78, 14: 28, 15: 23, 19: 66, 21: 67, 23: 68, 25: 69, 56: 62, 68: 72}
P3_1 = {14: 29, 15: 24, 51: 182, 52: 186, 53: 190, 54: 194, 55: 20, 56: 63, 68: 73, 71: 10, 72: 12, 73: 14, 74: 16}
P3_2 = {14: 79, 15: 25, 27: 34, 28: 35, 29: 36, 30: 37, 31: 204, 32: 205, 33: 206, 34: 207, 51: 183, 52: 187, 53: 191,
        54: 195, 56: 65, 68: 75, 71: 11, 72: 13, 73: 15, 74: 17}

# --- C text cross-check: pure "case N: e->event(M); break;" lines per function -------------------------------------
src = (here / "input_dispatch.c").read_text()


def c_events(fn):
    body = src[src.index("static void " + fn + "("):]
    body = body[:body.index("\n}\n")]
    return {int(k): int(v) for k, v in re.findall(r"case (\d+):\s+e->event\((\d+)\); break;", body)}


def c_calls(fn, addr):
    body = src[src.index("static void " + fn + "("):]
    body = body[:body.index("\n}\n")]
    out = {}
    for ks, v in re.findall(r"((?:case \d+: )+)\s*CALL1\(" + addr + r", (\w+)\); break;", body):
        for k in re.findall(r"\d+", ks):
            out[int(k)] = int(v, 0)
    return out


assert c_events("p2_count1") == P2_1 and c_events("p2_count3") == P2_3
assert c_events("p2_count2") == P2_2 and c_events("p3_count1") == P3_1 and c_events("p3_count2") == P3_2
assert c_events("p0_alt_b") == P0_B_EV and c_events("p0_alt_a") == {71: 40, 72: 41}
assert c_calls("p0_alt_a", "0x180F0") == P0_A and c_calls("p0_alt_b", "0x180F0") == P0_B_180F0
assert c_calls("p0_alt_b", "0x101DE") == P0_B_101DE


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem, ans):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *NARGS}, limit=3000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        evs.append((pc, *a[:NARGS[pc]]))
        regs = dict(r, a0=ans.get(pc, 0xa5a5))
        pc = r["ra"]


def model(st, c, ans, key, n, ph):
    """st: dict of GP+262/263/267/268/269/270 bytes; c: cfg bytes; returns expected call list."""
    ex = []

    def call(a, *args):
        ex.append((a, *args))
        return ans.get(a, 0xa5a5)

    def ev(x):
        ex.append((EV, x))

    if ph == 0:
        st[262] = call(0x8202) & 255
        if call(0xb664):
            st[269] = 1
            if n == 1:
                if key in P0_A: call(0x180f0, P0_A[key])
                elif key == 55: ev(42); call(TMR, 0xfe08, 0, 500, 0)
                elif key == 71: ev(40)
                elif key == 72: ev(41)
        if call(0xb6a8):
            st[270] = 1
            if key in P0_B_EV: ev(P0_B_EV[key])
            elif key in P0_B_101DE: call(0x101de, P0_B_101DE[key])
            elif key in P0_B_180F0: call(0x180f0, P0_B_180F0[key])
        else:
            if key in (8, 68):
                v = 1
                if not call(0xcd44): v = int(call(0xa9e8) != 0)
                st[268] = v
                call(0xccc2)
            elif key in P0_GUARD:
                if not st[262] and not call(0xb664): ev(P0_GUARD[key])
            elif key == 56: call(0xc364)
            elif key == 61:
                if n in (1, 2): call(0xac78, 2)
            elif key == 69: call(0xccf6)
        if key in (60, 61, 63, 64, 65): st[267] = call(0xd052) & 255
        elif 35 <= key <= 50: call(0x18430, 3)
        elif key == 76: ev(90)
        if key in (13, 58, 59, 63, 76):
            call(0xadb8, 0); call(0xa6aa); call(0xaaa0)
        if key == 64:
            st[263] = 1
            call(0xbd00, 1); call(0xda36, 1); ev(111)
        elif key in (63, 65, 66):
            if st[263]:
                st[263] = 0
                call(0xbd00, 0)
            call(0xda36, 0)
            ev({63: 110, 65: 112, 66: 113}[key])
        elif key == 77: ev(91)
        elif key == 78: ev(100)
        elif key == 79: ev(98 + int(st[262] != 0)); ev(101)
        if c[0] & 16:
            if key == 63:
                call(0xd668, 1)
                return ex
            if key in (64, 65, 66): call(0xd668, 0)
        if 1 <= key <= 16 or key in (60, 61, 68, 69): call(0x171de)
    elif ph == 1:
        call(0x155d0, 255)
    elif ph == 2:
        if not st[354]:
            if key in (60, 61) and n in (1, 2) and call(0xd052) == 4 and st[267] == 4 and not call(0xd662):
                if ((st[357] - 1) & 255) > 1 or call(0x10402):
                    call(0xadb8, 1)
                    if (c[7] & 8) and call(0xabfc): call(0xd05c, 3, 1, 0)
        elif (c[7] & 8) and key == 13 and n == 1 and call(0xabfc) and not st[262]:
            call(0xab02, 0)
        if not call(0xb6a8) and not st[270]:
            if n == 1:
                if key == 8:
                    call(0xccc2)
                    if (c[6] & 64) and not st[268]: call(0xcc60)
                    ev(76)
                elif key == 68:
                    if (c[6] & 64) and not st[268]: call(0xcc60)
                    ev(70)
                elif key in P2_1: ev(P2_1[key])
            elif n == 2:
                if key == 13: ev(3); call(0xac78, 1)
                elif key == 87: call(0x17344, (call(0x8440) ^ 1) & 255, 1)
                elif key in P2_2: ev(P2_2[key])
            elif n == 3 and key in P2_3: ev(P2_3[key])
        st[269] = st[270] = 0
    elif ph == 3:
        if not call(0xb664) and not st[269]:
            if n == 1:
                if key == 8: call(0xccf6)
                elif key in P3_1: ev(P3_1[key])
            elif n == 2:
                if key in P3_2: ev(P3_2[key])
            elif key == 2:
                if n == 4: call(0x1316a); call(0x12e86); call(0x12f18); call(0x94ee, 0x954e, 0x99e8, 100)
                elif n == 6: call(0x94ee, 0x95bc, 0x99e8, 1000)
                elif n == 10: call(0x9334); call(0x9ef0); call(0x96a2, 0)
        st[269] = st[270] = 0
        if key in (60, 61): call(0x171de); call(0x9fc8)
    elif ph == 4:
        call(0x155d0, 255)
        if key == 56: call(0xc364); ev(64)
        elif key == 68: call(0xccc2); ev(74)
        elif key == 55: call(TMR, 0xfe08, 0, 200, 0)
    return ex


random.seed(57)
OFFS = (262, 263, 267, 268, 269, 270, 354, 357)
n_cases = 0
seen = set()
codes = set()
for it in range(150000):
    mem = dict(ROM)
    for j in range(4):
        mem[GP + 84 + j] = (CFG >> (8 * j)) & 255
    c = [random.choice([0, 0xff, 0x10, 0x08, 0x40, random.randrange(256)]) for _ in range(8)]
    for i, b in enumerate(c):
        mem[CFG + i] = b
    for o in OFFS:
        mem[GP + o] = random.choice([0, 0, 1])
    mem[GP + 267] = random.choice([4, 4, 0, 1])
    mem[GP + 357] = random.choice([0, 1, 2, 3, 7])
    ph = random.choice([0, 0, 0, 1, 2, 2, 2, 3, 3, 4, 5, 6, 0xffffffff])
    key = random.randrange(0, 96) if it % 8 else random.randrange(256)
    n = random.choice([1, 1, 1, 2, 2, 3, 4, 6, 10, 0, 5, 11, random.randrange(256)])
    ans = {a: random.choice([0, 0, 1]) for a in GETTERS}
    ans[0xd052] = random.choice([4, 4, 2])
    ans[0x8202] = random.choice([0, 0, 1, 0x101])
    st = {o: mem[GP + o] for o in OFFS}
    exp = model(st, c, ans, key, n, ph)
    evs = drive(0xe220, {"a0": key, "a1": n, "a2": ph, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, ans)
    assert evs == exp, (ph, key, n, [tuple(map(hex, e)) for e in evs], [tuple(map(hex, e)) for e in exp])
    assert {o: g(mem, GP + o) for o in OFFS} == st, (ph, key, n)
    seen.add((ph, key, n) if n in (1, 2, 3) else (ph, key))
    codes.update(e[1] for e in evs if e[0] == EV)
    n_cases += 1
res = {"cases": n_cases, "distinct_phase_id_count": len(seen), "event_codes_seen": len(codes)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
