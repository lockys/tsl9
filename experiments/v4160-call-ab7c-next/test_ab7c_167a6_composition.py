"""Finite offline AB7C -> BIN 167a6 -> AB7C composition differential."""
import importlib.util
import inspect
import random
import sys
import tempfile
import unittest
from pathlib import Path

import existing_link_probe as link
import test_existing_execution as pre
import test_existing_return_execution as post
import test_getter_composition as ref

ROOT = Path(__file__).resolve().parents[2]
FULL_DIR = ROOT / 'experiments/v4160-167a6-full-offline'
sys.path.insert(0, str(FULL_DIR))
spec = importlib.util.spec_from_file_location('full_execution_composition', FULL_DIR / 'test_full_execution.py')
full = importlib.util.module_from_spec(spec)
spec.loader.exec_module(full)


def shared_executor(function, old, new):
    # Reuse the existing finite decoders while removing only their defensive
    # input copies, so all three stages really access the same RAM dictionary.
    source = inspect.getsource(function)
    if source.count(old) != 1:
        raise ValueError('unexpected interpreter source')
    namespace = dict(function.__globals__)
    exec(compile(source.replace(old, new), function.__code__.co_filename, 'exec'), namespace)
    return namespace[function.__name__]


prefix_execute = shared_executor(pre.execute, 'list(regs), dict(memory), []', 'list(regs), memory, []')
tail_execute = shared_executor(post.continuation, 'list(registers), dict(memory), [], []', 'list(registers), memory, [], []')


def run(code, callee, choice, current, key, high, hit):
    rng = random.Random(0x167a6 + choice + high)
    r = [rng.getrandbits(32) for _ in range(32)]
    r[0], r[1], r[2], r[3], r[10] = 0, 0x12345679, full.SP, full.GP, choice
    w = full.World(high)
    w.mem[ref.A], w.mem[ref.G] = current, 1
    w.mem[full.A], w.mem[full.A+1] = (key if hit else key ^ 1), 42
    for i in (1, 2, 35):
        w.mem[full.C+i*7], w.mem[full.C+i*7+1] = key, high
    # Two nested frames [SP-48,SP) must not overlap any fixture/global byte.
    stack = set(range(full.SP-48, full.SP))
    if stack.intersection(w.mem):
        raise ValueError('stack alias')
    regs, memory, boundary, prefix = prefix_execute(code, r, w.mem)
    if memory is not w.mem:
        raise ValueError('prefix RAM not shared')
    if boundary != [0xaba8, 0x167a6, 1]:
        raise ValueError('unexpected AB7C boundary')
    event = regs[10]
    # Transfer the actual memory object between the finite interpreters, not
    # a reconstructed fixture. The only external calls are World.call hooks.
    regs[1] = 0xabac
    cpu = full.CPU(callee, w, event)
    cpu.r = regs
    saved = {i: regs[i] for i in (2, 8, 9, *range(18, 28))}
    cpu.run()
    if cpu.return_target != 0xabac or any(cpu.r[i] != v for i, v in saved.items()):
        raise ValueError('callee violated normal return / saved-register assumptions')
    tail = tail_execute(code, cpu.r, w.mem)
    if tail['memory'] is not w.mem:
        raise ValueError('tail RAM not shared')
    events = prefix + [('call', 0xaba8, 0x167a6, 0xabac, event)] + w.events + [('return', 0xabac)] + tail['events']
    return tail, events, cpu.steps


def semantic_expected(choice, current, key, high, hit):
    # Handwritten fixture semantics, independent of all instruction decoders.
    events = [('read', ref.A, 1, current), ('read', ref.G, 1, 1),
              ('call', 0xaba8, 0x167a6, 0xabac, key)]
    for offset in range(0, 254, 2):
        events.append(('read', full.GP+96, 4, full.A))
        value = (key if hit else key ^ 1) if offset == 0 else 0
        events.append(('read', full.A+offset, 1, value))
        if value == key:
            events.extend([('read', full.A+offset+1, 1, 42),
                           ('call', 0x155d0, 42),
                           ('write', full.GP+100, 4, full.C)])
    slots = [full.C if hit else full.B, full.B]
    for index in range(1, 36):
        for table in range(2):
            base = slots[table]
            low = key if base == full.C and index in (1, 2, 35) else 0
            upper = high if base == full.C and index in (1, 2, 35) else 0
            events.extend([('read', full.GP+100+4*table, 4, base),
                           ('read', base+index*7, 1, low),
                           ('read', base+index*7+1, 1, upper)])
            if low | ((upper & 1) << 8) == key and upper & 2:
                events.append(('call', 0x1798a, table, index))
                if (table, index) == (0, 1):
                    slots[1] = full.C
                    events.append(('write', full.GP+104, 4, full.C))
    events.extend([('return', 0xabac), ('write', ref.A, 1, choice)])
    return events, slots


def semantic_actual(result):
    tail, events, _ = result
    relevant = []
    for event in events:
        if event[0] in ('call', 'return'):
            relevant.append(event)
        elif event[0] in ('read', 'write'):
            address = event[1]
            if (address in (ref.A, ref.G, full.GP+96, full.GP+100, full.GP+104)
                    or full.A <= address < full.C+256):
                relevant.append(event)
    return tail, relevant


class Composition(unittest.TestCase):
    def check_semantics(self, result, choice, current, key, high, hit):
        tail, events = semantic_actual(result)
        expected, slots = semantic_expected(choice, current, key, high, hit)
        self.assertEqual(events, expected)
        self.assertEqual((tail['pc'], tail['boundary'], tail['target']),
                         (0xabbe, 'indirect', 0x12345678))
        self.assertEqual((tail['registers'][2], tail['registers'][10], tail['memory'][ref.A]),
                         (full.SP, 1, choice))
        self.assertEqual([sum(tail['memory'][full.GP+100+4*i+j] << (8*j)
                              for j in range(4)) for i in range(2)], slots)
        rng = random.Random(0x167a6 + choice + high)
        original = [rng.getrandbits(32) for _ in range(32)]
        for reg in (8, 9, *range(18, 28)):
            self.assertEqual(tail['registers'][reg], original[reg])
        self.assertEqual(tail['registers'][1], 0x12345679)


    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='ab7c-167a6-')
        image = link.BIN.read_bytes()
        full.first.original()  # pinned BIN identity
        cls.callee = image[full.START-0x8000:full.END-0x8000]
        cls.bin_code = {pc: image[pc-0x8000] for pc in list(range(0xab7c, 0xabc4)) + list(range(0x8202, 0x820c))}
        cls.codes = {}
        for mode in ('c', 'cpp'):
            link.probe(mode, Path(cls.tmp.name))
            elf = link.ELF(Path(cls.tmp.name) / (mode + '.elf'))
            code = {pc: cls.bin_code[pc] for pc in range(0x8202, 0x820c)}
            for i in range(len(link.NAMES)):
                sec = elf.byname['.region%d' % i]
                code.update({sec['address']+j: b for j, b in enumerate(elf.data(sec))})
            cls.codes[mode] = code

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_composition(self):
        for choice, current, key in ((1, 2, 150), (2, 1, 151)):
            for high in (0, 1, 2, 3, 254, 255):
                for hit in (False, True):
                    args = (choice, current, key, high, hit)
                    expected = run(self.bin_code, self.callee, *args)
                    self.check_semantics(expected, *args)
                    for mode, code in self.codes.items():
                        with self.subTest(mode=mode, args=args):
                            actual = run(code, self.callee, *args)
                            self.assertEqual(actual, expected)
                            self.check_semantics(actual, *args)
                            tail, events, steps = actual
                            self.assertEqual(tail['target'], 0x12345678)
                            self.assertEqual(tail['registers'][2], full.SP)
                            self.assertEqual(tail['memory'][ref.A], choice)
                            self.assertEqual(steps[-1][0], 0x16856)
                            calls = [e for e in events if e[0] == 'call']
                            self.assertEqual(calls[0], ('call', 0xaba8, 0x167a6, 0xabac, key))
                            stack_writes = [e for e in events if e[0] == 'write' and full.SP-48 <= e[1] < full.SP]
                            stack_reads = [e for e in events if e[0] == 'read' and full.SP-48 <= e[1] < full.SP]
                            self.assertEqual(len(stack_writes), 10)
                            self.assertEqual(len(stack_reads), 10)
                            self.assertEqual(('call', 0x155d0, 42) in calls, hit)
                            if hit:
                                self.assertIn(('write', full.GP+100, 4, full.C), events)
                                if high == 2:
                                    self.assertEqual([e for e in calls if e[1] == 0x1798a],
                                                     [('call', 0x1798a, t, i) for i in (1, 2, 35) for t in (0, 1)])
                                    self.assertLess(events.index(('write', full.GP+104, 4, full.C)),
                                                    events.index(('read', full.GP+104, 4, full.C)))

    def test_callee_semantic_mutation(self):
        args = (1, 2, 150, 2, True)
        good = run(self.bin_code, self.callee, *args)
        self.check_semantics(good, *args)
        bad = bytearray(self.callee)
        offset = 0x167be - full.START
        word = int.from_bytes(bad[offset:offset+4], 'little') ^ 0x00200000
        bad[offset:offset+4] = word.to_bytes(4, 'little')
        mutant = run(self.bin_code, bad, *args)
        with self.assertRaises(AssertionError):
            self.check_semantics(mutant, *args)

    def test_real_instruction_mutation(self):
        args = (1, 2, 150, 2, True)
        expected = run(self.bin_code, self.callee, *args)
        for mode, code in self.codes.items():
            path = Path(self.tmp.name) / (mode + '.elf')
            elf = link.ELF(path)
            sec = next(s for s in elf.sections if s['address'] <= 0xab9a < s['address'] + s['size'])
            raw = bytearray(path.read_bytes())
            off = sec['offset'] + 0xab9a - sec['address']
            self.assertEqual(raw[off], 0x60)
            raw[off] = 0x50  # addi a0,zero,150 -> 149
            mutant_path = Path(self.tmp.name) / (mode + '-composition-mutant.elf')
            mutant_path.write_bytes(raw)
            changed = link.ELF(mutant_path)
            mutant = dict(code)
            for i in range(len(link.NAMES)):
                region = changed.byname['.region%d' % i]
                mutant.update({region['address']+j: b for j, b in enumerate(changed.data(region))})
            actual = run(mutant, self.callee, *args)
            self.assertEqual(run(code, self.callee, *args), expected)
            self.assertNotEqual(actual, expected)
            self.assertNotEqual(actual[1], expected[1])


if __name__ == '__main__':
    unittest.main()
