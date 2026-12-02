"""Independent regression probes for the shared APP whole_cfg helper.

These probes require rejection of unanalysed or mislabeled control flow.
"""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = runpy.run_path(str(ROOT / 'experiments/tsl9-original-RF-tx-path/audit-v1.py'))
DECODER = runpy.run_path(str(ROOT / 'experiments/tsl9-original-startup/build-v1.py'))


def op(pc, raw, typ, text):
    return dict(addr=pc, size=len(raw) // 2, bytes=raw, type=typ, opcode=text)


def function(operations):
    return dict(start=operations[0]['addr'], end=operations[-1]['addr'] + operations[-1]['size'], operations=operations)


class IndependentCFGProbes(unittest.TestCase):
    def test_unknown_instruction_is_rejected(self):
        f = function([op(0x1000, '0000', 'invalid', 'invalid'),
                      op(0x1002, '8280', 'ret', 'ret')])
        with self.assertRaises(ValueError):
            CFG['whole_cfg'](f, DECODER, set(), 0)

    def test_indirect_jump_to_local_instruction_is_rejected(self):
        # A branch makes the instruction following jr reachable syntactically;
        # the unknown jr destination can also be that instruction.
        f = function([op(0x1000, '63040000', 'cjmp', 'beq zero, zero, 0x1008'),
                      op(0x1004, '8282', 'rjmp', 'jr t0'),
                      op(0x1006, '0100', 'nop', 'nop'),
                      op(0x1008, '8280', 'ret', 'ret')])
        # 0x1006 must be reachable for the helper's existing coverage check.
        # Change branch target to 0x1006 (beq +6).
        f['operations'][0]['bytes'] = '63030000'
        with self.assertRaises(ValueError):
            CFG['whole_cfg'](f, DECODER, set(), 0)

    def test_mislabeled_return_is_rejected(self):
        f = function([op(0x1000, '0100', 'ret', 'ret')])
        with self.assertRaises(ValueError):
            CFG['whole_cfg'](f, DECODER, set(), 0)

    def test_indirect_call_is_rejected(self):
        f = function([op(0x1000, '8292', 'ucall', 'jalr t0'),
                      op(0x1002, '8280', 'ret', 'ret')])
        with self.assertRaises(ValueError):
            CFG['whole_cfg'](f, DECODER, set(), 0)

    def test_mislabeled_indirect_and_direct_control_are_rejected(self):
        for raw in ('8282', '8292', '6f000000', '8280'):
            with self.subTest(raw=raw):
                f = function([op(0x1000, raw, 'mov', 'mv'),
                              op(0x1000 + len(raw) // 2, '8280', 'ret', 'ret')])
                with self.assertRaises(ValueError):
                    CFG['whole_cfg'](f, DECODER, set(), 0)

    def test_normal_return_is_accepted(self):
        f = function([op(0x1000, '0100', 'nop', 'nop'),
                      op(0x1002, '8280', 'ret', 'ret')])
        _, _, result = CFG['whole_cfg'](f, DECODER, set(), 0)
        self.assertTrue(result['own_frame_balanced'])


if __name__ == '__main__':
    unittest.main()
