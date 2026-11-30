import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
BLOCK = 0x2000c29c
LEN = 112
RODATA = 0x1a69c          # "1234"
FILL, COPY, TX = 0xe048, 0xe04c, 0x9c0a
PADDR = {PROV + 72: FILL, PROV + 76: COPY}
STOPS = set(PADDR.values()) | {TX}

# expected preset image of the 112-byte block
EXPECT = [0] * LEN
EXPECT[2] = 0xFF; EXPECT[3] = 0x0F   # sh 0x0FFF
EXPECT[4] = 1                        # sb 1
EXPECT[8] = 0x01; EXPECT[9] = 0x01   # sh 0x0101


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == FILL:
            for j in range(a[2]):
                mem[a[0] + j] = a[1] & 0xff
        elif pc == COPY:
            evs.append(("copy", a[0], tuple(mem.get(a[1] + j, 0) for j in range(a[2]))))
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        elif pc == TX:
            evs.append(("tx", a[0], tuple(mem.get(a[1] + j, 0) for j in range(LEN))))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(1316)
n = 0
for _ in range(20000):
    mem = dict(PADDR)
    # active-record pointer lives at gp+84
    REC = 0x20010000 + 16 * random.randrange(64)
    mem[GP + 84] = REC
    for j, b in enumerate((0x31, 0x32, 0x33, 0x34)):
        mem[RODATA + j] = b
    for i in range(LEN):
        mem[BLOCK + i] = random.randrange(256)
    evs = drive(0x1316a, {"sp": SP, "gp": GP, "ra": DONE}, mem)
    exp = [
        ("copy", REC + 12, (0x31, 0x32, 0x33, 0x34)),
        ("copy", mem_sp_marker := evs[1][1], tuple(EXPECT)),  # buf copy (dst is stack sp, value checked)
        ("tx", 0x8077A00, tuple(EXPECT)),
    ]
    assert evs == exp, (evs, exp[:1])
    # the record pointed by gp+84 received the tag at +12
    assert [mem[REC + 12 + k] for k in range(4)] == [0x31, 0x32, 0x33, 0x34]
    n += 1
res = {"cases": n, "target": "0x8077A00", "len": LEN, "tag": "1234@rec+12"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
