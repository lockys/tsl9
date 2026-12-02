#!/usr/bin/env python3
"""Offline adversarial tests; all fixtures live inside this experiment."""
import copy
import hashlib
import importlib.util
import json
import marshal
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PROBE_SHA256 = 'bce339ccf3da56dbba2fb691e6bfb48a4de652d98b27a9cb1afb880b7ad42384'


def need(ok, why):
    if not ok: raise ValueError(why)


def rejects(fn, message):
    try: fn()
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        need(message in str(exc), 'wrong rejection: '+str(exc)+' expected '+message)
        return
    raise ValueError('accepted: '+message)


def main():
    need(len(sys.argv)==2 and sys.argv[1] in ('0','1'), 'level')
    level=int(sys.argv[1]); need(level==sys.flags.optimize, 'optimization')
    source=(HERE/'probe.py').read_bytes()
    need(hashlib.sha256(source).hexdigest()==PROBE_SHA256, 'new probe identity')
    ns={'__name__':'test_subject','__file__':str(HERE/'probe.py')}
    exec(compile(source,str(HERE/'probe.py'),'exec'),ns)
    data=ns['inputs'](ns['ROOT']); ns['mappings'](data)
    with tempfile.TemporaryDirectory(prefix='fixtures-', dir=HERE) as td:
        root=Path(td)
        for path, raw in data.items():
            p=root/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(raw)
        need(ns['inputs'](root)==data, 'snapshot bytes')
        for name, raw in data.items():
            p=root/name
            p.unlink(); rejects(lambda:ns['inputs'](root), 'missing input: '+name)
            p.write_bytes(raw+b'\0'); rejects(lambda:ns['inputs'](root), 'identity: '+name)
            p.write_bytes(raw)
        # Independently exercise the mapping guard, without the hash gate masking mutations.
        for name, section, selector, fields in [
            ('src/source-manifest.json','files','destination',('origin','replacements','sha256','origin_sha256')),
            ('src/source-manifest.json','native_units','curated_unit',('origin_unit','origin_unit_sha256','profile')),
            ('src/source-build-manifest.json','files','destination',('sha256',)),
            ('src/source-build-manifest.json','native_units','curated_unit',('name','profile'))]:
            obj=json.loads(data[name]); idx=next(i for i,x in enumerate(obj[section]) if x[selector]==ns['DEST'])
            for field in fields:
                mutated=copy.deepcopy(obj); mutated[section][idx][field]='BAD'
                d=dict(data); d[name]=json.dumps(mutated).encode()
                rejects(lambda:ns['mappings'](d), 'mapping')
            for action in ('missing','duplicate'):
                mutated=copy.deepcopy(obj)
                if action=='missing': del mutated[section][idx]
                else: mutated[section].append(copy.deepcopy(mutated[section][idx]))
                d=dict(data); d[name]=json.dumps(mutated).encode()
                rejects(lambda:ns['mappings'](d), 'mapping count')
        bm=json.loads(data['src/source-build-manifest.json'])
        for key in ('c','cpp'):
            for i in range(len(ns['PROFILES'][key])):
                mutated=copy.deepcopy(bm); mutated['code_profiles']['runtime-reset'][key][i]+='_BAD'
                d=dict(data); d['src/source-build-manifest.json']=json.dumps(mutated).encode()
                rejects(lambda:ns['mappings'](d), 'full profile sequence')
        # Place a valid hash-based hostile pyc next to an exact reader copy.
        reader=root/ns['BASE']/'elf.py'; cache=reader.parent/'__pycache__'; cache.mkdir()
        poison=cache/('elf.'+sys.implementation.cache_tag+('.opt-1' if level else '')+'.pyc')
        code=compile('raise RuntimeError("PYCDATA_POISON_EXECUTED")',str(reader),'exec')
        poison.write_bytes(importlib.util.MAGIC_NUMBER+(3).to_bytes(4,'little')+importlib.util.source_hash(reader.read_bytes())+marshal.dumps(code))
        flags=['-I','-B']+(['-O'] if level else [])
        loader='import importlib.util,sys; s=importlib.util.spec_from_file_location("elf",sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)'
        p=subprocess.run([sys.executable,*flags,'-c',loader,str(reader)],capture_output=True,timeout=30)
        need(p.returncode!=0 and b'PYCDATA_POISON_EXECUTED' in p.stderr, 'pyc control')
        # Actual pinned prior diagnostic reads and directly executes the reader
        # bytes from this snapshot, where a normal import runs the poison.
        old=ns['source_module'](data[ns['BASE']+'probe.py'],root/ns['BASE']/'probe.py','pinned_prior')
        old['ROOT']=root; old['HERE']=HERE
        import contextlib, io
        out=io.StringIO()
        saved_argv=sys.argv
        try:
            sys.argv=[str(root/ns['BASE']/'probe.py')]
            with contextlib.redirect_stdout(out): result=old['main']()
        finally:
            sys.argv=saved_argv
        need(result==1, 'prior fail closed')
        harness=ns['source_module'](data[ns['BASE']+'test_probe.py'],root/ns['BASE']/'test_probe.py','pinned_harness')
        report=json.loads(out.getvalue()); harness['check'](report,level,old,ns['PROFILES'])
        harness['exercise_schema'](report,level,old,ns['PROFILES'])
    # Run the actual new entry point from the same verified in-memory bytes.
    code='import sys; p=sys.argv[1]; sys.argv=[p]; exec(compile(sys.stdin.buffer.read(),p,"exec"),{"__name__":"__main__","__file__":p})'
    p=subprocess.run([sys.executable,*flags,'-c',code,str(HERE/'probe.py')],input=source,capture_output=True,timeout=300)
    need(p.returncode==1 and not p.stderr, 'new probe failed before report: '+p.stderr.decode('utf8','replace'))
    report=json.loads(p.stdout)
    need(set(report)=={'status','remote_membership','clean_replay','python_optimize','identities','profiles','prior_diagnostic'}, 'report fields')
    need(report['status']=='INCOMPLETE_FAIL_CLOSED' and report['remote_membership'].startswith('UNKNOWN') and report['clean_replay']=='UNKNOWN', 'evidence status')
    need(report['python_optimize']==level and report['profiles']==ns['PROFILES'], 'report profile')
    need(report['identities']=={k:{'sha256':v[0],'git_blob_sha1':v[1]} for k,v in ns['PINS'].items()}, 'report identity set')
    harness['check'](report['prior_diagnostic'],level,old,ns['PROFILES'])
    badcode='import sys; p=sys.argv[1]; sys.argv=[p,"fake-receipt"]; exec(compile(sys.stdin.buffer.read(),p,"exec"),{"__name__":"__main__","__file__":p})'
    bad=subprocess.run([sys.executable,*flags,'-c',badcode,str(HERE/'probe.py')],input=source,capture_output=True,timeout=30)
    need(bad.returncode==1 and not bad.stdout and b'no remote evidence supplied' in bad.stderr, 'unverified evidence rejected')
    print('PASS local identity, mutation, snapshot and pyc tests; probe exit=1; optimize='+str(level))


if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('FAIL: '+str(exc),file=sys.stderr); sys.exit(1)
