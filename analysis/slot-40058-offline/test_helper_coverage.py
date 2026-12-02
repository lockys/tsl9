"""Coverage of actual pinned helper addresses and fail-closed negative controls."""
import unittest
import helper_coverage as coverage
import rv32_helper as cpu


class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report, cls.witnesses, cls.code, cls.table = coverage.collect()

    def test_actual_address_coverage(self):
        r = self.report
        self.assertEqual((r['seeds'], r['instructions'], r['covered_instructions']), (9678, 296, 285))
        self.assertEqual((r['blocks'], r['covered_blocks']), (81, 75))
        self.assertEqual((r['branch_outcomes'], r['covered_branch_outcomes']), (90, 83))
        self.assertEqual(len(r['uncovered_instructions']), 11)
        self.assertEqual(len(r['uncovered_branch_outcomes']), 7)

    def test_correction_witness_edges(self):
        for (n, d), edge in zip(coverage.CORRECTION_WITNESSES,
                                ((0x6df96, 0x6e2a0), (0x6dfc8, 0x6dfce))):
            edges = set()
            cpu.run(n, d, self.code, self.table, edges=edges)
            self.assertIn(edge, edges)

    def test_unknown_mutation_at_each_reached_instruction(self):
        # Preserve the entire prefix, so the original witness must reach the mutation.
        # This is an unsupported-encoding test, not an integrity check on all mutations.
        for pc, (n, d) in sorted(self.witnesses.items()):
            code = bytearray(self.code)
            offset = pc - cpu.START
            code[offset:offset + 2] = b'\x00\x00'
            with self.subTest(pc=hex(pc)), self.assertRaisesRegex(ValueError, 'unknown compressed instruction'):
                cpu.run(n, d, code, self.table)

    def test_mapping_input_and_timeout_fail_closed(self):
        for n, d, code, table, budget in [(-1, 1, self.code, self.table, 150),
                (1, 1 << 64, self.code, self.table, 150),
                (1, 1, self.code[:-1], self.table, 150),
                (1, 1, self.code, self.table[:-1], 150),
                (1, 1, self.code, self.table, 0)]:
            with self.subTest(n=n, d=d, budget=budget), self.assertRaises(ValueError):
                cpu.run(n, d, code, table, budget=budget)


if __name__ == '__main__':
    unittest.main()
