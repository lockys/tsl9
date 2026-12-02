#!/usr/bin/env python3
"""Bounded synthetic checks for the incomplete probe; not acceptance tests."""
import copy
import unittest
import probe

class Caller:
    def __init__(self):
        self.sec = {'index': 7, 'type': 1, 'flags': 6, 'address': 0, 'size': 4, 'link': 0, 'info': 0, 'align': 2, 'entsize': 0}
        self.symbols = [
            {'index': 1, 'name': 'tsl9_record_dispatch_block_15e5a', 'value': 0, 'size': 4, 'info': 18, 'other': 0, 'section': 7},
            {'index': 2, 'name': 'tsl9_record_dispatch_provider_bd64', 'value': 0, 'size': 0, 'info': 16, 'other': 0, 'section': 0}]
        self.relocations = [{'section': 7, 'offset': 0, 'type': 17, 'symbol': 2, 'addend': 0}]
        self.sections = [{'type': 4, 'info': 7, 'size': 12, 'entsize': 12}]
        self.payload = bytes.fromhex('ef000000')
    def section(self, name):
        if name != '.text.tsl9_record_dispatch_block_15e5a': raise ValueError('name')
        return self.sec
    def data(self, sec): return self.payload

class Tests(unittest.TestCase):
    def test_caller_valid(self):
        self.assertEqual(probe.selection(Caller(), probe.CALLERS[0])['bytes'], 'ef000000')
    def test_mutation_full_raw_byte_rejected(self):
        e = Caller(); e.payload = bytes.fromhex('ef000100')
        with self.assertRaises(ValueError): probe.selection(e, probe.CALLERS[0])
    def test_wrong_rela_addend(self):
        e = Caller(); e.relocations[0]['addend'] = 2
        with self.assertRaises(ValueError): probe.selection(e, probe.CALLERS[0])
    def test_wrong_rela_target(self):
        e = Caller(); e.relocations[0]['symbol'] = 1
        with self.assertRaises(ValueError): probe.selection(e, probe.CALLERS[0])
    def test_wrong_binding(self):
        e = Caller(); e.symbols[1]['info'] = 0x20
        with self.assertRaises(ValueError): probe.selection(e, probe.CALLERS[0])
    def test_duplicate_symbol(self):
        e = Caller(); e.symbols.append(copy.copy(e.symbols[1]))
        with self.assertRaises(ValueError): probe.selection(e, probe.CALLERS[0])
    def test_missing_rela(self):
        e = Caller(); e.relocations.clear()
        with self.assertRaises(ValueError): probe.selection(e, probe.CALLERS[0])
    def test_empty_matrix_rejected(self):
        with self.assertRaises(ValueError): probe.check_matrix([])
    def test_full_matrix(self):
        cases = [{'language': l, 'case': c} for l in ('c11','c++17') for c in ('positive','wrong_data')]
        probe.check_matrix(cases)
        with self.assertRaises(ValueError): probe.check_matrix(cases + [cases[0]])
        with self.assertRaises(ValueError): probe.check_matrix(cases[:-1])

def successful(result):
    return result.testsRun > 0 and not result.skipped and result.wasSuccessful()

if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__)))
    raise SystemExit(0 if successful(result) else 1)
