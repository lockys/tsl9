import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
B6F4 = 0xb6f4; CD58 = 0xcd58
MODE = GP + 357; BED3 = 0x2000BED3; BED4 = 0x2000BED4


def model(code, flag, mode):
    if ((code - 1) & 0xff) > 1:
        return ("ret", None, None)
    in_set = (mode <= 10) and ((1630 >> mode) & 1)
    if not in_set:
        pick = (1 if code == 1 else 0) if flag else (1 if code == 2 else 0)
        return ("b6f4", 6 + pick, None)
    if flag:
        return ("cd58", 6 if code == 2 else 2, 4)
    return ("cd58", 4 if code == 2 else 8, 4)


def run_a476(code, flag, mode):
    mem = {MODE & M: mode}
    pc, r, _ = run(0xa476, {"sp": SP, "gp": GP, "ra": DONE, "a0": code, "a1": flag},
                   mem, stops={DONE, B6F4, CD58}, limit=600)
    return pc, (r.get("a0", 0) & M), (r.get("a1", 0) & M)


def check(kind, ea0, ea1, pc, a0, a1):
    if kind == "ret":
        assert pc == DONE, pc
    elif kind == "b6f4":
        assert pc == B6F4 and a0 == ea0, (pc, a0, ea0)
    else:
        assert pc == CD58 and a0 == ea0 and a1 == ea1, (pc, a0, a1, ea0, ea1)


random.seed(0xa476)
n = 0

# 0xA476 exhaustive over code x flag x mode
for code in range(256):
    for flag in (0, 1):
        for mode in range(256):
            pc, a0, a1 = run_a476(code, flag, mode)
            kind, ea0, ea1 = model(code, flag, mode)
            check(kind, ea0, ea1, pc, a0, a1)
            n += 1

# 0xA4CC: wrapper, flag=0, code from [BED3]
for _ in range(4000):
    code = random.randrange(256); mode = random.randrange(256)
    mem = {MODE & M: mode, BED3 & M: code}
    pc, r, _ = run(0xa4cc, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem,
                   stops={DONE, B6F4, CD58}, limit=600)
    kind, ea0, ea1 = model(code, 0, mode)
    check(kind, ea0, ea1, pc, r.get("a0", 0) & M, r.get("a1", 0) & M)
    n += 1

# 0xA4D8: wrapper, flag=1, code from [BED3], sets [BED4]=1
for _ in range(4000):
    code = random.randrange(256); mode = random.randrange(256)
    mem = {MODE & M: mode, BED3 & M: code, BED4 & M: random.randrange(256)}
    pc, r, _ = run(0xa4d8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem,
                   stops={DONE, B6F4, CD58}, limit=600)
    assert mem.get(BED4 & M) == 1
    kind, ea0, ea1 = model(code, 1, mode)
    check(kind, ea0, ea1, pc, r.get("a0", 0) & M, r.get("a1", 0) & M)
    n += 1

res = {"cases": n,
       "0xA476": "code in {1,2} else ret; mode=[gp+357]; in_set=(mode<=10 && (1630>>mode)&1); "
                 "!in_set -> tail B6F4(6+(flag?code==1:code==2)); "
                 "in_set&&flag -> CD58(code==2?6:2,4); in_set&&!flag -> CD58(code==2?4:8,4)",
       "0xA4CC": "tail A476([0x2000BED3], 0)",
       "0xA4D8": "[0x2000BED4]=1; tail A476([0x2000BED3], 1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
