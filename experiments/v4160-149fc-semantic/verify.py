from pathlib import Path
import hashlib, os, runpy, subprocess, tempfile

here = Path(__file__).resolve().parent
root = here.parents[1]
fw = root / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
data = fw.read_bytes()
if hashlib.sha256(data).hexdigest() != '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':
    raise RuntimeError('BIN SHA-256 mismatch')
expected = bytes.fromhex('0345040011479307f5ff93f7f70f6364f700ef607fce034604009305200a6ff00ff0')
def baseline(b): return b[0xc9fc:0xca1e] == expected
if not baseline(data):
    raise RuntimeError('baseline bytes mismatch')
mutated = bytearray(data); mutated[0xc9fc] ^= 1
if baseline(mutated):
    raise RuntimeError('baseline accepted byte mutation')

guard = runpy.run_path(str(root / 'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'))
cc, env, msvc = guard['host_tools'](root).compiler_for('c')
source = (here / 'model.c').read_text()
mutations = [('a0 <= 5', 'a0 < 5', 'failure at 5 case 0'),
             ('a0 >= 1', 'a0 >= 0', 'failure at 0 case 0'),
             ('0xa2, *byte', '0xa2, (uint8_t)a0', 'failure at 1 case 0'),
             ('a0 = call(a0, context);', '(void)call(a0, context);', 'failure at 1 case 0')]
mutants = []
for old, new, failure in mutations:
    if source.count(old) != 1:
        raise RuntimeError(f'mutation target not unique: {old}')
    mutants.append(source.replace(old, new))
with tempfile.TemporaryDirectory(prefix='v4160-model-') as td:
    temp = Path(td)
    for i, code in enumerate([source] + mutants):
        src = temp / 'variant.c'; src.write_text(code)
        exe = temp / 'check.exe'
        if msvc:
            cmd = [str(cc), '/nologo', '/W4', '/std:c11', '/I' + str(here), str(src), str(here / 'test.c'), '/Fe:' + str(exe)]
        else:
            cmd = [str(cc), '-std=c11', '-Wall', '-Wextra', '-I', str(here), str(src), str(here / 'test.c'), '-o', str(exe)]
        subprocess.run(cmd, cwd=temp, env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        result = subprocess.run([str(exe)], cwd=temp, env=env, capture_output=True, text=True)
        if i == 0:
            if result.returncode != 0:
                raise RuntimeError(f'model failed: {result.returncode}, {result.stdout!r}, {result.stderr!r}')
        elif result.returncode != 1 or result.stderr.strip() != mutations[i - 1][2] or result.stdout:
            raise RuntimeError(f'mutant {i} unexpected result: {result.returncode}, {result.stdout!r}, {result.stderr!r}')
        print('model passed' if i == 0 else f'mutant {i} rejected', (result.stdout + result.stderr).strip())
print('original BIN identity, 34 baseline bytes and byte mutation passed')
