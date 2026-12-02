#!/usr/bin/env python3
"""End-to-end checks: the observation succeeds but its acceptance gate fails closed."""
import collections, importlib.util, json, os, py_compile, subprocess, sys, tempfile, types, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent

def load_source(path):
 # -B stops writes, not reads of existing timestamp-based bytecode.
 module=types.ModuleType('probe_under_test')
 module.__file__=str(path)
 exec(compile(path.read_bytes(),str(path),'exec'),module.__dict__)
 return module

probe = load_source(HERE/'probe.py')

class ProbeTest(unittest.TestCase):
 def test_source_loader_ignores_stale_pyc(self):
  with tempfile.TemporaryDirectory(prefix='pyc-test-',dir=HERE) as temp:
   path=Path(temp)/'sample.py'; path.write_bytes(b'value = 1\n')
   before=path.stat()
   py_compile.compile(str(path),doraise=True,optimize=sys.flags.optimize)
   path.write_bytes(b'value = 2\n'); os.utime(path,ns=(before.st_atime_ns,before.st_mtime_ns))
   # Establish that ordinary import really would use the stale timestamp cache.
   spec=importlib.util.spec_from_file_location('stale_sample',path)
   stale=importlib.util.module_from_spec(spec); spec.loader.exec_module(stale)
   self.assertEqual(stale.value,1)
   self.assertEqual(load_source(path).value,2)

 def test_missing_or_changed_pin_stops_before_tools(self):
  with tempfile.TemporaryDirectory(prefix='pin-test-',dir=HERE) as temp:
   path=Path(temp)/'input'; path.write_bytes(b'changed')
   with self.assertRaises(ValueError): probe.load(path,'0'*64)
   with mock.patch.object(probe,'PINS',{'missing-file':'0'*64}), \
        mock.patch.object(probe,'run') as run:
    with self.assertRaises(FileNotFoundError): probe.main()
    run.assert_not_called()

 def test_git_replacement_and_environment_isolation(self):
  # No Git execution: check only the historical helper's command contract.
  hostile={'GIT_DIR':'hostile','GIT_WORK_TREE':'hostile','GIT_CONFIG_COUNT':'1',
           'GIT_REPLACE_REF_BASE':'hostile','GIT_CEILING_DIRECTORIES':'hostile',
           'CPATH':'hostile','C_INCLUDE_PATH':'hostile','CPLUS_INCLUDE_PATH':'hostile',
           'INCLUDE':'hostile','CL':'hostile','SDKROOT':'hostile'}
  with mock.patch.dict(os.environ,hostile), mock.patch.object(probe.subprocess,'run',
       return_value=SimpleNamespace(returncode=0,stdout=b'bytes',stderr=b'')) as command:
   self.assertEqual(probe.git_blob(HERE,'commit','pinned'),b'bytes')
   args=command.call_args.args[0]; env=command.call_args.kwargs['env']
   self.assertEqual(args[:4],['git','--no-replace-objects','--no-lazy-fetch','--no-optional-locks'])
   self.assertEqual(env['GIT_CEILING_DIRECTORIES'],str(HERE.resolve().parent))
   self.assertNotIn('GIT_DIR',env)
   probe.run([probe.TOOLS/'clang.exe','--version'])
   clean=command.call_args.kwargs['env']
   self.assertEqual(clean,{k:os.environ[k] for k in ('PATH','SystemRoot','WINDIR') if k in os.environ})
   self.assertFalse(set(hostile)&set(clean))
  diagnostic=('ld.lld: error: undefined symbol: '+probe.TARGET).encode()
  self.assertEqual(probe.missing_provider(SimpleNamespace(returncode=1,stderr=diagnostic)),diagnostic.decode())
  for code in (0,2,0xc0000005,-1073741819):
   with self.assertRaises(ValueError): probe.missing_provider(SimpleNamespace(returncode=code,stderr=diagnostic))
  for text in (b'undefined symbol',probe.TARGET.encode(),b'crash'):
   with self.assertRaises(ValueError): probe.missing_provider(SimpleNamespace(returncode=1,stderr=text))

 def test_git_without_no_lazy_fetch_fails_closed(self):
  with mock.patch.object(probe.subprocess,'run',return_value=SimpleNamespace(
       returncode=129,stdout=b'',stderr=b'unknown option: --no-lazy-fetch')) as command:
   with self.assertRaises(ValueError): probe.git_blob(HERE,'deadbeef','pinned')
   self.assertIn('--no-lazy-fetch',command.call_args.args[0])
   self.assertIn('--no-replace-objects',command.call_args.args[0])
   self.assertEqual(command.call_count,1)

 def test_both_python_modes(self):
  reports=[]
  for options in (['-B'],['-B','-O']):
   p=subprocess.run([sys.executable,*options,str(HERE/'probe.py')],capture_output=True,timeout=180)
   self.assertEqual(p.returncode,1,p.stderr.decode('utf8','replace'))
   self.assertIn(b'INCOMPLETE_FAIL_CLOSED',p.stderr)
   r=json.loads(p.stdout); self.assertEqual(r['status'],'INCOMPLETE_FAIL_CLOSED')
   self.assertEqual(r['git_membership'],'not checked')
   self.assertEqual(set(r['modes']),{'c11','c++17'})
   self.assertEqual(r['reference'],{'.caller':'efe0cf8b','.leaf':'17450020034575ce8280'})
   for mode in r['modes'].values():
    self.assertTrue(mode['missing_provider_rejected'])
    self.assertEqual(mode['missing_provider_exit_code'],1)
    self.assertIn('undefined symbol',mode['missing_provider_stderr'])
    self.assertIn(probe.TARGET,mode['missing_provider_stderr'])
    self.assertEqual(len(mode['preprocessing']),2)
    self.assertEqual(len(mode['preprocessing'][0]['header_trace']),1)
    self.assertEqual(mode['preprocessing'][1]['header_trace'],[])
    self.assertEqual(set(mode['cases']),{'positive','wrong_target','wrong_data'})
    self.assertEqual(mode['cases']['positive']['caller'],r['reference']['.caller'])
    self.assertEqual(mode['cases']['positive']['leaf'],r['reference']['.leaf'])
    self.assertEqual(mode['cases']['wrong_target']['leaf'],r['reference']['.leaf'])
    self.assertNotEqual(mode['cases']['wrong_target']['caller'],r['reference']['.caller'])
    self.assertEqual(mode['cases']['wrong_data']['caller'],r['reference']['.caller'])
    self.assertNotEqual(mode['cases']['wrong_data']['leaf'],r['reference']['.leaf'])
    self.assertEqual(set(mode['raw_mutations_rejected']),{'caller-rela-addend','caller-rd','caller-rela-offset','caller-rela-type','leaf-anchor','leaf-hi-type','final-PT_LOAD','final-caller-rd','final-leaf-byte','final-extra-alloc','final-undefined','final-extra-rela'})
   reports.append(r)
  self.assertEqual(reports[0],reports[1])

class RecordingResult(unittest.TextTestResult):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs); self.ids=[]
 def startTest(self,test):
  self.ids.append(test.id()); super().startTest(test)

if __name__=='__main__':
 result=unittest.main(verbosity=2,exit=False,testRunner=unittest.TextTestRunner(resultclass=RecordingResult)).result
 expected=collections.Counter(ProbeTest.__module__+'.ProbeTest.'+name for name in (
  'test_source_loader_ignores_stale_pyc','test_missing_or_changed_pin_stops_before_tools',
  'test_git_replacement_and_environment_isolation','test_git_without_no_lazy_fetch_fails_closed',
  'test_both_python_modes'))
 # Compare the actual IDs, including multiplicity, not merely the count.
 if (collections.Counter(result.ids)!=expected or result.skipped or result.expectedFailures or
     result.unexpectedSuccesses or not result.wasSuccessful()):
  print('FAIL_CLOSED: full suite requires exact 5 test IDs, 0 skips/xfail/xpass',file=sys.stderr)
  sys.exit(1)
 print('FULL_SUITE: 5 tests; 0 skips, 0 expected failures, 0 unexpected successes',file=sys.stderr)
