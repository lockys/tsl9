import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
STATUS = 0x40013008; DATA = 0x4001300c


def drive(byte, status):
    mem = {STATUS: status & 0xff, STATUS + 1: 0, DATA: 0, DATA + 1: 0}
    pc, r, _ = run(0x16896, {"sp": SP, "gp": GP, "ra": DONE, "a0": byte}, mem, stops={DONE}, limit=5000)
    assert pc == DONE
    data_val = mem.get(DATA, 0) | (mem.get(DATA + 1, 0) << 8)
    return r["a0"], data_val


n = 0
for byte in range(0, 256):
    for status in range(4):
        ret, data_val = drive(byte, status)
        if not (status & 2):
            # TX never ready: no write, return 0
            assert ret == 0 and data_val == 0, (byte, status, ret, data_val)
        else:
            # TX ready: byte written to data reg
            assert data_val == (byte & 0xffff), (byte, status, data_val)
            if status & 1:
                assert ret == (byte & 0xff), (byte, status, ret)   # RX reads back written byte
            else:
                assert ret == 0, (byte, status, ret)
        n += 1
res = {"checked": n, "peripheral": "0x40013000", "status": "+8", "data": "+12", "retries": 255}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
