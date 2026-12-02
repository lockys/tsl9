"""Synthetic subprocess tests; no real publication artifacts are opened."""
import ast
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def apk(with_manifest=True):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_STORED) as z:
        z.writestr('AndroidManifest.xml' if with_manifest else 'other.xml', b'fake-xml')
    return out.getvalue()


def fixture(root):
    (root / 'scripts').mkdir()
    (root / 'scripts/verify.py').write_bytes((HERE / 'candidate.py').read_bytes())
    (root / 'firmware-downloads').mkdir()
    rows = []
    for i in range(22):
        name = 'firmware-downloads/fake%02d.bin' % i
        data = ('fake-%02d' % i).encode()
        (root / name).write_bytes(data)
        rows.append(dict(path=name, bytes=len(data), sha256=digest(data)))
    data = apk()
    (root / 'fake.apk').write_bytes(data)
    info = dict(path='fake.apk', bytes=len(data), sha256=digest(data), original_download_name='fake.apk')
    rows.append({k: info[k] for k in ('path', 'bytes', 'sha256')})
    return dict(files=rows, APK=info, target_ready=False, rebuilt_flashable_BIN=False)


def replace_apk(root, m, data):
    (root / 'fake.apk').write_bytes(data)
    for item in (m['APK'], m['files'][-1]):
        item.update(bytes=len(data), sha256=digest(data))


def mutate(root, m, case, outside):
    rows, info = m['files'], m['APK']
    if case == 'row_outside': rows[0]['path'] = '../outside.bin'
    elif case == 'apk_outside': info['path'] = str(outside)
    elif case == 'apk_dot': info['path'] = './fake.apk'
    elif case == 'apk_parent': info['path'] = 'firmware-downloads/../fake.apk'
    elif case == 'row_dot': rows[-1]['path'] = './fake.apk'
    elif case == 'duplicate': rows.append(copy.deepcopy(rows[-1]))
    elif case == 'alias':
        (root / 'alias.apk').symlink_to(root / 'fake.apk')
        rows.append(dict(rows[-1], path='alias.apk'))
    elif case == 'symlink_escape':
        (root / 'escape.apk').symlink_to(outside)
        info['path'] = 'escape.apk'
    elif case == 'directory': info['path'] = 'firmware-downloads'
    elif case == 'missing': rows.pop()
    elif case == 'different_path':
        (root / 'other.apk').write_bytes((root / 'fake.apk').read_bytes())
        info['path'] = 'other.apk'
    elif case == 'apk_size': info['bytes'] += 1
    elif case == 'apk_sha': info['sha256'] = '0' * 64
    elif case == 'row_size': rows[-1]['bytes'] += 1
    elif case == 'row_sha': rows[-1]['sha256'] = '0' * 64
    elif case == 'file_size': rows[0]['bytes'] += 1
    elif case == 'file_sha': rows[0]['sha256'] = '0' * 64
    elif case == 'count': del rows[0]
    elif case == 'unique_sha':
        (root / rows[1]['path']).write_bytes((root / rows[0]['path']).read_bytes())
        rows[1]['sha256'] = rows[0]['sha256']
    elif case == 'crc': replace_apk(root, m, apk().replace(b'fake-xml', b'Fake-xml', 1))
    elif case == 'android_manifest': replace_apk(root, m, apk(False))
    elif case in ('target_ready', 'rebuilt_flashable_BIN'): m[case] = True
    else: raise ValueError(case)


class Tests(unittest.TestCase):
    def test_no_assert(self):
        tree = ast.parse((HERE / 'candidate.py').read_text(encoding='utf-8'))
        self.assertFalse(any(isinstance(n, ast.Assert) for n in ast.walk(tree)))

    def test_cli(self):
        cases = {'row_outside': 'non-normalized path', 'apk_outside': 'non-normalized path',
                 'apk_dot': 'non-normalized path', 'apk_parent': 'non-normalized path',
                 'row_dot': 'non-normalized path', 'duplicate': 'duplicate path or alias',
                 'alias': 'duplicate path or alias', 'symlink_escape': 'path outside root',
                 'directory': 'not a regular file', 'missing': 'APK row missing',
                 'different_path': 'APK row missing', 'apk_size': 'APK metadata mismatch',
                 'apk_sha': 'APK metadata mismatch', 'row_size': 'fake.apk', 'row_sha': 'fake.apk',
                 'file_size': 'firmware-downloads/fake00.bin', 'file_sha': 'firmware-downloads/fake00.bin', 'count': 'firmware count must be 22',
                 'unique_sha': 'firmware digests must be unique', 'crc': 'APK member CRC failure',
                 'android_manifest': 'AndroidManifest.xml missing', 'target_ready': 'target_ready must be false',
                 'rebuilt_flashable_BIN': 'rebuilt_flashable_BIN must be false'}
        for flags in (['-I', '-S', '-B'], ['-I', '-S', '-OB']):
            for case in ['positive', *cases]:
                with self.subTest(flags=flags, case=case), tempfile.TemporaryDirectory() as tmp:
                    base = Path(tmp)
                    root = base / 'root'
                    root.mkdir()
                    outside = base / 'outside.apk'
                    outside.write_bytes(apk())
                    m = fixture(root)
                    if case != 'positive':
                        try:
                            mutate(root, m, case, outside)
                        except OSError as e:
                            if case in ('alias', 'symlink_escape'):
                                self.skipTest('symlink creation unavailable: %s' % e)
                            raise
                    (root / 'publication-manifest.json').write_text(json.dumps(m), encoding='utf-8')
                    p = subprocess.run([sys.executable, *flags, str(root / 'scripts/verify.py')],
                                       capture_output=True, text=True, timeout=15)
                    if case == 'positive':
                        self.assertEqual(p.returncode, 0, p.stderr)
                        self.assertTrue(json.loads(p.stdout)['passed'])
                    else:
                        self.assertNotEqual(p.returncode, 0, case)
                        self.assertEqual(p.stderr.splitlines()[-1], 'AssertionError: ' + cases[case])
                        self.assertNotIn('"passed": true', p.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
