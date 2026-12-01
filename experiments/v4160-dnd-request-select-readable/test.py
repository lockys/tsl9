import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
LATCH = 0xb6ea
RET1 = 0xa2e4; RET2 = 0xa2e8
GP180 = GP + 180; GP174 = GP + 174; GP178 = GP + 178
SENT = 0xABCD


def drive(branch, blocked, value):
    # enter at 0xA26E (the complete request selector); fields come from memory
    mem = {GP180 & M: branch, GP174 & M: blocked, GP178 & M: value}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": SENT}
    pc, r, _ = run(0xa26e, regs, mem, stops={LATCH, RET1, RET2, DONE}, limit=600)
    return pc, (r.get("a0", 0) & M)


def model(branch, blocked, value):
    if branch == 0:
        if blocked:
            return ('noreq', None)
        return ('req', 3 if value else 1)
    if branch == 3:
        return ('req', 10 if value else 12)
    return ('req', 11 if value else 9)


random.seed(0xa26e)
n = 0
for _ in range(40000):
    branch = random.choice([0, 0, 1, 2, 3, random.randrange(256)])
    blocked = random.choice([0, 0, random.randrange(1, 256)])
    value = random.randrange(256)
    pc, a0 = drive(branch, blocked, value)
    kind, req = model(branch, blocked, value)
    if kind == 'noreq':
        # base class blocked: falls to the ret epilogue without latching; a0 keeps sentinel
        assert pc in (RET1, RET2) and a0 == SENT, (branch, blocked, value, hex(pc), a0)
    else:
        assert pc == LATCH and a0 == req, (branch, blocked, value, hex(pc), a0, req)
    n += 1

res = {"cases": n,
       "scope": "complete DND pending-request selector 0xA26E..0xA2E2 (inside 0xA204 handler)",
       "fields": "branch=[gp+180], blocked=[gp+174], value=[gp+178]",
       "mapping": "branch==0: blocked->no request; else value?3:1 . branch==3: value?10:12 . "
                  "else: value?11:9 . request tail-> latch 0xB6EA",
       "note": "TSL9-internal DND codes; NOT a decoded Tesla CAN signal (no TSL9 CAN spec; "
               "opendbc/flipper-tesla-fsd is a different device)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
