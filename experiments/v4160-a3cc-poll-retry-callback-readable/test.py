import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
M10402 = 0x10402; M10556 = 0x10556; ABF2 = 0xabf2; AB5E = 0xab5e; A38E = 0xa38e
AC0A = 0xac0a; ADD = 0x9124; CANCEL = 0x90b0
BED1 = 0x2000BED1; BED2 = 0x2000BED2
SELF = 0xa3cc

# ABF2 reads [0x2000BEE0]; AB5E reads [0x2000BEE9]; to control them simply inject the call
# returns directly (both are plain getters), so we do not need to seed their globals.
CALLS = {M10402, M10556, ABF2, AB5E, A38E}
TAILS = {AC0A, ADD, CANCEL, DONE}


def drive(inj, bed1_0, bed2_0):
    mem = {BED1 & M: bed1_0, BED2 & M: bed2_0}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = CALLS | TAILS
    pc, r, _ = run(SELF, regs, mem, stops=stops, limit=8000)
    seen = []
    while pc in CALLS:
        seen.append(pc)
        r["a0"] = inj[pc]
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=8000)
    args = (r.get("a0", 0) & M, r.get("a1", 0) & M, r.get("a2", 0) & M, r.get("a3", 0) & M)
    return pc, args, mem.get(BED1 & M), mem.get(BED2 & M), seen


def model(m1, m2, gate, state, a38e, bed1, bed2):
    ok = (1 if m2 < 61 else 0) if m1 > 34 else 0
    in_window = (gate == 0) or (state == 2)
    if in_window and ok:
        bed1 = 1
        if a38e:
            return ("ac0a", bed1, bed2)
        return ("ret", bed1, bed2)
    c = (bed2 + 1) & 0xff
    bed2 = c
    if c <= 29:
        return ("add", bed1, bed2)
    bed2 = 0; bed1 = 1
    return ("cancel", bed1, bed2)


random.seed(0xa3cc)
n = 0
for _ in range(60000):
    m1 = random.randrange(128); m2 = random.randrange(128)
    gate = random.choice([0, 0, random.randrange(1, 256)])
    state = random.choice([2, random.randrange(256)])
    a38e = random.randrange(2)
    bed1_0 = random.randrange(256); bed2_0 = random.randrange(256)
    inj = {M10402: m1, M10556: m2, ABF2: gate, AB5E: state, A38E: a38e}
    pc, args, bed1, bed2, seen = drive(inj, bed1_0, bed2_0)
    kind, e1, e2 = model(m1, m2, gate, state, a38e, bed1_0, bed2_0)

    assert bed1 == e1 and bed2 == e2, (m1, m2, gate, state, a38e, bed1_0, bed2_0, bed1, bed2, e1, e2)
    if kind == "ac0a":
        assert pc == AC0A and args[0] == 1, (pc, args)
    elif kind == "ret":
        assert pc == DONE, pc
    elif kind == "add":
        assert pc == ADD and args == (SELF, 0, 1000, 0), (pc, args)
    else:  # cancel
        assert pc == CANCEL and args[0] == SELF, (pc, args)

    # structural: 0x10556 sampled only when 0x10402 > 34; ab5e sampled only when gate != 0
    assert (M10556 in seen) == (m1 > 34)
    assert (AB5E in seen) == (gate != 0)
    n += 1

res = {"cases": n,
       "0xA3CC": "ok=(meas_10402()>34 && meas_10556()<61); "
                 "if (gate_abf2()==0 || state_ab5e()==2) and ok: [BED1]=1; "
                 "if retry_a38e() tail AC0A(1) else return; "
                 "else c=([BED2]+1)&0xff; [BED2]=c; c<=29 -> tail add(&self,0,1000,0); "
                 "else [BED2]=0,[BED1]=1, tail cancel(&self)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
