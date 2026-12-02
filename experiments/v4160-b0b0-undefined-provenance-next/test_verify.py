"""No skips: real offline toolchain replay and fail-closed negative checks."""
import contextlib, hashlib, io, json, marshal, os, py_compile, shutil, struct, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
VERIFY_SHA = 'f1db231e7d3e13b6a7cb795604a842de46e6ab2d3b0a392dfc55154e6b596eb6'
EVIDENCE_SHA = 'dac33ea85a755591c70074c4da2fdb51ba713cd3797248f9113154cea2f54c4c'

def load_verified(path, digest):
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != digest:
        raise ValueError('verify identity')
    module = types.ModuleType('provenance_verify')
    module.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module

# No import machinery or pyc: hash and execute exactly the same source bytes.
v = load_verified(HERE/'verify.py', VERIFY_SHA)

class Replay(unittest.TestCase):
    def test_real_replay(self):
        self.assertEqual(hashlib.sha256((HERE/'evidence.json').read_bytes()).hexdigest(), EVIDENCE_SHA)
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): rc=v.main()
        self.assertEqual(rc,1); self.assertEqual(err.getvalue(),'')
        text=out.getvalue().replace('\r\n','\n')
        marker='\nINCOMPLETE_FAIL_CLOSED: bounded static evidence only\n'
        self.assertTrue(text.endswith(marker)); result=json.loads(text[:-len(marker)])
        expected=json.loads((HERE/'evidence.json').read_text(encoding='utf8')); self.assertEqual(result,expected)
        self.assertEqual([m['mode'] for m in result['modes']],['c','cpp'])
        for row in result['modes']:
            self.assertEqual(len(row['undefined']),19); self.assertEqual(len(row['input_relocations']),36)
            self.assertEqual(len(row['after_provider_undefined']),14)
            self.assertEqual(len(row['after_provider_input_relocations']),33)
            self.assertEqual({r['name'] for r in row['after_provider_input_relocations']},set(row['after_provider_undefined']))
            queue=[r for r in row['after_provider_input_relocations'] if r['name']=='tsl9_queue_external_12a08']
            self.assertEqual(len(queue),1); self.assertEqual(queue[0]['object'],'provider')
            self.assertEqual(row['selected_provider'],'tsl9_record_helpers_provider_bd46')
            self.assertNotIn('tsl9_record_helpers_provider_bd46',row['after_provider_undefined'])
            self.assertIn('undefined symbol: destination',row['strict_failure'])
        defs=[r for r in result['after_provider_source_candidates']['tsl9_queue_external_12a08'] if r['candidate_definition']]
        self.assertEqual(len(defs),1); self.assertEqual(defs[0]['path'],'src/native/receive/record_dispatch.c')
        self.assertIsNotNone(defs[0]['native_unit'])
        self.assertEqual(hashlib.sha256((HERE/'evidence.json').read_bytes()).hexdigest(), EVIDENCE_SHA)

    def check_failure(self, expected):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): rc=v.main()
        self.assertEqual(rc,1); self.assertEqual(out.getvalue(),''); self.assertIn(expected,err.getvalue())

    def test_missing_actual_spec(self):
        read=Path.read_bytes
        def missing(path):
            if str(path).replace('\\','/').endswith('experiments/tsl9-record-helpers/spec-v1.json'): raise FileNotFoundError('missing pinned spec')
            return read(path)
        with patch.object(Path,'read_bytes',missing): self.check_failure('missing pinned spec')

    def test_raw_bin_mutation(self):
        read=Path.read_bytes
        def mutated(path):
            data=read(path)
            if path.name=='ID-2966-V4.1.60-decoded.bin': return data[:-1]+bytes([data[-1]^1])
            return data
        with patch.object(Path,'read_bytes',mutated): self.check_failure('identity:')

    def test_source_interference(self):
        result=json.loads((HERE/'evidence.json').read_text(encoding='utf8'))
        result['source_candidates']['tsl9_record_helpers_provider_bd46'][0]['path']='interfering.c'
        with patch.object(v,'run',return_value=result): self.check_failure('evidence differs')

    def test_relocation_mutation_rejected(self):
        result=json.loads((HERE/'evidence.json').read_text(encoding='utf8'))
        result['modes'][0]['input_relocations'][0]['type_number']=22
        with patch.object(v,'run',return_value=result): self.check_failure('evidence differs')

    def test_real_candidate_unhit_line_mutation(self):
        build,_,_,_,_=v.inputs()
        names=sorted(set(json.loads((HERE/'evidence.json').read_text(encoding='utf8'))['source_candidates']) | {'tsl9_queue_external_12a08'})
        with tempfile.TemporaryDirectory(prefix='.test-',dir=HERE) as temp:
            root=Path(temp); shutil.copytree(v.ROOT/'src',root/'src')
            path=root/'src/native/receive/record_dispatch.c'
            original=path.read_bytes()
            # Change an existing unhit comment line, leaving every queried token line intact.
            self.assertIn(b'Original [0x12A08',original)
            path.write_bytes(original.replace(b'Original [0x12A08',b'Mutated! [0x12A08',1))
            with self.assertRaisesRegex(ValueError,'candidate identity:'): v.sources(names,build,root)
            path.write_bytes(original)
            candidates=v.sources(names,build,root)
            self.assertTrue(any(r['candidate_definition'] for r in candidates['tsl9_queue_external_12a08']))

    def test_verify_hash_mutation_rejected_before_exec(self):
        with tempfile.TemporaryDirectory(prefix='.test-',dir=HERE) as temp:
            path=Path(temp)/'verify.py'; source=(HERE/'verify.py').read_bytes()
            path.write_bytes(source+b'\nraise RuntimeError("executed mutated source")\n')
            with self.assertRaisesRegex(ValueError,'verify identity'): load_verified(path,VERIFY_SHA)

    def test_hostile_timestamp_valid_stale_pyc_ignored(self):
        with tempfile.TemporaryDirectory(prefix='.test-',dir=HERE) as temp:
            root=Path(temp); path=root/'verify.py'; marker=root/'hostile-ran'
            source=(HERE/'verify.py').read_bytes()
            hostile=('from pathlib import Path\nPath('+repr(str(marker))+').write_text("bad")\n').encode()
            hostile+=b' '*(len(source)-len(hostile)-1)+b'\n'
            self.assertEqual(len(hostile),len(source)); path.write_bytes(hostile)
            stamp=int(path.stat().st_mtime); os.utime(path,(stamp,stamp))
            cache=Path(py_compile.compile(str(path),doraise=True,optimize=sys.flags.optimize,
                invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP))
            path.write_bytes(source); os.utime(path,(stamp,stamp))
            raw=cache.read_bytes(); flags,mtime,size=struct.unpack_from('<III',raw,4)
            self.assertEqual((flags,mtime,size),(0,stamp,len(source)))
            self.assertIn(str(marker),marshal.loads(raw[16:]).co_consts)
            loaded=load_verified(path,VERIFY_SHA)
            self.assertTrue(callable(loaded.run)); self.assertFalse(marker.exists())

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Replay))
    if not result.wasSuccessful() or result.skipped or result.testsRun != 8: sys.exit(1)
