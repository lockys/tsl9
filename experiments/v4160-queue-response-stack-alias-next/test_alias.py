"""Address-only synthetic alias analysis; no provider or device reachability claim."""
import importlib.util
from pathlib import Path
import unittest

MASK = 0xffffffff
# Saved registers on the 0x12cf8 epilogue stack frame.
SAVED = ((1,76),(8,72),(9,68),(18,64),(19,60),(20,56),(21,52),(22,48),(23,44))
STORES = ((26,0x56),(31,0))


def alias_deltas():
    """post-provider sp = entry-epilogue sp + delta (RV32 arithmetic)."""
    return {(rd, store, byte): (offset + byte - store) & MASK
            for rd, offset in SAVED for store, _ in STORES for byte in range(4)}


def store(memory, address, value):
    memory[address & MASK] = value & 255


def load_word(memory, address):
    return sum(memory[(address+i) & MASK] << (i*8) for i in range(4))


class AliasTests(unittest.TestCase):
    def test_constants_against_pinned_windows(self):
        root = Path(__file__).resolve().parents[2]
        path = root / 'experiments/v4160-queue-epilogue-12cf8-next/test_epilogue.py'
        spec = importlib.util.spec_from_file_location('queue_epilogue', path)
        epilogue = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(epilogue)
        image = epilogue.image()
        self.assertEqual(tuple(epilogue.decode(image)), SAVED)
        # Decode the two S-type SB immediate, base and source registers from the
        # same pinned image; preceding instruction loads a5 with 0x56.
        values = []
        for pc in (0x12d6a, 0x12d6e):
            word = int.from_bytes(image[pc-0x8000:pc-0x8000+4], 'little')
            self.assertEqual(word & 0x707f, 0x23)  # sb
            self.assertEqual((word >> 15) & 31, 2)  # sp
            imm = ((word >> 25) << 5) | ((word >> 7) & 31)
            values.append((imm, (word >> 20) & 31))
        self.assertEqual(values, [(26,15),(31,0)])
        self.assertEqual(image[0x12d64-0x8000:0x12d68-0x8000], bytes.fromhex('93076005'))
        self.assertEqual(len(alias_deltas()), 72)

    def test_exact_alias_deltas_and_byte_effects(self):
        for sp in (0x20001000, 0xfffffff0):
            for (reg, store_offset, byte), delta in alias_deltas().items():
                with self.subTest(sp=sp, reg=reg, offset=store_offset, byte=byte):
                    slot = dict(SAVED)[reg]
                    memory = {}
                    for i in range(4):
                        store(memory, sp+slot+i, 0xa1+i)
                    post_sp = (sp + delta) & MASK
                    value = dict(STORES)[store_offset]
                    self.assertEqual((post_sp+store_offset) & MASK, (sp+slot+byte) & MASK)
                    store(memory, post_sp+store_offset, value)
                    expected = sum((value if i == byte else 0xa1+i) << (i*8) for i in range(4))
                    self.assertEqual(load_word(memory, sp+slot), expected)

    def test_aligned_delta_partition_and_sequential_effects(self):
        groups = {}
        for (reg, store_offset, byte), delta in alias_deltas().items():
            if delta % 4 == 0:
                groups.setdefault(delta, []).append((reg, store_offset, byte))
        self.assertEqual(sorted(groups), list(range(16, 53, 4)))
        self.assertEqual([d for d in sorted(groups) if len(groups[d]) == 2],
                         list(range(20, 49, 4)))
        self.assertEqual([d for d in sorted(groups) if len(groups[d]) == 1], [16, 52])
        q = 0x20001000
        slots = dict(SAVED)
        for delta, hits in groups.items():
            memory = {q+offset+i: 0xaa for _, offset in SAVED for i in range(4)}
            for offset, value in STORES:
                store(memory, q+delta+offset, value)
            for reg, offset in SAVED:
                expected = [0xaa]*4
                for hit_reg, store_offset, byte in hits:
                    if hit_reg == reg:
                        expected[byte] = dict(STORES)[store_offset]
                self.assertEqual(load_word(memory, q+offset),
                                 sum(v << (8*i) for i, v in enumerate(expected)))

    def test_sequential_response_writes_both_slots_if_aliased(self):
        sp = 0x20001000
        # delta 22 means writes at frame offsets 48 and 53: saved s6 and s5.
        post_sp = sp + 22
        memory = {sp+offset+i:0xaa for _, offset in SAVED for i in range(4)}
        for offset, value in STORES:
            store(memory, post_sp+offset, value)
        self.assertEqual(load_word(memory, sp+48), 0xaaaaaa56)
        self.assertEqual(load_word(memory, sp+52), 0xaaaa00aa)

    def test_both_stack_pointers_word_aligned(self):
        aligned = [(reg, store_offset, byte, delta)
                   for (reg, store_offset, byte), delta in alias_deltas().items()
                   if delta % 4 == 0]
        self.assertEqual(len(aligned), 18)
        self.assertTrue(all(byte == (2 if offset == 26 else 3)
                            for _, offset, byte, _ in aligned))
        # Store addresses differ by five, so cannot touch the same four-byte word.
        self.assertTrue(all((reg, 31, 3, delta) not in aligned
                            for reg, offset, byte, delta in aligned if offset == 26))

    def test_dispatch_entry_frame_disjoint_from_response_record(self):
        # At dispatcher entry SP=P-48: s0 and ra are stored at P-8 and P-4.
        # These fixed modular offsets are disjoint from record bytes P+20..31.
        dispatcher = {((-48+offset+i) & MASK) for offset in (40,44) for i in range(4)}
        record = {(20+i) & MASK for i in range(12)}
        response = {offset & MASK for offset, _ in STORES}
        self.assertEqual(len(dispatcher), 8)
        root = Path(__file__).resolve().parents[2]
        spec = importlib.util.spec_from_file_location('dispatch_entry', root / 'experiments/v4160-record-dispatch-entry-next/test.py')
        entry = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(entry)
        image = entry.BIN.read_bytes()
        import hashlib
        self.assertEqual(hashlib.sha256(image).hexdigest(), entry.PIN)
        rows = entry.decode(image[0x12a08-0x8000:0x12a14-0x8000])
        self.assertEqual(rows, entry.EXPECTED)
        self.assertEqual(rows[:3], [('addi',2,2,-48), ('sw',8,2,40), ('sw',1,2,44)])
        self.assertTrue(dispatcher.isdisjoint(record))
        self.assertTrue(response.issubset(record))
        for p in (0, 0xfffffff0, 0x20001000):
            self.assertTrue({(p+x) & MASK for x in dispatcher}.isdisjoint(
                {(p+x) & MASK for x in record}))

    def test_record_bytes_after_response_and_entry_stores(self):
        # Model only these four stores, not provider activity or getter execution.
        for p in (0, 0xfffffff0, 0x20001000):
            memory = {(p+20+i) & MASK: i+0x20 for i in range(12)}
            for offset, value in STORES:
                store(memory, p+offset, value)
            for offset, value in ((-8, 0x11223344), (-4, 0x55667788)):
                for i in range(4):
                    store(memory, p+offset+i, (value >> (8*i)) & 255)
            actual = [memory[(p+20+i) & MASK] for i in range(12)]
            expected = list(range(0x20, 0x2c))
            expected[6], expected[11] = 0x56, 0
            self.assertEqual(actual, expected)
            self.assertEqual(actual[0] | (actual[1] << 8), 0x2120)

    def test_synthetic_getter_aliases(self):
        # Static decode confirms lbu a0,167(gp); c.jr ra.
        root = Path(__file__).resolve().parents[2]
        import hashlib
        path = root / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
        image = path.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667')
        code = image[0x81aa-0x8000:0x81b0-0x8000]
        self.assertEqual(code.hex(), '03c5710a8280')
        word = int.from_bytes(code[:4], 'little')
        self.assertEqual((word & 127, (word>>12)&7, (word>>7)&31, (word>>15)&31, word>>20),
                         (3, 4, 10, 3, 167))
        for p in (0, 0xfffffff0, 0x20001000):
            mem = {}
            for offset, value in STORES:
                store(mem, p+offset, value)
            for offset, value in ((-8, 0xa1b2c3d4), (-4, 0x00012d76)):
                for i in range(4):
                    store(mem, p+offset+i, value >> (8*i))
            # Mapping GP onto each prior store is a synthetic premise only.
            imm = word >> 20
            for delta, expected in ((-141,0x56),(-136,0)):
                self.assertEqual(mem[(p+delta+imm)&MASK], expected)
            for rel, expected in ((-8,0xd4),(-7,0xc3),(-6,0xb2),(-5,0xa1),
                                  (-4,0x76),(-3,0x2d),(-2,1),(-1,0)):
                gp = (p + rel - imm) & MASK
                self.assertEqual(mem[(gp+imm)&MASK], expected)

    def test_example_ra_and_non_alias(self):
        table = alias_deltas()
        self.assertEqual(table[(1,26,0)], 50)
        self.assertEqual(table[(1,31,3)], 48)
        self.assertNotIn(0, table.values())


if __name__ == '__main__':
    unittest.main(verbosity=2)
