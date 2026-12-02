import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import check


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = {'checker.py': check.PRIOR / 'check.py', 'proposal.patch': check.PRIOR / 'proposal.patch',
                     **{n: check.prior.ROOT / n for n in check.prior.NAMES}}
        cls.inputs = {n: check.prior.read(p) for n, p in cls.paths.items()}

    def test_real_patch_mutations(self):
        patch_bytes = self.inputs['proposal.patch']
        originals = {n: self.inputs[n] for n in check.prior.NAMES}
        mutations = [
            (b'if ($NoVersion) { $null } else { Get-ReverseToolVersion -Spec $spec }', b'Get-ReverseToolVersion -Spec $spec'),
            (b'if ($NoCapabilityProbes) { $null } else { Get-ReverseCapabilityState -Name $name }', b'Get-ReverseCapabilityState -Name $name'),
            (b'if ($NoCapabilityProbes) { @() } else { $capabilityNames }', b'if ($NoCapabilityProbes) { $capabilityNames } else { @() }'),
            (b"if ($definition.Name -notin @('clang', 'ld.lld'))", b"if ($definition.Name -in @('clang', 'ld.lld'))"),
        ]
        self.assertTrue(check.templates(check.prior.apply(patch_bytes, originals)))
        for old, new in mutations:
            with self.subTest(old=old):
                self.assertEqual(patch_bytes.count(old), 1)
                mutated = patch_bytes.replace(old, new)
                projected = check.prior.apply(mutated, originals)
                self.assertFalse(check.templates(projected))
                # Repin the mutated patch and projection: semantic templates must still reject it.
                pins = dict(check.PINS, **{'proposal.patch': check.prior.sha(mutated)})
                projected_pins = {n: check.prior.sha(projected[n]) for n in originals}
                data = dict(self.inputs, **{'proposal.patch': mutated})
                with patch.object(check, 'PINS', pins), patch.object(check, 'PROJECTED', projected_pins), patch.object(check.prior, 'read', side_effect=lambda p: data[next(n for n, path in self.paths.items() if path == p)]):
                    result = check.check(self.paths)
                self.assertFalse(result['local_audit'])
                self.assertNotIn('projected_sha256', result)

    def test_pin_and_drift_fail_closed(self):
        for mode in ('pin', 'missing'):
            calls = []
            def read(path):
                calls.append(path)
                if mode == 'missing' and len(calls) == 2:
                    raise OSError('secret')
                data = self.inputs[next(n for n, p in self.paths.items() if p == path)]
                if mode == 'pin' and len(calls) == 1:
                    return data + b'x'
                return data
            with self.subTest(mode=mode), patch.object(check.prior, 'read', side_effect=read):
                result = check.check(self.paths)
                self.assertFalse(result['local_audit'])
                self.assertEqual(set(result), {'passed', 'global_passed', 'local_audit', 'errors'})

    def test_post_read_drift_fail_closed(self):
        for target in ('proposal.patch', *check.prior.NAMES):
            with self.subTest(target=target):
                counts = {name: 0 for name in self.paths}
                initial = {}

                def read(path):
                    name = next(n for n, p in self.paths.items() if p == path)
                    counts[name] += 1
                    data = self.inputs[name]
                    if counts[name] == 1:
                        initial[name] = data
                    else:
                        self.assertEqual(set(initial), set(self.paths))
                        self.assertEqual({n: check.prior.sha(initial[n]) for n in initial}, check.PINS)
                        self.assertTrue(apply_spy.called)
                        self.assertTrue(templates_spy.called)
                        if name == target and counts[name] == 2:
                            return data + b'x'
                    return data

                with patch.object(check.prior, 'read', side_effect=read), \
                     patch.object(check.prior, 'apply', wraps=check.prior.apply) as apply_spy, \
                     patch.object(check, 'templates', wraps=check.templates) as templates_spy:
                    result = check.check(self.paths)
                self.assertEqual(counts, {name: 2 for name in self.paths})
                self.assertEqual(result, {'passed': False, 'global_passed': False,
                                          'local_audit': False, 'errors': ['input changed or unreadable']})

    def test_cli(self):
        for opt in ([], ['-O']):
            for args in ([], ['unexpected']):
                p = subprocess.run([sys.executable, '-B', *opt, str(check.HERE / 'check.py'), *args], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1)
                self.assertEqual(p.stderr, '')
                result = json.loads(p.stdout)
                self.assertFalse(result['passed'])
                self.assertFalse(result['global_passed'])
                self.assertEqual(result['local_audit'], not args)


if __name__ == '__main__':
    unittest.main()
