#!/usr/bin/env python3
"""Replay using only pin-checked inputs and this experiment in an isolated tree."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
# Execute source, never a possibly stale bytecode cache.
ns={'__name__':'subset_probe','__file__':str(HERE/'probe.py')}
exec(compile((HERE/'probe.py').read_bytes(),str(HERE/'probe.py'),'exec'),ns)

def main():
 with tempfile.TemporaryDirectory(prefix='subset-',dir=HERE) as temp:
  root=Path(temp); experiment=root/'experiments/v4160-81ee-caller-link'
  experiment.mkdir(parents=True)
  for name,digest in ns['PINS'].items():
   data=ns['load'](ROOT/name,digest)
   path=root/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
  for name in ('probe.py','test_probe.py'):
   (experiment/name).write_bytes((HERE/name).read_bytes())
  # Poison compiler lookup paths; the pinned resource header must still be used.
  poison=root/'poison'; poison.mkdir(); (poison/'stdint.h').write_text('#error poisoned header\n')
  no_path={**os.environ,'PATH':'','CPATH':str(poison),'C_INCLUDE_PATH':str(poison),
           'CPLUS_INCLUDE_PATH':str(poison),'INCLUDE':str(poison)}
  candidate=experiment/'candidate.c'; original=candidate.read_bytes()
  for options in (['-B'],['-B','-O']):
   p=subprocess.run([sys.executable,*options,str(experiment/'probe.py')],cwd=root,
                    env=no_path,capture_output=True,timeout=180)
   if p.returncode!=1 or b'INCOMPLETE_FAIL_CLOSED' not in p.stderr:
    raise ValueError('subset probe failed: '+p.stderr.decode('utf8','replace'))
   report=json.loads(p.stdout)
   if report['status']!='INCOMPLETE_FAIL_CLOSED' or report['git_membership']!='not checked':
    raise ValueError('subset report status')
   for damage in ('changed','missing'):
    if damage=='changed': candidate.write_bytes(original+b'\n')
    else: candidate.unlink()
    bad=subprocess.run([sys.executable,*options,str(experiment/'probe.py')],cwd=root,
                       env=no_path,capture_output=True,timeout=180)
    if bad.returncode!=1 or bad.stdout or not bad.stderr.startswith(b'FAILED: '):
     raise ValueError('subset '+damage+' pin did not fail closed')
    candidate.write_bytes(original)
   p=subprocess.run([sys.executable,*options,str(experiment/'test_probe.py')],cwd=root,
                    capture_output=True,timeout=300)
   marker=b'FULL_SUITE: 5 tests; 0 skips, 0 expected failures, 0 unexpected successes'
   if p.returncode!=0 or marker not in p.stderr:
    raise ValueError('subset test failed: '+p.stderr.decode('utf8','replace'))
   # Exercise the actual CLI and runner, including a fivefold duplicate that
   # used to satisfy the count-only gate. Inject decorators before __main__.
   cli='''import sys, unittest
path=sys.argv[1]; kind=sys.argv[2]
source=open(path,encoding='utf8').read()
injection=""
if kind == 'skip': injection="ProbeTest.test_source_loader_ignores_stale_pyc = unittest.skip('synthetic')(ProbeTest.test_source_loader_ignores_stale_pyc)\\n"
if kind == 'xfail': injection="ProbeTest.test_source_loader_ignores_stale_pyc = unittest.expectedFailure(lambda self: self.fail('synthetic'))\\n"
if kind == 'xpass': injection="ProbeTest.test_source_loader_ignores_stale_pyc = unittest.expectedFailure(lambda self: None)\\n"
source=source.replace("if __name__=='__main__':",injection+"if __name__=='__main__':")
name='ProbeTest.test_source_loader_ignores_stale_pyc'
sys.argv=[path]+([name]*5 if kind=='duplicate' else [name] if kind=='single' else [])
__file__=path
exec(compile(source,path,'exec'),globals())
'''
   for kind in ('duplicate','single','skip','xfail','xpass'):
    bad=subprocess.run([sys.executable,*options,'-c',cli,str(experiment/'test_probe.py'),kind],
                       cwd=root,env=no_path,capture_output=True,timeout=300)
    evidence={'duplicate':b'Ran 5 tests','single':b'Ran 1 test',
              'skip':b'skipped=1','xfail':b'expected failures=1','xpass':b'unexpected successes=1'}[kind]
    if (bad.returncode!=1 or b'FAIL_CLOSED: full suite requires exact 5 test IDs' not in bad.stderr or
        marker in bad.stderr or evidence not in bad.stderr or b'FAIL: ' in bad.stderr or b'ERROR: ' in bad.stderr):
     raise ValueError('CLI '+kind+' did not fail closed: '+bad.stderr.decode('utf8','replace'))
   print('subset %s: poisoned headers ignored; changed/missing pins and CLI duplicate/single/skip/xfail/xpass rejected; %s' % (' '.join(options),marker.decode()))
 return 0

if __name__=='__main__':
 try: sys.exit(main())
 except Exception as e:
  print('FAIL_CLOSED: '+str(e),file=sys.stderr); sys.exit(1)
