#!/usr/bin/env python3
"""Mutate each freshly linked ELF in memory; never execute an ELF or firmware."""
import re
import struct
import sys
import unittest
from unittest.mock import patch

import probe


def headers(data):
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    sections = [struct.unpack_from('<10I', data, h[6] + i * 40) for i in range(h[12])]
    return h, sections


def extra_load(data, start, size):
    b = bytearray(data)
    h, _ = headers(b)
    ph = bytes(b[h[5]:h[5] + h[10] * 32])
    # Move the complete table to the end; preserve all original bytes and entries.
    struct.pack_into('<I', b, 28, len(b))
    struct.pack_into('<H', b, 44, h[10] + 1)
    b.extend(ph)
    b.extend(struct.pack('<8I', 1, 0, start, start, size, size, 5, 1))
    return b


class RealElfMutationTests(unittest.TestCase):
    def test_all_eight_links(self):
        original_section = probe.section
        seen = []

        def check(data, name, address):
            idx, payload = original_section(data, name, address)
            seen.append(name)
            h, sections = headers(data)
            s = sections[idx]
            ph = [struct.unpack_from('<8I', data, h[5]+i*32) for i in range(h[10])]
            load = next(i for i, p in enumerate(ph) if p[0] == 1 and p[2] <= address < p[2]+p[5])

            def reject(b, reason):
                with self.assertRaisesRegex(ValueError, '^' + re.escape(reason) + '$'):
                    original_section(b, name, address)

            reject(extra_load(data, address, 6), 'target must intersect exactly one PT_LOAD')
            reject(extra_load(data, address+5, 1), 'target must intersect exactly one PT_LOAD')
            reject(extra_load(data, address-1, 2), 'target must intersect exactly one PT_LOAD')
            reject(extra_load(data, 0xfffffffe, 3), f'PT_LOAD {h[10]} VMA bounds')
            for start in (address-1, address+6):
                self.assertEqual(original_section(extra_load(data, start, 1), name, address), (idx, payload))

            for field, value, reason in [
                (20, 5, 'section address, size or flags'),
                # This also exceeds the actual file length, checked in the same guard.
                (16, 0xfffffffd, 'section file/VMA bounds'),
                # The fixed expected address rejects this before the VMA bounds guard.
                (12, 0xfffffffe, 'section address, size or flags'),
            ]:
                b = bytearray(data)
                struct.pack_into('<I', b, h[6]+idx*40+field, value)
                reject(b, reason)
            b = bytearray(data)
            struct.pack_into('<I', b, h[6]+idx*40+12, 0xfffffffe)
            with self.assertRaises(ValueError) as exc:
                original_section(b, name, 0xfffffffe)
            self.assertEqual(str(exc.exception), 'section file/VMA bounds')
            for typ in (1, 8):  # PROGBITS and NOBITS, even a one-byte overlap
                b = bytearray(data)
                other = next(i for i in range(1, len(sections)) if i != idx and i != h[13] and not (sections[i][2] & 2))
                off = h[6]+other*40
                struct.pack_into('<I', b, off+4, typ)
                struct.pack_into('<I', b, off+8, 2)
                struct.pack_into('<I', b, off+12, address+5)
                struct.pack_into('<I', b, off+20, 1)
                reject(b, f'alloc section {other} overlaps target')
                for start in (address-1, address+6):
                    adjacent = bytearray(b)
                    struct.pack_into('<I', adjacent, off+12, start)
                    self.assertEqual(original_section(adjacent, name, address), (idx, payload))
                struct.pack_into('<II', b, off+12, 0xfffffffe, 0)  # address, file offset
                struct.pack_into('<I', b, off+20, 3)
                reject(b, f'alloc section {other} VMA bounds')
            for field, value, reason in [
                (4, len(data), f'PT_LOAD {load} invalid executable file map'),
                (16, 0, f'PT_LOAD {load} incomplete file coverage'),
                (24, ph[load][6] & ~1, f'PT_LOAD {load} invalid executable file map'),
            ]:
                b = bytearray(data)
                struct.pack_into('<I', b, h[5]+load*32+field, value)
                reject(b, reason)
            b = bytearray(data)
            struct.pack_into('<I', b, h[5]+load*32+8, ph[load][2]-1)
            struct.pack_into('<I', b, h[5]+load*32+20, ph[load][5]+1)
            reject(b, f'PT_LOAD {load} file/VMA offset mismatch')
            b = bytearray(data)
            struct.pack_into('<I', b, h[5]+load*32+8, address+5)
            struct.pack_into('<II', b, h[5]+load*32+16, 1, 1)
            reject(b, f'PT_LOAD {load} incomplete VMA coverage')
            b = bytearray(data)
            struct.pack_into('<I', b, h[6]+idx*40+16, len(data)-3)
            reject(b, 'section file/VMA bounds')
            return idx, payload

        with patch.object(probe, 'section', side_effect=check), patch.object(sys, 'argv', [sys.argv[0]]):
            self.assertEqual(probe.main(), 1)  # Preserve the experiment's fail-closed verdict.
        self.assertEqual(len(seen), 8)


if __name__ == '__main__':
    unittest.main()
