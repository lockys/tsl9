"""Independent retained vector-stage ELF/raw-byte review. Never runs producer or RV32."""
import ast,collections,hashlib,json,re,struct
from pathlib import Path
W=Path(__file__).resolve().parents[3];P=W/'experiments/tsl9-v4160-startup'
B=P/'build/vectors-3fa3c9f60ccc4e0a850120ed9ea15151';OUT=Path(__file__).parent
parsers=[W/'apk-analysis/tsl9-domain-provenance-2026-10-20/startup-review/inspect.py',W/'apk-analysis/tsl9-v4160-platform-2026-10-20/clock-review/inspect-clock.py']
for path in parsers:
    t=ast.parse(path.read_text(encoding='utf-8'))
    exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),str(path),'exec'))
receipt=json.loads((B/'verification.json').read_text());plan=json.loads((P/'evidence/vector-plan.json').read_text())
fw=W/'apk-analysis/tsl9-version-download-2026-10-20/all-returned-options/ID-2966-V4.1.60/ID-2966-V4.1.60-decoded.bin';raw=fw.read_bytes()
assert sha(raw)==receipt['firmware_sha256']==plan['source_firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
assert all(hashed(P/n.replace('\\','/'))==h for n,h in receipt['source_files'].items())
assert all(hashed(Path(n))==h for n,h in receipt['tools'].items())
baseline=W/receipt['baseline_receipt'].replace('\\','/');assert hashed(baseline)==receipt['baseline_receipt_sha256']
prior=json.loads(baseline.read_text());assert prior['passed'] and prior['schema']=='ID2966-startup-clock-platform-v1'
specs={s['name']:s for s in plan['sections']};assert len(specs)==13
defined={s['name']:s for s in plan['defined_symbols']};unknown=plan['expected_undefined_symbols'];assert len(unknown)==15
def rawva(va,n):return raw[va-0x8000:va-0x8000+n]
def und(e):return sorted(s['name'] for s in e['symbols'] if s['name'] and s['shndx']==0)
def allocated(e):return [s for s in e['sections'] if s['flags']&2 and s['size']]
# Source literal capture must match all thirteen exact original fragments.
literal={};current=None
for line in (P/'src/vector_native.c').read_text().splitlines():
    m=re.search(r'\.section ([^,]+),',line)
    if m:current=m[1];literal[current]=bytearray()
    m=re.search(r'\.(2|4)byte 0x([0-9a-fA-F]+)',line)
    if m:literal[current].extend(int(m[2],16).to_bytes(int(m[1]),'little'))
assert set(literal)==set(specs)
for name,s in specs.items():assert bytes(literal[name])==rawva(s['originalVA'],s['bytes']) and sha(bytes(literal[name]))==s['sha256']
expected={(r['section'],r['offset']):r for r in plan['relocations']};assert len(expected)==190
hist=dict(collections.Counter(r['type_number'] for r in plan['relocations']))
assert hist=={17:10,1:62,44:10,23:18,24:8,16:5,25:10,45:66,26:1}
# Independently decode raw direct controls, R32 words, and each AUIPC/load-store pair.
for r in plan['relocations']:
    typ=r['type_number'];pc=r['originalPC'];target=r['target_originalVA']+r['addend']
    if typ==1:assert int.from_bytes(rawva(pc,4),'little')==target
    if typ in (16,17,44,45):
        c=decode_control(rawva(pc,2 if typ in (44,45) else 4),pc)
        assert c['target']==target and c['relocation'].endswith('('+str(typ)+')')
    if typ==26:assert int.from_bytes(rawva(pc,4),'little')&0xfffff000==(target+0x800)&0xfffff000
pair_evidence=[]
for p in plan['PCREL_pairs']:
    hp,lp=p['highPC'],p['lowPC'];h=int.from_bytes(rawva(hp,4),'little');l=int.from_bytes(rawva(lp,4),'little')
    assert h&127==0x17 and lp==hp+4 and h>>7&31==l>>15&31
    if p['low_format']=='S':
        assert l&127==0x23;imm=sx(((l>>25)<<5)|((l>>7)&31),12);lt=25
    else:
        assert l&127 in (3,0x13);imm=sx(l>>20,12);lt=24
    target=(hp+sx(h&0xfffff000,32)+imm)&0xffffffff;assert target==p['target_originalVA']
    sec=next(s for s in specs.values() if s['originalVA']<=hp<s['originalVA']+s['bytes'])
    hi=expected[(sec['name'],hp-sec['originalVA'])];lo=expected[(sec['name'],lp-sec['originalVA'])]
    assert hi['type_number']==23 and hi['target_originalVA']+hi['addend']==target
    assert lo['type_number']==lt and lo['target_originalVA']+lo['addend']==hp
    pair_evidence.append(dict(highPC=hp,lowPC=lp,low_type=lt,decoded_target=target))
assert len(pair_evidence)==18 and sum(p['low_type']==25 for p in pair_evidence)==10
dynamic=[]
for p in plan['dynamic_pointer_obligations']['indirect_instruction_sites']:
    pc=p['originalPC'];b=rawva(pc,len(bytes.fromhex(p['raw_hex'])));assert b.hex()==p['raw_hex']
    c=decode_control(b,pc);assert c['kind'] in ('c.jalr','jalr')
    dynamic.append(dict(VA=pc,bytes=b.hex(),decoded=c,runtime_target_unknown=True))
assert len(dynamic)==4
# Three compressed indirect sites have different pointer origins; only 18744 is RAM4.
assert [(p['VA'],p['bytes']) for p in dynamic[1:]]==[(0x98f8,'8297'),(0x994c,'8297'),(0x18744,'8297')]
assert rawva(0x1873e,12).hex()=='b7070020dc43829773002030'
assert rawva(0x84d4,10).hex()=='938501188841e7000500'
assert rawva(0x98f2,8).hex()=='b7070400bc578297'
assert rawva(0x993c,4).hex()=='8327c900'
assert rawva(0x97ba,8).hex()=='1729002013092970'
dynamic_origins=[dict(callVA=0x84da,pointer_address=0x20004180,provenance='addi a1,gp,384; c.lw a0,0(a1); jalr ra,a0,0; fixed GP=0x20004000'),dict(callVA=0x98f8,pointer_address=0x40068,provenance='lui a5,0x40; c.lw a5,104(a5); c.jalr a5'),dict(callVA=0x994c,pointer_address=0x2000bec8,provenance='s2 from AUIPC/ADDI at97BA/97BE = 0x2000BEBC; lw a5,12(s2); c.jalr a5'),dict(callVA=0x18744,pointer_address=0x20000004,provenance='lui a5,0x20000; c.lw a5,4(a5); c.jalr a5')]
ram_views={n:r['originalVA']-0x20004000 for n,r in unknown.items() if r['role'].startswith('data_address')};assert len(ram_views)==7
remaining=sorted((set(unknown)-set(ram_views)-{'tsl9v4160_reset'})|{'__tsl9v4160_main','__tsl9v4160_rom_entry'});assert len(remaining)==9
def checkram(e):
    s=symbol(e,'__tsl9v4160_ram');carrier=e['sections'][s['shndx']]
    assert carrier['type']==8 and carrier['size']==s['size']==35160 and len([z for z in allocated(e) if z['type']==8])==1
    for name,off in ram_views.items():
        a=symbol(e,name);assert (a['shndx'],a['info']&15,a['size'],a['value']-s['value'])==(s['shndx'],0,0,off)
        assert 0<=off<35160
def vrelas(e):
    rs=[r for r in e['relocations'] if r['section'] in specs];assert len(rs)==190
    for r in rs:
        want=expected[(r['section'],r['offset'])];assert r['type']==want['type_number']
        s=e['symbols'][r['symbol_index']]
        if s['shndx']==0:
            if r['symbol_index']==0:
                assert want['target'] in defined and defined[want['target']]['section']=='ABS';value=r['addend']
            else:
                assert s['name']==want['target'] and s['name'] in unknown;value=unknown[s['name']]['originalVA']+r['addend']
        elif s['shndx']==0xfff1:
            assert want['target'] in defined and defined[want['target']]['section']=='ABS';value=s['value']+r['addend']
        else:
            sec=e['sections'][s['shndx']]['name']
            if sec in specs:value=specs[sec]['originalVA']+s['value']+r['addend']
            elif sec=='.text.tsl9v4160.reset':value=0x186aa+s['value']+r['addend']
            elif sec=='.bss.tsl9v4160.ram':value=0x20004000+s['value']+r['addend']
            else:raise AssertionError(sec)
        assert value==want['target_originalVA']+want['addend']
results={};sections_report=[]
for mode in ('c','cpp'):
    d=B/mode;rr=receipt['modes'][mode];u=elf(d/'vector-native.o');e=elf(d/'native-platform.o');w=elf(d/'ADDRESS-WITNESS-ONLY.elf')
    assert u['kind']==e['kind']==1 and w['kind']==2 and w['entry']==0x8000
    assert u['sha256']==rr['vector_sha256'] and e['sha256']==rr['integrated_sha256'] and w['sha256']==rr['numeric_witness_sha256']
    assert und(u)==sorted(unknown) and und(e)==remaining and und(w)==[]
    assert len(e['relocations'])==211 and not w['relocations'];vrelas(u);vrelas(e)
    assert {s['name'] for s in allocated(u)}==set(specs)
    for name,s in specs.items():
        assert section(u,name)['data']==section(e,name)['data']==section(w,name)['data']==rawva(s['originalVA'],s['bytes'])
        assert section(w,name)['addr']==s['originalVA']
    for name,spec in defined.items():
        for obj,isfinal in [(u,False),(e,False),(w,True)]:
            s=symbol(obj,name);assert (s['info']&15,s['size'])==(spec['elf_type'],spec['size'])
            if spec['section']=='ABS':assert (s['shndx'],s['value'])==(0xfff1,spec['originalVA'])
            else:
                assert obj['sections'][s['shndx']]['name']==spec['section']
                assert s['value']==(spec['originalVA'] if isfinal else spec['originalVA']-specs[spec['section']]['originalVA'])
    base=elf(Path(prior['modes'][mode]['integrated_object']))
    assert base['sha256']==prior['modes'][mode]['integrated_sha256']
    roles=lambda rs:[(r['section'],r['offset'],r['type'],r['target'],r['addend']) for r in rs]
    assert roles([r for r in e['relocations'] if r['section'] not in specs])==roles(base['relocations'])
    for name,addr,ln in [('.text.reset',0x186aa,138),('.text.clock',0x1874a,234),('.rodata.initializer',0x1ab60,128)]:
        s=section(w,name);assert s['addr']==addr and s['data']==rawva(addr,ln)
    for name,ln,sec,va in [('tsl9v4160_reset',138,'.text.reset',0x186aa),('__tsl9v4160_clock_init',234,'.text.clock',0x1874a)]:
        s=symbol(w,name);assert (s['info']&15,s['size'],s['value'])==(2,ln,va) and w['sections'][s['shndx']]['name']==sec
    checkram(e);checkram(w);assert symbol(w,'__tsl9v4160_ram')['value']==0x20004000
    counter=elf(d/'COUNTERCASE-ABS-RAM.o');rejected=False
    try:checkram(counter)
    except AssertionError:rejected=True
    assert rejected
    diffs=[(a,b) for a,b in zip((d/'native-platform.o').read_bytes(),(d/'COUNTERCASE-ABS-RAM.o').read_bytes()) if a!=b]
    assert len(diffs)==2
    aset={s['name'] for s in allocated(w)};assert len(aset)==17 and aset==set(specs)|{'.text.reset','.text.clock','.rodata.initializer','.bss.ram'}
    code=sum(s['size'] for s in allocated(w) if s['flags']&4);ro=sum(s['size'] for s in allocated(w) if not s['flags']&4 and s['type']!=8)
    assert (code,ro)==(1322,456)
    for name in remaining:
        s=symbol(w,name);assert s['shndx']==0xfff1 and s['size']==0
    log=(d/'strict-final-link.log').read_bytes();assert sorted(set(re.findall(r'undefined symbol: (\w+)',log.decode())))==remaining
    assert not (d/'strict-incomplete.elf').exists() and rr['commands'][2]['exit']!=0 and sha(log)==rr['commands'][2]['log_sha256']
    results[mode]=dict(vector_sha256=u['sha256'],integrated_sha256=e['sha256'],witness_sha256=w['sha256'],countercase_sha256=counter['sha256'],ABS_alias_countercase_rejected=True,strict_log_sha256=sha(log),RAM_views_verified=True,provider_types_sizes_sections_verified=True,all_211_relocation_roles_verified=True)
    if mode=='c':sections_report=[{k:s[k] for k in ('name','type','flags','addr','size')} for s in allocated(w)]
assert results['c']['integrated_sha256']==results['cpp']['integrated_sha256'] and results['c']['witness_sha256']==results['cpp']['witness_sha256']
report=dict(schema='independent-ID2966-vector-platform-integration-review-v1',passed=True,blocking_findings=[],receipt_sha256=hashed(B/'verification.json'),baseline_receipt_sha256=hashed(baseline),source_files=receipt['source_files'],firmware_sha256=sha(raw),allocated_sections=sections_report,code_bytes=1322,RO_bytes=456,RAM_NOBITS_bytes=35160,allocated_file_bytes=1778,vector_relocations=190,total_relocations=211,R_RISCV_32_count=62,relocation_histogram=hist,PCREL_pair_raw_numeric_decode=pair_evidence,dynamic_call_sites=dynamic,RAM_views=ram_views,undefined_symbols=remaining,modes=results,limits=['328B capture means 82 observed words, not proved logical vector extent or IRQ count','Real handler FUNC symbols do not establish IRQ ABI or C-callable behavior','Seven RAM aliases view existing carrier; no runtime contents or type/extent contract is established','RAM0/4/8 are address-only ABS constants; callback targets and physical memory remain unknown','Nine UND are direct local-stage obligations only, not complete firmware remaining gaps','Numeric witness is not runnable/flashable firmware; no BIN, hardware mapping, timing or OTA proof'],producer_executed=False,build_rerun=False,target_execution=False,emulation=False,network=False,D_mutated=False)
report['dynamic_pointer_origins']=dynamic_origins
docs=[P/'README.md',P/'PLATFORM.md',W/'apk-analysis/tsl9-v4160-platform-2026-10-20/README.md']
report['reviewed_current_document_hashes']={str(f.relative_to(W)):hashed(f) for f in docs}
report['documentation_followup_resolved']=True
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'receipt_sha256':report['receipt_sha256'],'review_json_sha256':hashed(OUT/'review.json'),'modes':results},indent=2))
