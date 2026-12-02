"""Conditional host-model branch replay; neither hardware nor ISA execution."""
import ctypes
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
CASE = ROOT / 'analysis/wch-resident-candidate-2026-10-21'
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
LITERAL = b'CH32V20x_BLE_LIB_V1.3'
BODY_HASH = 'a9dbd2b47ccefe55ab45f0b4e5a073d7aeb00f42dbe503191a75b6b66efff3aa'
CARRIERS = (
    ('V1.31', 'carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin', 191078, '133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22', 0x406b2, 0x6e6a0),
    ('V1.40', 'carrier/REFERENCE-CANDIDATE-ONLY-00040000-0006EC56.bin', 191574, 'b02cf8ec6829425a558887bd6bc10d28ae1f0e2e9e1850333f0bab6088e9e941', 0x406f2, 0x6e890),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def window(data, base, address, length):
    offset = address - base
    if offset < 0 or offset + length > len(data):
        raise ValueError('missing bounded window')
    return data[offset:offset + length]


def validate(app, carriers):
    if digest(window(app, 0x8000, 0x199e2, 40)) != 'bb6128747c5ea4994b05006f5043e89e857e396404649742e49760ae411fcba0':
        raise ValueError('caller window changed')
    literal = window(app, 0x8000, 0x1ab1c, 21)
    if literal != LITERAL:
        raise ValueError('literal changed')
    if len(carriers) != 2:
        raise ValueError('both carriers required')
    markers, bodies = [], []
    for (_, _, size, sha, body_addr, marker_addr), data in zip(CARRIERS, carriers):
        if len(data) != size or digest(data) != sha:
            raise ValueError('carrier identity changed')
        def word(addr):
            return int.from_bytes(window(data, 0x40000, addr, 4), 'little')
        if word(0x4003c) != 0x20000442 or word(0x40034) != marker_addr:
            raise ValueError('slot changed')
        body = window(data, 0x40000, body_addr, 72)
        if digest(body) != BODY_HASH:
            raise ValueError('body changed')
        bodies.append(body)
        markers.append(window(data, 0x40000, marker_addr, 21))
    if bodies[0] != bodies[1]:
        raise ValueError('mapped bodies differ')
    return literal, markers


class Request(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint32) for name in ('kind', 'pc', 'address', 'value')]


class Result(ctypes.Structure):
    _fields_ = [('trace', Request * 64)] + [(name, ctypes.c_uint32) for name in ('count', 'flow', 'known', 'restored', 'value', 'mmio')]


def build_library(directory):
    output = Path(directory) / ('replay.dll' if os.name == 'nt' else 'replay.so')
    source = HERE / 'src/memcmp_contract.c'
    adapter = HERE / 'tests/caller_replay_adapter.c'
    if os.name == 'nt':
        vs = Path(os.environ.get('VSINSTALLDIR', r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'))
        devcmd = vs / 'Common7/Tools/VsDevCmd.bat'
        command = f'call "{devcmd}" -no_logo -arch=x64 -host_arch=x64 && cl /nologo /W4 /WX /LD /TC /I"{HERE / "src"}" "{source}" "{adapter}" /Fe:"{output}" /link /INCREMENTAL:NO'
        script = Path(directory) / 'build.cmd'
        script.write_text('@echo off\n' + command + '\n', encoding='utf-8')
        subprocess.run(['cmd', '/d', '/c', str(script)], cwd=directory, check=True)
    else:
        cc = os.environ.get('CC', 'cc')
        subprocess.run([cc, '-std=c11', '-Wall', '-Wextra', '-Werror', '-shared', '-fPIC', '-I', str(HERE / 'src'), str(source), str(adapter), '-o', str(output)], check=True)
    return ctypes.CDLL(str(output))


class BranchReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = APP.read_bytes()
        cls.carriers = [(CASE / entry[1]).read_bytes() for entry in CARRIERS]
        cls.literal, cls.markers = validate(cls.app, cls.carriers)
        cls.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.lib = build_library(cls.temp.name)
        cls.lib.replay.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(Result)]
        cls.lib.replay.restype = None

    @classmethod
    def tearDownClass(cls):
        if os.name == 'nt':
            import _ctypes
            _ctypes.FreeLibrary(cls.lib._handle)
        cls.temp.cleanup()

    def replay(self, marker, null=False, profile=1, budget=128):
        result = Result()
        self.lib.replay(marker, self.literal, null, profile, budget, ctypes.byref(result))
        return result

    def check_case(self, marker, mismatch=None, null=False):
        r = self.replay(marker, null)
        expected = int(mismatch is None)
        self.assertEqual((r.flow, r.known, r.restored, r.value, r.mmio), (0, 1, 1, expected, 0xfedcba98))
        reads = 0 if null else (21 if mismatch is None else mismatch + 1)
        trace = [(x.kind, x.pc, x.address, x.value) for x in r.trace[:r.count]]
        expected_trace = [(0, 0x20000446, 0x4002420c, 0), (1, 0x2000044a, 0x4002420c, 0), (2, 0x2000044e, 0, 0)]
        for i in range(reads):
            expected_trace += [(3, 0x20000474, 0x1000 + i, 0), (3, 0x20000478, 0x2000 + i, 0)]
        expected_trace += [(1, 0x2000045e if expected else 0x20000482, 0x4002420c, 0xfedcba98)]
        self.assertEqual(trace, expected_trace)
        self.assertEqual(0x19a0a if r.value != 0 else 0x19a08, 0x19a0a if expected else 0x19a08)
        return trace, r.value

    def test_both_pinned_carriers_and_each_byte_mutation(self):
        self.assertEqual(self.markers, [LITERAL, b'CH32V20x_BLE_LIB_V1.4'])
        outcomes = []
        for index, carrier in enumerate(CARRIERS):
            with self.subTest(carrier=carrier[0], scenario='own marker'):
                self.check_case(self.markers[index], None if index == 0 else 20)
            run = [self.check_case(self.literal), self.check_case(self.literal, null=True)]
            for i in range(21):
                changed = bytearray(self.literal)
                changed[i] ^= 1
                with self.subTest(carrier=carrier[0], byte=i):
                    run.append(self.check_case(bytes(changed), i))
            outcomes.append(run)
        self.assertEqual(outcomes[0], outcomes[1])

    def test_standard_memcmp_is_not_the_candidate_contract(self):
        for marker, candidate in [(self.literal, 1), (self.literal[:-1] + b'4', 0)]:
            r = self.replay(marker)
            self.assertEqual(r.value, candidate)
            # Standard memcmp: zero on equality, nonzero on mismatch.
            standard = next((a - b for a, b in zip(marker, self.literal) if a != b), 0)
            self.assertNotEqual(0x19a0a if standard else 0x19a08, 0x19a0a if r.value else 0x19a08)

    def test_unresolved_model_has_no_branch(self):
        for profile, budget in [(0, 128), (1, 3)]:
            r = self.replay(self.literal, profile=profile, budget=budget)
            self.assertNotEqual(r.flow, 0)
            self.assertEqual((r.known, r.restored), (0, 0))

    def test_integrity_rejects_mutation_and_missing_source(self):
        for addr in (0x199e2, 0x1ab1c):
            app = bytearray(self.app); app[addr - 0x8000] ^= 1
            with self.assertRaises(ValueError): validate(app, self.carriers)
        for i, entry in enumerate(CARRIERS):
            for addr in (0x40034, 0x4003c, entry[4]):
                carriers = list(self.carriers); data = bytearray(carriers[i]); data[addr - 0x40000] ^= 1; carriers[i] = data
                with self.assertRaises(ValueError): validate(self.app, carriers)
        with self.assertRaises(ValueError): validate(self.app, self.carriers[:1])
        with self.assertRaises(ValueError): validate(self.app, self.carriers[::-1])


if __name__ == '__main__':
    unittest.main()
