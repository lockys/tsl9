import contextlib
import hashlib
import io
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import verify as v


def elf():
    data = bytearray(512)
    ident = b'\x7fELF\x01\x01\x01' + bytes(9)
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, ident, 2, 243, 1, v.ADDR, 52, 128, 1, 52, 32, 1, 40, 3, 2)
    struct.pack_into('<8I', data, 52, 1, 256, v.ADDR, v.ADDR, 10, 10, 5, 1)
    struct.pack_into('<10I', data, 168, 1, 1, 6, v.ADDR, 256, 10, 0, 0, 2, 0)
    struct.pack_into('<10I', data, 208, 7, 3, 0, 0, 300, 17, 0, 0, 1, 0)
    data[256:266] = b'0123456789'
    data[300:317] = b'\0.text\0.shstrtab\0'
    return bytes(data)


class Tests(unittest.TestCase):
    def test_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'f'
            with self.assertRaises(OSError):
                v.pinned(p, '0' * 64)
            p.write_bytes(b'abc')
            digest = hashlib.sha256(b'abc').hexdigest()
            self.assertEqual(v.pinned(p, digest, 3), b'abc')
            for sha, size in [('0' * 64, 3), (digest, 2)]:
                with self.assertRaises(ValueError):
                    v.pinned(p, sha, size)

    def test_matrix(self):
        self.assertEqual(len({tuple(v.fixed(i)) for i in range(16)}), 16)
        for i in range(16):
            self.assertEqual(v.fixed(i), [f'-ffixed-x{n}' for n in range(11, 15) if i & (1 << (n - 11))])
        ref = b'0123456789'
        results = {i: b'x' * 10 for i in range(16)}
        results[15] = ref
        v.validate(results, ref)
        for fake in ({}, {**results, 0: ref}, {**results, 15: b'x' * 10}, {**results, 4: b''}):
            with self.assertRaises(ValueError):
                v.validate(fake, ref)

    def test_elf(self):
        data = elf()
        self.assertEqual(v.section(data), b'0123456789')
        for cut in (0, 51, 83, 247, 265, 316):
            with self.assertRaises(ValueError):
                v.section(data[:cut])
        for offset, value in ((52 + 24, 4), (52 + 12, v.ADDR + 2),
                              (168 + 8, 2), (168 + 12, v.ADDR + 2),
                              (36, 0), (36, 3), (36, 5), (36, 9), (36, 17), (36, 0x80000001)):
            changed = bytearray(data)
            struct.pack_into('<I', changed, offset, value)
            with self.assertRaises(ValueError):
                v.section(changed)
        # A second load is virtually disjoint, but must not alias .text physically
        # or overflow the 32-bit physical address space.
        separate = bytearray(data)
        struct.pack_into('<H', separate, 44, 2)
        struct.pack_into('<8I', separate, 84, 1, 320, 0x20000, 0x30000, 16, 16, 4, 1)
        self.assertEqual(v.section(separate), b'0123456789')
        for physical in (v.ADDR, 0xfffffff8):
            changed = bytearray(data)
            struct.pack_into('<H', changed, 44, 2)
            struct.pack_into('<8I', changed, 84, 1, 320, 0x20000, physical, 16, 16, 4, 1)
            with self.subTest(physical=physical), self.assertRaises(ValueError):
                v.section(changed)

    def test_main_matrix(self):
        ref = b'0123456789'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clang, ld, source, image = [root / name for name in ('clang', 'ld', 'leaf.c', 'image.bin')]
            clang.write_bytes(b'clang'); ld.write_bytes(b'linker'); source.write_bytes(b'pure C')
            image.write_bytes(bytes(v.ADDR - 0x8000) + ref + bytes(76800 - (v.ADDR - 0x8000) - 10))
            sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
            with patch.multiple(v, SOURCE=source, BIN=image, SOURCE_SHA=sha(source), BIN_SHA=sha(image),
                                CLANG_SHA=sha(clang), LD_SHA=sha(ld)):
                args = ['--clang', str(clang), '--ld', str(ld)]
                def exercise(mode):
                    commands = []
                    def fake_run(command, **kwargs):
                        self.assertEqual(kwargs, dict(shell=False, timeout=30, check=True, capture_output=True))
                        commands.append(command)
                        n = len(commands) - 1
                        mask = n // 2
                        output = Path(command[command.index('-o') + 1])
                        if n % 2 == 0:
                            self.assertEqual(command[:1], [str(clang)])
                            self.assertEqual(command[1:1 + len(v.FLAGS)], v.FLAGS)
                            self.assertEqual(command[1 + len(v.FLAGS):], v.fixed(mask) + ['-c', str(output.parent / 'leaf.c'), '-o', str(output)])
                            self.assertEqual((output.parent / 'leaf.c').read_bytes(), b'pure C')
                            self.assertEqual(output.name, f'{mask}.o')
                            output.write_bytes(b'object')
                        else:
                            self.assertEqual(command, [str(ld), '--no-relax', '--section-start=.text=0xb0b0',
                                '--defsym=destination=0x2000beeb', '-e', 'candidate', '-o', str(output), str(output.parent / f'{mask}.o')])
                            self.assertEqual(output.name, f'{mask}.elf')
                            self.assertEqual((output.parent / f'{mask}.o').read_bytes(), b'object')
                            if mode == 'timeout' and mask == 3:
                                raise subprocess.TimeoutExpired(command, 30)
                            if mode == 'error' and mask == 3:
                                raise subprocess.CalledProcessError(1, command)
                            content = bytearray(elf())
                            content[256:266] = ref if mask == 15 or (mode == 'extra' and mask == 0) else b'x' * 10
                            if mode == 'missing' and mask == 15:
                                content[256:266] = b'x' * 10
                            output.write_bytes(b'bad' if mode == 'bad' and mask == 3 else content)
                    out, err = io.StringIO(), io.StringIO()
                    with patch.object(v.subprocess, 'run', side_effect=fake_run), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        status = v.main(args)
                    self.assertEqual(status, 0 if mode == 'ok' else 1)
                    self.assertEqual(len(commands), 32 if mode in ('ok', 'extra', 'missing') else 8)
                    if mode == 'ok':
                        self.assertIn('PASS: only mask 15', out.getvalue())
                        for mask in range(16):
                            self.assertIn(f'mask={mask:02d} {v.fixed(mask)}', out.getvalue())
                        self.assertEqual(out.getvalue().count('match=True'), 1)
                        self.assertIn('mask=15', out.getvalue())
                    else:
                        self.assertIn('FAIL:', err.getvalue())
                    self.assertFalse(Path(commands[0][-1]).parent.exists())
                for mode in ('ok', 'extra', 'missing', 'bad', 'timeout', 'error'):
                    with self.subTest(mode=mode):
                        exercise(mode)

    def test_tool_identity_before_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good, bad, link = root / 'good', root / 'bad', root / 'link'
            good.write_bytes(b'tool'); bad.write_bytes(b'not tool')
            digest = hashlib.sha256(good.read_bytes()).hexdigest()
            with patch.multiple(v, CLANG_SHA=digest, LD_SHA=digest), patch.object(v.subprocess, 'run') as run:
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(v.main(['--clang', str(bad), '--ld', str(good)]), 1)
                    self.assertEqual(v.main(['--clang', str(good), '--ld', str(bad)]), 1)
                run.assert_not_called()

    def test_symlink_identity_before_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good, bad, link = root / 'good', root / 'bad', root / 'link'
            good.write_bytes(b'tool'); bad.write_bytes(b'not tool')
            digest = hashlib.sha256(good.read_bytes()).hexdigest()
            with patch.multiple(v, CLANG_SHA=digest, LD_SHA=digest), patch.object(v.subprocess, 'run') as run:
                try:
                    link.symlink_to(bad)
                except (OSError, NotImplementedError) as exc:
                    self.skipTest('symlink unavailable: ' + str(exc))
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(v.main(['--clang', str(link), '--ld', str(good)]), 1)
                    self.assertEqual(v.main(['--clang', str(good), '--ld', str(link)]), 1)
                run.assert_not_called()

    def test_fail_closed(self):
        for error in (subprocess.TimeoutExpired('tool', 30), subprocess.CalledProcessError(1, 'tool'), OSError('missing')):
            with patch.object(v.subprocess, 'run', side_effect=error):
                with self.assertRaises(type(error)):
                    v.run(['tool'])
        with patch.object(v, 'pinned', side_effect=subprocess.TimeoutExpired('tool', 30)), \
             patch.object(Path, 'is_file', return_value=True):
            self.assertEqual(v.main(['--clang', str(Path.cwd() / 'clang'), '--ld', str(Path.cwd() / 'ld')]), 1)
        self.assertEqual(v.main(['--clang', 'relative', '--ld', 'relative']), 1)


if __name__ == '__main__':
    unittest.main()
