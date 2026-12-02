"""Bounded APP argument proof and machine-byte replay; not hardware execution."""
import unittest

import helper_reference as ref
import rv32_helper as cpu
import scaling_model as model


def app_cfg(ops):
    entry = {0x6df22: ['bnez', 'a3', '0x6e078'],
             0x6df26: ['bleu', 'a2', 'a1', '0x6dfd6']}
    straight = {'srli', 'li', 'add', 'addi', 'slli', 'mv', 'or', 'mul',
                'sub', 'sll', 'divu', 'lui', 'remu', 'srl', 'and', 'auipc',
                'qk.c.lbu', 'sltu', 'xori'}
    todo, visited = [0x6df1a], set()
    while todo:
        pc = todo.pop()
        if pc in visited:
            continue
        visited.add(pc)
        ins = ops[pc]
        p = ins['opcode'].replace(',', '').split()
        fall = pc + ins['size']
        if pc in entry:
            if p != entry[pc]:
                raise ValueError(f'changed entry predicate at {pc:#x}')
            todo.append(fall)
        elif p == ['ret']:
            continue  # ABI return to caller, outside this helper CFG
        elif len(p) == 2 and p[0] == 'j':
            todo.append(int(p[-1], 0))
        elif (len(p) == 3 and p[0] in ('bnez', 'beqz') or
              len(p) == 4 and p[0] in ('bltu', 'bleu', 'beq')):
            todo.extend((fall, int(p[-1], 0)))
        elif p and p[0] in straight:
            todo.append(fall)
        else:
            raise ValueError(f'unsupported instruction at {pc:#x}: {ins["opcode"]}')
    return visited


class AppHelperEdges(unittest.TestCase):
    def test_cfg_rejects_unmodelled_instructions(self):
        for opcode in ('mystery a0, a1', 'jr a0', 'jalr zero, 0(ra)',
                       'mret', 'ret a0'):
            ops = {0x6df1a: {'opcode': opcode, 'size': 2},
                   0x6df1c: {'opcode': 'ret', 'size': 2}}
            with self.subTest(opcode=opcode), self.assertRaises(ValueError):
                app_cfg(ops)

    def test_cfg_rejects_changed_entry_predicates(self):
        ops, _ = ref.load()
        for pc in (0x6df22, 0x6df26):
            changed = dict(ops)
            changed[pc] = dict(ops[pc], opcode='j 0x6df1a')
            with self.subTest(pc=hex(pc)), self.assertRaises(ValueError):
                app_cfg(changed)

    def test_listing_control_transfers(self):
        ops, _ = ref.load()
        visited = app_cfg(ops)
        returns = {pc for pc, ins in ops.items() if ins['opcode'] == 'ret'}
        self.assertEqual(returns, {0x6dfd4, 0x6e076, 0x6e0b8, 0x6e0be,
                                   0x6e24c, 0x6e26a, 0x6e288})
        self.assertTrue(returns & visited)
        self.assertFalse([(pc, ins['opcode']) for pc, ins in ops.items()
                          if ins['opcode'].split()[0] in ('jr', 'jalr', 'mret')])

    def test_app_bounds_and_excluded_edges(self):
        # Enumerate all possible remainders, including the disabled case.
        ds = {80}
        for s in range(15):
            divisor = 1001 if s <= 1 else 2001 if s == 2 else 5001
            ds.update(model.app_d(s, r, 1) for r in range(divisor))
            ds.add(model.app_d(s, 0, 0))
        self.assertEqual((min(ds), max(ds)), (80, 104000))
        self.assertLessEqual((max(ds) * 65535 + 800) >> 32, 1)

        ops, table = ref.load()  # hash-pinned bytes and listing boundaries
        # Overapproximate both outcomes except the two entry predicates proved
        # by A3=0 and A1<=1<1600. No arithmetic-path assumptions needed.
        visited = app_cfg(ops)
        self.assertTrue({0x6e12a, 0x6e134, 0x6e138, 0x6e168, 0x6e234}.isdisjoint(visited))
        # Actual-byte interpreter: representative APP-scale extremes, both
        # high-word values, and the APP's independent second D=80 call.
        code = b''.join(bytes.fromhex(ops[pc]['bytes']) for pc in sorted(ops))
        for d in (80, 3200, 4800, 104000):
            for scale in (0, 1, 65534, 65535):
                n = d * scale + 800
                trace = set()
                lo, hi = cpu.run(n, 1600, code, table, trace=trace)
                self.assertEqual((hi << 32) | lo, n // 1600)
                self.assertTrue(trace <= visited)


if __name__ == '__main__':
    unittest.main()
