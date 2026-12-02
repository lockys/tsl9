#!/usr/bin/env python3
"""Validate the fail-closed diagnostic using the exact verified probe source."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROBE_PIN = 'c2103ea669c88827bb08476feff5b07c75a6f2ee7c0bb66763b3d9efea07705d'
REASONS = {
    'wrong_base':'final RAM', 'wrong_offset':'final section-backed record_flag_bf13',
    'extra_allocation':'final allocation', 'raw_ram_type':'ELF extent',
    'raw_code':'final BIN bd5a', 'raw_alias_abs':'final section-backed record_flag_bf13',
    'raw_eflags':'ELF type/entry/EFLAGS RVC', 'raw_pt_load':'PT_LOAD',
    **{'raw_'+n+'_'+v:'leaf HI' for n in ('bd5a','bd64') for v in ('addend','symbol')},
    **{'raw_'+n+'_symstr':('section name string table type' if n == 'full' else 'symbol string table type') for n in ('full','gc','final')},
    **{'raw_'+n+'_shstr':'section name string table type' for n in ('full','gc','final')},
    **{'raw_'+n+'_duplicate_global':'symbol local boundary' for n in ('full','gc','final')},
    **{'raw_'+n+'_'+v:'unsupported section type' for n in ('full','gc','final') for v in ('relr','dynsym','unknown_relocation')},
    **{'raw_'+n+'_zero_%02d'%i:'symbol zero entry' for n in ('full','gc','final') for i in range(16)},
    **{'raw_'+n+'_boundary_'+v:'symbol local boundary' for n in ('full','gc','final') for v in ('zero','all')},
    **{'raw_'+n+'_section_forged':'SECTION symbol metadata' for n in ('full','gc','final')},
    **{'raw_gc_section_'+v:('symbol local boundary' if v == 'binding' else 'SECTION symbol metadata') for v in ('name','value','size','binding','other','index')},
    'missing_provider':'linker: missing tsl9_runtime_reset_ram',
    'duplicate_carrier':'linker: duplicate tsl9_runtime_reset_ram',
}
HASHES = {'full_sha256':'981e3773fbf09116267558aae6876a9a04c481f195b7a041ef8738f3d71b5eb1',
          'gc_sha256':'aed941b55469c0e76af7587650e378b3bc4fff27ee316669ce9a033e1db60cf3',
          'final_sha256':'bfe0e0df062c0204c9fcf6c8a7159cb46df90d4ffd87060404012bd47d5d9b00'}
GAPS = ['published manifest provenance not established', 'full source object and adversarial mutation matrix not yet exhaustively validated']


def require(ok, message):
    if not ok: raise ValueError(message)


def verified_probe():
    source = (HERE/'probe.py').read_bytes()
    require(hashlib.sha256(source).hexdigest() == PROBE_PIN, 'probe source pin')
    ns = {'__name__':'verified_probe', '__file__':str(HERE/'probe.py')}
    exec(compile(source, str(HERE/'probe.py'), 'exec'), ns)
    # Validate actual local inputs, not just the report's claimed pin strings.
    data = {name:ns['load'](ns['ROOT']/name, pin) for name,pin in ns['PINS'].items()}
    for name,pin in ns['TOOLPINS'].items(): ns['load'](ns['TOOLS']/name, pin)
    ns['load'](ns['STDINT'], ns['HEADERPIN'])
    profiles = json.loads(data['src/source-build-manifest.json'])['code_profiles']['runtime-reset']
    return source, ns, profiles


def run_probe(level, source):
    # Feed the already hashed bytes to the subprocess; never reopen probe.py there.
    code = ('import sys; p=sys.argv[1]; sys.argv=[p]; '
            'exec(compile(sys.stdin.buffer.read(),p,"exec"),'
            '{"__name__":"__main__","__file__":p})')
    return subprocess.run([sys.executable,'-I','-B',*(['-O'] if level else []),'-c',code,str(HERE/'probe.py')],
                          input=source,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)


def keys(obj, expected, label):
    require(type(obj) is dict and set(obj) == set(expected), label)


def check(report, level, ns, profiles):
    keys(report, ('status','python_optimize','cases','gaps','pins','tool_pins'), 'report fields')
    require(report['status'] == 'INCOMPLETE_FAIL_CLOSED', 'status')
    require(type(report['python_optimize']) is int and report['python_optimize'] == level, 'optimization')
    require(report['pins'] == ns['PINS'] and report['tool_pins'] == ns['TOOLPINS'], 'pins')
    require(report['gaps'] == GAPS, 'gaps')
    cases=report['cases']
    require(type(cases) is list and len(cases)==2, 'case matrix')
    for case, language, profile in zip(cases, ('c11','c++17'), ('c','cpp')):
        keys(case, ('language','profile','full_sha256','gc_sha256','final_sha256','selected_bytes','negatives'), 'case fields')
        require(case['language'] == language and case['profile'] == profiles[profile], 'language/profile')
        require(all(case[k] == v for k,v in HASHES.items()), 'artifact hashes')
        require(case['selected_bytes'] == {'bd5a':'97070020a38ca71a8280','bd64':'170500200345f51a8280'}, 'selected bytes')
        neg=case['negatives']
        keys(neg, REASONS, 'negative matrix')
        require(all(neg[k]==v for k,v in REASONS.items()), 'negative reason')


def rejected(report, level, ns, profiles):
    try: check(report, level, ns, profiles)
    except (ValueError, KeyError, TypeError): return
    raise ValueError('harness accepted altered report')


def exercise_schema(report, level, ns, profiles):
    # Delete each field, inject an extra field in each object, and alter every
    # leaf in both cases, including profile arguments, hashes, pins and reasons.
    def visit(path, value):
        if type(value) is dict:
            x=copy.deepcopy(report); obj=x
            for part in path: obj=obj[part]
            obj['forged_extra']=1; rejected(x,level,ns,profiles)
            for key,child in value.items():
                x=copy.deepcopy(report); obj=x
                for part in path: obj=obj[part]
                del obj[key]; rejected(x,level,ns,profiles)
                visit(path+[key],child)
        elif type(value) is list:
            for i,child in enumerate(value):
                x=copy.deepcopy(report); obj=x
                for part in path: obj=obj[part]
                del obj[i]; rejected(x,level,ns,profiles)
                visit(path+[i],child)
        else:
            x=copy.deepcopy(report); obj=x
            for part in path[:-1]: obj=obj[part]
            obj[path[-1]] = 'FORGED' if type(value) is not int else 1-level
            rejected(x,level,ns,profiles)
    visit([],report)


def main():
    require(len(sys.argv)==2 and sys.argv[1] in ('0','1'), 'expected 0 or 1')
    level=int(sys.argv[1]); require(sys.flags.optimize==level, 'wrapper optimization')
    source,ns,profiles=verified_probe()
    p=run_probe(level,source)
    require(p.returncode==1 and not p.stderr, 'probe failed before diagnostic or did not fail closed: '+p.stderr.decode('utf8','replace'))
    report=json.loads(p.stdout); check(report,level,ns,profiles)
    exercise_schema(report,level,ns,profiles)
    print('PASS diagnostic tests; probe remains INCOMPLETE_FAIL_CLOSED exit=1; optimize='+str(level))


if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('FAIL: '+str(exc),file=sys.stderr); sys.exit(1)
