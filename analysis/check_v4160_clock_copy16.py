"""First task-ID reload: conditional V1.31 copy and callback frames, not hardware.
Usage: python analysis/check_v4160_clock_copy16.py <decoded APP> <V1.31 carrier>
Uses the repository's bounded RV32 interpreter; MMIO is a synthetic word.
"""
from hashlib import sha256
from pathlib import Path
import sys


def need(ok, what):
    if not ok:
        raise ValueError(what)


a, b = (Path(p).read_bytes() for p in sys.argv[1:])
need(sha256(a).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'APP')
need(sha256(b).hexdigest() == '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22', 'reference')
path = Path(__file__).resolve().parents[1] / 'experiments/tsl9-copy-instruction-interpreter/interpreter.py'
source = path.read_bytes().replace(b'\r\n', b'\n')
need(sha256(source).hexdigest() == '6aeebdcecd62241b29bc644cf442f3346131464a76b4a36a693f568d38816b1b', 'interpreter source')
m = {}; exec(compile(source, str(path), 'exec'), m)
code = b[0x5a2:0x5a2+58]
need(code == m['BODY'] and int.from_bytes(b[0x4c:0x50], 'little') == m['BASE'], 'mapped copy candidate')
# Conditional main entry SP, balanced prior calls. APP frame sizes: 32,16,32.
need([a[p-0x8000:p-0x8000+2].hex() for p in (0x8e88,0x19b16,0x19b56)] == ['0111','4111','0111'], 'APP frames')
src = 0x20010000-32-16-32; dst = 0x20003234; task = 0x20004184; base = m['RAM']
config = bytes.fromhex('c6910100ffffffff803ee80300000000')
for ident in range(256):
    ram = bytearray(0x20010000-base); ram[src-base:src-base+16] = config; ram[task-base] = ident
    vm = m['Machine'](ram,dst,src,16,code=code); vm.r[2] = src-32; vm.r[8] = 0x200031ec
    vm.r[9] = 0x40000; initial = vm.mmio; mm = m['MMIO']; vm.run(budget=160)
    events = [('read32',mm,initial),('write32',mm,0),('fence.i',)]
    for i,v in enumerate(config): events.extend([('read8',src+i,v),('write8',dst+i,v)])
    events.append(('write32',mm,initial)); ram[dst-base:dst-base+16] = config
    need(mm == 0x4002420c and vm.effects == events and vm.data == ram, 'ordered copy footprint')
    need((vm.r[2],vm.r[8],vm.r[9],vm.mmio,vm.pc) == (src-32,0x200031ec,0x40000,initial,m['RETURN_LINK']), 'normal return state')
# Decode each C.SWSP offset in the three nested prologues. The config callback
# and registration subroutine are siblings, not simultaneous calibration frames.
frames = [(0x43f46,32,[0x43f48,0x43f54,0x43f5e]),(0x43b0a,16,[0x43b10]),
          (0x43d62,32,[0x43d64,0x43d6e,0x43d70,0x43d72,0x43d74,0x43d76,0x43d78])]
sp = src; words = []
for pc,size,sites in frames:
    h = int.from_bytes(b[pc-0x40000:pc-0x40000+2],'little'); need(h == {32:0x1101,16:0x1141}[size], 'frame')
    sp -= size
    for pc in sites:
        h = int.from_bytes(b[pc-0x40000:pc-0x40000+2],'little'); need(h & 0xe003 == 0xc002,'SWSP')
        off = ((h>>9)&15)*4 + ((h>>7)&3)*64; need(off+4<=size,'frame offset'); words.append(sp+off)
need(len(set(words))==11 and min(words)==0x2000ff64 and max(words)==0x2000ffac, 'save range')
need(all(not p<=task<p+4 for p in words), 'task byte in save range')
print('PASS: 256 IDs retained; 16 ordered byte copies; MMIO clear/restore; 11 separated stack saves')
