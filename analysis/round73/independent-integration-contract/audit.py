"""R73 retained-metadata contract. No compiler, carrier or ELF payload reads."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

HERE=Path(__file__).resolve().parent
R=HERE.parent
W=R.parent
B=W/'seventy-second-round'
M=B/'model-root/experiments/tsl9-contract-model'
D=Path('C:/Users/locky/Documents/projects/re-tsl9')

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
    assert p.suffix.lower() not in {'.bin','.elf','.o'}, 'whole binary reads excluded'
    data=p.read_bytes()
    return {'path':p.as_posix(),'bytes':len(data),'sha256':sha(data)}
def save(name,v):
    p=HERE/name
    assert p.parent==HERE and name in {'mapping-evidence.json','validation.json','final-audit.json'}
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def pairs_in(v,path=''):
    if isinstance(v,dict):
        if {'hi_offset','symbol','original_target'}<=v.keys():
            if 'HI_records' in v:
                rr=[x for x in v['HI_records'] if x['symbol']==v['symbol']]
                assert len(rr)==1
                add=rr[0]['addend']
            else:
                assert v['hi_type']==23 and v['lo_type'] in (24,25) and v['anchor_verified']
                add=v['addend']
            yield {'receipt_path':path,'symbol':v['symbol'],'base':v['original_target']-add,
                   'original_target':v['original_target'],'addend':add,'hi_offset':v['hi_offset']}
        for k,x in v.items():yield from pairs_in(x,path+'/'+str(k))
    elif isinstance(v,list):
        for i,x in enumerate(v):yield from pairs_in(x,path+'/'+str(i))

def word(row):return int.from_bytes(bytes.fromhex(row['bytes']),'little')
def signed(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def transfer(row):
    v=word(row)
    if row['size']==4 and v&127==111:
        imm=((v>>31)<<20)|(((v>>12)&255)<<12)|(((v>>20)&1)<<11)|(((v>>21)&1023)<<1)
        return (row['addr']+signed(imm,21))&0xffffffff,(v>>7)&31,17
    if row['size']==2 and v&3==1 and v>>13 in (1,5):
        imm=(((v>>12)&1)<<11)|(((v>>11)&1)<<4)|(((v>>9)&3)<<8)|(((v>>8)&1)<<10)|(((v>>7)&1)<<6)|(((v>>6)&1)<<7)|(((v>>3)&7)<<1)|(((v>>2)&1)<<5)
        return (row['addr']+signed(imm,12))&0xffffffff,1 if v>>13==1 else 0,45
    raise AssertionError(('not JAL/C.J',hex(row['addr'])))

def decode_pair(a,z):
    hi=word(a);lo=word(z)
    assert a['size']==z['size']==4 and hi&127==23 and z['addr']==a['addr']+4
    reg=(hi>>7)&31
    assert (lo>>15)&31==reg
    op=lo&127
    if op in (3,19,103):imm=lo>>20;typ=24
    else:
        assert op==35
        imm=((lo>>25)<<5)|((lo>>7)&31);typ=25
    return {'target':(a['addr']+(hi&0xfffff000)+signed(imm,12))&0xffffffff,
            'hi_type':23,'lo_type':typ,'hi_register':reg,'low_opcode':z['opcode']}

def alias_rule(body,alias):
    assert alias['binding']==1 and alias['visibility']==2 and alias['type']==2
    assert all(alias[k]==body[k] for k in ('index','value','size'))

def collect():
    policy=read(HERE/'integration-contract.json'); ex=policy['expected']
    guard_paths=[HERE/'integration-contract.json',R/'SCOPE.md',R/'callback-cluster-code.json',R/'callback-direct-closure-code.json',
                 B/'platform-c.json',B/'layout-c.json',B/'memory-c.json',M/'layout/known-runtime-layout.json',
                 M/'layout/runtime-memory.json',M.parent.parent/'evidence/round57-memory-witness.json',
                 M.parent.parent/'evidence/round72-memory-native-binding.json',M/'verify-image-platform-native.ps1',
                 M/'src/target_dispatch.c']
    helper=W/'seventieth-round/independent-memory-implementation-review/audit.py'
    oldseal=read(helper.parent/'final-audit.json')
    hg=next(x for x in oldseal['members'] if x.get('file',x.get('path',''))=='audit.py')
    assert ident(helper)['sha256']==hg['sha256']
    guard_paths.extend([helper,helper.parent/'final-audit.json'])
    spec=importlib.util.spec_from_file_location('retained_elf_tables',helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    platform=read(B/'platform-c.json');plan=read(M/'layout/known-runtime-layout.json');memory=read(M/'layout/runtime-memory.json')
    capture=read(R/'callback-direct-closure-code.json'); initial=read(R/'callback-cluster-code.json')
    binding=read(M.parent.parent/'evidence/round72-memory-native-binding.json')
    frozen=read(M.parent.parent/'evidence/round57-memory-witness.json')
    assert capture['passed'] and not capture['stop_conditions'] and not capture['pending_entries']
    assert capture['initial_capture_sha256']==ident(R/'callback-cluster-code.json')['sha256']
    assert capture['scope_sha256']==ident(R/'SCOPE.md')['sha256']
    assert capture['baseline_platform_sha256']==platform['object_sha256']==policy['baseline_platform_claimed_sha256']
    assert capture['baseline_layout_sha256']==ident(M/'layout/known-runtime-layout.json')['sha256']==policy['baseline_layout_sha256']
    assert all(not capture[k] for k in ('original_opaque_or_identity_payload_selected','target_executed','emulation','network','hardware'))
    assert sum(x['bytes'] for x in initial['callbacks'])==470
    assert sum(x['instructions'] for x in initial['callbacks'])==164
    e=module.ELF(platform['object'])
    assert len(e.und())==218 and len(e.relocs)==1840 and len(e.functions())==330
    assert len(platform['exports'])==72 and len(memory['aliases'])==38 and memory['remaining_undefined']==180
    assert len([s for s in e.functions().values() if s['binding']==1 and s['visibility']==2])==44
    physical={z['original_va']:z for g in plan['groups'] if g['kind']=='code' for z in g['members']}
    assert len(physical)==286
    callbacks=capture['callbacks']; bystart={x['start']:x for x in callbacks}
    assert len(bystart)==30 and sum(x['bytes'] for x in callbacks)==2064 and sum(x['instructions'] for x in callbacks)==708
    assert capture['total_code_bytes']==2064 and capture['total_instructions']==708
    intervals=[];rows={};indirect=[]
    for b in callbacks:
        assert b['end_exclusive']-b['start']==b['bytes']
        assert len(b['rows'])==b['instructions']
        pc=b['start']
        for row in b['rows']:
            assert row['addr']==pc and row['size'] in (2,4) and len(bytes.fromhex(row['bytes']))==row['size']
            pc+=row['size'];assert row['addr'] not in rows;rows[row['addr']]=row
            if row['opcode'].startswith('jalr '):indirect.append({'body':b['start'],'site':row['addr'],'opcode':row['opcode'],'provider_proved':False})
        assert pc==b['end_exclusive']
        intervals.append({'start':b['start'],'end_exclusive':pc,'bytes':b['bytes'],'instructions':b['instructions'],
                          'retained_scope_sha256':b['raw_scope_sha256'],'fresh_decoder_attribution':'parent retained producer; not run by this reviewer'})
        assert not any(b['start']<m['original_va']+m['bytes'] and m['original_va']<pc for m in physical.values())
    assert len(indirect)==9
    frozen_by={x['file']:x for x in frozen['native_snapshot']}
    binding_by={x['file']:x for x in binding['native_snapshot']}
    owner_by={int(x['va'],16):x for x in policy['alias_owners']}
    direct=[];old_definitions={};need_alias={};new_internal=0;edgecounts={17:{0:0,1:0},45:{0:0,1:0}}
    for d in capture['direct_targets']:
        row=rows[d['site']];target,rd,typ=transfer(row)
        assert target==d['target'] and rd in (0,1)
        assert d['kind']==('call' if rd else 'jmp')
        edgecounts[typ][rd]+=1
        if target in bystart:
            new_internal+=1;resolution={'kind':'new-admitted-body','name':f'tsl9_runtime_unported_{target:x}'}
            assert d['covered_by_admitted']==target
        else:
            assert target in physical and d['covered_by_admitted'] is None
            ph=physical[target];s=e.symbol(ph['name'])
            aliases=[a for a in e.symbols if a['index']==s['index'] and a['value']==s['value'] and a['size']==s['size'] and a['type']==2 and a['binding']==1]
            if aliases:
                use=sorted(aliases,key=lambda a:(a['visibility'],a['name']))[0]
                resolution={'kind':'existing-global','name':use['name'],'visibility':use['visibility']}
            else:
                assert target in owner_by and s['binding']==0
                owner=owner_by[target];assert owner['body']==s['name'] and owner['bytes']==s['size']==ph['bytes']
                source=M/'src'/owner['source'];ig=ident(source)
                assert ig['bytes']==owner['source_bytes'] and ig['sha256']==owner['source_sha256']
                assert owner['body'] in source.read_text(encoding='utf-8')
                assert binding_by['src/'+owner['source']]['sha256']==ig['sha256']
                guard_paths.append(source)
                resolution={'kind':'needs-same-body-strong-hidden-alias','name':owner['alias'],'private':s['name']}
                need_alias[target]={**owner,'source_path':source.as_posix(),'input_section':e.sections[s['index']]['name'],
                    'symbol_metadata':s,'frozen_R57_member':'src/'+owner['source'] in frozen_by,
                    'same_R57_whole':('src/'+owner['source'] in frozen_by and frozen_by['src/'+owner['source']]['sha256']==ig['sha256'])}
            old_definitions[target]={'original_va':target,'physical_name':ph['name'],'bytes':ph['bytes'],**resolution}
        direct.append({'site':row['addr'],'body':next(b['start'] for b in callbacks if b['start']<=row['addr']<b['end_exclusive']),
                       'target':target,'width':row['size'],'rd':rd,'relocation_type':typ,**resolution})
    assert len(direct)==69 and new_internal==35 and len(old_definitions)==20 and len(need_alias)==7
    assert edgecounts=={17:{0:6,1:62},45:{0:0,1:1}}
    origins=list(pairs_in(platform));ram={a['name']:a for a in memory['aliases']}
    pc_pairs=[];used_ram=set();opaque_name=policy['new_opaque_address']['proposed_symbol']
    for b in callbacks:
        for i,a in enumerate(b['rows'][:-1]):
            if a['size']!=4 or word(a)&127!=23:continue
            low=b['rows'][i+1];pair=decode_pair(a,low);t=pair['target']
            if t in bystart:
                resolution={'kind':'new-code-address','symbol':f'tsl9_runtime_unported_{t:x}','addend':0}
                assert t==0x13160
            elif t==policy['new_opaque_address']['original_va']:
                assert t not in physical and f'tsl9_runtime_unported_{t:x}' not in e.und() and opaque_name not in e.und()
                resolution={'kind':'new-opaque-address-UND','symbol':opaque_name,'addend':0,'payload_or_body_read':False}
            else:
                name=policy['ram_target_symbols'][f'{t:x}'];base=ram[name]['origin'];used_ram.add(name)
                evidence=[o for o in origins if o['symbol']==name and o['base']==base]
                assert evidence and {o['base'] for o in origins if o['symbol']==name}=={base}
                assert name in e.und() and ram[name]['bytes']==0 and ram[name]['type']==0 and ram[name]['section']=='ram'
                resolution={'kind':'existing-RAM-point-plus-addend','symbol':name,'base':base,'addend':t-base,
                    'origin_receipt':(B/'platform-c.json').as_posix(),'origin_evidence':evidence[0],
                    'memory_alias_index':next(i for i,v in enumerate(memory['aliases']) if v['name']==name),
                    'extent_or_struct_proved':False}
            pc_pairs.append({'body':b['start'],'hi_site':a['addr'],'lo_site':low['addr'],**pair,**resolution,
                             'LO_symbol_must_be_own_HI_anchor':True,'LO_addend':0})
    assert len(pc_pairs)==20 and sum(p['lo_type']==24 for p in pc_pairs)==19 and sum(p['lo_type']==25 for p in pc_pairs)==1
    assert len(used_ram)==11
    closed=sorted(f'tsl9_runtime_unported_{start:x}' for start in bystart if f'tsl9_runtime_unported_{start:x}' in e.und())
    assert len(closed)==17
    refs={x['name'] for x in old_definitions.values()}|used_ram|{opaque_name}
    assert len(refs)==32
    # The formula models exact GLOBAL definitions. Alias names may be renamed coherently.
    combined=(e.und()|refs)-set(closed)-{x['alias'] for x in need_alias.values()}-{x['name'] for x in old_definitions.values() if x['kind']=='existing-global'}
    assert len(combined)==202 and combined-e.und()=={opaque_name} and e.und()-combined==set(closed)
    assert len(combined-{x['name'] for x in memory['aliases']})==164
    newly_prefixed={x['source'] for x in need_alias.values() if x['frozen_R57_member'] and x['same_R57_whole']}
    assert newly_prefixed=={'target_can_transmit.c','target_mode_setup.c'}
    assert binding['unchanged_frozen_native_sources']-len(newly_prefixed)==43
    assert binding['preserved_frozen_native_sources']==53 and binding['appended_alias_sources']+len(newly_prefixed)==8
    assert binding['appended_executable_sources']==2 and len(binding['native_snapshot'])==89
    retired=M/'src/target_dispatch.c';assert ident(retired)['sha256']==frozen_by['src/target_dispatch.c']['sha256']
    assert any(Path(x['object']).name.startswith('target_dispatch_layout-') for x in platform['components'])
    assert not any(Path(x['object']).name.startswith('target_dispatch-') for x in platform['components'])
    # Guard actual live identity only. This does not audit product contents or claim R73 delivery.
    live=ident(D/'export-manifest.json');manifest=read(D/'export-manifest.json')
    assert live['sha256']==policy['baseline_product_manifest_sha256']
    assert len(manifest['files'])==403 and manifest['source_model_inputs']==264
    guard_paths.append(D/'export-manifest.json')
    guards=[ident(p) for p in sorted(set(guard_paths),key=lambda p:p.as_posix())]
    expected={**ex,'module_RAM_names':sorted(used_ram),'module_UND_names':sorted(refs),
        'platform_new_UND_names':[opaque_name],'platform_closed_UND_names':closed,
        'public_exports_if_only_old_17_names_global':72+17,'public_exports_if_all_30_names_global':72+30,
        'source_member_counts_if_one_C_H_PS_added':{'native':92,'host':101},
        'actual_R73_implementation_or_compilation_verified':False}
    evidence={'schema':'R73-independent-retained-metadata-integration','phase':'R72 live; R73 code capture only; pre-native-implementation review',
        'source_of_fresh_decode':'Parent retained callback-direct-closure-code.json, not a fresh producer run by this reviewer',
        'baseline_live_manifest':live,'ELF_metadata_guard':e.guard(platform['object_sha256']),
        'input_guards':guards,'bodies':intervals,'direct_edges':direct,'indirect_sites':indirect,
        'existing_direct_targets':[old_definitions[t] for t in sorted(old_definitions)],
        'required_aliases':[need_alias[t] for t in sorted(need_alias)],'pc_pairs':pc_pairs,'conditional_expected':expected,
        'unknowns':['ROM pointer values, calling contracts and memory effects','9E8E referenced address role and contents',
                    'Original callback flag/event meaning beyond instructions','Physical MCU/PCB and ROM revision',
                    'Stack extent, IRQ delivery, BLE/OTA/Flash completion','C object extents and semantic struct types'],
        'carrier_opened':False,'canonical_opened':False,'ELF_payload_read':False,'target_compiled':False,'target_executed':False,
        'emulation':False,'network':False,'hardware':False,'native_bin':False}
    return evidence,negative_checks(e,need_alias,pc_pairs,closed,refs,combined)

def negative_checks(e,aliases,pc_pairs,closed,refs,combined):
    cases=[]
    def reject(name,fn):
        try:fn()
        except AssertionError:cases.append({'name':name,'incorrect_metadata_rejected':True})
        else:raise AssertionError('countercase accepted: '+name)
    body=e.symbol(next(iter(aliases.values()))['body'])
    good={**body,'binding':1,'visibility':2,'type':2};alias_rule(body,good)
    reject('alias default visibility is insufficient',lambda:alias_rule(body,{**good,'visibility':0}))
    reject('LOCAL alias cannot close external name',lambda:alias_rule(body,{**good,'binding':0}))
    reject('alias size mismatch duplicates or truncates body',lambda:alias_rule(body,{**good,'size':body['size']+2}))
    def owner(n):assert n=='target_dispatch_layout.c'
    reject('retired target_dispatch.c is not compiled owner',lambda:owner('target_dispatch.c'))
    store=next(p for p in pc_pairs if p['hi_site']==0xb574)
    def store_type(t):assert t==store['lo_type']==25
    reject('SB low relocation must be S form',lambda:store_type(24))
    def numeric(p):assert p['base']+p['addend']==p['target']
    pair=next(p for p in pc_pairs if p['target']==0x2000c792)
    numeric(pair);reject('config_records +0 cannot replace LHU +2',lambda:numeric({**pair,'addend':0}))
    # Direct formula: omitting one required GLOBAL leaves at least one original UND.
    reject('static-only new body does not close its old UND',lambda:assert_equal(len(combined|{closed[0]}),202))
    reject('omitting opaque9E8E is false dependency closure',lambda:assert_equal(len(combined)-1,202))
    reject('one fewer PCpair silently loses two relocations',lambda:assert_equal(69+2*(len(pc_pairs)-1),109))
    return {'schema':'R73-independent-host-metadata-validation','passed':True,'positive_contract_checks':'all collect assertions',
            'countercases':cases,'countercase_count':len(cases),'target_or_original_executed':False,
            'compiled':False,'emulation':False,'network':False,'hardware':False}

def assert_equal(a,b):assert a==b

def main():
    evidence,validation=collect()
    if '--seal' in sys.argv:
        assert not (HERE/'final-audit.json').exists(),'sealed package must not be modified'
        save('mapping-evidence.json',evidence);save('validation.json',validation)
        names=['README.md','audit.py','integration-contract.json','mapping-evidence.json','validation.json']
        members=[{'file':n,**{k:v for k,v in ident(HERE/n).items() if k!='path'}} for n in names]
        final={'schema':'R73-independent-integration-seal','passed':True,'phase':evidence['phase'],
               'non_build_files_including_this_seal':6,'members':members,'input_guards':evidence['input_guards'],
               'ELF_metadata_guard':evidence['ELF_metadata_guard'],'countercases':validation['countercase_count'],
               'original_or_native_executed':False,'network':False,'hardware':False,'native_bin':False,
               'seal_self_hash':'reported externally after readback; not self-referential'}
        save('final-audit.json',final)
        assert len(list(HERE.iterdir()))==6
        for m in members:assert {k:v for k,v in ident(HERE/m['file']).items() if k!='path'}=={k:m[k] for k in ('bytes','sha256')}
        print(json.dumps({'sealed':True,'final_audit':ident(HERE/'final-audit.json'),'files':6,'countercases':validation['countercase_count']}))
    else:
        print(json.dumps({'passed':True,'bodies':len(evidence['bodies']),'direct_edges':len(evidence['direct_edges']),
                          'pc_pairs':len(evidence['pc_pairs']),'aliases':len(evidence['required_aliases']),
                          'unit_UND':len(evidence['conditional_expected']['module_UND_names']),
                          'platform_UND':evidence['conditional_expected']['platform_undefined'],
                          'countercases':validation['countercase_count']}))

if __name__=='__main__':main()
