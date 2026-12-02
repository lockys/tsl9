"""R75 pre-implementation migration metadata; never compiles or reads carrier."""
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
B=D/'analysis/round74'
E=M.parent.parent/'evidence'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
    assert p.suffix.lower() not in {'.bin','.o','.elf'}
    b=p.read_bytes();return {'path':p.as_posix(),'bytes':len(b),'sha256':sha(b)}
def helper(name,p):
    final=read(p.parent/'final-audit.json');item=next(a for a in final['members'] if a.get('file',a.get('path'))==p.name)
    assert ident(p)['sha256']==item['sha256']
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def write(name,v):
    assert name in {'migration-evidence.json','validation.json','final-audit.json'}
    (HERE/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def collect():
    policy=read(HERE/'migration-policy.json')
    hp=W/'seventieth-round/independent-memory-implementation-review/audit.py'
    dp=W/'seventy-third-round/independent-integration-contract/audit.py'
    elf=helper('retained_ELF_tables',hp);dec=helper('retained_RV_field_decoder',dp)
    capture=read(R/'code-final-capture.json');tables=read(R/'validated-final-jump-tables.json')
    p=read(B/'destination-image-platform-native-c.json');e=elf.ELF(p['object'])
    plan=read(M/'layout/known-runtime-layout.json');memory=read(M/'layout/runtime-memory.json')
    binding=read(E/'round74-memory-native-binding.json');frozen=read(E/'round57-memory-witness.json')
    guards=[HERE/'migration-policy.json',R/'code-final-capture.json',R/'validated-final-jump-tables.json',R/'SCOPE.md',R/'code-complete-capture.json',
        R/'final-jump-table-scope.json',D/'export-manifest.json',B/'destination-image-platform-native-c.json',B/'destination-runtime-memory-layout-c.json',
        E/'round74-memory-native-binding.json',E/'round57-memory-witness.json',hp,hp.parent/'final-audit.json',dp,dp.parent/'final-audit.json']
    assert ident(D/'export-manifest.json')['sha256']==policy['baseline_manifest_sha256']
    assert capture['passed'] and capture['proven_candidates_valid'] and not any(capture[k] for k in ['quarantined','stop_conditions','pending_entries'])
    assert capture['scope_sha256']==tables['scope_sha256']==ident(R/'SCOPE.md')['sha256']
    assert capture['switch_scope_sha256']==ident(R/'validated-final-jump-tables.json')['sha256']
    assert capture['prior_partial_capture_sha256']==ident(R/'code-complete-capture.json')['sha256']
    assert capture['baseline_platform_sha256']==p['object_sha256']
    assert capture['baseline_layout_sha256']==ident(M/'layout/known-runtime-layout.json')['sha256']
    assert len(e.functions())==433 and len(e.und())==175 and len(e.relocs)==2222 and len(p['exports'])==168
    assert len(p['components'])==36 and len(memory['aliases'])==38 and memory['remaining_undefined']==137
    assert len(plan['groups'])==385 and plan['code_entries']==382 and plan['readonly_bytes']==1441
    physical={a['original_va']:a for g in plan['groups'] if g['kind']=='code' for a in g['members']}
    callbacks=capture['callbacks'];starts={b['start']:b for b in callbacks};rows={};ranges=[]
    assert len(starts)==199 and sum(b['bytes'] for b in callbacks)==24500 and sum(b['instructions'] for b in callbacks)==8011
    for b in callbacks:
        pos=b['start']
        for a in b['rows']:
            assert a['addr']==pos and len(bytes.fromhex(a['bytes']))==a['size'] and a['addr'] not in rows
            rows[a['addr']]=a;pos+=a['size']
        assert pos==b['end_exclusive'] and pos-b['start']==b['bytes'] and len(b['rows'])==b['instructions']
        assert not any(b['start']<a['original_va']+a['bytes'] and a['original_va']<pos for a in physical.values())
        ranges.append({k:b[k] for k in ['start','end_exclusive','bytes','instructions','raw_scope_sha256']})
    names={t:capture['reference_entry_names'].get(str(t),f'tsl9_runtime_unported_{t:x}') for t in starts}
    assert len(capture['reference_entry_names'])==5 and 0x199fc not in starts
    snapshot={a['file']:a for a in binding['native_snapshot']};assert len(snapshot)==100
    for name,record in snapshot.items():
        path=M/name;now=ident(path);assert now['sha256']==record['sha256'] and now['bytes']==record['bytes'];guards.append(path)
    assert len(read(B/'destination-runtime-memory-layout-c.json')['source_sha256'])==109
    frozen_by={a['file']:a for a in frozen['native_snapshot'] if a['file'].startswith('src/')}
    assert len(frozen_by)==53
    # Actual old component ownership, not guessed filename convention from a name.
    owners={}
    need=set(policy['alias_entries'])
    for part in p['components']:
        obj=elf.ELF(part['object']);hits=[t for t in need if physical[t]['name'] in obj.functions()]
        if not hits:continue
        stem=re.sub(r'-[0-9a-f]{32}\.o$','',Path(part['object']).name);source=M/'src'/(stem+'.c')
        for t in hits:owners[t]={'source':source.as_posix(),'source_identity':ident(source)}
    assert set(owners)==need
    new_aliases={};existing={};edges=[];counts={(4,1,17):0,(4,0,17):0,(2,1,45):0,(2,0,45):0}
    def old_code_target(t):
        assert t in physical,'old body-interior or uncovered target requires separate treatment'
        a=physical[t];s=e.symbol(a['name'])
        exported=[z for z in e.symbols if z['index']==s['index'] and z['value']==s['value'] and z['size']==s['size'] and z['binding']==1 and z['type']==2]
        if exported:
            use=sorted(exported,key=lambda z:(z['visibility'],z['name']))[0]
            existing[t]={'original_va':t,'body':s['name'],'bytes':s['size'],'symbol':use['name'],'visibility':use['visibility']}
            return use['name']
        assert t in need and s['binding']==0
        alias=s['name'].replace('tsl9_','tsl9_internal_',1)
        rel='src/'+Path(owners[t]['source']).name
        source_identity=owners[t]['source_identity']
        new_aliases[t]={'original_va':t,'body':s['name'],'bytes':s['size'],'proposed_alias':alias,**owners[t],
                        'frozen_member':rel in frozen_by,'whole_frozen':rel in frozen_by and frozen_by[rel]['sha256']==source_identity['sha256']}
        return alias
    for d in capture['direct_targets']:
        row=rows[d['site']];t,rd,typ=dec.transfer(row);assert t==d['target']
        counts[(row['size'],rd,typ)]+=1
        name=names[t] if t in starts else old_code_target(t)
        edges.append({'site':row['addr'],'target':t,'symbol':name,'width':row['size'],'rd':rd,'relocation_type':typ})
    assert len(edges)==573 and counts=={(4,1,17):406,(4,0,17):123,(2,1,45):32,(2,0,45):12}
    assert set(new_aliases)==need
    table_by={a['table_base']:a for a in tables['tables']}
    assert len(table_by)==10 and tables['total_bytes']==1036 and tables['total_entries']==259
    table_records=[]
    for t,table in sorted(table_by.items()):
        assert table['bytes']==table['entries']*4 and table['end_exclusive']==t+table['bytes'] and len(table['case_targets'])==table['entries']
        cases=[]
        for case in table['case_targets']:
            target=case['target'];cover=[b for b in callbacks if b['start']<=target<b['end_exclusive']]
            assert len(cover)==1
            cases.append({'ordinal':case['ordinal'],'code_entry':cover[0]['start'],'code_offset':target-cover[0]['start'],'target':target})
        assert not any(t<g['original_va']+g['bytes'] and g['original_va']<table['end_exclusive'] for g in plan['groups'])
        table_records.append({'base':t,'bytes':table['bytes'],'entries':table['entries'],'end_exclusive':table['end_exclusive'],
            'source_capture_hash_claim':table['raw_sha256'],'input_section':f'.rodata.tsl9_dependency_switch_{t:x}',
            'output_section':f'.tsl9_ro_{t:08x}','alignment':4,'object_binding':'LOCAL','cases':cases,'relocations':table['entries']*2})
    ram={a['name']:a for a in memory['aliases'] if a['type']==0 and not a['bytes'] and a['section']=='ram'}
    origins=list(dec.pairs_in(p));pairs=[];used_ram=set();opaque={};old_pc_count=0
    for b in callbacks:
        for i,a in enumerate(b['rows'][:-1]):
            if a['size']!=4 or dec.word(a)&127!=23:continue
            low=b['rows'][i+1];pair=dec.decode_pair(a,low);t=pair['target']
            new_cover=[z for z in callbacks if z['start']<=t<z['end_exclusive']]
            old_cover=[z for z in physical.values() if z['original_va']<=t<z['original_va']+z['bytes']]
            if new_cover:
                assert len(new_cover)==1 and new_cover[0]['start']==t
                ref={'kind':'new-code','symbol':names[t],'addend':0}
            elif old_cover:
                assert len(old_cover)==1 and old_cover[0]['original_va']==t
                before=len(new_aliases);name=old_code_target(t);assert len(new_aliases)==before,'unexpected PC-only LOCAL alias'
                ref={'kind':'old-code','symbol':name,'addend':0};old_pc_count+=1
            elif t in table_by:
                ref={'kind':'new-switch','symbol':f'tsl9_dependency_switch_{t:x}','addend':0}
            elif 0x20004000<=t<0x2000c950:
                exact=[o for o in origins if o['original_target']==t and o['symbol'] in ram and o['base']==ram[o['symbol']]['origin']]
                if exact:name=sorted(exact,key=lambda o:(abs(o['addend']),o['symbol']))[0]['symbol']
                else:name=max((name for name in ram if ram[name]['origin']<=t),key=lambda n:ram[n]['origin'])
                point=ram[name];proof=[o for o in origins if o['symbol']==name and o['base']==point['origin']]
                assert proof and name in e.und();used_ram.add(name)
                ref={'kind':'existing-RAM-point','symbol':name,'base':point['origin'],'addend':t-point['origin'],'origin_evidence':proof[0],'extent_proved':False}
            else:
                assert not any(o['original_target']==t and o['symbol'] in e.und() and not o['addend'] for o in origins)
                opaque[t]=f'tsl9_opaque_reference_{t:x}'
                ref={'kind':'new-opaque-address','symbol':opaque[t],'addend':0,'contents_or_callback_type_proved':False}
            pairs.append({'body':b['start'],'hi_site':a['addr'],'lo_site':low['addr'],**pair,**ref})
    assert len(pairs)==510 and sum(a['lo_type']==24 for a in pairs)==332 and sum(a['lo_type']==25 for a in pairs)==178
    assert len(opaque)==44
    external_names={a['symbol'] for a in edges if a['target'] not in starts}|{a['symbol'] for a in pairs if a['kind'] in ['existing-RAM-point','old-code','new-opaque-address']}
    closed=set(names.values())&e.und();assert len(closed)==111
    old_globals={a['name'] for a in e.symbols if a['binding']==1 and a['index']}
    alias_names={a['proposed_alias'] for a in new_aliases.values()}
    combined=(e.und()|external_names)-set(names.values())-old_globals-alias_names
    assert len(combined)==108 and e.und()-combined==closed and combined-e.und()==set(opaque.values())
    assert len(combined-{a['name'] for a in memory['aliases']})==70
    new_prefix={Path(a['source']).name for a in new_aliases.values() if a['whole_frozen']}
    assert new_prefix=={'target_dispatch_control.c','target_rf_queue.c'}
    old_ps={a for a in snapshot if a.endswith('.ps1')};extra_ps=set(policy['alias_unit_verifiers'])-old_ps
    assert len(extra_ps)==5
    for n in policy['alias_unit_verifiers']:guards.append(M/n)
    anchors=[]
    for n in ['verify-image-platform-native.ps1','verify-image-layout-relocatable.ps1','verify-image-memory-relocatable.ps1','verify-runtime-memory-layout.ps1']:
        path=M/n;guards.append(path)
        for line_no,line in enumerate(path.read_text().splitlines(),1):
            if any(k in line for k in ['$nativeFiles=@','foreach($nativeUnit','$nativeHidden.Count -ne','$nativeUndefined.Count -ne','$nativeRelocations -ne','Wrong known layout contract','Wrong memory/layout contract','Baseline code-only guard','Function name coverage','Undefined obligations changed','Normalized symbolic relocation changed','Physical body coverage','Undefined obligation laundering','Unauthorized allocated/writable/NOBITS','Incomplete current native binding','Incomplete source-prefix provenance','Incomplete frozen-source preservation','Invalid native source snapshot member','Complete R72 source prefix changed','Complete R67 source prefix changed','Incomplete R73 full-source prefix coverage']):
                anchors.append({'file':path.as_posix(),'line':line_no,'anchor':line[:1000],'full_line_length':len(line)})
    history_tests=history_countercases(binding)
    evidence={'schema':'R75-independent-migration-contract','phase':'R74 delivered; R75 captures only; new implementation not reviewed',
      'input_guards':[ident(q) for q in sorted(set(guards),key=lambda q:q.as_posix())],
      'baseline_ELF_metadata':e.guard(p['object_sha256']),'bodies':ranges,'direct_transfers':edges,'PCpairs':pairs,
      'shared_aliases':[new_aliases[t] for t in sorted(new_aliases)],'switch_tables':table_records,'migration_anchors':anchors,
      'conditional_expected':{**policy['expected'],'new_module_UND_selected_policy':len(external_names),'module_UND_names':sorted(external_names),
        'closed_prior_UND':sorted(closed),'new_opaque_UND':{f'{t:x}':s for t,s in sorted(opaque.items())},'remaining_platform_UND':sorted(combined),
        'used_existing_RAM_points':sorted(used_ram),'extra_guard_PS':sorted(extra_ps)},
      'historical_prefix_countercases':history_tests,
      'target_ready':False,'new_stage_reviewed':False,'compiled':False,'ELF_payload_read':False,'original_carrier_or_data_read':False,
      'target_executed':False,'emulation':False,'network':False,'hardware':False,'native_bin':False}
    return evidence,{'schema':'R75-migration-host-metadata-validation','passed':True,'history_tests':history_tests,
      'count':len(history_tests),'target_ready':False,'compiled':False,'network':False,'hardware':False}

def history_countercases(binding):
    out=[]
    config=next(a for a in binding['appended_native_sources'] if a['file']=='src/target_config_storage.c')
    init=next(a for a in binding['r73_complete_previous_sources'] if a['file']=='src/target_init_check.c')
    for file,transition in [(config['file'],config['current_transition']),(init['file'],init)]:
        raw=(M/file).read_bytes();n=transition['prefix_bytes'];end=n+transition['appended_bytes']
        assert len(raw)==end and sha(raw[n:end])==transition['appended_sha256']
        altered=raw+b'\n/* synthetic metadata-only appended alias marker */\n'
        assert sha(altered[n:])!=transition['appended_sha256']
        assert sha(altered[n:end])==transition['appended_sha256'] and sha(altered[:len(raw)])==sha(raw)
        out.append({'file':file,'historical_container_end':end,'historical_suffix_sha256':transition['appended_sha256'],
          'old_tail_to_latest_end_fails_on_append':True,'bounded_historical_slice_passes':True,'new_complete_previous_prefix_passes':True,
          'actual_file_modified':False})
    return out

def main():
    evidence,validation=collect()
    if '--seal' in sys.argv:
        assert not (HERE/'final-audit.json').exists()
        write('migration-evidence.json',evidence);write('validation.json',validation)
        members=[{'file':n,**{k:v for k,v in ident(HERE/n).items() if k!='path'}} for n in ['README.md','migration-policy.json','audit.py','migration-evidence.json','validation.json']]
        write('final-audit.json',{'schema':'R75-independent-migration-seal','passed':True,'phase':evidence['phase'],'non_build_files_including_seal':6,
          'members':members,'input_guards':evidence['input_guards'],'baseline_ELF_metadata':evidence['baseline_ELF_metadata'],
          'target_ready':False,'new_implementation_verified':False,'original_or_target_executed':False,'network':False,'hardware':False,
          'self_hash':'reported externally after readback'})
        assert len(list(HERE.iterdir()))==6
        for a in members:assert {k:v for k,v in ident(HERE/a['file']).items() if k!='path'}=={k:a[k] for k in ['bytes','sha256']}
        print(json.dumps({'sealed':True,'files':6,'final_audit':ident(HERE/'final-audit.json')}))
    else:
        print(json.dumps({'passed':True,'aliases':len(evidence['shared_aliases']),'tables':len(evidence['switch_tables']),
          'module_UND':evidence['conditional_expected']['new_module_UND_selected_policy'],'platform_UND':len(evidence['conditional_expected']['remaining_platform_UND']),
          'prefix_history_tests':len(validation['history_tests'])}))

if __name__=='__main__':main()
