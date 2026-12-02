"""Compare host candidates with raw firmware in the bounded RV32 interpreter."""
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
ROOT = HERE.parent.parent
spec = importlib.util.spec_from_file_location('oracle', ROOT / 'analysis/test_v4160_zero_id_queue_cpu.py')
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


def build(directory):
    for name in ('producer.c', 'build.bat'):
        shutil.copy2(HERE / name, directory / name)
    env = dict(os.environ, TEMP=str(directory), TMP=str(directory))
    subprocess.run(['cmd.exe', '/d', '/c', '.\\build.bat'], cwd=directory, env=env, check=True)


def exercise(dll, image):
    lib = ctypes.CDLL(str(dll))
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
                        require(observed == expected_calls, 'provider mismatch ' + label)
                        require(len(observed) == (free < 32), 'call count ' + label)
                        count += 1
    print('PASS %s: %d differential cases' % (dll.name, count))
    # Windows cannot delete a loaded DLL until its module is released.
    ctypes.windll.kernel32.FreeLibrary.argtypes = [ctypes.c_void_p]
    ctypes.windll.kernel32.FreeLibrary.restype = ctypes.c_int
    require(ctypes.windll.kernel32.FreeLibrary(lib._handle) != 0, 'FreeLibrary failed')


def main():
    image = o.IMAGE.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'firmware identity mismatch')
    with tempfile.TemporaryDirectory(prefix='v4160-producer-') as tmp:
        directory = Path(tmp)
        build(directory)
        for name in ('producer_c.dll', 'producer_cpp.dll'):
            exercise(directory / name, image)


if __name__ == '__main__':
    main()
