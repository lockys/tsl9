from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GUARD = ROOT / 'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'
GUARD_PIN = '76c6d512164da18cd0fc4641940301f2df2362251c584de0e6b049c21d0ad189'
HELPER = ROOT / 'scripts/portable_verify.py'
SOURCES = ('model.c', 'test.c', 'model.h')
MUTATIONS = [
    ('wrap', 'a4 + UINT32_C(1)', 'a4 == UINT32_MAX ? a4 : a4 + UINT32_C(1)'),
    ('comparison', 'a1 != r.a4', 'a1 == r.a4'),
    ('signedness', 'a1 != r.a4', '(a1 ^ UINT32_C(0x80000000)) < (r.a4 ^ UINT32_C(0x80000000))'),
    ('order', 'r.a5 = a5 + UINT32_C(1);', 'r.a5 = a1 == r.a4 ? a5 : a5 + UINT32_C(1);'),
]

EXPECTED_MISMATCH = {
    'wrap': b'mismatch 65535 0 0',
    'comparison': b'mismatch 0 0 0',
    'signedness': b'mismatch 0 2 0',
    'order': b'mismatch 0 0 0',
}

def check_result(result, name):
    if name == 'model':
        require(result.returncode == 0 and result.stdout == b'1048576 cases passed' + os.linesep.encode() and not result.stderr, 'model failed')
    else:
        require(result.returncode == 1 and not result.stdout and
                result.stderr == EXPECTED_MISMATCH[name] + os.linesep.encode(),
                'mutant not rejected by oracle: ' + name)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def command(argv, cwd, env):
    argv = [str(x) for x in argv]
    print('argv:', json.dumps(argv), flush=True)
    p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=120)
    print('exit:', p.returncode, 'stdout:', json.dumps(p.stdout.decode('latin-1')),
          'stderr:', json.dumps(p.stderr.decode('latin-1')), flush=True)
    return p

def run_host(guard, exe, cwd, env):
    before = guard['host_executable'](exe)
    print('host check before:', json.dumps(before, sort_keys=True), flush=True)
    try:
        return command([exe], cwd, env)
    finally:
        after = guard['host_executable'](exe)
        print('host check after:', json.dumps(after, sort_keys=True), flush=True)
        require(before == after, 'host executable changed during execution')

def check_evidence():
    fw = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    data = fw.read_bytes()
    require(len(data) == 76800 and sha(data) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'unexpected BIN')
    require(data[0xca96:0xca9e] == bytes.fromhex('05078507e39ee590'), 'instruction bytes differ')
    payload = json.loads((ROOT / 'src/native/tx_candidate/full-image-payload.json').read_bytes())
    ranges = [r for r in payload['ranges'] if r['start'] == 0x14056 and r['end'] == 0x14c8a]
    require(len(ranges) == 1, 'payload range missing or ambiguous')
    r = ranges[0]
    raw = bytes.fromhex(r['hex'])
    require(len(raw) == r['end'] - r['start'] and sha(raw) == r['sha256'] and raw == data[0xc056:0xcc8a], 'payload differs from BIN')

def verify():
    check_evidence()
    guard_bytes = GUARD.read_bytes()
    require(sha(guard_bytes) == GUARD_PIN, 'host guard pin mismatch')
    helper_bytes = HELPER.read_bytes()
    sources = {name: (HERE / name).read_bytes() for name in SOURCES}
    identities = {name: sha(value) for name, value in sources.items()}
    print('observed source SHA-256:', json.dumps(identities, sort_keys=True))
    print('guard SHA-256:', sha(guard_bytes), 'observed compiler helper SHA-256:', sha(helper_bytes), flush=True)
    try:
        # Execute exactly the checked guard bytes, not a second path read.
        guard = {'__file__': str(GUARD), '__name__': 'opaque_host_guard'}
        exec(compile(guard_bytes, str(GUARD), 'exec'), guard)
        # Import the already observed helper bytes, avoiding runpy/pycache writes.
        helper = {'__file__': str(HELPER), '__name__': 'opaque_compiler_helper'}
        exec(compile(helper_bytes, str(HELPER), 'exec'), helper)
        with tempfile.TemporaryDirectory(prefix='opaque-next-') as td:
            temp = Path(td)
            for lang in ('c', 'cpp'):
                cc, env, msvc = helper['compiler_for'](lang)
                cc = Path(cc).resolve()
                compiler_pin = sha(cc.read_bytes())
                env = dict(env, TMP=td, TEMP=td, TMPDIR=td)
                version = command([cc, '/Bv', '/?'] if msvc else [cc, '--version'], temp, env)
                require(version.returncode == 0, 'compiler version failed')
                print('compiler SHA-256:', compiler_pin, flush=True)
                for name, old, new in [('model', '', '')] + MUTATIONS:
                    text = sources['model.c'].decode('utf-8')
                    if name != 'model':
                        require(text.count(old) == 1, 'mutation anchor not unique: ' + name)
                        text = text.replace(old, new)
                    folder = temp / (lang + '-' + name)
                    folder.mkdir()
                    ext = '.c' if lang == 'c' else '.cpp'
                    (folder / ('model' + ext)).write_bytes(text.encode('utf-8'))
                    (folder / ('test' + ext)).write_bytes(sources['test.c'])
                    (folder / 'model.h').write_bytes(sources['model.h'])
                    exe = folder / ('test.exe' if os.name == 'nt' else 'test')
                    files = [folder / ('model' + ext), folder / ('test' + ext)]
                    if msvc:
                        cmd = [cc, '/nologo', '/W4', '/WX', '/TP' if lang == 'cpp' else '/TC', '/std:c++17' if lang == 'cpp' else '/std:c11', *files, '/Fe:' + str(exe)]
                    else:
                        cmd = [cc, '-std=c++17' if lang == 'cpp' else '-std=c11', '-Wall', '-Wextra', '-Werror', *([] if lang == 'cpp' else ['-Wstrict-prototypes']), *files, '-o', exe]
                    print('case:', lang, name, flush=True)
                    built = command(cmd, folder, env)
                    require(built.returncode == 0 and not built.stderr, 'compilation failed or stderr not empty: ' + name)
                    check_result(run_host(guard, exe, folder, env), name)
                require(sha(cc.read_bytes()) == compiler_pin, 'compiler changed')
            # Compile each translation unit in its own language, then link with C++.
            cpp, cpp_env, cpp_msvc = helper['compiler_for']('cpp')
            cpp = Path(cpp).resolve()
            cpp_pin = sha(cpp.read_bytes())
            for model_lang, test_lang in (('c', 'cpp'), ('cpp', 'c')):
                folder = temp / ('mixed-' + model_lang)
                folder.mkdir()
                (folder / 'model.h').write_bytes(sources['model.h'])
                objects = []
                for unit, lang in (('model', model_lang), ('test', test_lang)):
                    cc, env, msvc = helper['compiler_for'](lang)
                    cc = Path(cc).resolve()
                    pin = sha(cc.read_bytes())
                    env = dict(env, TMP=td, TEMP=td, TMPDIR=td)
                    source = folder / (unit + ('.c' if lang == 'c' else '.cpp'))
                    source.write_bytes(sources[unit + '.c'])
                    obj = folder / (unit + ('.obj' if msvc else '.o'))
                    if msvc:
                        cmd = [cc, '/nologo', '/W4', '/WX', '/TP' if lang == 'cpp' else '/TC', '/std:c++17' if lang == 'cpp' else '/std:c11', '/c', source, '/Fo' + str(obj)]
                    else:
                        cmd = [cc, '-std=c++17' if lang == 'cpp' else '-std=c11', '-Wall', '-Wextra', '-Werror', *([] if lang == 'cpp' else ['-Wstrict-prototypes']), '-c', source, '-o', obj]
                    built = command(cmd, folder, env)
                    require(built.returncode == 0 and not built.stderr, 'mixed compilation failed or stderr not empty')
                    require(sha(cc.read_bytes()) == pin, 'compiler changed')
                    objects.append(obj)
                exe = folder / ('test.exe' if os.name == 'nt' else 'test')
                env = dict(cpp_env, TMP=td, TEMP=td, TMPDIR=td)
                cmd = [cpp, '/nologo', *objects, '/Fe:' + str(exe)] if cpp_msvc else [cpp, *objects, '-o', exe]
                built = command(cmd, folder, env)
                require(built.returncode == 0 and not built.stderr, 'mixed link failed or stderr not empty')
                check_result(run_host(guard, exe, folder, env), 'model')
            require(sha(cpp.read_bytes()) == cpp_pin, 'compiler changed')
    finally:
        require(GUARD.read_bytes() == guard_bytes and HELPER.read_bytes() == helper_bytes, 'guard/helper changed')
        for name, data in sources.items():
            require((HERE / name).read_bytes() == data, 'source changed: ' + name)
        print('original source and helper bytes unchanged', flush=True)
    print('C and C++ tests completed; BIN identity and specified payload range verified; no BIN executed', flush=True)

def main():
    try:
        verify()
    except Exception as exc:
        print('verification stopped:', exc, file=sys.stderr, flush=True)
    print('overall status: FAIL-CLOSED (not deployable)', file=sys.stderr, flush=True)
    return 1

if __name__ == '__main__':
    sys.exit(main())
