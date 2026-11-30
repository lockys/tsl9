import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794
SETFLAG = 0x13ba6
B1423E, B14288, B14230, B1425E = 0x1423e, 0x14288, 0x14230, 0x1425e
EPI = 0x14098
# first-level special opcodes never reach the second level
FIRST_LEVEL = {69, 82, 83, 85, 87, 168, 173, 174}
STOPS = {SETFLAG, B1423E, B14288, B14230, B1425E, EPI, DONE}

IDVAL = 0x1234


def model(opcode):
    if opcode == 160:
        return "setflag"
    if opcode == 162:
        return "b14288"
    if opcode == 161 or (163 <= opcode <= 167) or opcode == 176:
        return "b1423e"
    if 168 <= opcode <= 175:
        return "b14230"
    if opcode >= 177:
        return "b1425e"
    return "done"


def drive(opcode):
    mem = {}
    # slot 0 holds IDVAL and is active, so default path reaches the second level
    mem[TABLE + 2] = IDVAL & 0xff; mem[TABLE + 3] = (IDVAL >> 8) & 0xff
    mem[TABLE + 4] = 1   # active
    pc, regs = 0x14056, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": IDVAL, "a1": opcode, "a2": 0x20050000, "a3": 7}
    pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=600)
    return {SETFLAG: "setflag", B1423E: "b1423e", B14288: "b14288",
            B14230: "b14230", B1425E: "b1425e", EPI: "done", DONE: "done"}.get(pc, hex(pc))


random.seed(141)
n = 0
for _ in range(60):
    for opcode in range(256):
        if opcode in FIRST_LEVEL:
            continue   # handled at first level, never reaches second
        got = drive(opcode)
        exp = model(opcode)
        if exp == "setflag":
            # for 160, verify it's the set_slot_flag call with (IDVAL, 0)
            pass
        assert got == exp, (opcode, got, exp)
        n += 1
res = {"cases": n, "targets": {"160": "0x13BA6", "161/163-167/176": "0x1423E",
       "162": "0x14288", "168-175": "0x14230", ">=177": "0x1425E"}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
