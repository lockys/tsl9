#!/usr/bin/env python3
"""Unit tests for the partial probe only, not the missing acceptance verifier."""
import unittest
import probe

class FakeELF:
    def __init__(self):
        self.sec = {'index': 7, 'type': 1, 'flags': 6, 'address': 0, 'size': 4}
        self.symbols = [
            {'index': 1, 'name': 'tsl9_record_dispatch_block_15e5a', 'value': 0, 'size': 4, 'info': 0x12, 'other': 0, 'section': 7},
            {'index': 2, 'name': 'tsl9_record_dispatch_provider_bd64', 'value': 0, 'size': 0, 'info': 0x10, 'other': 0, 'section': 0},
        ]
        self.relocations = [{'section': 7, 'offset': 0, 'type': 17, 'symbol': 2, 'addend': 0}]
    def section(self, name):
        if name != '.text.tsl9_record_dispatch_block_15e5a':
            raise ValueError('section name')
        return self.sec
    def data(self, section):
        return bytes.fromhex('ef000000')

def select(e):
    return probe.selected(e, '15e5a', 4, 'tsl9_record_dispatch_provider_bd64', 0)

class Tests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(select(FakeELF())['bytes_before_link'], 'ef000000')
    def test_relocation_missing(self):
        e = FakeELF(); e.relocations.clear()
        with self.assertRaises(ValueError): select(e)
    def test_duplicate_target_name(self):
        e = FakeELF(); e.symbols.append(dict(e.symbols[1], index=3))
        with self.assertRaises(ValueError): select(e)
    def test_wrong_relocation_symbol(self):
        e = FakeELF(); e.relocations[0]['symbol'] = 1
        with self.assertRaises(ValueError): select(e)
    def test_nonzero_addend(self):
        e = FakeELF(); e.relocations[0]['addend'] = 2
        with self.assertRaises(ValueError): select(e)
    def test_not_a_function(self):
        e = FakeELF(); e.symbols[0]['info'] = 0x10
        with self.assertRaises(ValueError): select(e)
    def test_defined_target(self):
        e = FakeELF(); e.symbols[1]['section'] = 7
        with self.assertRaises(ValueError): select(e)

def successful(result):
    return result.testsRun > 0 and not result.skipped and result.wasSuccessful()

class RunnerTests(unittest.TestCase):
    def test_zero_matrix_like_empty_suite_is_rejected(self):
        r = unittest.TestResult()
        self.assertFalse(successful(r))
    def test_skip_is_rejected(self):
        r = unittest.TestResult(); r.testsRun = 1; r.skipped.append((self, 'skip'))
        self.assertFalse(successful(r))

if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__)))
    raise SystemExit(0 if successful(result) else 1)
