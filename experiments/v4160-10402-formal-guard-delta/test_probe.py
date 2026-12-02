#!/usr/bin/env python3
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

path=Path(__file__).with_name('probe.py')
spec=importlib.util.spec_from_file_location('guard_delta_probe',path)
p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
data=p.snapshot(); p.check_pins(data); baseline=p.analyze(data)
proposal=baseline['proposal']
expected_old=b'''REGION void tsl9_state_leaf_entry_10402(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlhu a0, 80(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
expected_new=b'ENTRY int tsl9_state_leaf_entry_10402(void);'
if (proposal['offset'] != 14770 or bytes.fromhex(proposal['old_hex']) != expected_old
    or bytes.fromhex(proposal['new_hex']) != expected_new
    or p.sha(expected_old) != '1462f9fb43b4dcabed6f16f8241dd4adb0e453bede725ef49d6232d160ce7977'
    or p.sha(expected_new) != 'b4e042967011d394de169d742df92c2e20302af09da2b86a2ca005fae18c6eda'
    or proposal['derived_sha256'] != '50c9880d57ad1d679c2a2a9a3c586149c772f3e0e59771b94e2510242a1b4a83'
    or proposal['leaf_path'] != 'src/native/receive/state_leaf_10402.c'
    or proposal['leaf_sha256'] != '1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623'
    or baseline['alias'] != {'tsl9_events_external_10402':'tsl9_state_leaf_entry_10402'}
    or baseline['unit']['scope'] != 'Original 27 state-event reader roots plus 2 called helpers: 472B,153 instructions,45 architectural regions. C11/C++17 preserve 438 non-control bytes and 10 typed branches/calls; static original-VA encoding reproduces all selected original bytes. Original AUIPC/GP reads, packed fields, two helper calls, 16B frame and RA save/restore retained. No memory ownership, physical field meaning, private ABI, MCU/ROM/IRQ or OTA proof; no target/model/ISA execution.'):
    raise RuntimeError('local regression constants mismatch')

def rejected(label, changes, expected):
    altered=dict(data); m=json.loads(altered['src/source-manifest.json']); b=json.loads(altered['src/source-build-manifest.json'])
    changes(m,b)
    altered['src/source-manifest.json']=json.dumps(m).encode(); altered['src/source-build-manifest.json']=json.dumps(b).encode()
    try: p.analyze(altered)
    except ValueError as e:
        if str(e)!=expected: raise RuntimeError(label+': '+str(e))
    else: raise RuntimeError(label+' accepted')

def record(m): return next(x for x in m['files'] if x['destination']==p.SOURCE)
def unit(m): return next(x for x in m['native_units'] if x['curated_unit']==p.SOURCE)
def add_unit(m, **changes):
    duplicate=copy.deepcopy(unit(m)); duplicate.update(changes); m['native_units'].append(duplicate)
def rejected_data(label, altered, expected):
    try: p.analyze(altered)
    except ValueError as e:
        if str(e)!=expected: raise RuntimeError(label+': '+str(e))
    else: raise RuntimeError(label+' accepted')

bad_spec=dict(data); doc=json.loads(data[p.SPEC]); doc['source_sha256']='0'*64; bad_spec[p.SPEC]=json.dumps(doc).encode()
rejected_data('bad spec hash',bad_spec,'spec source hash mismatch')
changed_origin=dict(data); changed_origin[p.ORIGIN]+=b'\n'
rejected_data('changed actual origin',changed_origin,'spec source hash mismatch')
rejected('same name different paths',lambda m,b:add_unit(m,curated_unit='src/other.c',origin_unit='experiments/other.c'),'native unit name count != 1')
rejected('duplicate origin',lambda m,b:add_unit(m,name='other',curated_unit='src/other.c'),'native unit origin count != 1')
rejected('duplicate curated',lambda m,b:add_unit(m,name='other',origin_unit='experiments/other.c'),'native unit curated count != 1')
rejected('wrong record',lambda m,b:record(m).update(sha256='0'*64),'ordinary record mismatch')
rejected('extra entry',lambda m,b:m['files'].append(copy.deepcopy(m['files'][0])),'inventory count mismatch')
rejected('remove',lambda m,b:m['files'].remove(record(m)),'ordinary record count != 1')
rejected('duplicate',lambda m,b:m['files'].append(copy.deepcopy(record(m))),'ordinary record count != 1')
missing=dict(data); del missing[p.SPEC]
try: p.check_pins(missing)
except ValueError as e:
    if str(e)!='pin inventory mismatch': raise
else: raise RuntimeError('missing expected pin accepted')
for options in (['-B'],['-O','-B']):
    r=subprocess.run([sys.executable,*options,str(path)],capture_output=True,text=True)
    result=json.loads(r.stdout)
    if r.returncode!=1 or result['passed'] is not False or result['status']!='unapproved-proposal' or result['proposal']!=baseline: raise RuntimeError(str(result))
print('actual snapshot and in-memory negative cases OK; probe false/exit 1')
