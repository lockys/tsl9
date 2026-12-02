"""Independent retained-data ELF review. Host metadata only; no native tools."""
import argparse,collections,hashlib,json,re,runpy,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];ROOT=W/'experiments/tsl9-v4160-startup'
READER=W/'apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/integration-review/checker.py'
READER_SHA='1e3efcf347d9f9f4073ae85dc6b58b4eac62b4c760a340de0d1551c2480a733a'
DATA=(0x19de0,0x19dfc,0x1a078,0x1a0d8,0x1a430,0x1a454,0x1a478,0x1a638,0x1a668,0x1a674,0x1aae8,0x1ab48)
RECORDS={0x19de0:(0x8b90,0,0x85c8),0x19dfc:(0,0x888c,0),0x1a668:(0x10d30,0x10d2e,0),0x1a674:(0x10c36,0x11544,0x10c34)}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();digest=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(Path(p).read_bytes());enc=lambda v:(json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
sx=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x
def need(ok,message):
    if not ok:raise AssertionError(message)

def spans(points):
    out=[]
    for p in sorted(points):
        if out and out[-1][1]==p:out[-1][1]=p+1
        else:out.append([p,p+1])
    return out

def domain(base,proposal):
    source=(0x8000,0x1ac00);potential=set(range(0x1a078,0x1a078+4096));available=potential&set(range(*source))
    old=set()
    for v in base['allocations'].values():
        if v['kind']=='RAM':continue
        overlap=available&set(range(v['originalVA'],v['originalVA']+v['bytes']))
        if overlap:need(v['kind']=='RO','Existing instruction storage is not reclassified as data')
        old|=overlap
    missing=spans(available-old)
    need(len(available)==2952 and len(old)==2691 and len(missing)==17 and sum(b-a for a,b in missing)==261,'Independent available-source difference')
    need(missing==[[x['originalVA'],x['end_exclusive']]for x in proposal['proposed_source_fragments']],'Exact sealed candidate-coverage spans')
    primary=next(x for x in proposal['reader_domains']if x['base']==0x1a078)
    need(primary['local_read_byte_offsets_count']==4096 and primary['exact_dense_offsets_inclusive']==[0,4095],'Finite potential raw domain from sealed code proof')
    result=[[0x19de0,0x19dec],[0x19dfc,0x19e08]]
    for a,b in missing:
        result.extend([[a,0x1a668],[0x1a668,0x1a674],[0x1a674,b]]if(a,b)==(0x1a636,0x1a680)else[[a,b]])
    result.sort();need(len(result)==21 and sum(b-a for a,b in result)==285,'Independent21 spans/285B:261+24')
    need(len(potential-available)==1144 and spans(potential-available)==[[0x1ac00,0x1b078]],'Original-source exterior remains1144B')
    return result,dict(potential_byte_domain=4096,source_intersection_bytes=2952,old_RO_bytes_in_intersection=2691,
        old_missing_intervals=17,new_dense_bytes=261,extra_low_records_bytes=24,
        split74_bytes=[50,12,12],new_RO_sections=21,new_RO_bytes=285,
        source_exterior=[0x1ac00,0x1b078],source_exterior_bytes=1144,
        potential_domain_is_not_an_execution_trace=True,complete_runtime_domain_supplied=False)

def fragments(e,sections,h):
    need(set(e.allocations())=={s['name']for s in sections}and e.kind==1 and not e.relas and not e.und(),'Data-only unit; zero code/RELA/UND')
    globals_=[x for x in e.symbols if x['bind']in(1,2)and x['name']and x['owner']!=0]
    need(len(globals_)==21 and {x['name']for x in globals_}=={s['symbol']for s in sections},'Exactly21 private OBJECT definitions')
    for s in sections:
        sec=e.byname[s['name']];sym=e.symbol[s['symbol']]
        need((sec['type'],sec['flags'],sec['size'],sec['alignment'])==(1,2,s['bytes'],1),'Exact finite RO carrier')
        need(digest(sec['data'])==s['sha256']and sec['data']==bytes.fromhex(s['raw_hex']),'Declared admitted source bytes')
        need(h['role'](sym)==(s['symbol'],s['name'],0,s['bytes'],17,0),'Exact private OBJECT view, not original-object assertion')

def bind_rows(before,base,allocations,bw,h):
    result=[]
    for va in DATA:
        name='__tsl9v4160_'+('conditional_address_'if va in(0x1a638,0x1a668,0x1a674)else'address_')+format(va,'x')
        original=[x for x in before.symbols if x['name']==name]
        need(len(original)==1 and h['role'](original[0])==(name,'0',0,0,16,0),'One original canonical NOTYPE0 UND')
        owners=[(n,s)for n,s in allocations.items()if s['originalVA']<=va<s['originalVA']+s['bytes']]
        need(len(owners)==1 and owners[0][1]['kind']=='RO','Actual unique RO byte at address, no extent assumption')
        section,item=owners[0];refs=[x for x in before.relas if x['symbol']['name']==name]
        need(len(refs)==1 and(refs[0]['type'],refs[0]['addend'])==(23,0),'Original single HI23 address use/A0')
        r=refs[0];low=[x for x in before.relas if x['section']==r['section']and x['offset']==r['offset']+4]
        need(len(low)==1 and(low[0]['type'],low[0]['addend'])==(24,0)and low[0]['symbol']['section']==r['section']and low[0]['symbol']['value']==r['offset'],'Own LOW24 anchor preserved')
        pc=base['allocations'][r['section']]['originalVA']+r['offset'];hi,lo=struct.unpack_from('<II',bw.byname[r['section']]['data'],r['offset'])
        need(hi&127==0x17 and lo&127==0x13 and(lo>>12)&7==0 and(hi>>7)&31==(lo>>7)&31==(lo>>15)&31,'Original pointer AUIPC/ADDI dataflow')
        need((pc+sx(hi&0xfffff000,32)+sx(lo>>20,12))&0xffffffff==va==bw.symbol[name]['value'],'Exact original encoded pointer')
        result.append(dict(name=name,originalVA=va,section=section,offset=va-item['originalVA'],reference_section=r['section'],reference_offset=r['offset'],referenceVA=pc,raw_HI_LOW=struct.pack('<II',hi,lo).hex(),elf_type=0,size=0))
    return result

def raw_counter(e,h,bindings=()):
    mapping={b['name']:(b['name'],b['section'],b['offset'],0,16,0)for b in bindings}
    return collections.Counter((x['section'],x['offset'],x['type'],mapping.get(x['symbol']['name'],h['role'](x['symbol'])),x['addend'])for x in e.relas)

def audit_bound(after,merged,allocations,bindings,addresses,h):
    need(after.kind==merged.kind==1 and set(after.allocations())==set(allocations),'Exact681 ET_REL allocation records')
    for name in allocations:need(h['section_fields'](after.byname[name])==h['section_fields'](merged.byname[name]),'Every merged raw allocation retained')
    expected=h['symbol_counter'](merged)
    for b in bindings:
        expected[(b['name'],'0',0,0,16,0)]-=1;expected[(b['name'],b['section'],b['offset'],0,16,0)]+=1
        actual=[x for x in after.symbols if x['name']==b['name']]
        need(len(actual)==1 and h['role'](actual[0])==(b['name'],b['section'],b['offset'],0,16,0),'Exact canonical data-address role, no ABS/FUNC/OBJECT extent')
    need(h['symbol_counter'](after)==+expected,'Only12 canonical raw roles change; no extra alias/provider')
    need(raw_counter(after,h)==raw_counter(merged,h,bindings)and len(after.relas)==8280,'Exact8280 raw RELA, only twelve S-role transitions')
    need(h['semantics'](after,allocations,addresses)==h['semantics'](merged,allocations,addresses),'Every original numeric S+A retained')
    need(after.und()=={'__tsl9v4160_rom_entry'},'Resident remains strict true UND')

def linked_symbols(witness,bw,bound,before,unit,bindings,allocations,h,merged):
    names={b['name']for b in bindings};old=h['symbol_counter'](before);partial=h['symbol_counter'](bound)
    old=collections.Counter({k:v for k,v in old.items()if k[0]not in names});partial=collections.Counter({k:v for k,v in partial.items()if k[0]not in names})
    need(not old-partial,'No lost old nonbinding partial symbol')
    additions=collections.Counter();discarded=[];unitroles=h['symbol_counter'](unit)
    new_ro=set(bound.allocations())-set(before.allocations())
    need(len(new_ro)==21 and all((bound.byname[n]['type'],bound.byname[n]['flags'])==(1,2)for n in new_ro),'Only21 new genuine RO sections may supply generated SECTION records')
    for r,count in(partial-old).items():
        name,owner,value,size,info,other=r
        if owner=='.comment':
            sec=unit.byname[owner]
            need(re.fullmatch(r'\$d\.\d+',name)and(value,size,info,other)==(0,0,0,0)and unitroles[r]==count,'Only exact new unit-local .comment mapping marker may disappear')
            need((sec['type'],sec['flags'],sec['size'],sec['alignment'],sec['entsize'])==(1,48,159,1,1),'Observed fixed compiler nonallocated comment section')
            need(not any(x['section']==owner or x['symbol']['section']==owner for x in unit.relas),'No relocation depends on discarded metadata')
            discarded.append(dict(role=list(r),count=count,
                section_metadata=dict(type=1,flags=48,size=159,alignment=1,entsize=1),section_data_sha256=digest(sec['data']),
                reason='new_unit_local_mapping_marker_in_explicitly_discarded_nonallocated_comment'));continue
        if owner in new_ro and name=='':
            need((value,size,info,other,count)==(0,0,3,0,1),'Only one new unnamed LOCAL SECTION0 record per RO carrier may be omitted')
            stages=[]
            for stage,e in(('unit',unit),('merge',merged),('bound',bound)):
                symbols=[s for s in e.symbols if s['section']==owner and s['name']=='' and s['type']==3]
                need(len(symbols)==(0 if stage=='unit'else 1),'Exact observed generated SECTION occurrence count:unit0/merge1/bound1')
                need(all(h['role'](s)==r for s in symbols),'Every generated SECTION role is exact')
                offsets={s['file_offset']for s in symbols}
                need(not any(x['symbol']['file_offset']in offsets for x in e.relas),'No actual sh_link-selected RELA references omitted SECTION record')
                stages.append(dict(stage=stage,symbol_indices=[s['index']for s in symbols],symbol_file_offsets=sorted(offsets),RELA_references=0,absent_in_unit=not symbols and stage=='unit'))
            discarded.append(dict(role=list(r),count=count,linked_role=[name,owner,allocations[owner]['originalVA'],size,info,other],
                stages=stages,reason='Only new generated unreferenced LOCAL SECTION metadata; all inherited symbols remain exact'));continue
        if owner in allocations:value+=allocations[owner]['originalVA']
        additions[(name,owner,value,size,info,other)]+=count
    expected=h['symbol_counter'](bw)
    for b in bindings:
        expected[h['role'](bw.symbol[b['name']])]-=1
        expected[(b['name'],b['section'],b['originalVA'],0,16,0)]+=1
    need(h['symbol_counter'](witness)==+expected+additions,'Exact final symbols minus only one proved new comment marker and21 new unreferenced SECTION records')
    need({x['role'][1]for x in discarded if x['role'][0]==''}==new_ro,'Exactly all21 new anonymous SECTION records, no broader omission')
    return discarded

def records_gate(e,allocations,linked,h):
    views=[];nonnull=0;nulls=0
    for va,expected in RECORDS.items():
        owners=[(n,s)for n,s in allocations.items()if s['originalVA']==va and s['bytes']==12 and s['kind']=='RO']
        need(len(owners)==1,'One exact12B record view, no overlapping duplicate');name,item=owners[0];sec=e.byname[name]
        words=struct.unpack('<3I',sec['data']);need(words==expected,'Four original records preserve every fixed word and null')
        need(not any(x['section']==name for x in e.relas),'No new R32 or other record relocation')
        for word in words:
            if word==0:nulls+=1;continue
            nonnull+=1;code=[(n,s)for n,s in allocations.items()if s['kind']=='code'and s['originalVA']<=word<s['originalVA']+s['bytes']]
            need(len(code)==1,'Fixed nonzero record word addresses real existing code');owner,s=code[0]
            need(any(x['name']and(x['section'],x['value'],x['bind'],x['type'],x['size'])==(owner,word if linked else word-s['originalVA'],1,0,0)for x in e.symbols),'Exact existing private instruction-entry anchor')
            if linked:need(e.byname[owner]['address']==s['originalVA'],'Original fixed code placement')
        views.append(dict(originalVA=va,bytes=12,raw_sha256=digest(sec['data']),fixed_original_VA=True,symbolic_R32=0,
            original_C_object_extent_proved=False,original_ROM_ABI_or_read_extent_proved=False))
    need((nonnull,nulls)==(8,4),'Eight original code-address words/four null words')
    return views

def countercases(after,merged,allocations,bindings,addresses,sections,h,parent):
    folder=HERE/'countercases';folder.mkdir(exist_ok=True);cases=[]
    dense=next(b for b in bindings if b['originalVA']==0x1a078);s=after.symbol[dense['name']]
    data=bytearray(after.raw);data[s['file_offset']+12]=0x11;struct.pack_into('<I',data,s['file_offset']+8,4096)
    cases.append(('false_complete_4096_OBJECT_extent',bytes(data)))
    fragment=max(sections,key=lambda s:s['bytes']);sec=after.byname[fragment['name']]
    data=bytearray(after.raw);struct.pack_into('<I',data,after.shoff+sec['index']*40+4,8)
    cases.append(('NOBITS_substitute_for_admitted_source',bytes(data)))
    record=next(s for s in sections if s['originalVA']==0x19de0)
    data=bytearray(after.raw);struct.pack_into('<I',data,after.byname[record['name']]['offset'],0)
    cases.append(('invented_record_null_repair',bytes(data)))
    interior=next(b for b in bindings if b['originalVA']==0x1a638)
    ref=next(x for x in after.relas if x['symbol']['name']==interior['name'])
    owner=next(s for s in sections if s['name']==interior['section']);private=after.symbol[owner['symbol']]
    data=bytearray(after.raw);struct.pack_into('<Ii',data,ref['file_offset']+4,(private['index']<<8)|23,interior['offset'])
    cases.append(('same_numeric_private_OBJECT_plus_A',bytes(data)));result=[]
    for tag,data in cases:
        p=folder/(tag+'.elf-countercase');p.write_bytes(data);bad=h['ELF'](p)
        try:audit_bound(bad,merged,allocations,bindings,addresses,h)
        except AssertionError as e:reason=str(e)
        else:raise AssertionError('Independent countercase accepted '+tag)
        try:
            e=parent['ELF'](p);parent['binding_gate'](e,parent['ELF'](merged.path),allocations,bindings,addresses);parent['storage_gate'](e,sections)
        except AssertionError as e:parent_reason=str(e)
        else:raise AssertionError('Current parent gates accepted '+tag)
        row=dict(case=tag,path=p.relative_to(HERE).as_posix(),bytes=len(data),sha256=sha(p),independent_rejected=True,reason=reason,parent_gate_rejected=True,parent_reason=parent_reason)
        if tag=='same_numeric_private_OBJECT_plus_A':
            need(h['semantics'](bad,allocations,addresses)==h['semantics'](after,allocations,addresses),'Same S+A does not authorize replacing the original canonical target/addend')
            row['all_numeric_RELA_targets_equal']=True
        result.append(row)
    return result

def main(path):
    need(not(HERE/'final-audit.json').exists(),'Sealed review is immutable')
    need(sha(READER)==READER_SHA,'Unchanged sealed independent ELF parser');h=runpy.run_path(str(READER),run_name='parser_definitions_only')
    path=Path(path).resolve();r=read(path);need(r['passed']and r['schema']=='ID2966-retained-data-native-extension-v1','Actual final285B native receipt')
    inputs={}
    def guard(p):
        p=Path(p).resolve();inputs[str(p)]=dict(bytes=p.stat().st_size,sha256=sha(p));return p
    for p in(path,READER,Path(__file__)):guard(p)
    for name in('before-verifier.py','symbol-difference.json','repaired-metadata-replay.json'):guard(HERE.parent/'integration-debug'/name)
    difference=read(HERE.parent/'integration-debug/symbol-difference.json')
    need(difference['original_verifier_sha256']==sha(HERE.parent/'integration-debug/before-verifier.py'),'Preserved first-failure source identity, not current source relabelled')
    basepath=guard(r['baseline_receipt']);base=read(basepath);need(sha(basepath)==r['baseline_receipt_sha256'],'Exact13-UND baseline receipt')
    need(r['firmware_sha256']==base['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','No cross-version or source identity substitution')
    for name,value in r['source_files'].items():need(sha(guard(ROOT/name))==value,'Actual native source recipe/plan')
    plan=read(ROOT/'evidence/retained-data-plan.json');spec=read(ROOT/'evidence/retained-data-addresses.json')
    for proof in plan['proofs']:
        p=guard(HERE.parent/proof['scope']/proof['seal']);seal=read(p);need(seal['passed']and sha(p)==proof['sha256'],'Exact completed admission seal')
        for item in seal['members']:
            child=(p.parent/item['path']).resolve();need(child.is_relative_to(HERE.parent.resolve()),'Proof stays in admitted local root')
            need(guard(child).stat().st_size==item['bytes']and sha(child)==item['sha256'],'Exact admission member')
    proposal=read(HERE.parent/'retained-read-domains/report.json');views=read(HERE.parent/'record-views/report.json')
    expected,account=domain(base,proposal);sections=plan['sections']
    need([[s['originalVA'],s['originalVA']+s['bytes']]for s in sections]==expected,'21 actual fragments match sealed difference/split proposal')
    need(spec['native_plan_sha256']==sha(ROOT/'evidence/retained-data-plan.json'),'Address plan binds exact storage plan')
    allocations=dict(base['allocations'])
    for s in sections:allocations[s['name']]=dict(s,end_exclusive=s['originalVA']+s['bytes'])
    need(allocations==r['allocations']and len(allocations)==681,'Exact681 allocation union')
    parent=runpy.run_path(str(ROOT/'verify-retained-data-extension.py'),run_name='gate_definitions_only')
    for tool in('clang.exe','ld.lld.exe'):guard(parent['BIN']/tool)
    modes={}
    for mode in('c','cpp'):
        row=r['modes'][mode];before=h['ELF'](guard(base['modes'][mode]['integrated_object']));bw=h['ELF'](guard(before.path.parent/'ADDRESS-WITNESS-ONLY.elf'))
        unit=h['ELF'](guard(row['unit_object']));merged=h['ELF'](guard(row['storage_merge_object']));after=h['ELF'](guard(row['integrated_object']));witness=h['ELF'](guard(after.path.parent/'ADDRESS-WITNESS-ONLY.elf'))
        need(sha(before.path)==base['modes'][mode]['integrated_sha256']=='9952f90244819aa224ccbfd2b3de951b62507d4e6557e7eb75be65fe9cab457f','True current13-UND baseline ELF')
        need(row['relocations']==8280 and row['allocation_sections']==681 and row['coverage']['source_coverage_bytes']==76705 and row['coverage']['unrepresented_bytes']==95,'Reported counts agree with independently derived storage coverage')
        for key,e in(('unit_sha256',unit),('storage_merge_sha256',merged),('integrated_sha256',after),('numeric_witness_sha256',witness)):
            need(sha(e.path)==row[key],'Actual artifact bound to receipt '+key)
        fragments(unit,sections,h)
        for name in before.allocations():need(h['section_fields'](before.byname[name])==h['section_fields'](merged.byname[name]),'All660 old raw allocations retained')
        need(h['symbol_counter'](merged)==h['expected_symbols'](before,unit,plan),'Exact complete storage-merge symbol increment')
        need(h['raw_relas'](merged)==h['raw_relas'](before)and merged.und()==before.und(),'Storage merge closes no contract or relocation')
        addresses={n:bw.symbol[n]['value']for n in before.und()};bindings=bind_rows(before,base,allocations,bw,h)
        need(bindings==r['bindings']==spec['bindings'],'Exact12 original pointer materializations')
        audit_bound(after,merged,allocations,bindings,addresses,h)
        discarded=linked_symbols(witness,bw,after,before,unit,bindings,allocations,h,merged)
        need(collections.Counter((tuple(x['role']),x['count'])for x in discarded)==
            collections.Counter((tuple(x['role']),x['count'])for x in row['discarded_new_unit_metadata']),
            'Independent exact omitted roles/counts equal producer; metadata/index evidence is recomputed independently')
        need(witness.kind==2,'Actual numeric-address ELF witness')
        for name,s in allocations.items():
            sec=witness.byname[name];need((sec['address'],sec['size'])==(s['originalVA'],s['bytes']),'Every original placement/size')
            if name in base['allocations']:need(sec['data']==bw.byname[name]['data'],'Every old final byte retained')
            else:need(sec['data']==unit.byname[name]['data'],'Every new source-view byte reaches final image')
        # Compare every selected byte with its independently sealed source hash.
        def at(a,b):
            out=bytearray()
            for address in range(a,b):
                owners=[s for s in sections if s['originalVA']<=address<s['originalVA']+s['bytes']]
                need(len(owners)==1,'Unique new byte owner');s=owners[0];out.append(unit.byname[s['name']]['data'][address-s['originalVA']])
            return bytes(out)
        for item in proposal['proposed_source_fragments']:need(digest(at(item['originalVA'],item['end_exclusive']))==item['sha256'],'Actual source hash of all17 original gaps including74B reconstructed split')
        for item in views['record_views']:need(digest(at(item['originalVA'],item['end_exclusive']))==item['sha256'],'Actual admitted original record-source hash')
        records=records_gate(after,allocations,False,h);need(records==records_gate(witness,allocations,True,h),'Fixed raw record words/fields survive original-VA final link')
        oldtable=read(ROOT/'evidence/reachable-code-plan.json')['existing_original_VA_fixed_tables'][0]
        sec=witness.byname[oldtable['section']];off=oldtable['section_offset']
        need(list(struct.unpack_from('<17I',sec['data'],off))==[x['original_u32']for x in oldtable['entries']],'Old17-ordinal fixed table retained')
        logs=('compile-retained-data.log','merge-real-data-storage.log','bind-data-addresses.log','strict-final-link.log','numeric-address-witness.log')
        for name in logs:guard(after.path.parent/name)
        log=(after.path.parent/'strict-final-link.log').read_text(errors='replace')
        need(set(re.findall(r'undefined symbol: (\w+)',log))=={'__tsl9v4160_rom_entry'}and not(after.path.parent/'strict-incomplete.elf').exists(),'Actual strict resident failure; no strict output')
        for case in row['actual_countercases']:
            p=guard(case['path']);need(sha(p)==case['sha256']and case['rejected'],'Actual parent countercase')
            try:audit_bound(h['ELF'](p),merged,allocations,bindings,addresses,h)
            except (AssertionError,KeyError):pass
            else:raise AssertionError('Parent countercase not rejected independently '+case['case'])
        for case in row['linked_metadata_countercases']:
            p=guard(case['path']);need(sha(p)==case['sha256']and case['rejected'],'Actual linked-metadata countercase')
            try:linked_symbols(witness,bw,h['ELF'](p),before,unit,bindings,allocations,h,merged)
            except (AssertionError,KeyError):pass
            else:raise AssertionError('Linked-metadata countercase not rejected independently '+case['case'])
        independent_cases=countercases(after,merged,allocations,bindings,addresses,sections,h,parent)if mode=='c'else[]
        modes[mode]=dict(passed=True,unit_sha256=sha(unit.path),storage_merge_sha256=sha(merged.path),integrated_sha256=sha(after.path),numeric_witness_sha256=sha(witness.path),
            old_raw_allocations_retained=660,new_RO_sections=21,new_RO_bytes=285,new_code_bytes=0,allocated_sections=681,
            private_OBJECTs=21,unit_RELA=0,unit_UND=0,symbol_records=len(after.symbols),raw_RELA=8280,new_RELA=0,
            exact_data_address_U_to_D=12,own_LOW24_anchors_unchanged=12,strict_fatal_UND=['__tsl9v4160_rom_entry'],
            discarded_new_unit_metadata=discarded,fixed_original_VA_records=records,
            parent_binding_countercases_rejected=len(row['actual_countercases']),parent_metadata_countercases_rejected=len(row['linked_metadata_countercases']),
            parent_actual_countercases_rejected=len(row['actual_countercases'])+len(row['linked_metadata_countercases']),
            independent_countercases=independent_cases,
            source_coverage_bytes=76420+285,unrepresented_source_bytes=76800-76420-285,source_exterior_unprovided=1144)
    need(all(modes['c'][k]==modes['cpp'][k]for k in('unit_sha256','storage_merge_sha256','integrated_sha256','numeric_witness_sha256')),'Freshly read C/C++ artifacts identical')
    false=('original_data_object_extents_proved','data_runtime_domains_complete','original_C_ABIs_proved','opaque_callee_ABIs_proved','IRQ_ABI_proved','firmware_executed','emulation','network','hardware','native_bin','ota_verified')
    need(all(r[k]is False for k in false)and r['unprovided_source_exterior_read_union_bytes']==1144,'All source-exterior/domain/ABI/readiness gaps explicit')
    need(r['callback_runtime_contracts_still_unproved']==base['callback_runtime_contracts_still_unproved']and
        len(r['data_runtime_contracts_still_unproved'])==12 and set(r['data_runtime_contracts_still_unproved'])=={b['name']for b in bindings},'Ten callback plus exact twelve data runtime contracts still unproved')
    need(r['source_coverage_bytes']==76705 and r['new_RO_bytes']==285 and r['new_code_bytes']==0,'Reported native source coverage is metadata only, without exterior allocation')
    for p,v in inputs.items():need(Path(p).stat().st_size==v['bytes']and sha(p)==v['sha256'],'Final exact input guard')
    review=dict(schema='independent-retained-data-integration-review-v1',passed=True,findings=[],blocking_findings=[],target_ready=False,
        native_receipt=str(path),native_receipt_sha256=sha(path),finalnative_receipt_sha256=sha(path),domain=account,modes=modes,inputs=inputs,
        resolved_findings=[
            'Pre-run static .comment finding:the actual new LOCAL mapping marker uses flags48,not0,and is discarded by final link; only its exact role/count/sectionmetadata and no-RELA-reference may be omitted.',
            'First actual mainrun stopped at final-metadata comparison:21 linker-generated anonymous LOCAL SECTION records are absent in the original unit,present once per new RO in merge/bound,and omitted by final link. Exact new21 set/roles and actual sh_link-selected zero-reference proof allow only this omission; inherited symbols remain exact. Failed source preimage/symbol-difference are retained as inputs.'],
        scope='W stage-only metadata/source-proof inspection; no compiler/linker/producer/RV32/emulation/network/hardware/D operation or new original payload read',
        limitations=['12 canonical labels provide only original address constants; private OBJECT sizes are carrier-view extents, not original wholeobjects',
            'Fixed raw record words require original code placement; no general rebase, ROM identity/ABI/lifetime/callability proof',
            'Only available source intersection is supplied;1144 exterior potential read bytes remain unprovided and95 original source bytes unrepresented'])
    (HERE/'review.json').write_bytes(enc(review));print(json.dumps(dict(passed=True,native_receipt_sha256=review['native_receipt_sha256'],RO=285,sections=681,UND=1,RELA=8280,guards=len(inputs),target_ready=False)))

def check():
    a=read(HERE/'final-audit.json');r=read(HERE/'review.json');need(a['passed']and a['sealed']and not a['target_ready'],'Sealed independent review')
    need(a['native_receipt_sha256']==r['native_receipt_sha256']==sha(r['native_receipt']),'Exact final native receipt')
    for m in a['members']:
        p=(HERE/m['path']).resolve();need(p.is_relative_to(HERE)and p.stat().st_size==m['bytes']and sha(p)==m['sha256'],'Actual sealed member')
    for p,v in r['inputs'].items():need(Path(p).stat().st_size==v['bytes']and sha(p)==v['sha256'],'Exact preserved input')
    print(json.dumps(dict(passed=True,readonly=True,sealed=True,members=len(a['members']),inputs=len(r['inputs']),sha256=sha(HERE/'final-audit.json'),target_ready=False)))
if __name__=='__main__':
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--receipt',type=Path);g.add_argument('--check',action='store_true');a=p.parse_args();check()if a.check else main(a.receipt)
