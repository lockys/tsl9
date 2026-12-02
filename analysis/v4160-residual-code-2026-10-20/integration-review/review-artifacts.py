"""Independent read-only ELF/raw review; never builds or executes target code."""
from pathlib import Path
from collections import Counter
import ast,hashlib,json,re,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
NATIVE=OUT.parent/'native';BUILD=NATIVE/'build/3e43d9cd5d194ef0b1efa4aa27123169'
ROOT=W/'experiments/tsl9-v4160-startup';BASE=ROOT/'build/table-extension-e1083b45264141229a6826f85a13b0b4'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
DEC=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v

def elf(path):
    data=Path(path).read_bytes();assert data[:7]==b'\x7fELF\x01\x01\x01'
    header=struct.unpack_from('<16sHHIIIIIHHHHHH',data);assert header[1]in(1,2)and header[2]==243
    sections=[]
    for i in range(header[12]):
        row=dict(zip(('nameoff','type','flags','addr','offset','size','link','info','align','entsize'),struct.unpack_from('<10I',data,header[6]+i*header[11])));row['index']=i;sections.append(row)
    s=sections[header[13]];names=data[s['offset']:s['offset']+s['size']]
    string=lambda b,o:b[o:b.index(0,o)].decode()
    for s in sections:s['name']=string(names,s['nameoff']);s['data']=data[s['offset']:s['offset']+s['size']]if s['type']!=8 else b''
    symbols=[]
    for s in sections:
        if s['type']!=2:continue
        strings=sections[s['link']]['data']
        for off in range(0,s['size'],s['entsize']):
            n,v,z,info,other,index=struct.unpack_from('<IIIBBH',s['data'],off);symbols.append(dict(name=string(strings,n),value=v,size=z,type=info&15,binding=info>>4,other=other,index=index))
    relocs=[]
    for s in sections:
        if s['type']!=4:continue
        for off in range(0,s['size'],s['entsize']):
            pos,info,addend=struct.unpack_from('<IIi',s['data'],off);relocs.append(dict(section=sections[s['info']]['name'],offset=pos,type=info&255,symbol_index=info>>8,target=symbols[info>>8]['name'],addend=addend))
    return dict(path=str(path),sha256=SHA(data),kind=header[1],raw=data,sections=sections,byname={s['name']:s for s in sections},symbols=symbols,symbol={s['name']:s for s in symbols if s['name']},relocations=relocs)

def symbol_record(e,s):
    return(s['name'],s['value'],s['size'],s['type'],s['binding'],s['other'],e['sections'][s['index']]['name']if 0<s['index']<len(e['sections'])else s['index'])

def normalized(e,r,alloc,unknown):
    s=e['symbols'][r['symbol_index']]
    if s['index']==0:value=unknown[s['name']]if s['name']else 0
    elif s['index']==0xfff1:value=s['value']
    else:value=alloc[e['sections'][s['index']]['name']]['originalVA']+s['value']
    return value+r['addend']

def standalone(e,plan,image):
    assert e['kind']==1
    allocated={s['name']:s for s in e['sections']if s['flags']&2 and s['size']};assert set(allocated)=={x['name']for x in plan['sections']}
    for row in plan['sections']:
        s=allocated[row['name']];assert(s['type'],s['flags'],s['size'],s['addr'])==(1,6,12,0)
        assert s['data']==image[row['originalVA']-0x8000:row['originalVA']-0x8000+12]and SHA(s['data'])==row['sha256']
    glob={s['name']:s for s in e['symbols']if s['binding']==1};assert set(glob)=={'__tsl9v4160_call_f666','__tsl9v4160_call_9ae4','__tsl9v4160_ram'}
    for row in plan['defined_symbols']:
        s=glob[row['name']];assert(s['type'],s['size'],s['value'])==(2,12,0)and 0<s['index']<len(e['sections'])and s['index']!=0xfff1 and e['sections'][s['index']]['name']==row['section']
    s=glob['__tsl9v4160_ram'];assert(s['index'],s['type'],s['size'],s['value'])==(0,0,0,0)
    assert len(e['relocations'])==2
    high=next(x for x in e['relocations']if x['type']==23);low=next(x for x in e['relocations']if x['type']==25)
    assert(high['section'],high['offset'],high['target'],high['addend'])==('.text.tsl9v4160.residual_code_f666',2,'__tsl9v4160_ram',0x7F99)
    assert(low['section'],low['offset'],low['addend'])==(high['section'],6,0)
    anchor=e['symbols'][low['symbol_index']];assert anchor['value']==2 and anchor['index']==e['byname'][high['section']]['index']and anchor['binding']==0
    return True

def main():
    plan=json.loads((NATIVE/'plan.json').read_text());cfg=json.loads((NATIVE/'cfg-proof.json').read_text());image=FW.read_bytes();assert SHA(image)==plan['source_firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    pins={'src/residual_code_native.c':'94578c7ca657c58fca9324b21d36e445bc90acdb75a8940e759bfa84bfcf89d0','src/residual_code_native.h':'c58a736dc97afcb7db2991c9bd312a555cf59c0a861b94bbdb9750908b73ee6e','plan.json':'9a0317c2e0fce81e67896ce80fddb5589444e399e0d7c8450105715644e47a04','cfg-proof.json':'9e90639509b6dae1371d3e65b087d90aa2a209c3c67b09e1c02c20c56cb3a2e6'}
    for p,h in pins.items():assert SHA((NATIVE/p).read_bytes())==h
    sp=BUILD/'verification.json';assert SHA(sp.read_bytes())=='6a2d869077bfade87bb43e181148ad0caf6e7ea2fdb4b54c0e6078c915b2198a';sr=json.loads(sp.read_text())
    for p,h in sr['source_files'].items():assert SHA((NATIVE/p).read_bytes())==h
    bp=BASE/'verification.json';assert SHA(bp.read_bytes())=='2001fc4b15274f6ce8b7c4ae9c21ab7e18f5010dc70f3a9cfc3ae2abc1e3063c';baseline=json.loads(bp.read_text());bo=elf(Path(baseline['modes']['c']['integrated_object']));assert bo['sha256']==baseline['modes']['c']['integrated_sha256']
    ram=bo['symbol']['__tsl9v4160_ram'];assert(ram['type'],ram['size'],ram['value'],ram['binding'])==(1,35160,0,1)and bo['sections'][ram['index']]['type']==8 and bo['sections'][ram['index']]['name']=='.bss.tsl9v4160.ram'
    # Decode all eight original instructions by raw fields, including twoRAreturns only.
    h=lambda p:int.from_bytes(image[p-0x8000:p-0x8000+2],'little');w=lambda p:int.from_bytes(image[p-0x8000:p-0x8000+4],'little')
    assert w(0x9AE4)==0x400117B7 and h(0x9AE8)==0x4709 and w(0x9AEA)==0x80E7AA23 and h(0x9AEE)==0x8082
    assert h(0xF666)==0x4785 and w(0xF668)==0x1FFFD717 and w(0xF66C)==0x92F708A3 and h(0xF670)==0x8082
    imm=lambda z:SX((z>>25)<<5|(z>>7&31),12)
    assert w(0x9AEA)&0x707f==0x2023 and(w(0x9AE4)&0xfffff000)+imm(w(0x9AEA))==0x40010814
    assert w(0xF66C)&0x707f==0x23 and(0xF668+(w(0xF668)&0xfffff000)+imm(w(0xF66C)))&0xffffffff==0x2000BF99
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(DEC.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(DEC),'exec'),ns);flow=ns['flow']
    instructions=[]
    for entry in(0x9AE4,0xF666):
        pc=entry
        while pc<entry+12:
            n,kind,edges,call=flow(pc);assert kind in('linear','return')and call is None
            instructions.append(dict(PC=pc,bytes=n,raw_hex=image[pc-0x8000:pc-0x8000+n].hex(),flow=kind));pc+=n
        assert pc==entry+12
    assert len(instructions)==8 and sum(r['flow']=='return'for r in instructions)==2
    incoming=[];base_indirect=[]
    for name,a in baseline['allocations'].items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n,kind,edges,call=flow(pc);targets=[]
            if kind in('direct_jump','conditional_branch'):targets.extend(edges if kind=='direct_jump'else edges[:1])
            if call and 'target'in call:targets.append(call['target'])
            for target in targets:
                if target in(0x9AE4,0xF666):incoming.append(dict(sourcePC=pc,target=target,flow=kind,raw_hex=image[pc-0x8000:pc-0x8000+n].hex()))
            if kind in('indirect_call','indirect_tail'):base_indirect.append(dict(PC=pc,flow=kind))
            pc+=n
        assert pc==end
    assert{(r['sourcePC'],r['target'])for r in incoming}=={(0xB192,0xF666),(0x1557E,0x9AE4)}
    modes={}
    for mode,m in sr['modes'].items():
        e=elf(Path(m['object']));assert e['sha256']==m['object_sha256'];standalone(e,plan,image)
        witness=elf(Path(m['numeric_witness']));assert witness['sha256']==m['numeric_witness_sha256']and witness['kind']==2
        for row in plan['sections']:
            s=witness['byname'][row['name']];assert s['addr']==row['originalVA']and s['data']==image[row['originalVA']-0x8000:row['originalVA']-0x8000+12]
        assert not(Path(m['object']).parent/'strict-incomplete.elf').exists()
        strict=(Path(m['object']).parent/'strict-link.log').read_text();assert set(re.findall(r'undefined symbol: (\w+)',strict))=={'__tsl9v4160_ram'}
        negatives=[]
        for r in m['negative_fixture_records']:
            p=Path(r['path']);assert SHA(p.read_bytes())==r['sha256'];rejected=False
            try:standalone(elf(p),plan,image)
            except(AssertionError,KeyError,StopIteration):rejected=True
            assert rejected,r['case'];negatives.append(dict(case=r['case'],path=str(p),sha256=r['sha256'],independent_predicates_rejected=True))
        assert len(negatives)==8
        modes[mode]=dict(object_sha256=e['sha256'],numeric_witness_sha256=witness['sha256'],independent_negative_fixtures=negatives,strict_no_ELF=True)
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
    result=dict(schema='ID2966-residual24-independent-standalone-review-v1',passed=True,blocking_findings=[],source_sha256=SHA(image),standalone_receipt=dict(path=str(sp),sha256=SHA(sp.read_bytes())),baseline_receipt=dict(path=str(bp),sha256=SHA(bp.read_bytes())),reviewed_native_pins=pins,modes=modes,new_instructions=instructions,actual545_known_direct_incoming=incoming,new_counts=dict(code_bytes=24,instructions=8,allocations=2,relocations=2,RA_returns=2,indirect_call_sites=0,indirect_tail_sites=0,known_local_computed_dispatch_sites=0),baseline_indirect_sites=base_indirect,baseline_counts=dict(allocated_sections=len(baseline['allocations']),RELA=len(bo['relocations']),globals=sum(s['binding']==1 for s in bo['symbols']),full_locals=sum(s['binding']==0 for s in bo['symbols'][1:])),own_inspector_sha256=SHA(Path(__file__).read_bytes()),full_ROOT_integration_review_pending=True,target_execution=False,emulation=False,network=False,hardware=False)
    (OUT/'standalone-review.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,code=24,instructions=8,negative_fixtures_per_mode=8,blocking_findings=[],ROOT_review_pending=True)))

def integration():
    load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
    pin=lambda p,h:SHA(Path(p).read_bytes())==h
    final=ROOT/'build/table-extension-fbae5cf1888447b5b1efbf9f1554c67c';rp=final/'verification.json'
    assert pin(rp,'683de1114eed1142b700e74e5b261035e020088f9bf0a2225dd0409eed52e7ee')
    receipt=load(rp);baseline=load(BASE/'verification.json');spec=load(ROOT/'evidence/residual-code-integration.json');oldspec=load(ROOT/'evidence/direct-frontier-integration.json')
    assert pin(DEC,'0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b')
    for path,h in baseline['source_files'].items():assert pin(ROOT/path,h)
    for path,h in receipt['source_files'].items():assert pin(ROOT/path,h)
    assert pin(ROOT/'evidence/residual-code-integration.json','c9c89c5de84fd9bbd2ec1d723d034884a20be5861c5d5f60ce2fe96f0a3c43f8')
    assert spec['modules'][:-1]==oldspec['modules'] and len(spec['modules'])==12
    assert set(spec['required_providers'])-set(oldspec['required_providers'])=={'__tsl9v4160_call_9ae4','__tsl9v4160_call_f666'}
    assert spec['required_code_views']==oldspec['required_code_views'] and len(spec['required_code_views'])==2
    for module in spec['modules']:
        for role,key in [('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]:assert pin(ROOT/module[role],module[key])
    oldreviewdir=W/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/integration-review';oldreview=load(oldreviewdir/'review.json');oldseal=load(oldreviewdir/'final-audit.json')
    assert pin(oldreviewdir/'review.json','7f075ccb3b856284a3f853d9f69176164862f24dcb3ba54515e9ee5f8279b078') and pin(oldreviewdir/'final-audit.json','8b8e146e9b2894f8ae989cee260dfb2297faa637665df351d63b1bcd0c2159ba')
    assert oldseal['passed'] and oldseal['sealed']
    for member in oldseal['members']:assert pin(oldreviewdir/member['path'],member['sha256'])
    historical_docs={}
    for path,h in oldreview['reviewed_document_hashes'].items():
        actual=W/path
        if path.replace('\\','/')=='experiments/tsl9-v4160-startup/README.md':actual=Path('C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/README.md')
        assert pin(actual,h),(path,str(actual));historical_docs[path]=dict(sha256=h,verified_preimage_path=str(actual))
    sections=receipt['allocations'];oldalloc=baseline['allocations'];assert len(sections)==547 and len(oldalloc)==545
    for name,row in oldalloc.items():assert sections[name]==row
    newnames=set(sections)-set(oldalloc);plan=load(NATIVE/'plan.json');assert newnames=={x['name']for x in plan['sections']}
    allocated=lambda e,s:0<s['index']<len(e['sections'])and bool(e['sections'][s['index']]['flags']&2)
    symbols=lambda e,b:Counter(symbol_record(e,s)for s in e['symbols']if s['binding']==b and allocated(e,s))
    logical=lambda e:Counter((r['section'],r['offset'],r['type'],r['target'],r['addend'])for r in e['relocations'])
    sem=lambda e,a,u:Counter((r['section'],r['offset'],r['type'],normalized(e,r,a,u)&0xffffffff)for r in e['relocations'])
    image=FW.read_bytes();assert SHA(image)==spec['firmware_sha256'];ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(DEC.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(DEC),'exec'),ns);flow=ns['flow']
    known={0x8556,0x85B6,0x12B56,0x14D50,0x15362,0xC158,0xC1BC,0xC2A4,0xDBFE,0xE244,0xE27E,0xE826,0xE974,0xEA6C,0x1564E,0x1808E}
    flowcounts=Counter();indirect=[]
    for name,a in sections.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n,k,edges,call=flow(pc);flowcounts[k]+=1
            if k in('indirect_call','indirect_tail'):indirect.append((pc,k))
            pc+=n
        assert pc==end
    assert (flowcounts['indirect_call'],flowcounts['indirect_tail'],flowcounts['return'])==(178,56,438)
    assert known<={p for p,k in indirect} and len(known)==16
    in_new=lambda v:any(a<=v<b for a,b in[(0x9AE4,0x9AF0),(0xF666,0xF672)])
    expressions=[]
    for module in oldspec['modules']:
        for expr in load(ROOT/module['plan']).get('relative32_expressions',[]):
            assert not in_new((expr['target_originalVA']+expr['target_addend'])&0xfffffffe)
            expressions.append(expr)
    assert len(expressions)==534 and receipt['modes']['c']['RAM_views']==baseline['modes']['c']['RAM_views'] and len(receipt['modes']['c']['RAM_views'])==27
    dp=W/'apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/dispatch-review/proof.json';assert pin(dp,'652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9')
    for edge in load(dp)['computed_CFG_edges']:assert not in_new(edge['target'])
    modes={}
    for mode,m in receipt['modes'].items():
        e=elf(Path(m['integrated_object']));bo=elf(Path(baseline['modes'][mode]['integrated_object']));w=elf(final/mode/'ADDRESS-WITNESS-ONLY.elf');bw=elf(BASE/mode/'ADDRESS-WITNESS-ONLY.elf')
        assert e['sha256']==m['integrated_sha256']=='27102f00c7398039e34d0aacf9af6843ddcb444861ae5de27163c5dbfd6353a7'
        assert w['sha256']==m['numeric_witness_sha256']=='8de01eb17483fc740132941f2ba5c3905975d49aad114614ccd3a62b061ae48d'
        assert set(s['name']for s in e['sections']if s['flags']&2 and s['size'])==set(sections)
        for name,a in sections.items():
            s=e['byname'][name];ws=w['byname'][name];assert(s['size'],s['flags'])==(a['bytes'],a['flags'])and ws['addr']==a['originalVA']
            if name in oldalloc:
                old=bo['byname'][name];oldw=bw['byname'][name]
                assert(s['type'],s['flags'],s['size'],s['align'],s['data'])==(old['type'],old['flags'],old['size'],old['align'],old['data'])
                assert(ws['type'],ws['flags'],ws['size'],ws['data'])==(oldw['type'],oldw['flags'],oldw['size'],oldw['data'])
            if s['type']!=8:assert ws['data']==image[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
        glob={s['name']:s for s in bo['symbols']if s['binding']==1};resolved={'__tsl9v4160_call_9ae4','__tsl9v4160_call_f666'}
        for name,s in glob.items():
            t=e['symbol'][name]
            if name in resolved:
                assert s['index']==0 and t['type']==2 and t['size']==12 and t['value']==0 and allocated(e,t)
                assert e['sections'][t['index']]['name']in newnames
            else:assert symbol_record(bo,s)==symbol_record(e,t)
        assert not(symbols(bo,0)-symbols(e,0))and not(symbols(bo,1)-symbols(e,1))
        assert sum(symbols(bo,0).values())==3461 and sum(symbols(e,0).values())==3466
        assert sum(symbols(bo,1).values())==667 and sum(symbols(e,1).values())==669
        assert len(spec['required_providers'])==535
        for name in spec['required_providers']:assert allocated(e,e['symbol'][name])
        assert len([s for s in e['symbols']if s['binding']==1 and s['index']==0xfff1])==4
        assert not(logical(bo)-logical(e)) and len(bo['relocations'])==6256 and len(e['relocations'])==6258
        oldsem=sem(bo,oldalloc,oldspec['expected_undefined_symbols']);newsem=sem(e,sections,spec['expected_undefined_symbols']);assert not(oldsem-newsem)
        added=newsem-oldsem;assert sum(added.values())==2
        assert{(row[0],row[1],row[2])for row in added}=={('.text.tsl9v4160.residual_code_f666',2,23),('.text.tsl9v4160.residual_code_f666',6,25)}
        incoming=[dict(section=r['section'],offset=r['offset'],type=r['type'],target=normalized(bo,r,oldalloc,oldspec['expected_undefined_symbols'])&0xffffffff)for r in bo['relocations']if in_new(normalized(bo,r,oldalloc,oldspec['expected_undefined_symbols'])&0xffffffff)]
        assert len(incoming)==2 and all(r['type']==17 for r in incoming)and {r['target']for r in incoming}=={0x9AE4,0xF666}
        und={s['name']for s in e['symbols']if s['binding']==1 and s['index']==0};assert und==set(spec['expected_undefined_symbols'])==set(m['undefined_symbols'])and len(und)==63
        assert{n for n in und if not n.startswith('__tsl9v4160_address_')}=={'__tsl9v4160_rom_entry'}
        ram=e['symbol']['__tsl9v4160_ram'];assert(ram['type'],ram['size'],ram['value'])==(1,35160,0)and e['sections'][ram['index']]['type']==8
        assert sum(r['type']in(35,39)for r in e['relocations'])==1068
        for x in expressions:
            assert int.from_bytes(w['byname'][x['section']]['data'][x['offset']:x['offset']+4],'little')==x['original_u32']
        ne=elf(final/mode/'residual-code.o');standalone(ne,plan,image)
        strict=final/mode/'strict-final-link.log';assert not(final/mode/'strict-incomplete.elf').exists()
        assert set(re.findall(r'undefined symbol: (\w+)',strict.read_text()))==und
        modes[mode]=dict(object_sha256=e['sha256'],numeric_witness_sha256=w['sha256'],old_allocations_byte_type_flags_preserved=545,old_allocated_globals_preserved=667,old_allocated_full_locals_preserved=3461,old_semantic_RELA_preserved=6256,added_semantic_RELA=[list(x)+[n]for x,n in added.items()],known_incoming_relocations=incoming,strict_failed_no_ELF=True)
    docs=[ROOT/'README.md',ROOT/'RESIDUAL-CODE.md',OUT.parent/'README.md',OUT.parent/'REPLAY-NOTES.md',OUT.parent/'NEXT-WORK.md',NATIVE/'README.md',OUT.parent/'triage/README.md']
    reviewed={str(p.relative_to(W)).replace('\\','/'):SHA(p.read_bytes())for p in docs}
    result=dict(schema='ID2966-independent-residual-code-integration-review-v1',passed=True,blocking_findings=[],receipt=dict(path=str(rp),sha256=SHA(rp.read_bytes())),baseline_receipt=dict(path=str(BASE/'verification.json'),sha256=SHA((BASE/'verification.json').read_bytes())),baseline_review=dict(path=str(oldreviewdir/'review.json'),sha256=SHA((oldreviewdir/'review.json').read_bytes())),modes=modes,counts=dict(code_bytes=52898,RO_bytes=3008,allocation_sections=547,semantic_RELA=6258,allocated_globals=669,allocated_full_locals=3466,module_providers=535,existing_code_views=2,RAM_views=27,relative_expressions=534,undefined=63,materialized_only_UND=62,direct_ROM_UND=1,non_ROM_direct_UND=0,indirect_call_sites=178,indirect_tail_sites=56,known_local_computed_dispatch_sites=16,RA_returns=438),preserved_computed_dispatch_sites=sorted(known),historical_document_preimages=historical_docs,reviewed_document_hashes=reviewed,inspector_sha256=SHA(Path(__file__).read_bytes()),standalone_review_sha256=SHA((OUT/'standalone-review.json').read_bytes()),limits=['Only captured static references are inventoried; arbitrary dynamic incoming targets and ABI are unknown.','The two section-backed FUNC12 fragments are not source-language ABI claims.','The 16 previously proved local computed domains are retained, not newly generalized.','62 materialized-only UND and resident ROM remain; strict final link fails.','1AAE8 initial-index lifecycle/alias and missing744B remain unknown; no data provider was added.','Numeric witness is address-only evidence, not an executable firmware, hardware or OTA proof.'],target_ready=False,native_bin=False,ota_verified=False,target_execution=False,emulation=False,network=False,hardware=False)
    result['reviewed_source_files']=receipt['source_files'];result['preserved_baseline_source_files']=baseline['source_files']
    result['raw_decoder_dependency']=dict(path=str(DEC),sha256=SHA(DEC.read_bytes()),only_functions_extracted=['cj','flow'],no_top_level_import=True)
    (OUT/'review.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(integration_passed=True,blocking_findings=[],counts=result['counts'])))

if __name__=='__main__':
    main()
    if '--integration'in sys.argv:integration()
