#!/usr/bin/env python3
"""Prove a valid malicious reader pyc is ignored by the actual probe."""
import importlib.util
import json
import marshal
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def need(ok, why):
    if not ok: raise ValueError(why)


def main():
    need(len(sys.argv)==2 and sys.argv[1] in ('0','1'), 'expected level')
    level=int(sys.argv[1]); need(sys.flags.optimize==level, 'optimization')
    # Load the harness as source, not via a possibly stale bytecode cache.
    harness={'__name__':'probe_harness', '__file__':str(HERE/'test_probe.py')}
    exec(compile((HERE/'test_probe.py').read_bytes(),str(HERE/'test_probe.py'),'exec'),harness)
    source,ns,profiles=harness['verified_probe']()
    cache=HERE/'__pycache__'
    name='elf.'+sys.implementation.cache_tag+('.opt-1' if level else '')+'.pyc'
    poison=cache/name
    cache.mkdir()  # refuse to touch any pre-existing directory
    try:
        reader=HERE/'elf.py'
        payload=compile('raise RuntimeError("PYCDATA_POISON_EXECUTED")',str(reader),'exec')
        poison.write_bytes(importlib.util.MAGIC_NUMBER+(3).to_bytes(4,'little')+importlib.util.source_hash(reader.read_bytes())+marshal.dumps(payload))
        flags=['-I','-B',*(['-O'] if level else [])]
        code='import importlib.util,sys; s=importlib.util.spec_from_file_location("elf",sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)'
        control=subprocess.run([sys.executable,*flags,'-c',code,str(reader)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
        need(control.returncode != 0 and b'PYCDATA_POISON_EXECUTED' in control.stderr, 'poison not loadable by normal import')
        p=harness['run_probe'](level,source)
        need(p.returncode==1 and not p.stderr, 'probe rejected before diagnostic: '+p.stderr.decode('utf8','replace'))
        report=json.loads(p.stdout)
        harness['check'](report,level,ns,profiles)
    finally:
        if poison.exists(): poison.unlink()
        cache.rmdir()
    print('PASS valid poisoned pyc ignored; optimize='+str(level)+'; probe remains fail closed')


if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('FAIL: '+str(exc),file=sys.stderr); sys.exit(1)
