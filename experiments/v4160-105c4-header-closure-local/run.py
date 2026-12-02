#!/usr/bin/env python3
"""Offline compile dependency observation; generated objects are never executed."""
import base64
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
RESOURCE = CLANG.parent.parent / 'lib/clang/18/include'
HEADER = RESOURCE / 'stdint.h'
PINS = {
    ROOT / 'src/native/receive/feature_state_records.c': '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
    ROOT / 'experiments/v4160-new-leaf-turn/leaf.c': 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff',
    ROOT / 'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    CLANG: '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
    HEADER: '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34',
}
BLOCK = b'''REGION void tsl9_feature_state_records_provider_105c4(void)
{
    REGS;
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x00000003)); LIVE;
    a0 = a0 + UINT32_C(0xfffffffc); LIVE;
    a0 = (uint32_t)(a0 == UINT32_C(0)); LIVE;
    PORT(".option push\\n.option rvc\\nret\\n.option pop\\n");
    __builtin_unreachable();
}
'''


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_pins(pins):
    errors = []
    for path, expected in pins.items():
        try:
            actual = sha(path.read_bytes())
        except OSError as exc:
            errors.append('pin unreadable: ' + str(path) + ': ' + str(exc))
            continue
        if actual != expected:
            errors.append('pin mismatch: ' + str(path))
    need(not errors, '; '.join(errors))


@contextmanager
def workspace(report):
    tmp = tempfile.TemporaryDirectory(prefix='header closure ')
    try:
        yield tmp.name
    finally:
        primary = sys.exc_info()[1]
        try:
            tmp.cleanup()
        except Exception as exc:
            report['cleanup_error'] = type(exc).__name__ + ': ' + str(exc)
            if primary is None:
                raise


def parse_depfile(raw):
    """Accept a single Clang make rule; reject unsupported make syntax."""
    text = raw.decode('utf-8', 'strict')
    need('\0' not in text and '\r' not in text.replace('\r\n', ''), 'invalid depfile')
    text = re.sub(r'\\\r?\n', ' ', text).replace('\r\n', '\n')
    need(text.endswith('\n') and text.count('\n') == 1, 'expected one complete rule')
    text = text[:-1]
    words, token, separator = [], [], False
    raw_backslash, escaped_special, drive_backslash = False, False, False

    def finish_token():
        nonlocal token, raw_backslash, escaped_special, drive_backslash
        need(not (escaped_special and (raw_backslash or drive_backslash)),
             'ambiguous Windows backslash escape')
        words.append(''.join(token))
        token = []
        raw_backslash = escaped_special = drive_backslash = False

    i = 0
    while i < len(text):
        c = text[i]
        if c == '\\':
            need(i + 1 < len(text), 'trailing escape')
            nxt = text[i + 1]
            if nxt in ' \t#\\:':
                need(nxt != '\\', 'ambiguous doubled backslash')
                escaped_special = True
                token.append(nxt)
                i += 2
                continue
            raw_backslash = True
            token.append('\\')
        elif c == '$':
            need(i + 1 < len(text) and text[i + 1] == '$', 'unsupported make variable')
            token.append('$')
            i += 2
            continue
        elif c == '#':
            raise ValueError('unsupported comment')
        elif c == ':':
            drive = len(token) == 1 and token[0].isalpha() and i + 1 < len(text) and text[i + 1] in '/\\'
            if not drive:
                need(not separator and token and not words, 'invalid rule separator')
                finish_token(); separator = True
                i += 1
                continue
            drive_backslash = text[i + 1] == '\\'
            token.append(c)
        elif c in ' \t':
            if token:
                finish_token()
        else:
            token.append(c)
        i += 1
    if token:
        finish_token()
    need(separator and len(words) >= 2, 'missing target or dependencies')
    return words[0], words[1:]


def canonical(path, cwd):
    p = Path(path)
    if not p.is_absolute():
        p = cwd / p
    return os.path.normcase(str(p.resolve(strict=True)))


def validate(raw, cwd, target, allowed):
    name, deps = parse_depfile(raw)
    # The object may be absent on failure, but successful compilations must produce it.
    need(canonical(name, cwd) == canonical(target, cwd), 'unexpected target')
    actual = [canonical(p, cwd) for p in deps]
    expected = [canonical(p, cwd) for p in allowed]
    need(len(set(actual)) == len(actual), 'duplicate dependency')
    need(set(actual) == set(expected), 'dependency set mismatch: ' + repr(actual))
    return actual


def run(report):
    need(os.name == 'nt', 'Windows host required')
    check_pins(PINS)
    source = (ROOT / 'src/native/receive/feature_state_records.c').read_bytes()
    leaf = (ROOT / 'experiments/v4160-new-leaf-turn/leaf.c').read_bytes()
    need(source.count(BLOCK) == 1, 'split block count')
    split = source.replace(BLOCK, b'', 1)
    profiles = json.loads((ROOT / 'src/source-build-manifest.json').read_bytes())['code_profiles']['queue-consumer-a0-a5']
    need(set(profiles) == {'c', 'cpp'} and all(type(profiles[x]) is list and all(type(y) is str for y in profiles[x]) for x in profiles), 'invalid profiles')
    report.update(pins={str(p): h for p, h in PINS.items()}, split_sha256=sha(split), profiles=profiles)
    with workspace(report) as tmp:
        cwd = Path(tmp)
        report['workspace'] = str(cwd)
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        report['environment'] = env
        snapshots = {}
        try:
            for language in ('c', 'cpp'):
                for name, data in (('owner', source), ('split', split), ('leaf', leaf)):
                    folder = cwd / language / name
                    folder.mkdir(parents=True)
                    src = folder / ('leaf.c' if name == 'leaf' else 'feature_state_records.c')
                    src.write_bytes(data)
                    snapshots[src] = sha(data)
                    out, dep = folder / 'output.o', folder / 'output.d'
                    # Clang writes path arguments into make depfiles. Forward slashes
                    # disambiguate Windows separators from make's backslash escapes.
                    extra = ['-Dleaf=tsl9_feature_state_records_provider_105c4', '-nostdinc'] if name == 'leaf' else ['-nostdinc', '-isystem', RESOURCE.as_posix()]
                    argv = [CLANG.as_posix(), *profiles[language], *extra, '-MD', '-MF', dep.as_posix(), '-c', src.as_posix(), '-o', out.as_posix()]
                    entry = {'language': language, 'case': name, 'argv': argv, 'cwd': str(cwd)}
                    report['cases'].append(entry)
                    check_pins(PINS); check_pins(snapshots)
                    raw = None
                    dep_error = None
                    try:
                        try:
                            result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=90, shell=False)
                        except subprocess.TimeoutExpired as exc:
                            entry.update(exit=None, stdout_base64=base64.b64encode(exc.stdout or b'').decode(), stderr_base64=base64.b64encode(exc.stderr or b'').decode(), error='timeout')
                            raise
                    finally:
                        try:
                            raw = dep.read_bytes()
                            entry['depfile_base64'] = base64.b64encode(raw).decode()
                        except OSError as exc:
                            dep_error = exc
                            entry['depfile_error'] = type(exc).__name__ + ': ' + str(exc)
                    entry.update(exit=result.returncode, stdout_base64=base64.b64encode(result.stdout).decode(), stderr_base64=base64.b64encode(result.stderr).decode())
                    need(result.returncode == 0, 'compiler failed')
                    check_pins(PINS); check_pins(snapshots)
                    if dep_error is not None:
                        raise dep_error
                    entry['dependencies'] = validate(raw, cwd, out, [src] + ([] if name == 'leaf' else [HEADER]))
                    entry['object_sha256'] = sha(out.read_bytes())
        finally:
            primary = sys.exc_info()[1]
            post_errors = []
            for pins in (PINS, snapshots):
                try:
                    check_pins(pins)
                except Exception as exc:
                    post_errors.append(type(exc).__name__ + ': ' + str(exc))
            if post_errors:
                report['post_pin_errors'] = post_errors
                if primary is None:
                    raise ValueError('post-pin check failed: ' + '; '.join(post_errors))
    report['status'] = 'PASS'


if __name__ == '__main__':
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'cases': [], 'python_optimization': sys.flags.optimize,
              'scope': 'Diagnostic compile flags differ from formal profile; no historic identity, target ABI, or full BIN claim. Depfiles cover preprocessing inputs only; pre/post hashes cannot exclude transient mutation.'}
    try:
        run(report)
    except Exception as exc:
        report['error'] = type(exc).__name__ + ': ' + str(exc)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report['status'] == 'PASS' else 1)
