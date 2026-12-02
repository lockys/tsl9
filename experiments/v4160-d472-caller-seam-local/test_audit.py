import hashlib
import json
import unittest

import audit


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.files, self.pins = audit.load()

    def mutate(self, path, old, new, repin=True):
        data = self.files[path]
        self.assertIn(old.encode(), data)
        self.files[path] = data.replace(old.encode(), new.encode(), 1)
        if repin:
            self.pins[path] = hashlib.sha256(self.files[path]).hexdigest()

    def test_current_graph(self):
        result = audit.validate(self.files, self.pins)
        self.assertEqual(result['event']['provider'], audit.LEAF)
        self.assertIn('not provider binding', result['dispatcher']['resolution'])
        self.assertIn('no semantic verification or observed link', result['verification'])

    def test_drift_rejected_before_analysis(self):
        self.mutate('src/native/receive/state_events.c', audit.EVENT, 'changed_symbol', False)
        with self.assertRaisesRegex(ValueError, 'input changed'):
            audit.validate(self.files, self.pins)

    def test_wrong_alias_rejected(self):
        self.mutate('src/compact-layout.json', '"' + audit.EVENT + '": "' + audit.LEAF + '"',
                    '"' + audit.EVENT + '": "wrong_leaf"')
        with self.assertRaisesRegex(ValueError, 'event alias mismatch'):
            audit.validate(self.files, self.pins)

    def test_dispatcher_alias_rejected(self):
        path = 'src/compact-layout.json'
        mapping = json.loads(self.files[path])
        mapping['candidate_aliases'][audit.DISPATCH] = audit.LEAF
        self.files[path] = json.dumps(mapping).encode()
        self.pins[path] = hashlib.sha256(self.files[path]).hexdigest()
        with self.assertRaisesRegex(ValueError, 'unexpected dispatcher alias'):
            audit.validate(self.files, self.pins)

    def test_relocation_missing(self):
        self.mutate('src/native/receive/state_events.c', 'R_RISCV_JAL, ' + audit.EVENT, 'R_RISCV_JAL, wrong')
        with self.assertRaisesRegex(ValueError, 'event relocation missing'):
            audit.validate(self.files, self.pins)

    def test_numeric_witness_missing(self):
        self.mutate('scripts/source-ota-epilogue.py', '--defsym=' + audit.DISPATCH + '=0xd472',
                    '--defsym=' + audit.DISPATCH + '=0x1234')
        with self.assertRaisesRegex(ValueError, 'standalone witness changed'):
            audit.validate(self.files, self.pins)

    def test_formal_candidate_path_missing(self):
        self.mutate('scripts/build-v4160-source-candidate.py', 'dispatch21 != raw[0][0x656:0x692]',
                    'dispatch21 != raw[0][0x657:0x692]')
        with self.assertRaisesRegex(ValueError, 'formal candidate fragment path changed'):
            audit.validate(self.files, self.pins)

    def test_exclusion_missing(self):
        self.mutate('scripts/build-compact-source-layout.py', '(0x14056, 0x14c8a)', '(0x14056, 0x14600)')
        with self.assertRaisesRegex(ValueError, 'compact exclusion changed'):
            audit.validate(self.files, self.pins)

    def test_unit_profile_changed(self):
        path = 'src/source-build-manifest.json'
        manifest = json.loads(self.files[path])
        next(u for u in manifest['native_units'] if u['name'] == 'state-leaf-reads')['profile'] = 'ring-bank'
        self.files[path] = json.dumps(manifest).encode()
        self.pins[path] = hashlib.sha256(self.files[path]).hexdigest()
        with self.assertRaisesRegex(ValueError, 'selected unit mismatch'):
            audit.validate(self.files, self.pins)

    def test_duplicate_selected_unit_rejected(self):
        path = 'src/source-build-manifest.json'
        manifest = json.loads(self.files[path])
        unit = next(u for u in manifest['native_units'] if u['name'] == 'state-events')
        manifest['native_units'].append(dict(unit))
        self.files[path] = json.dumps(manifest).encode()
        self.pins[path] = hashlib.sha256(self.files[path]).hexdigest()
        with self.assertRaisesRegex(ValueError, 'selected unit mismatch: state-events'):
            audit.validate(self.files, self.pins)

    def test_inventory_missing(self):
        del self.files['src/compact-layout.json']
        with self.assertRaisesRegex(ValueError, 'input inventory mismatch'):
            audit.validate(self.files, self.pins)


if __name__ == '__main__':
    unittest.main()
