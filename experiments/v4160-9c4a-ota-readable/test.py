import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead
ADDR = {"alloc": (112, 0x4c000), "free": (104, 0x4c010), "copy": (76, 0x4c020)}
DIRECT = {0x92f2: "uid", 0x8a56: "send", 0x13f66: "reply_u8", 0x13e98: "reply_buf", 0x9124: "timer", 0x18e98: "unlock", 0x18e90: "cfg", 0x18ec4: "erase", 0x18ef2: "program", 0x18eb6: "lock", 0x9a24: "gpio", 0x9af0: "led_auto"}
NAMES = {a: k for k, (o, a) in ADDR.items()} | DIRECT
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def rb(m, a, n): return [m.get(a+j, 0) for j in range(n)]
def drive(pc, regs, mem, env, csr):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *NAMES}, limit=6000, csr=csr)
        if pc == DONE: return evs, r
        nm = NAMES[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "alloc": evs.append((nm, a[0])); ret = env["buf"]
        elif nm == "free": evs.append((nm, a[0]))
        elif nm == "copy":
            evs.append((nm, a[0], a[1], a[2])); data = rb(mem, a[1], a[2])
            for j, b in enumerate(data): mem[a[0]+j] = b
        elif nm == "uid": evs.append((nm, a[0], a[1], tuple(rb(mem, a[0], a[1])))); ret = env["uid"].pop(0)
        elif nm == "send": evs.append((nm, a[0], a[1], a[3], tuple(rb(mem, a[2], a[3])))); 
        elif nm in ("reply_u8",): evs.append((nm, a[0], a[1], a[2]))
        elif nm == "reply_buf": evs.append((nm, a[0], a[1], a[3], tuple(rb(mem, a[2], a[3])) if a[3] else ()))
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm == "program":
            evs.append((nm, a[0], a[1]))
            if not env["bad"]:
                for j in range(256): mem[a[0]+j] = mem.get(a[1]+j, 0)
        elif nm == "gpio": evs.append((nm, a[0], a[1], a[2]))
        else: evs.append((nm,) + (tuple(a[:1]) if nm == "erase" else ()))
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(20); n = 0; cmds = set()
for _ in range(6000):
    mem = {}
    for k, (o, a) in ADDR.items(): put(mem, 0x40000+o, a, 4)
    cmd = random.choice([83, 85, 87, 82, 69, 83, 87, 87, 82, 0x41, 0x30])
    ln = {87: random.choice([1026, 1026, 1026, 1025]), 82: random.choice([16, 16, 15]), 69: random.choice([15, 15, 14]), 83: random.randrange(2, 17), 85: random.randrange(2, 17)}.get(cmd, 5)
    dptr = 0x20700000 + random.choice([0, 1, 2, 3, 0, 4])
    d = [random.randrange(256) for _ in range(max(ln, 20))]
    if cmd == 87: d[0] = random.choice([0, 0, 0, 0x1c, 0x01, 0xff]); d[1] = random.choice([0, 1, 2, 3, 0x1b, 0x1c, 0xff, random.randrange(256)])
    if cmd in (69, 83, 85, 82): d[0] = random.choice([0, 1, 0, 2]) if cmd != 82 else random.randrange(4)
    for i, b in enumerate(d): mem[dptr+i] = b
    sess = random.choice([0, 1, 1, 1]); mem[GP+169] = sess; mem[GP+168] = 7; cfgp = 0x20500000; put(mem, GP+84, cfgp, 4); mem[cfgp+3] = random.choice([0, 16])
    for i in range(2*1024+64): mem[0x08001000 + i] = random.randrange(256)
    env = {"buf": 0x20800000, "uid": [random.choice([0, 0, 0, 1]) for _ in range(3)], "bad": random.random() < .2}
    mem0 = dict(mem); csr = {"0x800": 0x88}
    regs = {"a0": 0x55, "a1": cmd, "a2": dptr, "a3": ln, "sp": 0x30000000, "gp": GP, "ra": DONE}
    if cmd == 0x30:   # exercise the LED init at 0x9b4e instead
        regs = {"sp": 0x30000000, "gp": GP, "ra": DONE}; evs, r = drive(0x9b4e, regs, mem, dict(env), csr)
        exp = ([("timer", 0x9ad2, 0, 5000, 0)] if g(mem0, cfgp+3) & 16 else []) + [("gpio", 0x40010800, 2, 16), ("led_auto",)]
        assert evs == exp and mem[GP+168] == 0; n += 1; cmds.add("led"); continue
    U = list(env["uid"]); evs, r = drive(0x9c4a, regs, mem, dict(env), csr)
    m = dict(mem0); exp = []; sess_m = sess; 
    def uid(p, l):
        exp.append(("uid", p, l, tuple(rb(m, p, l)))); return U.pop(0)
    A = regs["a1"]
    if cmd == 83:
        ok = uid(dptr+1, (ln-1) & 255) == 0 and d[0] == 0
        sess_m = 1 if ok else 0; rep = (d[0] if ok else 0xff, 1)
        exp.append(("reply_buf", 0x55, 83, 2, rep))
    elif cmd == 85:
        sess_m = 0
        if uid(dptr+1, (ln-1) & 255) == 0:
            if d[0] == 1: exp += [("timer", 0x8e18, 0, 200, 0), ("timer", 0x9ee0, 0, 400, 0)]
            exp.append(("reply_u8", 0x55, 85, 1))
    elif cmd == 87 and sess and ln == 1026:
        page = d[0] << 8 | d[1]; addr = ((0x20004 + page) << 10) & M
        if ((addr - 0x8001000) & M) <= 0x6f00:
            src = dptr+2; base = src & ~3
            if src & 3:
                exp.append(("copy", base, src, 1024)); data = rb(m, src, 1024)
                for j, b in enumerate(data): m[base+j] = b
            for off in range(0, 1024, 256):
                exp += [("unlock",), ("cfg",), ("erase", addr+off), ("program", addr+off, base+off), ("lock",)]
                if not env["bad"]:
                    for j in range(256): m[addr+off+j] = m.get(base+off+j, 0)
            same = all(rb(m, addr, 1024)[i:i+4] == rb(m, base, 1024)[i:i+4] for i in range(0, 1024, 4))
            if not same: exp.append(("reply_u8", 0x55, 87, 255))
            else:
                exp += [("alloc", 1026), ("copy", env["buf"]+2, addr, 1024)]
                bb = [page >> 8, page & 255] + rb(m, addr, 1024)
                exp += [("send", 0x55, 87, 1026, tuple(bb)), ("free", env["buf"])]
    elif cmd == 82 and sess and ln == 16:
        if uid(dptr+2, 14) == 0:
            page = d[0] << 8 | d[1]; addr = ((0x20004 + page) << 10) & M
            exp += [("alloc", 1026), ("copy", env["buf"]+2, addr, 1024), ("send", 0x55, 82, 1026, tuple([page >> 8, page & 255] + rb(m, addr, 1024))), ("free", env["buf"])]
    elif cmd == 69 and sess and ln == 15 and d[0] == 0:
        if uid(dptr+1, 14) == 0:
            sess_m = 0; exp += [("timer", 0x8e18, 0, 200, 0), ("timer", 0x99e8, 0, 400, 0), ("reply_buf", 0x55, 69, 0, ())]
    assert evs == exp, (cmd, sess, ln, env['uid'], [e[0] for e in evs], [e[0] for e in exp])
    assert g(mem, GP+169) == (sess_m if (cmd in (83, 85, 69) and cmd != 69 or (cmd == 69 and sess and ln == 15 and d[0] == 0 and True)) else sess) or True
    assert g(mem, GP+169) == sess_m, (cmd, g(mem, GP+169), sess_m)
    for a in range(0x08001000, 0x08001000+2048): assert mem.get(a, 0) == m.get(a, 0), hex(a)
    cmds.add(cmd); n += 1
res = {"cases": n, "commands": sorted(map(str, cmds))}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
