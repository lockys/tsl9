import errno
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import audit


class RealTreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = audit.load_reviewed(audit.PROOF, audit.PROOF.read_bytes())
        cls.mat = audit.load_reviewed(audit.MATERIALIZER, audit.MATERIALIZER.read_bytes())
        cls.tree, cls.inv, cls.prep = cls.proof['load']()
        cls.candidate = cls.proof['model'](cls.tree, cls.prep)

    def test_model_guards_without_outer_hash(self):
        tree, inv, prep = self.tree, self.inv, self.prep
        broken = dict(tree)
        broken.pop(next(iter(broken)))
        with self.assertRaisesRegex(ValueError, '^baseline paths$'):
            self.proof['validate_baseline'](broken, inv)
        broken = dict(tree)
        key = next(iter(broken))
        broken[key] += b'x'
        with self.assertRaisesRegex(ValueError, '^baseline bytes: '):
            self.proof['validate_baseline'](broken, inv)
        candidate = dict(self.candidate)
        candidate.pop(prep['LEAF_PATH'])
        with self.assertRaisesRegex(ValueError, '^candidate paths$'):
            self.proof['compare'](tree, candidate, prep)
        candidate = dict(self.candidate)
        candidate[prep['LEAF_PATH']] += b'x'
        with self.assertRaisesRegex(ValueError, '^candidate bytes: '):
            self.proof['compare'](tree, candidate, prep)
        source = tree[prep['SOURCE']].replace(prep['OLD_10408'], prep['NEIGHBOR'], 1)
        with self.assertRaisesRegex(ValueError, '^10402 original block count$'):
            self.proof['transform'](source.replace(prep['OLD'], b''), prep)

    def test_real_tree_disk_mutations_and_collision(self):
        mat = self.mat
        with tempfile.TemporaryDirectory(prefix='nine-test-') as tmp:
            frozen = mat['materialize'](tmp, self.candidate.items())
            root = Path(tmp)
            name = self.prep['LEAF_PATH']
            file = root.joinpath(*name.split('/'))
            data = file.read_bytes()
            file.unlink()
            with self.assertRaisesRegex(ValueError, '^inventory mismatch$'):
                mat['verify'](root, frozen.items())
            file.write_bytes(data)
            extra = root / 'unexpected'
            extra.write_bytes(b'x')
            with self.assertRaisesRegex(ValueError, '^unexpected or changed file$'):
                mat['verify'](root, frozen.items())
            extra.unlink()
            file.write_bytes(bytes([data[0] ^ 1]) + data[1:])
            with self.assertRaisesRegex(ValueError, '^unexpected or changed file$'):
                mat['verify'](root, frozen.items())
        entries = list(self.candidate.items())
        entries.append((name.upper(), b'x'))
        with self.assertRaisesRegex(ValueError, '^duplicate, case or file/directory collision$'):
            mat['validate'](entries)

    def test_symlink(self):
        with tempfile.TemporaryDirectory(prefix='nine-test-') as tmp:
            root = Path(tmp)
            self.mat['materialize'](root, self.candidate.items())
            link = root / 'link'
            try:
                link.symlink_to(root / self.prep['LEAF_PATH'])
            except OSError as exc:
                if ((os.name == 'nt' and getattr(exc, 'winerror', None) == 1314)
                    or (os.name != 'nt' and exc.errno in (errno.ENOTSUP, errno.EOPNOTSUPP, errno.EPERM, errno.EACCES))):
                    self.skipTest('symlink unavailable: ' + str(exc))
                raise
            with self.assertRaisesRegex(ValueError, '^symlink or reparse point$'):
                self.mat['verify'](root, self.candidate.items())

    def test_pinned_exec_and_snapshot_guard(self):
        raw = audit.PROOF.read_bytes()
        with self.assertRaisesRegex(ValueError, '^dependency pin: '):
            audit.load_reviewed(audit.PROOF, raw + b'\n')
        real_snapshot = audit.snapshot
        calls = []
        def changed(proof):
            result = real_snapshot(proof)
            calls.append(1)
            if len(calls) == 2:
                result[0][str(audit.PROOF)] += b'x'
            return result
        with mock.patch.object(audit, 'snapshot', side_effect=changed):
            with self.assertRaisesRegex(ValueError, '^dependency snapshot changed$'):
                audit.run()


if __name__ == '__main__':
    unittest.main()
