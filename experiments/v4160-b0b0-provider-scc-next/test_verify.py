"""Offline controls; no target execution. Failures are redacted."""
import contextlib, hashlib, importlib.util, io, json, sys, unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('entry', HERE/'run.py')
entry=importlib.util.module_from_spec(spec); spec.loader.exec_module(entry)
v=entry.load(HERE/'verify.py')

class Tests(unittest.TestCase):
    def test_snapshot_inventories_and_real_negatives(self):
        e=json.loads(v.pin(HERE/'evidence.json',v.EVIDENCE_SHA))
        self.assertEqual([m['mode'] for m in e['modes']],['c','cpp'])
        prior=json.loads(v.pin(v.PREV/'evidence.json',v.PINS['evidence.json']))
        self.assertEqual(len(e['owner_candidates']),63)
        self.assertEqual(sum(bool(x) for x in e['owner_candidates'].values()),19)
        for rows in e['owner_candidates'].values():
            for row in rows:
                self.assertTrue(row['path'].startswith('src/'))
                self.assertGreater(row['line'],0)
        closure=json.loads(v.pin(v.CLOSURE/'evidence.json',v.CLOSURE_PINS['evidence.json']))
        for m,old,previous in zip(e['modes'],prior['modes'],closure['modes']):
            self.assertEqual(m['prior_strict_stages'],previous['prior_strict_stages'])
            self.assertEqual(m['extra_stages'][:2],previous['extra_stages'])
            self.assertEqual(len(m['extra_stages']),5)
            stages=m['prior_strict_stages']; self.assertEqual(len(stages),18)
            self.assertEqual(stages[0]['undefined'],old['baseline_undefined'])
            for s,previous in zip(stages[1:],old['stages']):
                self.assertEqual(s['undefined'],previous['after_undefined'])
            for s in stages:
                self.assertEqual(s['exit'],1)
                self.assertEqual(s['undefined'],s['diagnostic_symbols'])
                self.assertEqual({r['name'] for r in s['input_relocations']},set(s['undefined']))
            current=old['final_undefined']
            self.assertEqual(len(current),66)
            for row, expected in zip(m['extra_stages'],[(1,0,65),(3,1,63),(1,25,87),(4,0,83),(1,0,82)]):
                self.assertEqual(row['before_undefined'],current)
                self.assertEqual((len(row['resolved']),len(row['introduced']),len(row['after_undefined'])),expected)
                self.assertEqual(row['strict']['exit'],1)
                self.assertEqual(row['strict']['diagnostic_symbols'],row['after_undefined'])
                self.assertEqual({r['name'] for r in row['strict']['input_relocations']},set(row['after_undefined']))
                self.assertEqual(set(row['after_undefined']),(set(current)-set(row['resolved']))|set(row['introduced']))
                self.assertEqual(row['missing_negative']['exit'],1)
                self.assertEqual(row['missing_negative']['diagnostic_symbols'],current)
                self.assertTrue(set(row['resolved']).issubset(current))
                self.assertEqual(row['duplicate_negative']['exit'],1)
                self.assertEqual(row['duplicate_negative']['diagnostic_symbols'],row['duplicate_negative']['strong_definitions'])
                self.assertTrue(row['definition_records'])
                current=row['after_undefined']
    def test_pins_reject_before_subprocess(self):
        p,_=v.load_previous(); nested,_=p.load_prior()
        cases=[HERE/'verify.py',HERE/'evidence.json',HERE/'pins.json',*[v.PREV/k for k in v.PINS],
               *[v.CLOSURE/k for k in v.CLOSURE_PINS], *[v.ROOT/path for path,sha in v.EXTRA],nested.CLANG,nested.LLD,
               v.ROOT/'src/source-build-manifest.json']
        read=Path.read_bytes
        for path in cases:
            for missing in (False,True):
                def altered(self):
                    if self==path:
                        if missing: raise FileNotFoundError('private')
                        return read(self)+b'changed'
                    return read(self)
                with self.subTest(path=path.name,missing=missing),patch.object(Path,'read_bytes',altered),patch.object(v.subprocess,'run') as proc:
                    with self.assertRaises((ValueError,FileNotFoundError)): v.run()
                    proc.assert_not_called()
    def test_loader_rejects_untrusted_code(self):
        read=Path.read_bytes
        for payload in (b"open('private','w').write('bad')",b"import subprocess; subprocess.run(['bad'])",b'broken Python !'):
            def altered(self): return payload if self==HERE/'verify.py' else read(self)
            with patch.object(Path,'read_bytes',altered),patch.object(v.subprocess,'run') as proc:
                with self.assertRaises(ValueError): entry.load(HERE/'verify.py')
                proc.assert_not_called()
    def test_redaction_and_nonzero(self):
        for exc in (ValueError('private path/source stderr'),FileNotFoundError('private')):
            out,err=io.StringIO(),io.StringIO()
            with patch.object(v,'run',side_effect=exc),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
                self.assertEqual(v.main(),1)
            self.assertEqual(out.getvalue(),'')
            self.assertEqual(err.getvalue(),'INCOMPLETE_FAIL_CLOSED: verification failed (details withheld)\n')
    def test_checked_link_blocks_changed_objects(self):
        p,_=v.load_previous()
        with unittest.mock.patch.object(p,'object_sha',return_value='changed'):
            with unittest.mock.patch.object(v.subprocess,'run') as proc:
                with self.assertRaises(ValueError): p.checked_link([(Path('private'),'expected')],lambda: proc())
                proc.assert_not_called()
    def test_diagnostic_rejects_extra_and_wrong_exit(self):
        p,_=v.load_previous()
        import types
        raw=b'ld.lld: error: undefined symbol: foo\n>>> referenced by a.c\n>>>            work/a.o:(foo)\n'
        def proc(stderr,code=1): return types.SimpleNamespace(stderr=stderr,stdout=b'',returncode=code)
        self.assertEqual(p.diagnostics(proc(raw),'undefined',Path('work'),['a.o'],{'foo'}),['foo'])
        for bad in (proc(raw+b'ld.lld: error: private\n'),proc(raw,2)):
            with self.assertRaises(ValueError): p.diagnostics(bad,'undefined',Path('work'),['a.o'],{'foo'})

class Redacted(unittest.TextTestResult):
    def _exc_info_to_string(self,err,test): return 'Details withheld.\n'
if __name__=='__main__':
    unittest.main(testRunner=unittest.TextTestRunner(resultclass=Redacted,verbosity=2))
