"""Read actual local ELF metadata; never execute/link/compile firmware."""
import argparse, collections, hashlib, json, runpy, struct
from pathlib import Path

HERE=Path(__file__).resolve().parent; W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
READER=W/'apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/integration-review/checker.py'
READER_SHA='1e3efcf347d9f9f4073ae85dc6b58b4eac62b4c760a340de0d1551c2480a733a'
CALLBACKS=(0x901a,0xb0d0,0x11442,0x119c8,0x17476,0x174ee,0x1979a,0x197be,0x197f0,0x1995c)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
digest=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(Path(p).read_bytes())
enc=lambda v:(json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
def need(ok,message):
    if not ok:raise AssertionError(message)
sx=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x

def helpers():
    need(sha(READER)==READER_SHA,'Unchanged independently sealed ELF parser')
    return runpy.run_path(str(READER),run_name='sealed_parser_definitions_only')

def derive(before,baseline,bw,h):
    result=[]
    for address in CALLBACKS:
        name='__tsl9v4160_address_'+format(address,'x')
        original=[s for s in before.symbols if s['name']==name]
        need(len(original)==1 and h['role'](original[0])==(name,'0',0,0,16,0),'Exactly one default address-only UND')
        owners=[(n,s)for n,s in baseline['allocations'].items()if s['kind']=='code' and s['originalVA']<=address<s['originalVA']+s['bytes']]
        need(len(owners)==1,'Unique existing code storage')
        section,owner=owners[0];offset=address-owner['originalVA']
        anchors=[s['name']for s in before.symbols if s['name']and s['section']==section and s['value']==offset and (s['bind'],s['type'],s['size'])==(1,0,0)]
        need(anchors,'Existing exact-entry private NOTYPE0 anchor')
        refs=[r for r in before.relas if r['symbol']['name']==name]
        need(len(refs)==1 and (refs[0]['type'],refs[0]['addend'])==(23,0),'Only one address HI23 with signed A0')
        ref=refs[0];pc=baseline['allocations'][ref['section']]['originalVA']+ref['offset']
        lows=[r for r in before.relas if r['section']==ref['section']and r['offset']==ref['offset']+4]
        need(len(lows)==1 and (lows[0]['type'],lows[0]['addend'])==(24,0),'One adjacent LOW24/A0')
        low=lows[0];need(low['symbol']['section']==ref['section']and low['symbol']['value']==ref['offset'],'Actual LOW own-HI symbol')
        highword,lowword=struct.unpack_from('<II',bw.byname[ref['section']]['data'],ref['offset'])
        need(highword&127==0x17 and lowword&127==0x13 and (lowword>>12)&7==0,'Original AUIPC/ADDI pointer construction')
        need((highword>>7)&31==(lowword>>7)&31==(lowword>>15)&31,'Original own-register dataflow')
        literal=(pc+sx(highword&0xfffff000,32)+sx(lowword>>20,12))&0xffffffff
        need(literal==address==bw.symbol[name]['value'],'Original pointer literal equals instruction origin')
        result.append(dict(name=name,originalVA=address,section=section,offset=offset,private_anchors=sorted(anchors),
            reference_section=ref['section'],reference_offset=ref['offset'],referenceVA=pc,
            raw_HI_LOW=struct.pack('<II',highword,lowword).hex(),elf_type=0,size=0))
    return result

def raw_counter(e,h,bindings=None):
    replacements={b['name']:(b['name'],b['section'],b['offset'],0,16,0)for b in bindings or []}
    return collections.Counter((r['section'],r['offset'],r['type'],replacements.get(r['symbol']['name'],h['role'](r['symbol'])),r['addend'])for r in e.relas)

def audit(after,before,baseline,bindings,addresses,h):
    need(before.kind==after.kind==1,'Actual ET_REL before and after')
    need(set(after.allocations())==set(before.allocations())==set(baseline['allocations']),'Exact660 allocation records; no new bytes')
    for name in before.allocations():
        need(h['section_fields'](before.byname[name])==h['section_fields'](after.byname[name]),'Every raw allocation field/byte retained '+name)
    expected=h['symbol_counter'](before)
    names={b['name']for b in bindings}
    for b in bindings:
        expected[(b['name'],'0',0,0,16,0)]-=1
        expected[(b['name'],b['section'],b['offset'],0,16,0)]+=1
        actual=[s for s in after.symbols if s['name']==b['name']]
        need(len(actual)==1 and h['role'](actual[0])==(b['name'],b['section'],b['offset'],0,16,0),
             'Exactly one real section-relative NOTYPE0/default canonical label')
    expected=+expected
    need(h['symbol_counter'](after)==expected,'Only exact10 UND-to-section roles; every other raw record retained')
    need(len(after.symbols)==len(before.symbols)==5592,'No new symbol record/hidden alias/provider')
    need(raw_counter(after,h)==raw_counter(before,h,bindings),'All8280 raw RELA; only ten S roles change, signed A/place/type kept')
    need(len(after.relas)==len(before.relas)==8280,'No new/deleted relocation')
    need(h['semantics'](after,baseline['allocations'],addresses)==h['semantics'](before,baseline['allocations'],addresses),'Every original numeric S+A unchanged')
    need(after.und()==before.und()-names and len(after.und())==13,'Exactly13 remaining genuine UND')

def load_map(e):
    off=struct.unpack_from('<I',e.raw,28)[0];size,count=struct.unpack_from('<HH',e.raw,42)
    need(size==32 and off+size*count<=len(e.raw),'Actual bounded ELF32 program headers')
    result={}
    for i in range(count):
        typ,start,va,_,filesz,memsz,flags,align=struct.unpack_from('<8I',e.raw,off+i*size)
        if typ!=1:continue
        need(start+filesz<=len(e.raw)and filesz<=memsz,'Actual LOAD file/memory ranges')
        for address in range(max(0x8000,va),min(0x1ac00,va+filesz)):
            value=e.raw[start+address-va]
            need(address not in result or result[address]==value,'No ambiguous LOAD values')
            result[address]=value
    return result

def negatives(after,before,base,bindings,addresses,h,parent,context):
    folder=HERE/'countercases';folder.mkdir(exist_ok=True)
    b=next(b for b in bindings if b['originalVA']==0x11442)
    symbol=after.symbol[b['name']];ref=next(r for r in after.relas if r['symbol']['name']==b['name'])
    private=after.symbol[b['private_anchors'][0]]
    cases=[]
    v=bytearray(after.raw);struct.pack_into('<H',v,symbol['file_offset']+14,0xfff1);struct.pack_into('<I',v,symbol['file_offset']+4,b['originalVA'])
    cases.append(('same_numeric_ABS_substitute',bytes(v)))
    v=bytearray(after.raw);v[symbol['file_offset']+12]=0x12;cases.append(('false_FUNC_type',bytes(v)))
    v=bytearray(after.raw);struct.pack_into('<I',v,symbol['file_offset']+4,0);cases.append(('internal_entry_replaced_by_section_start',bytes(v)))
    v=bytearray(after.raw);struct.pack_into('<I',v,ref['file_offset']+4,(private['index']<<8)|ref['type']);cases.append(('same_numeric_private_symbol_retarget',bytes(v)))
    results=[]
    for tag,data in cases:
        path=folder/(tag+'.elf-countercase');path.write_bytes(data);candidate=h['ELF'](path)
        try:audit(candidate,before,base,bindings,addresses,h)
        except AssertionError as e:reason=str(e)
        else:raise AssertionError('Independent countercase accepted '+tag)
        try:parent['binding_gate'](parent['ELF'](path),**context)
        except AssertionError as e:parent_reason=str(e)
        else:raise AssertionError('Current parent gate accepted '+tag)
        row=dict(case=tag,path=path.relative_to(HERE).as_posix(),bytes=len(data),sha256=sha(path),
            independent_rejected=True,reason=reason,parent_gate_rejected=True,parent_reason=parent_reason)
        if tag in('same_numeric_ABS_substitute','same_numeric_private_symbol_retarget'):
            need(h['semantics'](candidate,base['allocations'],addresses)==h['semantics'](after,base['allocations'],addresses),'Equal numeric targets do not authorize role substitution')
            row['all_numeric_RELA_targets_equal']=True
        results.append(row)
    return results

def main(receipt_path):
    need(not(HERE/'final-audit.json').exists(),'Sealed review is immutable')
    receipt_path=Path(receipt_path).resolve();r=read(receipt_path);h=helpers()
    need(r['passed']and r['schema']=='ID2966-callback-address-native-bindings-v1','Actual final native receipt')
    guards={}
    def guard(p):
        p=Path(p).resolve();guards[str(p)]=dict(bytes=p.stat().st_size,sha256=sha(p));return p
    for p in (receipt_path,READER,Path(__file__)):guard(p)
    baseline_path=guard(r['baseline_receipt']);base=read(baseline_path)
    need(sha(baseline_path)==r['baseline_receipt_sha256'],'Exact current660 baseline receipt')
    need(base['firmware_sha256']==r['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','One exact V4.1.60/ID2966 source, not prior version')
    for name,value in r['source_files'].items():need(sha(guard(ROOT/name))==value,'Actual source recipe/plan guard')
    plan=read(ROOT/'evidence/callback-address-bindings.json');proof=plan['proof']
    proofpath=guard(HERE.parent/proof['scope']/proof['seal']);seal=read(proofpath)
    need(sha(proofpath)==proof['sha256']and seal['passed'],'Exact completed source-entry proof')
    for member in seal['members']:
        p=(proofpath.parent/member['path']).resolve();need(p.is_relative_to(HERE.parent.resolve()),'Source-proof member stays in declared proof root')
        need(guard(p).stat().st_size==member['bytes']and sha(p)==member['sha256'],'Actual sealed source-proof member')
    parent=runpy.run_path(str(ROOT/'verify-callback-address-bindings.py'),run_name='gate_definitions_only')
    guard(parent['BIN']/'ld.lld.exe');modes={}
    probe_path=guard(HERE.parent/'section-binding-probe/b7d9e2da60a1460aba8460f525f64b05/probe.json')
    probe=read(probe_path);probe_object=h['ELF'](guard(probe['object']))
    need(sha(probe_object.path)==probe['output_sha256'],'Exact earlier experimental probe object')
    for mode in('c','cpp'):
        before=h['ELF'](guard(base['modes'][mode]['integrated_object']));bw=h['ELF'](guard(before.path.parent/'ADDRESS-WITNESS-ONLY.elf'))
        after=h['ELF'](guard(r['modes'][mode]['integrated_object']));witness=h['ELF'](guard(after.path.parent/'ADDRESS-WITNESS-ONLY.elf'))
        need(bw.kind==witness.kind==2,'Actual numeric witnesses are ELF executables, never firmware-readiness evidence')
        need(sha(before.path)==base['modes'][mode]['integrated_sha256']=='72aa6c1ea1c081a56a3601052ced8f445a50e05fe79e311292fa7e05db4a354b','Actual pinned660 baseline ELF')
        need(sha(after.path)==r['modes'][mode]['integrated_sha256']and sha(witness.path)==r['modes'][mode]['numeric_witness_sha256'],'Exact final native artifacts')
        bindings=derive(before,base,bw,h);need(bindings==r['bindings']==plan['bindings'],'Exact original source pointer/entry binding ledger')
        addresses={n:bw.symbol[n]['value']for n in before.und()}
        audit(after,before,base,bindings,addresses,h);audit(probe_object,before,base,bindings,addresses,h)
        need(sha(after.path)==probe['output_sha256'],'Formal actual object matches earlier zero-byte probe')
        symbols=h['symbol_counter'](bw)
        for b in bindings:
            old=bw.symbol[b['name']];symbols[h['role'](old)]-=1
            symbols[(b['name'],b['section'],b['originalVA'],0,16,0)]+=1
        need(h['symbol_counter'](witness)==+symbols,'Exact final witness symbol delta; no ABS/FUNC substitution')
        need(load_map(witness)==load_map(bw),'Every file-backed LOAD source byte/padding unchanged')
        for name,allocation in base['allocations'].items():
            s=witness.byname[name]
            need((s['address'],s['size'],s['type'],s['flags'],s['alignment'],s['data'])==
                (allocation['originalVA'],allocation['bytes'],bw.byname[name]['type'],bw.byname[name]['flags'],bw.byname[name]['alignment'],bw.byname[name]['data']),
                'Every original final placement/metadata/byte retained '+name)
        table_plan=read(ROOT/'evidence/reachable-code-plan.json')['existing_original_VA_fixed_tables']
        need(len(table_plan)==1,'Exactly one inherited17-ordinal fixed table audit')
        table=table_plan[0];sec=witness.byname[table['section']];at=table['section_offset']
        need(table['bytes']==68 and len(table['entries'])==17 and
            list(struct.unpack_from('<17I',sec['data'],at))==[x['original_u32']for x in table['entries']],
            'Every original fixed table ordinal/value retained')
        need(not any(x['section']==table['section']and at<=x['offset']<at+68 for x in after.relas),'No new symbolic table relocation')
        need(r['modes'][mode]['coverage']==base['modes'][mode]['coverage'],'No fictitious source-coverage gain')
        log=guard(after.path.parent/'strict-final-link.log')
        need(set(__import__('re').findall(r'undefined symbol: (\w+)',log.read_text(errors='replace')))==after.und()and
            not(after.path.parent/'strict-incomplete.elf').exists(),'Actual strict final link still rejects all13 UND')
        for name in('bind-instruction-addresses.log','numeric-address-witness.log'):guard(after.path.parent/name)
        context=dict(before=parent['ELF'](before.path),allocations=base['allocations'],bindings=bindings,addresses=addresses)
        parent['binding_gate'](parent['ELF'](after.path),**context)
        cases=negatives(after,before,base,bindings,addresses,h,parent,context)if mode=='c'else[]
        for case in r['modes'][mode]['actual_countercases']:
            p=guard(case['path']);need(sha(p)==case['sha256']and case['rejected'],'Actual parent countercase')
            try:audit(h['ELF'](p),before,base,bindings,addresses,h)
            except (AssertionError,KeyError):pass
            else:raise AssertionError('Parent countercase accepted independently '+case['case'])
        modes[mode]=dict(passed=True,ELF_kind=after.kind,allocations=660,code_bytes_added=0,RO_bytes_added=0,
            symbol_records=5592,RELA=8280,HI23_A0_address_bindings=10,unchanged_own_LOW24=10,
            old_fixed_table_ordinals_preserved=17,
            integrated_sha256=sha(after.path),numeric_witness_sha256=sha(witness.path),
            remaining_true_UND=sorted(after.und()),strict_rejected=True,
            every_original_allocation_and_final_LOAD_byte_retained=True,every_nonbinding_raw_symbol_retained=True,
            every_raw_RELA_preserved_except_exact_ten_U_to_D_roles=True,
            source_entry_bindings=bindings,parent_actual_countercases_rejected=len(r['modes'][mode]['actual_countercases']),
            independent_countercases=cases)
    need(modes['c']['integrated_sha256']==modes['cpp']['integrated_sha256']and modes['c']['numeric_witness_sha256']==modes['cpp']['numeric_witness_sha256'],'Actual C/C++ byte identity')
    need(all(r[k]is False for k in('original_C_ABIs_proved','opaque_callee_ABIs_proved','IRQ_ABI_proved','firmware_executed','emulation','network','hardware','native_bin','ota_verified')),'No readiness or ABI claim promoted')
    need(set(r['callback_runtime_contracts_still_unproved'])=={'__tsl9v4160_address_'+format(x,'x')for x in CALLBACKS},'All ten runtime contracts remain explicitly unproved')
    for p,v in guards.items():need(Path(p).stat().st_size==v['bytes']and sha(p)==v['sha256'],'Final stable-input readback')
    review=dict(schema='independent-callback-address-binding-review-v1',passed=True,blocking_findings=[],findings=[],target_ready=False,
        native_receipt=str(receipt_path),native_receipt_sha256=sha(receipt_path),finalnative_receipt_sha256=sha(receipt_path),
        scope='W actual ELF/source inspection only; no native tool or RV32 execution and no destination operations',
        conclusion='Ten existing source-backed instruction addresses are bound; no original C/resident/callback ABI or runtime success is proved',
        source_evidence='Firmware-sources independent sealed instruction-entry/address proof; retained baseline numeric witness and immutable native source identity; original C function extent/ABI and indirect CFG remain unproved; no new original payload read by this reviewer',
        callback_runtime_contracts_still_unproved=r['callback_runtime_contracts_still_unproved'],
        no_abi_or_readiness_flags_promoted=True,
        modes=modes,inputs=guards)
    (HERE/'review.json').write_bytes(enc(review))
    print(json.dumps(dict(passed=True,native_receipt_sha256=review['native_receipt_sha256'],UND=13,bindings=10,RELA=8280,guards=len(guards),target_ready=False)))

def check():
    a=read(HERE/'final-audit.json');r=read(HERE/'review.json')
    need(a['passed']and a['sealed']and not a['target_ready'],'Sealed review')
    need(a['native_receipt_sha256']==r['native_receipt_sha256']==sha(r['native_receipt']),'Exact final receipt')
    for row in a['members']:
        p=(HERE/row['path']).resolve();need(p.is_relative_to(HERE),'Only own sealed members')
        need(p.stat().st_size==row['bytes']and sha(p)==row['sha256'],'Actual member '+row['path'])
    for p,v in r['inputs'].items():need(Path(p).stat().st_size==v['bytes']and sha(p)==v['sha256'],'Actual unchanged input '+p)
    print(json.dumps(dict(passed=True,readonly=True,sealed=True,members=len(a['members']),guards=len(r['inputs']),sha256=sha(HERE/'final-audit.json'),target_ready=False)))

if __name__=='__main__':
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--receipt',type=Path);g.add_argument('--check',action='store_true');a=p.parse_args()
    check()if a.check else main(a.receipt)
