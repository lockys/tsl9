"""Offline replay and fail-before-subprocess controls; no target execution."""
import contextlib, hashlib, importlib.util, io, json, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
def load(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError('verifier identity')
    mod=types.ModuleType('verify'); mod.__file__=str(path)
    exec(compile(raw,str(path),'exec'),mod.__dict__)
    return mod

try:
    LOCK=json.loads((HERE/'pins.json').read_bytes())
    spec=importlib.util.spec_from_file_location('entry',HERE/'run.py')
    entry=importlib.util.module_from_spec(spec); spec.loader.exec_module(entry)
    if entry.VERIFY_SHA256 != LOCK['verify']: raise ValueError('entry identity')
    v=entry.load(HERE/'verify.py',entry.VERIFY_SHA256)
except Exception:
    print('test setup failed (details withheld)',file=sys.stderr)
    sys.exit(1)

class RedactedResult(unittest.TextTestResult):
    def _exc_info_to_string(self, err, test):
        return 'Failure details withheld to protect paths and source text.\n'

class Tests(unittest.TestCase):
    def test_real_replay(self):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err): rc=v.main()
        self.assertEqual(rc,1); self.assertEqual(err.getvalue(),'')
        self.assertEqual(out.getvalue(),'INCOMPLETE_FAIL_CLOSED: replay matched; whole-graph strict link failed\n')
        evidence=json.loads((HERE/'evidence.json').read_bytes())
        self.assertEqual([x['mode'] for x in evidence['modes']],['c','cpp'])
        for m in evidence['modes']:
            self.assertEqual(len(m['baseline_undefined']),14)
            self.assertEqual(len(m['stages']),17)
            self.assertEqual(m['strict_link_exit'],1)
            hashes=m['baseline_object_sha256'].copy(); stage_sha=m['baseline_stage_sha256']
            self.assertEqual(set(hashes),{'split','data','continuations','leaf'})
            for s in m['stages']:
                label=Path(s['source']).stem
                self.assertEqual(set(s['input_object_sha256']),set(hashes)|{label})
                self.assertTrue(all(s['input_object_sha256'][k]==value for k,value in hashes.items()))
                hashes=s['input_object_sha256']; self.assertEqual(s['cumulative_input_sha256'],stage_sha)
                stage_sha=s['stage_sha256']
                self.assertTrue(all(len(h)==64 for h in [*hashes.values(),stage_sha]))
            self.assertTrue(all(s['status']=='linked' for s in m['stages']))
            self.assertEqual(len(m['final_undefined']),66)
            self.assertEqual(m['strict_diagnostic_symbols'],m['final_undefined'])
            self.assertEqual({r['name'] for r in m['strict_input_relocations']},set(m['final_undefined']))
            self.assertIn('not original provenance',m['strict_diagnostic_input_label'])
            self.assertEqual(len(m['provider_duplicate_negatives']),17)
            for n in m['provider_duplicate_negatives']:
                if n['strong_definitions']:
                    self.assertEqual(n['link_exit'],1)
                    self.assertEqual(n['duplicate_symbols'],n['strong_definitions'])
                else:
                    self.assertEqual(n['status'],'no_strong_definition')
                    self.assertEqual(n['link_exit'],0)
            for s in m['stages']:
                self.assertEqual({r['name'] for r in s['input_relocations']},set(s['after_undefined']))
                self.assertEqual({r['name'] for r in s['provider_undefined_relocations']},set(s['provider_undefined']))
                self.assertEqual(set(s['provider_definition_records']),set(s['provider_definitions']))
                for name,records in s['provider_definition_records'].items():
                    self.assertTrue(records)
                    for row in records:
                        self.assertIn(row,m['input_definitions'][name])
                        self.assertEqual(set(row),{'object','symbol_table_section_index','symbol_index','binding','type_number','section_index','section','value','size'})
                        self.assertIn(row['binding'],('strong','weak'))
        self.assertEqual(hashlib.sha256((HERE/'evidence.json').read_bytes()).hexdigest(),LOCK['evidence'])

    def test_missing_or_changed_preflight_zero_subprocess(self):
        # Capture every read path, including all manifest units, prior pins and scan files.
        read=Path.read_bytes; cached={}
        def capture(path):
            if path not in cached: cached[path]=read(path)
            return cached[path]
        with patch.object(Path,'read_bytes',capture): v.preflight()
        scan=json.loads(cached[HERE/'scan-pins.json'])
        self.assertTrue({v.ROOT/name for name in scan} <= set(cached))
        cases=list(cached)
        # Reuse hashes of immutable captured bytes, especially the large compiler binaries.
        sha=hashlib.sha256; hashes={}
        def memo(data=b''):
            key=id(data)
            if key not in hashes: hashes[key]=(data,sha(data))
            return hashes[key][1].copy()
        with patch.object(hashlib,'sha256',memo):
            for target in cases:
                for mode in ('missing','wrong'):
                    with self.subTest(target=target.name,mode=mode):
                        def altered(path):
                            if path==target:
                                if mode=='missing': raise FileNotFoundError('private source line and path')
                                return cached[path]+b'changed'
                            return cached[path]
                        with patch.object(Path,'read_bytes',altered),patch.object(v.subprocess,'run') as proc:
                            with self.assertRaises((ValueError,FileNotFoundError)): v.run()
                            proc.assert_not_called()

    def test_scan_inventory_mutations_zero_subprocess(self):
        scan=json.loads((HERE/'scan-pins.json').read_bytes())
        victim=v.ROOT/next(iter(scan)); added=v.ROOT/'src'/'unexpected-scan-file.c'
        rglob=Path.rglob; is_file=Path.is_file
        for mode in ('added','deleted','changed'):
            with self.subTest(mode=mode):
                def altered_rglob(path,pattern):
                    items=list(rglob(path,pattern))
                    if path==v.ROOT/'src':
                        if mode=='added': items.append(added)
                        if mode=='deleted': items.remove(victim)
                    return iter(items)
                def altered_is_file(path): return True if path==added else is_file(path)
                read=Path.read_bytes
                def altered_read(path):
                    raw=read(path)
                    return raw+b'changed' if mode=='changed' and path==victim else raw
                with patch.object(Path,'rglob',altered_rglob),patch.object(Path,'is_file',altered_is_file),patch.object(Path,'read_bytes',altered_read),patch.object(v.subprocess,'run') as proc:
                    with self.assertRaises(ValueError): v.run()
                    proc.assert_not_called()

    def test_postflight_rejects_changed_late_source(self):
        target=v.ROOT/'src/native/receive/state_events.c'; read=Path.read_bytes
        changed=[False]
        def altered(path):
            data=read(path)
            return data+b'changed' if changed[0] and path==target else data
        def replay(*args):
            changed[0]=True
            return {}
        with patch.object(Path,'read_bytes',altered),patch.object(v,'replay',replay),patch.object(v.subprocess,'run') as proc:
            with self.assertRaises(ValueError): v.run()
            proc.assert_not_called()

    def test_change_between_subprocesses_stops_next(self):
        target=v.ROOT/'src/native/receive/state_events.c'; read=Path.read_bytes
        changed=[False]
        def altered(path):
            data=read(path)
            return data+b'changed' if changed[0] and path==target else data
        def replay(*args):
            v.subprocess.run(['first'])
            changed[0]=True
            v.subprocess.run(['second'])
        with patch.object(Path,'read_bytes',altered),patch.object(v,'replay',replay),patch.object(v.subprocess,'run') as proc:
            with self.assertRaises(ValueError): v.run()
            self.assertEqual(proc.call_count,1)

    def test_diagnostics_reject_extra_or_malformed_lines(self):
        d=Path('work'); obj='a.o'
        for kind,verb in (('undefined','referenced by'),('duplicate','defined at')):
            location='>>>            '+str(d)+'/a.o:(sym)\n'
            pair='>>> '+verb+' a.c\n'+location
            good=('ld.lld: error: '+kind+' symbol: sym\n'+pair*(1 if kind=='undefined' else 2)).encode()
            def proc(stderr,stdout=b'',rc=1): return types.SimpleNamespace(stderr=stderr,stdout=stdout,returncode=rc)
            self.assertEqual(v.diagnostics(proc(good),kind,d,[obj],{'sym'}),['sym'])
            variants=[good+b'ld.lld: error: private source\n',good+b'\nld.lld: error: other failure\n',
                      good+b'\n>>> extra private data\n',good.replace(b'a.c',b'private source text'),
                      good.replace(b'a.o',b'other.o'),good.replace(b'symbol: sym',b'symbol: sym extra'),
                      good+good,good+b'\n']
            for bad in variants:
                with self.subTest(kind=kind,bad=bad):
                    with self.assertRaises(ValueError): v.diagnostics(proc(bad),kind,d,[obj],{'sym'})
            with self.assertRaises(ValueError): v.diagnostics(proc(good,stdout=b'secret'),kind,d,[obj],{'sym'})
            for rc in (0,2,-1):
                with self.assertRaises(ValueError): v.diagnostics(proc(good,rc=rc),kind,d,[obj],{'sym'})

    def test_entry_untrusted_bytes_and_loader_fail_closed(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            marker=Path(tmp)/'side-effect'
            malicious=("from pathlib import Path\nimport subprocess\nPath(%r).write_text('bad')\nsubprocess.run(['bad'])\n" % str(marker)).encode()
            malformed=malicious+b'def broken(:\n'
            for raw, digest in ((malicious,entry.VERIFY_SHA256),(malformed,hashlib.sha256(malformed).hexdigest())):
                out,err=io.StringIO(),io.StringIO()
                with patch.object(Path,'read_bytes',return_value=raw),patch.object(entry,'VERIFY_SHA256',digest),patch('subprocess.run') as proc,contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
                    self.assertEqual(entry.main(),1)
                    proc.assert_not_called()
                self.assertFalse(marker.exists())
                self.assertEqual(out.getvalue(),'')
                self.assertEqual(err.getvalue(),'INCOMPLETE_FAIL_CLOSED: verification failed (details withheld)\n')
            safe=b'value = 42\n'; digest=hashlib.sha256(safe).hexdigest()
            with patch.object(Path,'read_bytes',side_effect=[safe,malicious]) as read,patch('subprocess.run') as proc:
                self.assertEqual(entry.load(HERE/'verify.py',digest).value,42)
                self.assertEqual(read.call_count,1); proc.assert_not_called()
            self.assertFalse(marker.exists())

    def test_raw_object_mutation_stops_linker(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            old=Path(tmp)/'previous.o'; new=Path(tmp)/'provider.o'
            old.write_bytes(b'old object'); new.write_bytes(b'new object')
            inputs=[(p,hashlib.sha256(p.read_bytes()).hexdigest()) for p in (old,new)]
            for mode in ('changed','missing'):
                if mode=='changed': old.write_bytes(b'old objecT')
                else: old.unlink()
                with patch.object(v.subprocess,'run') as proc:
                    with self.assertRaises((ValueError,FileNotFoundError)):
                        v.checked_link(inputs,lambda: v.subprocess.run(['linker']))
                    proc.assert_not_called()
                old.write_bytes(b'old object')
            def mutate(): old.write_bytes(b'changed')
            with self.assertRaises(ValueError): v.checked_link(inputs,mutate)

    def test_compiled_previous_object_mutation_before_batch_link(self):
        original=v.checked_link; observed=[]
        class StopReplay(Exception): pass
        def intercept(inputs,action):
            if len(inputs)!=6: return original(inputs,action)
            previous=inputs[0][0]; raw=previous.read_bytes()
            self.assertEqual(raw[:4],b'\x7fELF')
            try:
                for mode in ('changed','missing'):
                    if mode=='changed': previous.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
                    else: previous.unlink()
                    called=[]
                    with self.assertRaises((ValueError,FileNotFoundError)):
                        original(inputs,lambda: called.append(True))
                    self.assertEqual(called,[]); observed.append(mode)
                    previous.write_bytes(raw)
            finally:
                previous.write_bytes(raw)
            raise StopReplay()
        with patch.object(v,'checked_link',intercept):
            with self.assertRaises(StopReplay): v.run()
        self.assertEqual(observed,['changed','missing'])

    def test_ledger_mutation_and_diagnostic_redaction(self):
        result=json.loads((HERE/'evidence.json').read_bytes())
        result['modes'][0]['stages'][0]['input_relocations'][0]['offset']+=1
        for replacement in (result,ValueError('C:\\Users\\secret source code')):
            out,err=io.StringIO(),io.StringIO()
            kwargs={'side_effect':replacement} if isinstance(replacement,Exception) else {'return_value':replacement}
            with patch.object(v,'run',**kwargs),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err): rc=v.main()
            self.assertEqual(rc,1); self.assertEqual(out.getvalue(),'')
            self.assertEqual(err.getvalue(),'INCOMPLETE_FAIL_CLOSED: verification failed (details withheld)\n')
        expected=json.loads((HERE/'evidence.json').read_bytes())
        def noisy():
            print('private source text'); print('C:\\secret',file=sys.stderr)
            return expected
        out,err=io.StringIO(),io.StringIO()
        with patch.object(v,'run',noisy),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err): rc=v.main()
        self.assertEqual(rc,1)
        self.assertEqual(out.getvalue(),'INCOMPLETE_FAIL_CLOSED: replay matched; whole-graph strict link failed\n')
        self.assertEqual(err.getvalue(),'')

if __name__=='__main__':
    r=unittest.TextTestRunner(verbosity=2,resultclass=RedactedResult).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    if not r.wasSuccessful() or r.skipped or r.testsRun!=10: sys.exit(1)
