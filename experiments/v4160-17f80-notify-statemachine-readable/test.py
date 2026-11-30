import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C9124 = 0x9124; C17C4E = 0x17c4e
SELF = 0x17F80
# globals (base = pc + 0x1FFF5000)
A_932 = 0x2000C932   # g1 guard byte
A_944 = 0x2000C944   # g2 guard byte
A_920 = 0x2000C920   # scratch word (= status copy)
A_92C = 0x2000C92C   # status word
A_927 = 0x2000C927   # counter byte
A_928 = 0x2000C928   # code byte
STOPS = {C9124, C17C4E, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def setup(S):
    mem = {}
    wr(mem, A_92C, S['c92c'])
    wr(mem, A_920, S['c920'])
    mem[A_932] = S['c932'] & 0xff
    mem[A_944] = S['c944'] & 0xff
    mem[A_927] = S['c927'] & 0xff
    mem[A_928] = S['c928'] & 0xff
    return mem


def drive(S):
    mem = setup(S)
    ev = []
    pc, regs = 0x17f80, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=2000)
        if pc == DONE:
            fin = {'c92c': rw(mem, A_92C), 'c920': rw(mem, A_920),
                   'c927': mem.get(A_927, 0) & 0xff, 'c928': mem.get(A_928, 0) & 0xff}
            return ev, fin
        if pc == C9124:
            ev.append(("9124", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C17C4E:
            ev.append(("17c4e",)); regs = dict(r, a0=0); pc = r["ra"]


def model(S, ev):
    g1 = S['c932'] & 0xff; g2 = S['c944'] & 0xff
    if g1 != 0 or g2 != 0:
        ev.append(("9124", SELF, 0, 100, 0))   # tail reschedule, no cnt++
        return
    S['c920'] = S['c92c']                       # copy status word to scratch
    ev.append(("17c4e",))
    s12 = S['c92c']
    g4 = S['c927'] & 0xff
    g5 = S['c928'] & 0xff
    if s12 != 0:
        if g5 <= g4:
            S['c928'] = 3
            S['c927'] = 0
            S['c92c'] = 0
            model(S, ev)                        # recursive (jal); returns and continues
        else:
            ev.append(("9124", SELF, 0, 100, 0))
    else:
        if g4 < g5:
            ev.append(("9124", SELF, 0, 20, 0))
    S['c927'] = (S['c927'] + 1) & 0xff          # cnt++


random.seed(0x17f80 & 0xffff)
n = 0
for _ in range(20000):
    S = {'c92c': random.randrange(1 << 32),
         'c920': random.randrange(1 << 32),
         'c932': random.choice([0, 0, random.randrange(1, 256)]),
         'c944': random.choice([0, 0, random.randrange(1, 256)]),
         'c927': random.randrange(256),
         'c928': random.randrange(256)}
    Scopy = dict(S)
    got_ev, got_fin = drive(S)
    exp_ev = []
    model(Scopy, exp_ev)
    assert got_ev == exp_ev, (S, got_ev, exp_ev)
    # final state (only meaningful when the body ran; guard path leaves state unchanged anyway)
    for k in ('c92c', 'c920', 'c927', 'c928'):
        assert got_fin[k] == (Scopy[k] & (M if k in ('c92c', 'c920') else 0xff)), (k, got_fin[k], Scopy[k])
    n += 1

res = {"cases": n,
       "guard": "if [0x2000C932]||[0x2000C944]: reschedule self (9124,0,100,0)",
       "body": "[0x2000C920]=[0x2000C92C]; 0x17C4E(); branch on status word & counters; cnt[0x2000C927]++",
       "recurse": "status!=0 && code<=cnt -> reset(code=3,cnt=0,status=0) + recurse"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
