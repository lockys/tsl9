"""Compile isolated C mutants and demand a behavioral differential mismatch."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import test

HERE = Path(__file__).resolve().parent
# Each replacement is applied once to a temporary copy, never the source or image.
MUTANTS = {
    'wrapped increment': ('((unsigned)s->index + 1u)', '(uint8_t)(s->index + 1u)'),
    'wrong divisor': ('divisor + 1u : 2u', 'divisor + 2u : 2u'),
    'before-store index event': ('s->index = (uint8_t)next;\n    emit(event, context, C7E8_INDEX, next);', 'emit(event, context, C7E8_INDEX, next);\n    s->index = (uint8_t)next;'),
    'enabled secondary gate': ('if (s->config & 4u) return -1;', 'if (s->secondary) return 0;\n    if (s->config & 4u) return -1;'),
    'missing index': ('s->index = (uint8_t)next;', '/* omitted index store */'),
    'missing countdown': ('--s->countdown;', '/* omitted countdown store */'),
    'missing output': ('s->out = 1;', '/* omitted output store */'),
    'missing hook': ('if (!s->countdown) emit(event, context, C7E8_HOOK, 0);', '/* omitted hook */'),
    'reordered hook': ('emit(event, context, C7E8_COUNTDOWN, s->countdown);\n        if (!s->countdown) emit(event, context, C7E8_HOOK, 0);', 'if (!s->countdown) emit(event, context, C7E8_HOOK, 0);\n        emit(event, context, C7E8_COUNTDOWN, s->countdown);'),
    'enable equals one': ('if (!s->enabled)', 'if (s->enabled != 1)'),
    'skip same output': ('s->out = 1;\n    emit(event, context, C7E8_OUT, 1);', 'if (s->out != 1) { s->out = 1; emit(event, context, C7E8_OUT, 1); }'),
    'extra enabled write': ('divisor = s->config & 3u;', 's->enabled ^= 1;\n    divisor = s->config & 3u;'),
    'extra secondary write': ('divisor = s->config & 3u;', 's->secondary ^= 1;\n    divisor = s->config & 3u;'),
    'extra config write': ('next = ((unsigned)', 's->config ^= 8;\n    next = ((unsigned)'),
}
CASES = [(e, sec, cfg, idx, count, out)
         for e in (0, 1, 2, 255) for sec in (0, 1)
         for cfg in (0, 2, 3) for idx in (0, 1, 254, 255)
         for count in (0, 1, 2) for out in (1, 165)]


def compare(exe, code):
    data = ''.join(' '.join(map(str, case)) + '\n' for case in CASES)
    proc = subprocess.run([str(exe)], input=data, text=True, capture_output=True, check=True, timeout=30)
    lines = proc.stdout.splitlines()
    test.require(len(lines) == len(CASES), 'driver result count')
    for case, line in zip(CASES, lines):
        ev, result = line.split('|')
        observed = tuple(map(int, result.split())) + ([tuple(map(int, x.split(':'))) for x in ev.split()],)
        expected = test.run(code, case)
        if observed != expected:
            return case, observed, expected
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--compiler', default='cc', help='compiler executable (cl for MSVC)')
    parser.add_argument('--language', choices=('c', 'c++'), default='c')
    args = parser.parse_args()
    compiler = shutil.which(args.compiler)
    test.require(compiler is not None, 'compiler not found: ' + args.compiler)
    image = test.BIN.read_bytes()
    test.require(hashlib.sha256(image).hexdigest() == test.SHA, 'firmware SHA-256 mismatch')
    code = image[0xc7e8 - 0x8000:0xc8a2 - 0x8000]
    original = (HERE / 'model.c').read_text()
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        shutil.copy(HERE / 'model.h', temp)
        shutil.copy(HERE / 'driver.c', temp)
        for name, replacement in [('baseline', None)] + list(MUTANTS.items()):
            source = original
            if replacement:
                old, new = replacement
                # The output-store mutation intentionally targets the first (disabled) store.
                test.require(source.count(old) == (2 if name == 'missing output' else 1), 'mutation anchor: ' + name)
                source = source.replace(old, new, 1)
            (temp / 'model.c').write_text(source)
            exe = temp / ('model.exe' if os.name == 'nt' else 'model')
            if Path(compiler).name.lower() in ('cl', 'cl.exe'):
                cmd = [compiler, '/nologo', '/W4', '/WX', '/D_CRT_SECURE_NO_WARNINGS',
                       '/TP' if args.language == 'c++' else '/TC',
                       '/std:c++17' if args.language == 'c++' else '/std:c11',
                       'model.c', 'driver.c', '/Fe:' + str(exe)]
            else:
                cmd = [compiler, '-x', args.language, '-std=' + ('c++17' if args.language == 'c++' else 'c11'),
                       '-Wall', '-Wextra', '-Werror', 'model.c', 'driver.c', '-o', str(exe)]
            subprocess.run(cmd, cwd=temp, check=True, capture_output=True, timeout=60)
            mismatch = compare(exe, code)
            test.require((mismatch is None) if replacement is None else (mismatch is not None),
                         '%s: %s' % (name, 'baseline mismatch %r' % (mismatch,) if replacement is None else 'mutant survived'))
            print('%s: %s' % (name, 'PASS' if mismatch is None else 'killed at %r' % (mismatch[0],)), flush=True)
    print('compiler=%s language=%s python_optimized=%s' % (compiler, args.language, bool(sys.flags.optimize)))


if __name__ == '__main__':
    main()
