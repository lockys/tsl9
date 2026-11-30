import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000


def crc_update(crc, byte):
    crc = (crc ^ ((byte & 0xff) << 8)) & 0xFFFF
    for _ in range(8):
        if crc & 0x8000:
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF
        else:
            crc = (crc << 1) & 0xFFFF
    return crc


def call(crc, byte):
    pc, r, _ = run(0x9290, {"sp": SP, "gp": GP, "ra": DONE, "a0": crc, "a1": byte},
                   mem={}, stops={DONE}, limit=500)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


random.seed(0x9290)
n = 0
# exhaustive over all 256 byte values for a spread of crc states, plus a full message CRC check
crcs = [0x0000, 0xFFFF, 0x1234, 0xABCD] + [random.randrange(0x10000) for _ in range(60)]
for crc in crcs:
    for byte in range(256):
        got = call(crc, byte)
        exp = crc_update(crc, byte)
        assert got == exp, (hex(crc), byte, hex(got), hex(exp))
        n += 1

# known XMODEM CRC vector: "123456789" with init 0x0000 -> 0x31C3
crc = 0x0000
for ch in b"123456789":
    crc = call(crc, ch)
assert crc == 0x31C3, hex(crc)

res = {"cases": n, "xmodem_123456789": hex(crc),
       "0x9290": "CRC-16/CCITT (XMODEM) per-byte update, poly 0x1021, MSB-first, no reflection"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
