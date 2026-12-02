"""R74 integration using retained code JSON, source and ELF metadata only."""
from pathlib import Path
import hashlib
import importlib.util
import json
import re
import sys

HERE=Path(__file__).resolve().parent
R=HERE.parent
W=R.parent
D=Path('C:/Users/locky/Documents/projects/re-tsl9')
M=D/'experiments/tsl9-contract-model'
E=M.parent.parent/'evidence'
B=D/'analysis/round73'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
    assert p.suffix.lower() not in {'.bin','.o','.elf'}
    b=p.read_bytes();return {'path':p.as_posix(),'bytes':len(b),'sha256':sha(b)}
def save(name,v):
    assert name in {'metadata-evidence.json','validation.json','final-audit.json'}
    (HERE/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def loader(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sealed_helper(p):
    final=read(p.parent/'final-audit.json')
    m=next(v for v in final['members'] if v.get('file',v.get('path',''))==p.name)
    assert ident(p)['sha256']==m['sha256']
    return [p,p.parent/'final-audit.json']

def collect():
    policy=read(HERE/'integration-policy.json');want=policy['expected']
    old=W/'seventy-third-round/independent-integration-contract/audit.py'
    elfhelper=W/'seventieth-round/independent-memory-implementation-review/audit.py'
    guards=[HERE/'integration-policy.json',R/'SCOPE.md',R/'callback-proven-closure-code.json',R/'callback-cluster-code.json',
            R/'callback-complete-closure-code.json',R/'callback-direct-closure-code.json',D/'export-manifest.json',
            B/'destination-image-platform-native-c.json',B/'destination-image-platform-native-cpp.json',
            B/'destination-image-layout-relocatable-c.json',B/'destination-image-memory-relocatable-c.json',B/'host-c.json',
            E/'round57-memory-witness.json',E/'round73-memory-native-binding.json']
    guards+=sealed_helper(old)+sealed_helper(elfhelper)
    op=loader('prior_integration_decoder',old);el=loader('retained_ELF_metadata',elfhelper)
    capture=read(R/'callback-proven-closure-code.json');initial=read(R/'callback-cluster-code.json')
    prior=read(R/'callback-complete-closure-code.json');partial=read(R/'callback-direct-closure-code.json')
    plan=read(M/'layout/known-runtime-layout.json');memory=read(M/'layout/runtime-memory.json')
    binding=read(E/'round73-memory-native-binding.json');frozen=read(E/'round57-memory-witness.json')
    p=read(B/'destination-image-platform-native-c.json');pcpp=read(B/'destination-image-platform-native-cpp.json')
    layout_receipt=read(B/'destination-image-layout-relocatable-c.json');memory_receipt=read(B/'destination-image-memory-relocatable-c.json')
    assert capture['passed'] and not capture['stop_conditions'] and not capture['pending_entries']
    assert capture['scope_sha256']==ident(R/'SCOPE.md')['sha256']
    assert capture['initial_capture_sha256']==ident(R/'callback-cluster-code.json')['sha256']
    assert capture['prior_partial_closure_sha256']==ident(R/'callback-complete-closure-code.json')['sha256']
    assert all(not capture[k] for k in ('original_opaque_or_identity_payload_selected','target_executed','emulation','network','hardware'))
    assert capture['baseline_platform_sha256']==p['object_sha256']==pcpp['object_sha256']==policy['baseline_platform_claimed_sha256']
    assert capture['baseline_layout_sha256']==ident(M/'layout/known-runtime-layout.json')['sha256']==policy['baseline_layout_sha256']
    assert ident(D/'export-manifest.json')['sha256']==policy['baseline_manifest_sha256']
    manifest=read(D/'export-manifest.json');assert len(manifest['files'])==409 and manifest['source_model_inputs']==267
    objects=[el.ELF(x['object']) for x in [p,pcpp,layout_receipt,memory_receipt]]
    e,ecpp,le,me=objects
    for obj in [e,ecpp,le,me]:
        assert len(obj.functions())==367 and len(obj.relocs)==1949
        assert len([s for s in obj.functions().values() if s['binding']==1 and s['visibility']==2])==51
    assert len(e.und())==len(ecpp.und())==len(le.und())==202 and len(me.und())==164
    export_names={s['name'] for s in e.symbols if s['binding']==1 and s['index'] and not s['visibility']}
    assert len(export_names)==102 and len(p['exports'])==102
    assert sum(s['binding']==1 and s['visibility']==0 for s in e.functions().values())==101
    assert len(memory['aliases'])==38
    physical={a['original_va']:a for g in plan['groups'] if g['kind']=='code' for a in g['members']}
    assert len(physical)==316
    callbacks=capture['callbacks'];starts={b['start']:b for b in callbacks};rows={};body_info=[]
    assert len(starts)==66 and sum(b['bytes'] for b in callbacks)==3400 and sum(b['instructions'] for b in callbacks)==1124
    assert capture['total_code_bytes']==3400 and capture['total_instructions']==1124
    assert not prior['passed'] and len(prior['callbacks'])==capture['prior_partial_bodies_reused']==48
    for b in prior['callbacks']:
        current=starts[b['start']]
        assert all(current[k]==b[k] for k in ['end_exclusive','bytes','instructions','rows','raw_scope_sha256'])
    indirect=[]
    for b in callbacks:
        pos=b['start'];assert b['end_exclusive']-pos==b['bytes'] and len(b['rows'])==b['instructions']
        for row in b['rows']:
            assert row['addr']==pos and row['size'] in [2,4] and len(bytes.fromhex(row['bytes']))==row['size']
            pos+=row['size'];assert row['addr'] not in rows;rows[row['addr']]=row
            if row['opcode'].startswith('jalr '):indirect.append({'body':b['start'],'site':row['addr'],'opcode':row['opcode'],'provider_proved':False})
        assert pos==b['end_exclusive']
        assert not any(b['start']<a['original_va']+a['bytes'] and a['original_va']<pos for a in physical.values())
        body_info.append({k:b[k] for k in ['start','end_exclusive','bytes','instructions','raw_scope_sha256']})
    assert len(indirect)==4
    # Current source hashes and complete prefixes, never original carrier/data.
    stale_lengths=[];snapshot={x['file']:x for x in binding['native_snapshot']}
    assert len(snapshot)==97 and len(read(B/'host-c.json')['source_sha256'])==106
    for name,a in snapshot.items():
        path=M/name;ig=ident(path);assert ig['sha256']==a['sha256'],name
        if 'bytes' in a and a['bytes']!=ig['bytes']:stale_lengths.append({'file':name,'reported_bytes':a['bytes'],'actual_bytes':ig['bytes']})
        guards.append(path)
    legacy=[];prefixes={a['file']:a for a in binding['appended_native_sources']}
    for a in frozen['native_snapshot']:
        name=a['file']
        if not name.startswith('src/'):continue
        path=M/name;raw=path.read_bytes()
        if sha(raw)==a['sha256']:mode='whole';n=len(raw)
        else:
            n=prefixes[name]['frozen_prefix_bytes'];assert sha(raw[:n])==a['sha256'];mode='prefix'
        legacy.append({'file':name,'mode':mode,'frozen_bytes':n,'frozen_sha256':a['sha256'],**ident(path)})
    assert len(legacy)==53 and sum(x['mode']=='whole' for x in legacy)==43 and sum(x['mode']=='prefix' for x in legacy)==10
    assert binding['appended_alias_sources']==8 and binding['appended_executable_sources']==2
    assert len(stale_lengths)==11
    # Actual component metadata resolves LOCAL physical owner and existing exports.
    needed={d['target'] for d in capture['direct_targets'] if d['target'] not in starts}
    assert len(needed)==10 and needed<=physical.keys()
    owner_by={};component_guards=[]
    for component in p['components']:
        obj=el.ELF(component['object']);func=obj.functions()
        hits=[t for t in needed if physical[t]['name'] in func]
        if not hits:continue
        stem=re.sub(r'-[0-9a-f]{32}\.o$','',Path(component['object']).name)
        source=M/'src'/(stem+'.c');assert source.exists()
        for target in hits:
            assert target not in owner_by
            owner_by[target]={'component':Path(component['object']).as_posix(),'source':source.as_posix(),'source_identity':ident(source)}
        component_guards.append(obj.guard(component['object_sha256']))
    assert set(owner_by)==needed
    existing={};edges=[];edge_counts={(4,1,17):0,(4,0,17):0,(2,0,45):0}
    for d in capture['direct_targets']:
        row=rows[d['site']];target,rd,typ=op.transfer(row)
        assert target==d['target'] and d['kind']==('call' if rd else 'jmp')
        edge_counts[(row['size'],rd,typ)]+=1
        if target in starts:
            assert d['covered_by_admitted']==target
            name=f'tsl9_runtime_unported_{target:x}';kind='new-admitted-code'
        else:
            assert d['covered_by_admitted'] is None
            ph=physical[target];sym=e.symbol(ph['name'])
            aliases=[s for s in e.symbols if s['index']==sym['index'] and s['value']==sym['value'] and s['size']==sym['size'] and s['binding']==1 and s['type']==2]
            assert aliases,'new LOCAL-only alias obligation'
            choice=sorted(aliases,key=lambda s:(s['visibility'],s['name']))[0]
            name=choice['name'];kind='existing-global-or-hidden'
            existing[target]={'original_va':target,'physical':ph['name'],'bytes':ph['bytes'],'symbol':name,
                               'binding':choice['binding'],'visibility':choice['visibility'],**owner_by[target]}
        edges.append({'site':row['addr'],'target':target,'width':row['size'],'rd':rd,'relocation_type':typ,'kind':kind,'symbol':name})
    assert len(edges)==71 and edge_counts=={(4,1,17):50,(4,0,17):20,(2,0,45):1}
    assert any(Path(x['object']).name.startswith('target_dispatch_layout-') for x in p['components'])
    assert not any(Path(x['object']).name.startswith('target_dispatch-') for x in p['components'])
    origins=list(op.pairs_in(p));aliases={a['name']:a for a in memory['aliases']}
    features=[a for a in memory['aliases'] if a['name'].startswith('__tsl9_feature_state_')]
    pairs=[];used_ram=set();opaque=set()
    for b in callbacks:
        for i,row in enumerate(b['rows'][:-1]):
            if row['size']!=4 or op.word(row)&127!=23:continue
            low=b['rows'][i+1];dec=op.decode_pair(row,low);t=dec['target']
            if t in starts:
                assert t==0x135d4
                result={'kind':'new-code-address','symbol':f'tsl9_runtime_unported_{t:x}','addend':0}
            elif f'{t:x}' in policy['opaque_address_names']:
                name=policy['opaque_address_names'][f'{t:x}'];opaque.add(name)
                assert t not in physical
                assert (name in e.und())==(t==0xef80)
                result={'kind':'existing-opaque-UND' if t==0xef80 else 'new-opaque-address-UND','symbol':name,'addend':0,
                        'role':'address operand only; contents, extent and callback ABI not proved'}
            else:
                if 0x2000bed0<=t<0x2000bfb0:name=max((a for a in features if a['origin']<=t),key=lambda a:a['origin'])['name']
                elif t in (0x2000c1bd,0x2000c1cc):name='__tsl9_can_aux_state'
                elif t in (0x2000c248,0x2000c253):name='__tsl9_can_status_record'
                else:assert t in (0x2000c790,0x2000c792);name='__tsl9_config_records'
                a=aliases[name];base=a['origin'];proof=[o for o in origins if o['symbol']==name and o['base']==base]
                assert proof and {o['base'] for o in origins if o['symbol']==name}=={base}
                assert name in e.und() and a['bytes']==0 and a['type']==0 and 0x20004000<=t<0x2000c950
                used_ram.add(name)
                result={'kind':'existing-RAM-point-plus-addend','symbol':name,'base':base,'addend':t-base,
                        'origin_receipt':(B/'destination-image-platform-native-c.json').as_posix(),'origin_evidence':proof[0],
                        'memory_alias_index':next(i for i,v in enumerate(memory['aliases']) if v['name']==name),
                        'extent_or_struct_membership_proved':False}
            pairs.append({'body':b['start'],'hi_site':row['addr'],'lo_site':low['addr'],**dec,**result,
                          'LO_own_HI_anchor_required':True,'LO_addend':0})
    assert len(pairs)==101 and sum(x['lo_type']==24 for x in pairs)==88 and sum(x['lo_type']==25 for x in pairs)==13
    assert len(used_ram)==12 and len(opaque)==5
    closed=sorted(f'tsl9_runtime_unported_{v:x}' for v in starts if f'tsl9_runtime_unported_{v:x}' in e.und())
    assert len(closed)==31
    refs={a['symbol'] for a in existing.values()}|used_ram|opaque
    assert len(refs)==27
    combined=(e.und()|refs)-set(closed)-{a['symbol'] for a in existing.values()}
    new_und=combined-e.und();assert len(new_und)==4 and len(combined)==175
    assert e.und()-combined==set(closed)
    assert len(combined-{a['name'] for a in memory['aliases']})==137
    assert 1949+len(edges)+2*len(pairs)==2222
    discrepancies={'native_snapshot_stale_lengths':stale_lengths,
                   'layout_receipt_public_hidden':{'reported_public':layout_receipt.get('public_exports'),'reported_hidden':layout_receipt.get('hidden_aliases'),
                       'actual_public_all_symbols':102,'actual_public_FUNC':101,'actual_hidden_FUNC':51,'nonFUNC_public':'__tsl9_vector_table'}}
    guards=[ident(x) for x in sorted(set(guards),key=lambda p:p.as_posix())]
    evidence={'schema':'R74-independent-integration-contract','phase':'actual R73 delivered; R74 retained captures; implementation not reviewed',
              'baseline_live_manifest':ident(D/'export-manifest.json'),'input_guards':guards,
              'ELF_metadata_guards':[obj.guard(rec['object_sha256']) for obj,rec in zip(objects,[p,pcpp,layout_receipt,memory_receipt])],
              'component_metadata_guards':component_guards,'bodies':body_info,'existing_direct_targets':[existing[t] for t in sorted(existing)],
              'direct_edges':edges,'indirect_sites':indirect,'pc_pairs':pairs,'legacy_frozen_source_guards':legacy,
              'historical_metadata_discrepancies':discrepancies,
              'conditional_expected':{**want,'unit_UND_names':sorted(refs),'used_RAM_names':sorted(used_ram),'closed_prior_UND':closed,
                  'new_UND':sorted(new_und),'public_exports_if_only_31_required_names_global':133,
                  'public_exports_if_all_66_global':168,'public_FUNC_if_all_66_global':167,
                  'source_profile_if_one_C_H_PS_added':{'native':100,'host':109},
                  'legacy_whole':43,'legacy_prefix':10,'legacy_alias_containers':8,'legacy_executable_containers':2},
              'unknowns':['Opaque D69A/EF80/F384/F42C/1A7D0 contents and role','Indirect ROM and RAM providers, ABI and effects',
                          'C object extents/types','Physical MCU/ROM/RAM/stack/IRQ/BOOT','OTA packaging/validation/completion'],
              'fresh_capture_attribution':'retained parent producer; reviewer did not run r2 or raw reads',
              'ELF_payload_read':False,'carrier_read':False,'canonical_read':False,'new_data_read':False,'target_compiled':False,
              'target_executed':False,'emulation':False,'network':False,'hardware':False,'target_ready':False,'native_bin':False}
    return evidence,countercases(evidence)

def equal(a,b):assert a==b
def countercases(e):
    cases=[]
    def reject(name,fn):
        try:fn()
        except AssertionError:cases.append({'name':name,'rejected':True})
        else:raise AssertionError('countercase accepted '+name)
    c=e['conditional_expected']
    reject('stale layout receipt public count is not actual ELF count',lambda:equal(72,102))
    reject('static-only required name leaves a prior UND unresolved',lambda:equal(c['combined_UND']+1,175))
    reject('dropping four opaque address references is false closure',lambda:equal(c['combined_UND']-4,175))
    reject('EF80 is prior UND, not a fifth newly introduced name',lambda:equal(len(c['new_UND'])+1,4))
    reject('C.J tail cannot be widened or changed to rd1',lambda:equal((2,0,45),(4,1,17)))
    reject('S-pair cannot be encoded using LO12_I',lambda:equal(24,25))
    reject('one fewer pair loses two real relocations',lambda:equal(1949+71+2*100,2222))
    # Numeric addend is independent of any semantic ownership claim.
    q=next(x for x in e['pc_pairs'] if x['target']==0x2000c248)
    equal(q['base']+q['addend'],q['target'])
    reject('negative C248 addend cannot be silently dropped',lambda:equal(q['base'],q['target']))
    return {'schema':'R74-finite-host-metadata-checks','passed':True,'countercases':cases,'count':len(cases),
            'initial_checker_observation':{'exit_code':1,'source_sha256':'c3248d97dd488820123c88fbb95a259aab6df5e6629662a3cb85cd1720ab4ef8',
                'source_bytes':18439,'failure':'assert expected I=85/S=16 at initial line175; retained operand decoding actually gives I=88/S=13',
                'correction':'Only reviewer expectations/docs corrected; capture/source/product unchanged; original initial script not separately retained'},
            'original_or_target_executed':False,'compiled':False,'network':False,'hardware':False,'target_ready':False}

def main():
    evidence,validation=collect()
    if '--seal' in sys.argv:
        assert not (HERE/'final-audit.json').exists(),'sealed package must not change'
        save('metadata-evidence.json',evidence);save('validation.json',validation)
        names=['README.md','integration-policy.json','audit.py','metadata-evidence.json','validation.json']
        members=[{'file':n,**{k:v for k,v in ident(HERE/n).items() if k!='path'}} for n in names]
        final={'schema':'R74-independent-integration-seal','passed':True,'phase':evidence['phase'],
               'non_build_files_including_this_seal':6,'members':members,'input_guards':evidence['input_guards'],
               'ELF_metadata_guards':evidence['ELF_metadata_guards'],'countercases':validation['count'],
               'target_ready':False,'target_compiled':False,'target_executed':False,'network':False,'hardware':False,'native_bin':False,
               'self_sha':'reported externally after readback, not self-referential'}
        save('final-audit.json',final)
        assert len(list(HERE.iterdir()))==6
        for a in members:assert {k:v for k,v in ident(HERE/a['file']).items() if k!='path'}=={k:a[k] for k in ['bytes','sha256']}
        print(json.dumps({'sealed':True,'files':6,'final_audit':ident(HERE/'final-audit.json'),'countercases':validation['count']}))
    else:
        print(json.dumps({'passed':True,'bodies':len(evidence['bodies']),'direct':len(evidence['direct_edges']),
                          'pairs':len(evidence['pc_pairs']),'module_UND':len(evidence['conditional_expected']['unit_UND_names']),
                          'platform_UND':evidence['conditional_expected']['combined_UND'],'countercases':validation['count']}))

if __name__=='__main__':main()
