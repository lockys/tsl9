#!/usr/bin/env python3
"""Compare selected BIN instruction bytes with four pinned linked ELFs."""
import hashlib
import json
import struct
from pathlib import Path
import probe

ROOT = probe.ROOT
ELFS = {'original': '5612d0c724514f6d55621637c19525597418248e0473f1be0bfecfc239f74ade',
        'split': '415d0059eea5210f7df540e7dcb11bb430a5d1f68ce21da6d967263679459444'}
ROWS = [(0x1094c, 8, '.out_caller_a'), (0x10be4, 8, '.out_caller_b'),
        (0x10956, 4, '.out_caller_a'), (0x10bbe, 4, '.out_tail'),
        (0x10bf6, 2, '.out_caller_b'), (0x105d4, 2, '.out_neighbor'),
        (0x105ea, 2, '.out_neighbor_branch')]
LAYOUT = {'.out_caller_a': (0x10944, 22), '.out_caller_b': (0x10bde, 26),
          '.out_tail': (0x10bbe, 4), '.out_neighbor': (0x105d0, 6),
          '.out_neighbor_branch': (0x105e8, 4), '.out_neighbor_return': (0x105e4, 4),
          '.out_target': (0x105c4, 12), '.out_trampoline_a': (0x1083c, 12),
          '.out_trampoline_b': (0x107c6, 18)}

def sections(raw):
    probe.need(len(raw) >= 52 and raw[:7] == b'\x7fELF\x01\x01\x01', 'ELF header')
    probe.need(struct.unpack_from('<HH', raw, 16) == (2, 243), 'ELF type/machine')
    off = struct.unpack_from('<I', raw, 32)[0]
    size, count, names = struct.unpack_from('<HHH', raw, 46)
    probe.need(size == 40 and 0 < count and names < count and off + size * count <= len(raw), 'section table')
    table = [struct.unpack_from('<10I', raw, off + size * i) for i in range(count)]
    ns = table[names]
    probe.need(ns[1] == 3 and ns[4] + ns[5] <= len(raw), 'section names')
    strings = raw[ns[4]:ns[4]+ns[5]]
    out = {}
    for s in table:
        probe.need(s[0] < len(strings), 'name offset')
        end = strings.find(b'\0', s[0])
        probe.need(end >= 0, 'name termination')
        name = strings[s[0]:end].decode('ascii')
        if name.startswith('.out_'):
            probe.need(name not in out and s[1] == 1 and s[4] + s[5] <= len(raw), 'section identity/bounds')
            out[name] = (s[3], raw[s[4]:s[4]+s[5]])
    return out

def compare(image, sec, row):
    pc, size, name = row
    probe.need(size > 0, 'invalid comparison size')
    probe.need(name in sec, 'missing section '+name)
    address, data = sec[name]
    offset = pc - address
    probe.need(0 <= offset and offset + size <= len(data), 'instruction bounds '+hex(pc))
    probe.need(0 <= pc-probe.BASE and pc-probe.BASE+size <= len(image), 'BIN instruction bounds '+hex(pc))
    expected = image[pc-probe.BASE:pc-probe.BASE+size]
    probe.need(len(expected) == size and data[offset:offset+size] == expected, 'instruction bytes '+hex(pc))

def main():
    image = probe.IMAGE.read_bytes()
    probe.need(len(image) == 76800 and hashlib.sha256(image).hexdigest() == probe.PIN, 'BIN pin')
    for size in (0, -1):
        try: compare(image, {}, (probe.BASE, size, 'test'))
        except ValueError as exc: probe.need(str(exc) == 'invalid comparison size', 'wrong size rejection')
        else: raise ValueError('accepted nonpositive comparison size')
    try: compare(image, {'test': (probe.BASE-2, b'\0\0')}, (probe.BASE-2, 2, 'test'))
    except ValueError as exc: probe.need(str(exc) == 'BIN instruction bounds '+hex(probe.BASE-2), 'wrong BIN bounds rejection')
    else: raise ValueError('accepted negative BIN offset')
    end = probe.BASE + len(image)
    compare(image, {'test': (end-2, image[-2:])}, (end-2, 2, 'test'))
    try: compare(image, {'test': (end-1, b'\0\0')}, (end-1, 2, 'test'))
    except ValueError as exc: probe.need(str(exc) == 'BIN instruction bounds '+hex(end-1), 'wrong BIN upper bounds rejection')
    else: raise ValueError('accepted BIN end overflow')
    tested = []
    for run in ('run-oejyaetb', 'run-upq1qo0p'):
        for case, digest in ELFS.items():
            path = ROOT / 'experiments/v4160-105c4-used-leaf-split-link-next' / run / (case+'.elf')
            raw = path.read_bytes()
            probe.need(hashlib.sha256(raw).hexdigest() == digest, 'ELF pin')
            sec = sections(raw)
            for name, (address, size) in LAYOUT.items():
                probe.need(name in sec and sec[name][0] == address and len(sec[name][1]) == size, 'section layout '+name)
                compare(image, sec, (address, size, name))
                data = sec[name][1]; altered = bytearray(data); altered[-1] ^= 1
                bad = dict(sec); bad[name] = (address, bytes(altered))
                try: compare(image, bad, (address, size, name))
                except ValueError as exc: probe.need(str(exc) == 'instruction bytes '+hex(address), 'wrong section negative rejection')
                else: raise ValueError('accepted changed section byte')
            for row in ROWS:
                compare(image, sec, row)
                pc, _, name = row
                address, data = sec[name]
                altered = bytearray(data)
                altered[pc-address] ^= 1
                bad = dict(sec); bad[name] = (address, bytes(altered))
                try: compare(image, bad, row)
                except ValueError as exc: probe.need(str(exc) == 'instruction bytes '+hex(pc), 'wrong negative rejection')
                else: raise ValueError('accepted changed byte')
            tested.append(run+'/'+case)
    print(json.dumps({'status':'SELECTED_ONLY','elfs':tested,'sites_per_elf':len(ROWS),'byte_mutations_rejected':len(tested)*len(ROWS),
                      'sections_per_elf':len(LAYOUT),'section_bytes_per_elf':sum(size for _,size in LAYOUT.values()),
                      'section_mutations_rejected':len(tested)*len(LAYOUT)}, indent=2))

if __name__ == '__main__':
    main()
