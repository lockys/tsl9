import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('closure', HERE / 'closure.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


class ClosureTests(unittest.TestCase):
    def test_pins_detect_changed_missing_and_forged_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'input'
            p.write_bytes(b'original')
            pin = c.digest(p)
            c.verify({p: pin})
            for expected in ('0' * 64,):
                with self.assertRaises(ValueError):
                    c.verify({p: expected})
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                c.verify({p: pin})
            p.unlink()
            with self.assertRaises(OSError):
                c.verify({p: pin})

    def test_depfile_unknown_missing_or_duplicate_fails(self):
        parser = c.load(c.PARSER)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, obj, header, extra = [root / n for n in ('s.c', 'a.o', 'stdint.h', 'other.h')]
            for p in (src, obj, header, extra):
                p.write_bytes(b'x')
            def dep(*items):
                return (obj.as_posix() + ': ' + ' '.join(p.as_posix() for p in items) + '\n').encode()
            self.assertEqual(c.dependencies(dep(src, header), parser, root, obj, src, header, root), {src.resolve(), header.resolve()})
            for items in ((src, extra), (header,), (src, src)):
                with self.assertRaises(ValueError):
                    c.dependencies(dep(*items), parser, root, obj, src, header, root)
            header.unlink()
            with self.assertRaises(OSError):
                c.dependencies(dep(src, header), parser, root, obj, src, header, root)

    def test_resolved_source_and_header_must_remain_in_their_roots(self):
        parser = c.load(c.PARSER)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            temp, resource, outside = (root / n for n in ('temp', 'resource', 'outside'))
            for p in (temp, resource, outside):
                p.mkdir()
            src, header, obj = temp / 's.c', resource / 'stdint.h', temp / 'a.o'
            src.write_bytes(b'source')
            header.write_bytes(b'header')
            (outside / 's.c').write_bytes(b'source')
            (outside / 'stdint.h').write_bytes(b'header')
            def dep():
                return (obj.as_posix() + ': ' + src.as_posix() + ' ' + header.as_posix() + '\n').encode()
            c.dependencies(dep(), parser, temp, obj, src, header, resource)
            for path, destination in ((src, outside / 's.c'), (header, outside / 'stdint.h')):
                original = path.read_bytes()
                path.unlink()
                try:
                    path.symlink_to(destination)
                except OSError as exc:
                    self.skipTest(f'symlinks unavailable: {exc}')
                with self.assertRaises(ValueError):
                    c.dependencies(dep(), parser, temp, obj, src, header, resource)
                path.unlink()
                path.write_bytes(original)

    @unittest.skipUnless(c.os.name == 'nt', 'Windows junction test')
    def test_junction_escape(self):
        import subprocess
        parser = c.load(c.PARSER)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            temp, resource, outside = (root / n for n in ('temp', 'resource', 'outside'))
            for p in (temp, resource, outside):
                p.mkdir()
            (outside / 's.c').write_bytes(b'source')
            (outside / 'stdint.h').write_bytes(b'header')
            src, header, obj = temp / 's.c', resource / 'stdint.h', temp / 'a.o'
            src.write_bytes(b'source')
            header.write_bytes(b'header')
            for base, filename in ((temp, 's.c'), (resource, 'stdint.h')):
                link = base / 'escape'
                subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(outside)],
                               check=True, capture_output=True)
                escaped_src = link / filename if base == temp else src
                escaped_header = link / filename if base == resource else header
                raw = (obj.as_posix() + ': ' + escaped_src.as_posix() + ' ' + escaped_header.as_posix() + '\n').encode()
                with self.assertRaises(ValueError):
                    c.dependencies(raw, parser, temp, obj, escaped_src, escaped_header, resource)
                link.rmdir()

    def test_success_without_object_rejects_stale_and_invalid_output(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'unit.o'
            out.write_bytes(b'stale')
            with mock.patch.object(c.subprocess, 'run', return_value=mock.Mock(returncode=0)):
                with self.assertRaises(FileNotFoundError):
                    c.compile_object(['compiler'], Path(td), out)
                self.assertFalse(out.exists())
            def write_invalid(*args, **kwargs):
                out.write_bytes(b'not an ELF')
                return mock.Mock(returncode=0)
            with mock.patch.object(c.subprocess, 'run', side_effect=write_invalid):
                with self.assertRaises(ValueError):
                    c.compile_object(['compiler'], Path(td), out)

    def test_main_fail_closed(self):
        with mock.patch.object(c, 'survey', side_effect=ValueError('private path')):
            self.assertEqual(c.main(), 1)

    @unittest.skipUnless(c.os.name == 'nt', 'Windows compiler required')
    def test_actual_six_compiles(self):
        report = c.survey()
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(len(report['cases']), 6)
        self.assertEqual({len(x['dependencies']) for x in report['cases']}, {1, 2})


if __name__ == '__main__':
    unittest.main()
