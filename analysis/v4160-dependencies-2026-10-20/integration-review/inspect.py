"""Independent retained dependency-stage parser. No producer/build/target execution."""
import ast,hashlib,json,re,struct,sys,collections
from pathlib import Path
W=Path(__file__).resolve().parents[3];P=W/'experiments/tsl9-v4160-startup';OUT=Path(__file__).parent
B=Path(sys.argv[1]).resolve();assert B.is_relative_to((P/'build').resolve())
for path in [W/'apk-analysis/tsl9-domain-provenance-2026-10-20/startup-review/inspect.py',W/'apk-analysis/tsl9-v4160-platform-2026-10-20/clock-review/inspect-clock.py']:
    tree=ast.parse(path.read_text(encoding='utf-8'))
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),str(path),'exec'))
receipt=json.loads((B/'verification.json').read_text());assert receipt['passed'] and receipt['schema']=='ID2966-native-dependencies-v1'
baseline_path=Path(receipt['baseline_receipt']);base=json.loads(baseline_path.read_text());assert hashed(baseline_path)==receipt['baseline_receipt_sha256']
assert base['schema']=='ID2966-native-vector-clock-platform-v1'
fw=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';raw=fw.read_bytes()
assert len(raw)==76800 and sha(raw)==receipt['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
assert all(hashed(P/n.replace('\\','/'))==h for n,h in receipt['source_files'].items())
assert all(hashed(P/n.replace('\\','/'))==h for n,h in base['source_files'].items())
assert all(hashed(Path(n))==h for n,h in receipt['tools'].items())
plans={stem:json.loads((P/'evidence'/name).read_text()) for stem,name in [('main_native','main-plan.json'),('callee_native','callee-plan.json')]}
for stem,plan in plans.items():
    captures={};current=None
    for line in (P/'src'/(stem+'.c')).read_text().splitlines():
        match=re.search(r'\.section ([^,]+),',line)
        if match:current=match[1];captures[current]=bytearray()
        match=re.search(r'\.(2|4)byte 0x([0-9a-fA-F]+)',line)
        if match:captures[current].extend(int(match[2],16).to_bytes(int(match[1]),'little'))
    assert set(captures)=={s['name'] for s in plan['sections']}
    for section_spec in plan['sections']:
        va=section_spec['originalVA'];size=section_spec['bytes'];assert bytes(captures[section_spec['name']])==raw[va-0x8000:va-0x8000+size]
providers={s['name']:s for p in plans.values() for s in p['defined_symbols']}
assert len(providers)==9 and all(s['section']!='ABS' and s['elf_type']==2 for s in providers.values())
alloc=receipt['allocations'];intervals=sorted((s['originalVA'],s['originalVA']+s['bytes'],n) for n,s in alloc.items() if s['kind']!='RAM')
assert all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:]))
assert sum(e-s for s,e,n in intervals)==2162
def rawva(va,n):return raw[va-0x8000:va-0x8000+n]
def und(e):return sorted(s['name'] for s in e['symbols'] if s['name'] and s['shndx']==0)
def allocated(e):return [s for s in e['sections'] if s['flags']&2 and s['size']]
def checkproviders(e,linked=False):
    for n,p in providers.items():
        s=symbol(e,n);sec=section(e,p['section'])
        assert s['shndx'] not in (0,0xfff1) and e['sections'][s['shndx']]['name']==sec['name'] and (s['info']&15,s['size'])==(2,p['size'])
        assert s['value']==(p['originalVA'] if linked else p['originalVA']-alloc[p['section']]['originalVA'])
        assert sec['size']>=p['size'] and sec['data']==rawva(alloc[p['section']]['originalVA'],sec['size'])
def checkram(e,views):
    r=symbol(e,'__tsl9v4160_ram');s=e['sections'][r['shndx']]
    assert r['shndx'] not in (0,0xfff1) and s['type']==8 and s['size']==r['size']==35160
    assert len([x for x in allocated(e) if x['type']==8])==1
    assert len(views)==8 and views['__tsl9v4160_data_2000c038']==0x8038
    for n,offset in views.items():
        a=symbol(e,n);assert (a['shndx'],a['info']&15,a['size'],a['value']-r['value'])==(r['shndx'],0,0,offset)
def modcheck(e,p):
    sections={s['name']:s for s in p['sections']};unknown=p['expected_undefined_symbols'];refs={(r['section'],r['offset']):r for r in p['relocations']}
    assert e['kind']==1 and und(e)==sorted(unknown) and len(e['relocations'])==len(refs)
    assert {s['name'] for s in allocated(e)}==set(sections)
    controls=[];dynamic=[]
    for name,spec in sections.items():
        data=section(e,name)['data'];assert data==rawva(spec['originalVA'],spec['bytes'])
        pos=0
        while pos<len(data):
            h=int.from_bytes(data[pos:pos+2],'little');width=4 if h&3==3 else 2;assert pos+width<=len(data)
            c=decode_control(data[pos:pos+width],spec['originalVA']+pos)
            if c and 'target' in c:
                r=refs[(name,pos)];assert c['target']==r['target_originalVA']+r['addend']
                assert c['relocation'].endswith('('+str(r['type_number'])+')')
                controls.append(dict(VA=spec['originalVA']+pos,bytes=data[pos:pos+width].hex(),target=c['target'],kind=c['kind']))
            elif c and c['kind'] in ('c.jalr','jalr'):dynamic.append(dict(VA=spec['originalVA']+pos,bytes=data[pos:pos+width].hex(),decoded=c,target_unknown=True))
            pos+=width
    for r in e['relocations']:
        want=refs[(r['section'],r['offset'])];assert r['type']==want['type_number'];s=e['symbols'][r['symbol_index']]
        if s['shndx']==0:
            assert s['name']==want['target'] and s['name'] in unknown;value=unknown[s['name']]['originalVA']+r['addend']
        else:
            assert s['shndx']!=0xfff1
            name=e['sections'][s['shndx']]['name'];value=sections[name]['originalVA']+s['value']+r['addend']
        assert value==want['target_originalVA']+want['addend']
    return dict(direct_control_inventory=controls,indirect_calls=dynamic,relocations=e['relocations'])
results={};module_evidence={}
remaining=['__tsl9v4160_call_8180','__tsl9v4160_call_9250','__tsl9v4160_rom_entry']
for mode in ('c','cpp'):
    d=B/mode;rr=receipt['modes'][mode];e=elf(d/'native-dependencies.o');w=elf(d/'ADDRESS-WITNESS-ONLY.elf')
    assert e['kind']==1 and w['kind']==2 and w['entry']==0x8000
    assert e['sha256']==rr['integrated_sha256'] and w['sha256']==rr['numeric_witness_sha256']
    assert und(e)==remaining and und(w)==[] and not w['relocations']
    old=elf(Path(base['modes'][mode]['integrated_object']));assert old['sha256']==base['modes'][mode]['integrated_sha256']
    newsections={s['name'] for p in plans.values() for s in p['sections']}
    roles=lambda rs:[(r['section'],r['offset'],r['type'],r['target'],r['addend']) for r in rs]
    assert roles([r for r in e['relocations'] if r['section'] not in newsections])==roles(old['relocations'])
    assert len(e['relocations'])==211+sum(len(p['relocations']) for p in plans.values())
    for stem,p in plans.items():module_evidence[mode+'-'+stem]=modcheck(elf(d/(stem+'.o')),p)
    checkproviders(e);checkproviders(w,True);checkram(e,rr['RAM_views']);checkram(w,rr['RAM_views'])
    for s in allocated(old):
        n=section(e,s['name']);assert (n['type'],n['size'],n['data'])==(s['type'],s['size'],s['data'])
    assert {s['name'] for s in allocated(w)}==set(alloc)
    for name,p in alloc.items():
        s=section(w,name);assert (s['addr'],s['size'])==(p['originalVA'],p['bytes'])
        if p['kind']=='RAM':assert s['type']==8
        else:assert s['type']==1 and s['data']==rawva(p['originalVA'],p['bytes'])
    assert sum(s['size'] for s in allocated(w) if s['flags']&4)==1706
    assert sum(s['size'] for s in allocated(w) if s['type']!=8 and not s['flags']&4)==456
    for name,val in [('__tsl9v4160_call_8180',0x8180),('__tsl9v4160_call_9250',0x9250),('__tsl9v4160_rom_entry',0x40000)]:
        assert (symbol(w,name)['shndx'],symbol(w,name)['size'],symbol(w,name)['value'])==(0xfff1,0,val)
    for name,size in [('tsl9v4160_reset',138),('__tsl9v4160_clock_init',234)]:
        s=symbol(w,name);assert s['info']&15==2 and s['size']==size and s['shndx'] not in (0,0xfff1)
    vb=symbol(w,'__tsl9v4160_vector_base');assert (vb['value'],vb['info']&15,vb['size'])==(0x8038,0,0) and w['sections'][vb['shndx']]['name']=='.rodata.tsl9v4160.vector_capture'
    counter=elf(d/'COUNTERCASE-ABS-main.o');rejected=False
    try:checkproviders(counter)
    except AssertionError:rejected=True
    assert rejected and symbol(counter,'__tsl9v4160_main')['shndx']==0xfff1
    assert len([1 for a,b in zip((d/'native-dependencies.o').read_bytes(),(d/'COUNTERCASE-ABS-main.o').read_bytes()) if a!=b])==2
    log=(d/'strict-final-link.log').read_bytes();assert sorted(set(re.findall(r'undefined symbol: (\w+)',log.decode())))==remaining
    assert rr['commands'][3]['exit']!=0 and sha(log)==rr['commands'][3]['log_sha256'] and not(d/'strict-incomplete.elf').exists()
    results[mode]=dict(integrated_sha256=e['sha256'],witness_sha256=w['sha256'],countercase_sha256=counter['sha256'],ABS_main_rejected=True,providers_verified=9,RAM_views_verified=8,strict_output_absent=True,strict_log_sha256=sha(log),relocations=len(e['relocations']),allocated_sections=len(allocated(w)))
assert results['c']['integrated_sha256']==results['cpp']['integrated_sha256'] and results['c']['witness_sha256']==results['cpp']['witness_sha256']
report=dict(schema='independent-ID2966-main-callee-integration-review-v1',passed=True,blocking_findings=[],receipt=str(B/'verification.json'),receipt_sha256=hashed(B/'verification.json'),baseline_receipt_sha256=hashed(baseline_path),firmware_sha256=sha(raw),source_files=receipt['source_files'],baseline_source_files=base['source_files'],modes=results,providers=providers,allocations=alloc,intervals_nonoverlapping=True,code_bytes=1706,RO_bytes=456,allocated_file_bytes=2162,RAM_NOBITS_bytes=35160,undefined_symbols=remaining,module_evidence=module_evidence,limits=['Three direct local-stage UND are not complete firmware remaining gaps','RAM views are existing-storage addresses, not typed runtime field/value proof','Old four dynamic platform calls, RAM0 loop callback, ROM and initializer pointer obligations remain unknown','Main preserves entry ra; ROM handoff and actual return contract unproved','Numeric witness is not executable/flashable firmware; no MCU/IRQ/stack/OTA proof'],producer_executed=False,build_rerun=False,target_execution=False,emulation=False,network=False,D_mutated=False)
assert rawva(0x81b0,6).hex()=='b7070400fc5f' and rawva(0x81ba,2).hex()=='8297'
assert rawva(0x12bfe,6).hex()=='b7070400fc47' and rawva(0x12c0c,2).hex()=='8297'
hp=0x12bd2;h=int.from_bytes(rawva(hp,4),'little');l=int.from_bytes(rawva(hp+4,4),'little')
assert h&127==0x17 and l&0x707f==0x13 and h>>7&31==l>>15&31==l>>7&31==17
assert (hp+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff==0x2000c038
report['new_dynamic_pointer_origins']=[dict(callVA=0x81ba,raw_call='8297',pointer_address=0x4007c,raw_base_load='b7070400fc5f',pointer_value_body_ABI_unknown=True),dict(callVA=0x12c0c,raw_call='8297',pointer_address=0x4004c,raw_base_load='b7070400fc47',pointer_value_body_ABI_unknown=True)]
report['new_PC_relative_pair']=dict(highPC=hp,lowPC=hp+4,raw_hex=rawva(hp,8).hex(),decoded_target=0x2000c038,low_anchor_same_section_verified=True)
sidecar=W/'apk-analysis/tsl9-v4160-dependencies-2026-10-20/callees/pointer-provenance.json'
sp=json.loads(sidecar.read_text());assert sp['source_sha256']==sha(raw)
for item in sp['ROM_pointer_calls']:
    lui=int.from_bytes(rawva(item['LUI_PC'],4),'little');load=int.from_bytes(rawva(item['C_LW_PC'],2),'little')
    off=((load>>10)&7)<<3|((load>>6)&1)<<2|((load>>5)&1)<<6
    assert lui==item['LUI_word'] and load==item['C_LW_halfword'] and off==item['load_unsigned_offset']
    assert (lui&0xfffff000)+off==item['pointer_slot_numeric_address']
    assert sha(rawva(item['LUI_PC'],item['C_LW_PC']+2-item['LUI_PC']))==item['original_instruction_slice_sha256']
assert sp['legacy_plan_field_scope']['describes_only_callsite']==0x81ba and sp['legacy_plan_field_scope']['does_not_describe_callsite']==0x12c0c
docs=[P/'README.md',P/'DEPENDENCIES.md',W/'apk-analysis/tsl9-v4160-dependencies-2026-10-20/README.md',sidecar.parent/'README.md']
report['reviewed_document_hashes']={str(p.relative_to(W)):hashed(p) for p in docs}
report['pointer_provenance_sidecar_sha256']=hashed(sidecar)
report['singular_legacy_pointer_slot_scope_clarified']=True
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'receipt_sha256':report['receipt_sha256'],'review_json_sha256':hashed(OUT/'review.json'),'modes':results},indent=2))
