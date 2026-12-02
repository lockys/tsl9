#!/usr/bin/env python3
"""Static, read-only guard delta diagnostic; never an approval."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = {
'scripts/verify-curated-source.py':'1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
'scripts/generate-source-build-manifest.py':'7c1fd60502256a51bd2807e5b95b0969dc801095765d04293815b5ffe25e52ae',
'scripts/source-build-support.py':'50d8e229a2f95128197a9dccd1a04c187ac98a192d911c74e20305d6e1d5fadd',
'scripts/verify-source-aggregate.py':'e6fd9bb60f2414fe7a60f25d3e751c0d459978a25487c234b926ce4248674a37',
'src/source-manifest.json':'30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
'src/source-build-manifest.json':'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
'src/compact-layout.json':'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
'src/native/receive/state_leaf_reads.c':'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
'experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c':'28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
'experiments/tsl9-state-callbacks/spec-v1.json':'73b2e7aba699d6b21cfd26f5708588bfb6cab321da7372b5d94b721d0aff906d',
'experiments/tsl9-state-callbacks/integration-v1.json':'ba9b92249ae0ce931a5cf6c4abd54e26b10e228d810e227d9e54edc770cf87f7',
'experiments/v4160-10402-formal-source-candidate/snapshot/leaf.c':'1738aa9c65a2520f21b0d545f7422a21263962c421b6b54a06b0d308e38b6623',
}
SOURCE='src/native/receive/state_leaf_reads.c'
ORIGIN='experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c'
LEAF='experiments/v4160-10402-formal-source-candidate/snapshot/leaf.c'
SPEC='experiments/tsl9-state-callbacks/spec-v1.json'
OLD=b'''REGION void tsl9_state_leaf_entry_10402(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlhu a0, 80(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
NEW=b'ENTRY int tsl9_state_leaf_entry_10402(void);'

def need(ok, reason):
    if not ok: raise ValueError(reason)
def sha(data): return hashlib.sha256(data).hexdigest()
def parse(data):
    def pairs(items):
        result={}
        for k,v in items:
            need(k not in result, 'duplicate JSON key: '+k); result[k]=v
        return result
    return json.loads(data, object_pairs_hook=pairs, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
def snapshot(): return {path:(ROOT/path).read_bytes() for path in PINS}
def check_pins(data, pins=PINS):
    need(set(data)==set(pins), 'pin inventory mismatch')
    for path, pin in pins.items(): need(sha(data[path])==pin, 'pin mismatch: '+path)
def one(items, predicate, label):
    found=[x for x in items if predicate(x)]
    need(len(found)==1, label+' count != 1')
    return found[0]

def analyze(data):
    m=parse(data['src/source-manifest.json']); b=parse(data['src/source-build-manifest.json'])
    spec=parse(data[SPEC]); layout=parse(data['src/compact-layout.json'])
    need(spec['source']==ORIGIN and spec['curated_source']==SOURCE, 'spec association mismatch')
    need(spec['source_sha256']==sha(data[ORIGIN]), 'spec source hash mismatch')
    file=one(m['files'],lambda x:x.get('destination')==SOURCE,'ordinary record')
    need(file=={'origin':ORIGIN,'destination':SOURCE,'replacements':[], 'origin_sha256':sha(data[ORIGIN]),'sha256':sha(data[SOURCE])}, 'ordinary record mismatch')
    need(data[ORIGIN]==data[SOURCE], 'origin source mismatch')
    unit=one(m['native_units'],lambda x:x.get('curated_unit')==SOURCE,'native unit curated')
    need(one(m['native_units'],lambda x:x.get('name')=='state-leaf-reads','native unit name') is unit, 'native unit name association mismatch')
    need(one(m['native_units'],lambda x:x.get('origin_unit')==ORIGIN,'native unit origin') is unit, 'native unit origin association mismatch')
    need(unit['name']=='state-leaf-reads' and unit['profile']=='queue-consumer-a0-a5' and unit['origin_unit']==ORIGIN and unit['origin_unit_sha256']==sha(data[ORIGIN]), 'native unit mismatch')
    need(data[SOURCE].count(OLD)==1, 'replacement count != 1')
    i=data[SOURCE].index(OLD); derived=data[SOURCE][:i]+NEW+data[SOURCE][i+len(OLD):]
    bf=one(b['files'],lambda x:x.get('destination')==SOURCE,'build file')
    need(bf=={'destination':SOURCE,'sha256':sha(data[SOURCE])}, 'build file mismatch')
    bu=one(b['native_units'],lambda x:x.get('curated_unit')==SOURCE,'build unit')
    need(one(b['native_units'],lambda x:x.get('name')=='state-leaf-reads','build unit name') is bu, 'build unit name association mismatch')
    need(bu=={'name':unit['name'],'curated_unit':SOURCE,'profile':unit['profile']}, 'build unit mismatch')
    alias=layout['candidate_aliases']; need(alias.get('tsl9_events_external_10402')=='tsl9_state_leaf_entry_10402', 'alias mismatch')
    need(len(m['files'])==173 and len(b['files'])==173 and len(m['native_units'])==125 and len(b['native_units'])==125, 'inventory count mismatch')
    need(len({x['destination'] for x in m['files']})==173 and len({x['destination'] for x in b['files']})==173, 'duplicate destination')
    return {'ordinary_record':file,'unit':unit,'spec':{'path':SPEC,'source':spec['source'],'curated_source':spec['curated_source']},'build_file':bf,'build_unit':bu,'flags':b['code_profiles'][unit['profile']], 'alias':{'tsl9_events_external_10402':alias['tsl9_events_external_10402']}, 'proposal':{'offset':i,'old_hex':OLD.hex(),'new_hex':NEW.hex(),'derived_sha256':sha(derived),'leaf_path':'src/native/receive/state_leaf_10402.c','leaf_sha256':sha(data[LEAF]),'minimum_observed_effects':['record replacement and changed destination hash','add leaf file and native unit with independently justified origin and profile','build file hash and inventory/unit counts change','spec, compiler flags, alias and aggregate effects require independent review; no automatic change asserted']}}

def main():
    result={'passed':False,'status':'diagnostic','proposal':None,'missing':{'provenance':'independent origin and replacement authorization absent','gp':'live GP and memory ownership not established','witness':'definition, placement and relaxation not established','guard_acceptance_policy':'no independent acceptance policy or approval','integration':'build, link, aggregate and runtime not verified','caller_reference':'actual caller and reference BIN not read or verified in this snapshot; no caller/reference claims inherited'}}
    try:
        data=snapshot(); check_pins(data); analysis=analyze(data)
        need(snapshot()==data,'input changed during analysis')
        result.update(status='unapproved-proposal',proposal=analysis)
    except (OSError,ValueError,KeyError,TypeError) as e: result['error']=str(e)
    print(json.dumps(result,indent=2)); return 1
if __name__=='__main__': sys.exit(main())
