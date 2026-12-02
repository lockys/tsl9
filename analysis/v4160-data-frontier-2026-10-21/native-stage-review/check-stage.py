"""Independent actual finite-data ELF review. No compiler/producer/target invocation."""
import argparse
import ast
import collections
import hashlib
import json
import re
import runpy
import struct
from pathlib import Path

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
RECEIPT=ROOT/'build/finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json'
RECEIPT_SHA='19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45'
READER=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
READER_SHA='735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
CLOSED={
 '__tsl9v4160_address_19dec','__tsl9v4160_address_1a69c',
 *('__tsl9v4160_conditional_address_'+s for s in ['1a608','1a614','1a61c','1a628','1a62c'])}
CANONICAL_PARAMETERS={'__tsl9v4160_address_'+s for s in ['1a430','1a454','1a478']}


def sha(value):return hashlib.sha256(value).hexdigest()
def file_sha(path):return sha(Path(path).read_bytes())
def load(path):return json.loads(Path(path).read_bytes())
def encoded(value):return (json.dumps(value,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
def relative(path):return Path(path).resolve().relative_to(W).as_posix()


def source_arrays(plan,raw):
    source=(ROOT/plan['source']).read_text()
    header=(ROOT/plan['header']).read_text()
    pattern=r'ORIGINAL_RO\(([0-9a-f]+)\)\s+const\s+(unsigned char|uint16_t)\s+(\w+)\[(\d+)\]\s*=\s*(\{.*?\}|"[^"\n]*")\s*;'
    rows={}
    for match in re.finditer(pattern,source,re.S):
        address,kind,name,count,body=match.groups();base=int(address,16);count=int(count)
        if body.startswith('{'):
            values=ast.literal_eval('['+body[1:-1]+']')
            values=[ord(x) if isinstance(x,str) else x for x in values]
            assert len(values)==count
            data=bytes(values) if kind=='unsigned char' else struct.pack('<'+'H'*count,*values)
        else:
            data=ast.literal_eval(body).encode('ascii')+b'\0';assert len(data)==count
        assert data==raw[base-0x8000:base-0x8000+len(data)]
        assert re.search(r'extern const\s+'+re.escape(kind)+r'\s+'+name+r'\['+str(count)+r'\];',header)
        rows[name]=dict(name=name,originalVA=base,bytes=len(data),elements=count,type=kind,sha256=sha(data))
    assert len(rows)==10 and sum(x['bytes'] for x in rows.values())==232
    assert not any(name in source or name in header for name in CANONICAL_PARAMETERS)
    for item in plan['items']:
        row=rows[item['name']]
        assert row['originalVA']==item['originalVA'] and row['bytes']==item['bytes'] and row['sha256']==item['sha256']
    return rows


def gate(e,items,metadata,linked=False):
    for item in items:
        sec=e['byname'][item['section']];sym=metadata['named'](e,item['name'])
        assert (sec['type'],sec['flags'],sec['size'],sec['align'])==(1,2,item['bytes'],1)
        assert sec['data']==bytes.fromhex(item['raw_hex'])
        assert (sym['section'],sym['info'],sym['other'],sym['size'],sym['value'])==(sec['index'],0x11,0,item['bytes'],item['originalVA'] if linked else 0)
        if linked:assert sec['address']==item['originalVA']


def expected_mutant(e,items,tag,metadata):
    first=items[0];string=next(x for x in items if x['kind']=='NUL-literal');seq=next(x for x in items if x['kind']=='conditional-U16-view')
    item=string if tag=='NUL_byte' else seq if tag=='U16_byte' else first
    data=bytearray(e['raw']);at=metadata['named'](e,item['name'])['file_offset'];sec=e['byname'][item['section']]
    if tag=='ABS':struct.pack_into('<H',data,at+14,0xfff1);struct.pack_into('<I',data,at+4,item['originalVA'])
    elif tag=='FUNC':data[at+12]=0x12
    elif tag=='short_size':struct.pack_into('<I',data,at+8,item['bytes']-1)
    elif tag=='offset1':struct.pack_into('<I',data,at+4,1)
    elif tag=='writable':struct.pack_into('<I',data,e['shoff']+sec['index']*40+8,3)
    elif tag=='wrong_section':struct.pack_into('<H',data,at+14,e['byname'][items[1]['section']]['index'])
    elif tag=='hidden':data[at+13]=2
    elif tag=='NUL_byte':data[sec['offset']+item['bytes']-1]=1
    elif tag in ('payload_byte','U16_byte'):data[sec['offset']]^=1
    else:raise AssertionError('unexpected actual fixture tag')
    return bytes(data)


def derive():
    assert file_sha(RECEIPT)==RECEIPT_SHA and file_sha(READER)==READER_SHA
    metadata=runpy.run_path(str(READER),run_name='sealed_independent_ELF_reader')
    report=load(RECEIPT);assert report['passed'] and report['schema']=='ID2966-finite-data-native-extension-v1'
    baseline_path=Path(report['baseline_receipt']);assert file_sha(baseline_path)==report['baseline_receipt_sha256']
    baseline=load(baseline_path);assert baseline['passed'] and len(baseline['allocations'])==641
    pins={}
    for name,digest in report['source_files'].items():
        assert file_sha(ROOT/name)==digest,'producer source drift: '+name
        pins[relative(ROOT/name)]=digest
    plan=load(ROOT/'evidence/finite-data-plan.json');items=plan['items']
    assert len(items)==10 and len({x['name'] for x in items})==10 and len({x['section'] for x in items})==10
    assert {x['name'] for x in items if x['closes_canonical_data_identity']}==CLOSED==set(report['closed_data_identities'])
    private={x['name'] for x in items if not x['closes_canonical_data_identity']}
    assert private==set(report['private_conditional_views'])=={'__tsl9v4160_sequence_storage_'+s for s in ['1a430','1a454','1a478']}
    assert sum(x['bytes'] for x in items if x['closes_canonical_data_identity'])==58
    assert sum(x['bytes'] for x in items if not x['closes_canonical_data_identity'])==174
    firmware=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    raw=firmware.read_bytes();assert len(raw)==76800 and sha(raw)==report['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    arrays=source_arrays(plan,raw)
    proofs=[]
    for proof in plan['proofs']:
        path=HERE.parent/proof['scope']/proof['seal'];assert file_sha(path)==proof['sha256']
        seal=load(path);assert seal['passed']
        if 'sealed' in seal:assert seal['sealed']
        members=seal.get('members',seal.get('files'))
        if isinstance(members,dict):members=[dict(path=k,**v) for k,v in members.items()]
        assert members
        for row in members:
            member=(path.parent/row['path']).resolve()
            assert member.is_relative_to(path.parent.resolve()) and member.stat().st_size==row['bytes'] and file_sha(member)==row['sha256']
        proofs.append(dict(path=relative(path),sha256=proof['sha256'],member_count=len(members),schema=seal['schema']))
    parameter_report=load(HERE.parent/'parameter-data/report.json')
    assert file_sha(HERE.parent/'parameter-data/report.json')=='dd9953932b478fc97d6dd0ac31199a70d950bdaab2c34fc2978d68a6e33caa8d'
    for p in parameter_report['parameters']:
        item=next(x for x in items if x['originalVA']==p['base'])
        assert item['name'] in private and item['bytes']==p['bytes'] and item['sha256']==p['source_sha256']
        assert list(struct.unpack('<'+'H'*p['uint16_count'],bytes.fromhex(item['raw_hex'])))==p['uint16_values_LE']
    modes={}
    for mode in ('c','cpp'):
        row=report['modes'][mode];old_path=Path(baseline['modes'][mode]['integrated_object']);new_path=Path(row['integrated_object'])
        old=metadata['elf'](old_path);new=metadata['elf'](new_path);unit=metadata['elf'](new_path.parent/'finite-data.o')
        old_witness_path=old_path.parent/'ADDRESS-WITNESS-ONLY.elf';witness_path=new_path.parent/'ADDRESS-WITNESS-ONLY.elf'
        before_witness=metadata['elf'](old_witness_path);witness=metadata['elf'](witness_path)
        assert file_sha(old_path)==baseline['modes'][mode]['integrated_sha256']=='2683ebb66dfa5f0107dbaca35495cdf629ca645698f223cc7f266554bce16aac'
        assert file_sha(old_witness_path)==baseline['modes'][mode]['numeric_witness_sha256']=='832f94f842c05170d764babd37046d7c1c836fffa091849e15f7c2f437f542ce'
        assert file_sha(new_path)==row['integrated_sha256'] and file_sha(witness_path)==row['numeric_witness_sha256']
        assert (old['kind'],new['kind'],unit['kind'],witness['kind'])==(1,1,1,2)
        old_alloc=metadata['allocated'](old);new_alloc=metadata['allocated'](new)
        assert len(old_alloc)==641 and len(new_alloc)==651 and set(new_alloc)-set(old_alloc)=={x['section'] for x in items}
        assert set(new_alloc)==set(report['allocations'])
        for name,before in old_alloc.items():
            assert all(before[key]==new_alloc[name][key] for key in ('type','flags','size','align','data'))
        gate(unit,items,metadata);gate(new,items,metadata);gate(witness,items,metadata,True)
        assert len(metadata['allocated'](unit))==10 and not unit['relas'] and not metadata['und'](unit)
        assert {s['name'] for s in unit['symbols'] if s['bind']!=0}=={x['name'] for x in items}
        assert metadata['und'](new)==metadata['und'](old)-CLOSED and len(metadata['und'](old))==30 and len(metadata['und'](new))==23
        for name in CANONICAL_PARAMETERS:
            symbol=metadata['named'](new,name)
            assert (symbol['section'],symbol['value'],symbol['size'],symbol['info'],symbol['other'])==(0,0,0,0x10,0)
            assert not any(s['name']==name for s in unit['symbols'])
        old_roles=metadata['symbol_counter'](old,CLOSED);new_roles=metadata['symbol_counter'](new,CLOSED)
        assert not old_roles-new_roles,'every inherited local/global/SECTION/bind/other occurrence'
        expected=collections.Counter()
        for role,count in metadata['symbol_counter'](unit,CLOSED).items():
            if role==('', '#0',0,0,0,0):continue
            name,section,value,size,info,other=role
            if section=='.riscv.attributes':
                sec=unit['byname'][section]
                assert (value,size,info,other)==(0,0,0,0) and sec['type']==0x70000003 and not sec['flags']&2
                section='#65521'
            expected[(name,section,value,size,info,other)]+=count
        expected.update(('',x['section'],0,0,3,0) for x in items)
        assert new_roles-old_roles==expected,'exact actual-unit metadata plus output SECTIONs; no mapping-name allowlist'
        old_globals=collections.Counter(metadata['symbol_key'](old,s) for s in old['symbols'] if s['bind']!=0 and s['name'] not in CLOSED)
        remaining_globals=collections.Counter(metadata['symbol_key'](new,s) for s in new['symbols'] if s['bind']!=0 and s['name'] not in CLOSED|private)
        assert old_globals==remaining_globals
        addresses={n:metadata['named'](before_witness,n)['value'] for n in metadata['und'](old)}
        old_sem=metadata['semantic_counter'](old,baseline['allocations'],addresses)
        new_sem=metadata['semantic_counter'](new,report['allocations'],addresses)
        assert len(old['relas'])==len(new['relas'])==8107 and old_sem==new_sem
        assert metadata['role_counter'](old,CLOSED)==metadata['role_counter'](new,CLOSED)
        hilo=metadata['own_low_check'](new,report['allocations'],addresses)
        assert hilo==metadata['own_low_check'](old,baseline['allocations'],addresses)
        for name,alloc in report['allocations'].items():
            sec=witness['byname'][name];assert sec['address']==alloc['originalVA'] and sec['size']==alloc['bytes']
            if alloc['kind']!='RAM':
                start=alloc['originalVA']-0x8000;assert 0<=start and start+alloc['bytes']<=len(raw)
                assert sec['data']==raw[start:start+alloc['bytes']]
            if name in old_alloc:
                assert all(sec[k]==before_witness['byname'][name][k] for k in ('type','flags','address','size','align','data'))
        for gap in parameter_report['preserved_gaps']:
            assert not any(s['address']<gap['end_exclusive'] and gap['start']<s['address']+s['size'] for s in metadata['allocated'](witness).values())
        log=(new_path.parent/'strict-final-link.log').read_bytes()
        assert not (new_path.parent/'strict-incomplete.elf').exists()
        assert set(re.findall(rb'undefined symbol: (\w+)',log))=={n.encode() for n in metadata['und'](new)}
        cases=[]
        for case in row['actual_countercases']:
            path=Path(case['path']);assert file_sha(path)==case['sha256'] and case['rejected']
            bad=metadata['elf'](path);assert bad['raw']==expected_mutant(new,items,case['case'],metadata)
            try:gate(bad,items,metadata)
            except AssertionError:pass
            else:raise AssertionError('accepted actual countercase: '+case['case'])
            cases.append(dict(case=case['case'],path=relative(path),sha256=case['sha256'],exact_mutation_checked=True,independently_rejected=True))
        assert len(cases)==10 and len({x['case'] for x in cases})==10
        allocated_symbols=[s for s in new['symbols'] if 0<s['section']<0xff00 and new['sections'][s['section']]['flags']&2]
        code=sum(s['size'] for s in new_alloc.values() if s['flags']&4)
        ro=sum(s['size'] for s in new_alloc.values() if not s['flags']&4 and not s['flags']&1)
        modes[mode]=dict(object_sha256=file_sha(new_path),numeric_witness_sha256=file_sha(witness_path),
                         old_allocations=len(old_alloc),allocations=len(new_alloc),semantic_RELA=sum(new_sem.values()),
                         code_bytes=code,RO_bytes=ro,named_UND_before=30,named_UND_after=23,
                         all_old_symbol_occurrences_preserved=sum(old_roles.values()),
                         allocated_globals=sum(s['bind']!=0 for s in allocated_symbols),allocated_locals=sum(s['bind']==0 for s in allocated_symbols),
                         exact_added_metadata_occurrences=sum(expected.values()),HI_own_LOW_counts=hilo,
                         strict_missing_fatal_no_ELF=True,actual_countercases=cases,
                         original_parameter_canonicals_true_UND=sorted(CANONICAL_PARAMETERS))
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
    assert modes['c']['numeric_witness_sha256']==modes['cpp']['numeric_witness_sha256']
    return dict(schema='ID2966-finite-data-independent-stage-review-v1',passed=True,blocking_findings=[],
                receipt=relative(RECEIPT),receipt_sha256=RECEIPT_SHA,
                baseline_receipt=relative(baseline_path),baseline_receipt_sha256=file_sha(baseline_path),
                source_files=pins,ELF_reader=dict(path=relative(READER),sha256=READER_SHA),
                role_proofs=proofs,source_array_checks=list(arrays.values()),modes=modes,
                counts={k:modes['c'][k] for k in ['old_allocations','allocations','semantic_RELA','code_bytes','RO_bytes','named_UND_before','named_UND_after','allocated_globals','allocated_locals','exact_added_metadata_occurrences']},
                closed_canonical_storage_identities=sorted(CLOSED),private_carriers=sorted(private),
                original_parameter_canonical_bindings_unchanged=True,
                resolved_source_review_finding=dict(id='mapping-symbol-extras',preflight='preflight.json',preflight_sha256=file_sha(HERE/'preflight.json'),
                                                    final_status='resolved; exact unit metadata Counter and narrowly verified attributes normalization, no name allowlist'),
                limits=dict(original_C_extents_proved=False,parameter_state_lifetime_or_alias_closure=False,
                            opaque_resident_ABI_proved=False,numeric_witness_only=True,native_BIN=False,OTA_verified=False,
                            compiler_producer_or_target_run_by_reviewer=False,D_modified=False,network=False))


def main():
    parser=argparse.ArgumentParser();g=parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');args=parser.parse_args()
    report=derive();data=encoded(report)
    if args.write:
        assert not (HERE/'final-audit.json').exists()
        with (HERE/'review.json').open('xb') as f:f.write(data)
    else:
        assert (HERE/'review.json').read_bytes()==data,'byte-exact review replay'
        if (HERE/'final-audit.json').exists():
            seal=load(HERE/'final-audit.json');assert seal['passed'] and seal['sealed'] and seal['review_sha256']==sha(data)
            for row in seal['members']:
                assert Path(row['path']).name==row['path']
                b=(HERE/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
    print(json.dumps(dict(passed=True,mode='write' if args.write else 'check',counts=report['counts'],
                         closed_canonical_count=7,private_original_canonicals_remain_UND=3,actual_countercases_per_language=10),indent=2))


if __name__=='__main__':main()
