import copy
import hashlib
import runpy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

helpers = runpy.run_path(str(Path(__file__).with_name('verify.py')))
check_symbols = helpers['check_symbols']
check_placement = helpers['check_placement']
check_jals = helpers['check_jals']
JAL_SITES = helpers['JAL_SITES']
NAMES = ('entry', 'call', 'return')
EXP = Path(__file__).resolve().parents[1]
tx = runpy.run_path(str(EXP / 'v4160-tx-selected-overlay-next/verify.py'))
ab = runpy.run_path(str(EXP / 'v4160-four-leaf-relax-ab/probe.py'))


class HelperAuthentication(unittest.TestCase):
    def test_rejection_before_side_effect_and_run_path_globals(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'helper.py'
            marker = Path(td) / 'marker'
            data = ("from pathlib import Path\nPath(%r).write_text('executed')\n"
                    "def info(): return __name__, __file__, __package__, __spec__\n" % str(marker)).encode()
            pin = hashlib.sha256(data).hexdigest()
            path.write_bytes(data + b'# mutation')
            for bad_pin in (pin, None, ''):
                with self.subTest(pin=bad_pin), self.assertRaises(ValueError):
                    helpers['load_helper'](path, bad_pin)
                self.assertFalse(marker.exists())
            path.write_bytes(data)
            result = helpers['load_helper'](path, pin)
            self.assertEqual(result['info'](), ('<run_path>', str(path), '', None))
            self.assertTrue(marker.exists())

    def test_replacement_after_read_uses_authenticated_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'helper.py'
            data = b'value = "authenticated"\n'
            path.write_bytes(data)
            read = Path.read_bytes
            def swap(p):
                result = read(p)
                p.write_bytes(b'value = "replacement"\n')
                return result
            with patch.object(Path, 'read_bytes', swap):
                result = helpers['load_helper'](path, hashlib.sha256(data).hexdigest())
            self.assertEqual(result['value'], 'authenticated')
            self.assertEqual(path.read_bytes(), b'value = "replacement"\n')

    def test_direct_inventory_and_missing_pin(self):
        pins = helpers['HELPER_PINS']
        self.assertEqual(len(pins), 6)
        for name in pins:
            with self.subTest(name=name):
                helpers['direct_helper'](EXP / name)
        path = EXP / next(iter(pins))
        with patch.dict(pins, {}, clear=True), self.assertRaisesRegex(ValueError, 'missing helper pin'):
            helpers['direct_helper'](path)


class ObjectPinChecks(unittest.TestCase):
    def test_snapshot_is_independent_and_rechecked(self):
        names = [stage + '-' + mode for stage in ('unplaced', 'candidate-aliases') for mode in ('c', 'cpp')]
        obj = lambda root, name: root / 'aggregate' / (name + '.o')
        with tempfile.TemporaryDirectory() as td:
            root, dest = Path(td) / 'original', Path(td) / 'private'
            (root / 'aggregate').mkdir(parents=True)
            pins = {}
            for name in names:
                data = name.encode()
                obj(root, name).write_bytes(data)
                pins[name] = hashlib.sha256(data).hexdigest()
            with helpers['snapshot_objects'](root, obj, pins, dest) as snapshot:
                for name in names:
                    obj(root, name).write_bytes(b'mutated original')
                    self.assertEqual(obj(snapshot, name).read_bytes(), name.encode())
                helpers['check_object_pins'](snapshot, obj, pins)
            with self.assertRaisesRegex(ValueError, '^object pin: eight/'):
                with helpers['snapshot_objects'](root, obj, pins, Path(td) / 'invalid'):
                    self.fail('invalid input accepted')
            for name in names:
                obj(root, name).write_bytes(name.encode())
            with self.assertRaisesRegex(ValueError, '^object pin: eight/'):
                with helpers['snapshot_objects'](root, obj, pins, Path(td) / 'tampered') as snapshot:
                    obj(snapshot, names[0]).write_bytes(b'tampered copy')

    def test_each_real_object_mutation_rejected(self):
        diag = runpy.run_path(str(EXP / 'v4160-10408-aggregate-audit/diagnostic_compact_fresh.py'))
        pins, obj = diag['OBJECTS']['eight'], diag['obj']
        root = EXP / 'v4160-eight-leaf-aggregate/run-rebuild-20261115-worker-01'
        if not root.is_dir():
            root = diag['EIGHT_RUN']
        with tempfile.TemporaryDirectory() as td:
            copied = Path(td)
            (copied / 'aggregate').mkdir()
            for name in pins:
                obj(copied, name).write_bytes(obj(root, name).read_bytes())
            helpers['check_object_pins'](copied, obj, pins)
            for name in pins:
                path = obj(copied, name)
                original = path.read_bytes()
                changed = bytearray(original)
                changed[-1] ^= 1
                path.write_bytes(changed)
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, '^object pin: eight/' + name):
                    helpers['check_object_pins'](copied, obj, pins)
                path.write_bytes(original)
            with self.assertRaisesRegex(ValueError, '^eight object pin inventory$'):
                helpers['check_object_pins'](copied, obj, {})


class AssumptionChecks(unittest.TestCase):
    def test_gp_symbol(self):
        check = helpers['check_gp']
        good = dict(name='__global_pointer$', index=0xfff1, value=0x20004000)
        check(SimpleNamespace(symbols=[good]), ab['gp_status'])
        for symbols in ([], [dict(good, value=0x20004001)], [good, good], [dict(good, index=0)]):
            with self.subTest(symbols=symbols), self.assertRaisesRegex(ValueError, '^gp symbol$'):
                check(SimpleNamespace(symbols=symbols), ab['gp_status'])

    def test_ram_pair_and_mutation(self):
        owner = tx['OWNER']
        data = bytearray(280)
        offset = 0x80
        # AUIPC a3,0x20002; ADDI a3,a3,0x6b6 at fixed PC 0x8ad6.
        data[offset:offset+8] = bytes.fromhex('972600209386666b')
        snapshot = {owner: ('.output_0', 0x8a56, 280, bytes(data))}
        check = lambda: helpers['check_ram'](snapshot, owner, tx['decode_ram_address'])
        check()
        data[offset+2] ^= 1
        snapshot[owner] = ('.output_0', 0x8a56, 280, bytes(data))
        with self.assertRaisesRegex(ValueError, '^TX RAM address mismatch$'):
            check()


class JalChecks(unittest.TestCase):
    def test_sites_and_mutations(self):
        snapshot = {}
        for name, off, target in JAL_SITES:
            start = target - off - 4
            data = bytearray(off + 4)
            data[off:off+4] = (0x004000ef).to_bytes(4, 'little')
            snapshot[name] = (name, start, len(data), bytes(data))
        check_jals(snapshot)
        for name, off, _ in JAL_SITES:
            for byte, mask, reason in ((0, 1, 'opcode'), (0, 0x80, 'rd'), (2, 0x10, 'target')):
                bad = dict(snapshot)
                section, start, size, data = bad[name]
                data = bytearray(data); data[off+byte] ^= mask
                bad[name] = (section, start, size, bytes(data))
                with self.subTest(name=name, reason=reason), self.assertRaisesRegex(ValueError, 'JAL ' + reason):
                    check_jals(bad)
        name, _, _ = JAL_SITES[0]
        del snapshot[name]
        with self.assertRaisesRegex(ValueError, 'JAL section missing'):
            check_jals(snapshot)


class SymbolChecks(unittest.TestCase):
    def setUp(self):
        symbols = [dict(name=n, value=0x8a56 + 2*i, size=0, info=16, other=0, index=7)
                   for i, n in enumerate(NAMES)]
        self.base = SimpleNamespace(symbols=copy.deepcopy(symbols))
        self.linked = SimpleNamespace(symbols=symbols, byname={'.output_172':
            dict(address=0x8a56, size=280, index=7)})

    def check(self):
        check_symbols(self.base, self.linked, '.output_172', NAMES)

    def test_valid(self):
        self.check()

    def test_each_symbol_metadata_and_owner(self):
        for i in range(3):
            for key in ('value', 'size', 'info', 'other', 'index'):
                with self.subTest(symbol=i, field=key):
                    self.linked.symbols[i][key] += 1
                    with self.assertRaises(ValueError):
                        self.check()
                    self.linked.symbols[i][key] -= 1

    def test_duplicate_and_out_of_range(self):
        self.linked.symbols.append(copy.deepcopy(self.linked.symbols[0]))
        with self.assertRaises(ValueError):
            self.check()
        self.linked.symbols.pop()
        self.base.symbols[0]['value'] = self.linked.symbols[0]['value'] = 0x8b6e
        with self.assertRaisesRegex(ValueError, 'symbol owner changed'):
            self.check()


class PlacementChecks(unittest.TestCase):
    def test_coverage_and_placement(self):
        selected = [(0x8000, 0x8002, 'first'), (0x8002, 0x8004, 'second')]
        snapshot = {'first': ('.output_0', 0x8000, 2, b'aa'),
                    'second': ('.output_1', 0x8002, 2, b'bb')}
        check_placement(snapshot, selected)
        for bad in ({'first': snapshot['first']},
                    dict(snapshot, extra=('.output_2', 0x8004, 1, b'x')),
                    dict(snapshot, first=('.output_0', 0x8002, 2, b'aa')),
                    dict(snapshot, first=('.output_1', 0x8000, 2, b'aa')),
                    dict(snapshot, first=('.output_0', 0x8000, 1, b'a'))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check_placement(bad, selected)
        with self.assertRaises(ValueError):
            check_placement(snapshot, [selected[0], selected[0]])


if __name__ == '__main__':
    unittest.main()
