"""Offline publication verifier candidate; assumes a stable, trusted local tree."""
from pathlib import Path, PurePosixPath, PureWindowsPath
import hashlib, io, json, zipfile

ROOT = Path(__file__).resolve().parents[1]


def checked_path(name):
    if (not isinstance(name, str) or not name or '\\' in name
            or PureWindowsPath(name).drive or PurePosixPath(name).is_absolute()
            or any(part in ('', '.', '..') for part in name.split('/'))):
        raise AssertionError('non-normalized path')
    path = (ROOT / name).resolve()
    if not path.is_relative_to(ROOT):
        raise AssertionError('path outside root')
    if not path.is_file():
        raise AssertionError('not a regular file')
    return path


def main():
    manifest = json.loads((ROOT / 'publication-manifest.json').read_text(encoding='utf-8'))
    apk_info = manifest['APK']
    apk_path = checked_path(apk_info['path'])
    names, resolved = set(), set()
    apk_data = None
    for row in manifest['files']:
        path = checked_path(row['path'])
        if row['path'] in names or path in resolved:
            raise AssertionError('duplicate path or alias')
        names.add(row['path'])
        resolved.add(path)
        raw = path.read_bytes()
        if not len(raw) == row['bytes']:
            raise AssertionError(row['path'])
        if not hashlib.sha256(raw).hexdigest() == row['sha256']:
            raise AssertionError(row['path'])
        if path == apk_path:
            if (row['path'] != apk_info['path'] or row['bytes'] != apk_info['bytes']
                    or row['sha256'] != apk_info['sha256']):
                raise AssertionError('APK metadata mismatch')
            apk_data = raw
    if apk_data is None:
        raise AssertionError('APK row missing')
    firmware = [r for r in manifest['files'] if r['path'].startswith('firmware-downloads/') and r['path'].endswith('.bin')]
    if len(firmware) != 22:
        raise AssertionError('firmware count must be 22')
    if len({r['sha256'] for r in firmware}) != 22:
        raise AssertionError('firmware digests must be unique')
    with zipfile.ZipFile(io.BytesIO(apk_data)) as archive:
        if not archive.testzip() is None:
            raise AssertionError('APK member CRC failure')
        if not 'AndroidManifest.xml' in archive.namelist():
            raise AssertionError('AndroidManifest.xml missing')
    if manifest['target_ready']:
        raise AssertionError('target_ready must be false')
    if manifest['rebuilt_flashable_BIN']:
        raise AssertionError('rebuilt_flashable_BIN must be false')
    print(json.dumps({'passed': True, 'manifest_files': len(names), 'unique_original_BINs': len(firmware), 'APK_SHA256_and_member_CRC': 'passed', 'network': False, 'target_executed': False, 'flashable_rebuild_verified': False}))


if __name__ == '__main__':
    main()
