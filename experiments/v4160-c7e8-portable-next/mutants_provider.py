"""Compile provider mutants in an external temporary directory and require mismatches."""
import argparse
import hashlib
import itertools
from pathlib import Path
import shutil
import subprocess
import tempfile
import test

HERE = Path(__file__).resolve().parent
MUTANTS = {
    'wrong 8202 argument': ('event(s, 5, out_address);', 'event(s, 5, out_address + 1u);'),
    'inverted provider return': ('if (!ret) {', 'if (ret) {'),
    'inverted stack byte': ('if (byte) {', 'if (!byte) {'),
    'wrong notify value': ('event(s, 7, next ? 2 : 1);', 'event(s, 7, next ? 1 : 2);'),
    'missing finalizer': ('event(s, 8, byte);', '/* omitted */'),
    'late index event': ('s->index = (uint8_t)next; event(s, 1, next);', 'event(s, 1, next); s->index = (uint8_t)next;'),
    'missing callback effect': ('if (effects) s->countdown = 7;', '/* omitted */'),
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--compiler', default='cl')
    p.add_argument('--language', choices=('c', 'c++'), default='c')
    args = p.parse_args()
    compiler = shutil.which(args.compiler)
    test.require(compiler is not None, 'compiler not found')
    image = test.BIN.read_bytes()
    test.require(hashlib.sha256(image).hexdigest() == test.SHA, 'firmware SHA-256 mismatch')
    code = image[0x47e8:0x48a2]
    cases = list(itertools.product((1,), (0,), (4, 5, 6, 7), (0, 1, 255), (0, 1, 2), (165,), (0, 1), (0, 1), (0, 1)))
    data = ''.join(' '.join(map(str, c)) + '\n' for c in cases)
    expected = [test.run(code, c[:6], c[6:]) for c in cases]
    original = (HERE / 'provider.c').read_text()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copy(HERE / 'model.h', root)
        for name, change in [('baseline', None)] + list(MUTANTS.items()):
            source = original
            if change:
                old, new = change
                test.require(source.count(old) == 1, 'mutation anchor ' + name)
                source = source.replace(old, new)
            (root / 'provider.c').write_text(source)
            exe = root / 'provider.exe'
            if Path(compiler).name.lower() in ('cl', 'cl.exe'):
                cmd = [compiler, '/nologo', '/W4', '/WX', '/D_CRT_SECURE_NO_WARNINGS',
                       '/TP' if args.language == 'c++' else '/TC',
                       '/std:c++17' if args.language == 'c++' else '/std:c11', 'provider.c', '/Fe:' + str(exe)]
            else:
                cmd = [compiler, '-x', args.language, '-std=' + ('c++17' if args.language == 'c++' else 'c11'), '-Wall', '-Wextra', '-Werror', 'provider.c', '-o', str(exe)]
            subprocess.run(cmd, cwd=root, check=True, capture_output=True)
            proc = subprocess.run([str(exe)], input=data, text=True, capture_output=True, check=True)
            lines = proc.stdout.splitlines()
            test.require(len(lines) == len(cases), 'result count')
            actual = []
            for line in lines:
                ev, result = line.split('|')
                actual.append(tuple(map(int, result.split())) + ([tuple(map(int, x.split(':'))) for x in ev.split()],))
            mismatch = next((c for c, a, b in zip(cases, actual, expected) if a != b), None)
            test.require((mismatch is None) if change is None else (mismatch is not None), name + ' failed mutation control')
            print(name, 'PASS' if mismatch is None else 'killed at %r' % (mismatch,))


if __name__ == '__main__':
    main()
