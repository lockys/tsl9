"""Compare host candidates with raw firmware in the bounded RV32 interpreter."""
import argparse
import ctypes
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('oracle', HERE / 'oracle.py')
o = importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def effects(idx, tag, mode):
    # The provider's fixed write count is independent of n. It can cross a slot.
    if not mode:
        return []
    count = 9 if idx < 31 * 12 else 8
    return [(idx + 3 + i, ((tag >> 8) + i * 17) & 255) for i in range(count)] + [
        (idx, 0x77), (idx + 11, 0x88), ((idx + 19) % 384, (tag >> 24) & 255)]


class ObservedCPU(o.CPU):
    def run_producer(self, ident, length, tag, mode):
        self.reg[10:14] = [ident, o.SOURCE, length, tag]
        stop = self.run(0x12bc8, {o.PROVIDER, o.RETURN})
        observed = []
        if stop == o.PROVIDER:
            dest, src, n, a3 = self.reg[10:14]
            idx = dest - o.QUEUE - 3
            observed.append((idx, src, n, a3, self.queue()))
            for offset, val in effects(idx, a3, mode):
                self.mem(o.QUEUE + offset, 1, val)
            # Synthetic provider returns normally, preserving registers.
            self.run(self.reg[1], {o.RETURN})
        return observed


def build(directory, compiler, family, language, source, name):
    src = directory / (name + '.c')
    src.write_text(source, encoding='utf-8')
    dll = directory / (name + ('.dll' if os.name == 'nt' else '.dylib' if sys.platform == 'darwin' else '.so'))
    if family == 'msvc':
        args = [compiler, '/nologo', '/W4', '/WX', '/LD', '/TC' if language == 'c' else '/TP',
                '/std:c11' if language == 'c' else '/std:c++17', str(src), '/Fe:' + str(dll),
                '/link', '/IMPLIB:' + str(directory / (name + '.lib'))]
    else:
        args = [compiler, '-shared', '-fPIC', '-x', 'c' if language == 'c' else 'c++',
                '-std=c11' if language == 'c' else '-std=c++17', '-Wall', '-Wextra', '-Werror',
                str(src), '-o', str(dll)]
    env = dict(os.environ, TEMP=str(directory), TMP=str(directory), TMPDIR=str(directory))
    subprocess.run(args, cwd=directory, env=env, check=True)
    return dll


def exercise_loaded(lib, dll, image, mutant_field=None):
    bytep = ctypes.POINTER(ctypes.c_uint8)
    callback_type = ctypes.CFUNCTYPE(None, bytep, bytep, ctypes.c_uint32, ctypes.c_uint32)
    lib.producer.argtypes = [bytep, ctypes.c_uint32, bytep, ctypes.c_uint32, ctypes.c_uint32, callback_type]
    lib.producer.restype = None
    count = 0
    for free in range(33):
        for ident in (0, 1, 0x7ff, 0x10000, 0x10123, 0xffffffff):
            for length in (0, 1, 8, 9, 255, 256):
                for tag in (0x1234, 0xa5bc1234):
                    for mode in (False, True):
                        before = o.fixture(32)
                        if free < 32:
                            before[free * 12:free * 12 + 2] = b'\0\0'
                            # Additional holes separated by occupied slots.
                            for hole in range(free + 2, 32, 3):
                                before[hole * 12:hole * 12 + 2] = b'\0\0'
                        cpu = ObservedCPU(image, before)
                        expected_calls = cpu.run_producer(ident, length, tag, mode)
                        arr = (ctypes.c_uint8 * 384).from_buffer_copy(before)
                        src = (ctypes.c_uint8 * 1)(0xa5)
                        observed = []

                        @callback_type
                        def provider(dest, source, n, a3):
                            idx = ctypes.addressof(dest.contents) - ctypes.addressof(arr) - 3
                            source_addr = o.SOURCE if ctypes.addressof(source.contents) == ctypes.addressof(src) else -1
                            observed.append((idx, source_addr, n, a3, bytes(arr)))
                            for offset, val in effects(idx, a3, mode):
                                arr[offset] = val

                        lib.producer(arr, ident, src, length, tag, provider)
                        label = 'free=%d id=%#x length=%d tag=%#x mode=%s' % (free, ident, length, tag, mode)
                        require(bytes(arr) == cpu.queue(), 'queue mismatch ' + label)
                        if mutant_field and expected_calls:
                            require(len(observed) == 1, 'mutation changed call count')
                            actual = observed[0]
                            expected = expected_calls[0]
                            require(all(actual[i] == expected[i] for i in range(5) if i != mutant_field), 'unrelated callback field changed')
                            require(actual[mutant_field] == (expected[mutant_field] ^ 0x10000), 'expected high-bit mutation not detected')
                            print('PASS %s: callback argument high-bit mutation detected (%s)' % (dll.name, label))
                            return
                        require(observed == expected_calls, 'provider mismatch ' + label)
                        require(len(observed) == (free < 32), 'call count ' + label)
                        count += 1
    require(mutant_field is None, 'callback argument mutation survived')
    print('PASS %s: %d differential cases' % (dll.name, count))


def exercise(dll, image, mutant_field=None):
    lib = ctypes.CDLL(str(dll))
    try:
        return exercise_loaded(lib, dll, image, mutant_field)
    finally:
        if os.name == 'nt':
            ctypes.windll.kernel32.FreeLibrary.argtypes = [ctypes.c_void_p]
            ctypes.windll.kernel32.FreeLibrary.restype = ctypes.c_int
            require(ctypes.windll.kernel32.FreeLibrary(lib._handle) != 0, 'FreeLibrary failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bin', type=Path, help='original decoded firmware BIN')
    parser.add_argument('--compiler', default=os.environ.get('CC'), help='compiler executable; overrides CC')
    parser.add_argument('--family', choices=('msvc', 'gcc'), required=True, help='compiler command-line family')
    args = parser.parse_args()
    require(bool(args.compiler), 'supply --compiler or set CC to a compiler executable')
    compiler = shutil.which(args.compiler)
    require(compiler is not None, 'compiler not found: ' + args.compiler)
    compiler = str(Path(compiler).resolve())
    image = args.bin.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'firmware identity mismatch')
    o.verify(image)
    source = (HERE / 'producer.c').read_text(encoding='utf-8')
    call = 'provider(slot + 3, source, length, tag);'
    require(source.count(call) == 1, 'mutation source pin mismatch')
    mutants = [('tag', 'provider(slot + 3, source, length, tag ^ 0x10000u);', 3),
               ('length', 'provider(slot + 3, source, length ^ 0x10000u, tag);', 2)]
    with tempfile.TemporaryDirectory(prefix='v4160-producer-') as tmp:
        directory = Path(tmp)
        for language in ('c', 'cpp'):
            exercise(build(directory, compiler, args.family, language, source, 'producer_' + language), image)
            for name, replacement, field in mutants:
                mutant = source.replace(call, replacement)
                exercise(build(directory, compiler, args.family, language, mutant, 'mutant_' + language + '_' + name), image, field)


if __name__ == '__main__':
    main()
