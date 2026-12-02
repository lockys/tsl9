"""Actual R75 staged ELF review. No compile, original carrier or opaque payload read."""
from pathlib import Path
from collections import Counter
import hashlib
import importlib.util
import json
import re
import struct
import sys

HERE=Path(__file__).resolve().parent
R=HERE.parent
W=R.parent
M=R/'model-root/experiments/tsl9-contract-model'
D=Path('C:/Users/locky/Documents/projects/re-tsl9')
OLD=D/'experiments/tsl9-contract-model'
B=D/'analysis/round74'
BASE='82a1333084cbc78f0ec5781cb4835d1aa2dfa88717df2a5d5643e8e711ea054d'
SKIP={'.rodata.tsl9_init_image','.tsl9_runtime_initializer'}

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
    assert p.suffix.lower() not in {'.bin','.o','.elf','.exe'}
    b=p.read_bytes();return {'path':p.as_posix(),'bytes':len(b),'sha256':sha(b)}
def loader(name,p):
    seal=read(p.parent/'final-audit.json');g=next(x for x in seal['members'] if x.get('file',x.get('path'))==p.name)
    assert ident(p)['sha256']==g['sha256']
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def output(name,v):
    assert name in ['review-evidence.json','final-audit.json']
    (HERE/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def members(plan):return [m for g in plan['groups'] if g['kind']=='code' for m in g['members']]
def allocated(e):return [s for s in e.sections if s['size'] and s['flags']&2]
def publics(e):return {s['name'] for s in e.symbols if s['index'] and s['binding']==1 and not s['visibility']}

class Payloads:
    def __init__(self):self.cache={}
    def get(self,e,index):
        s=e.sections[index];assert s['name'] not in SKIP and s['type']!=8
        k=(e.path.as_posix(),index)
        if k not in self.cache:self.cache[k]=e.payload(s)
        return self.cache[k]
    def function(self,e,s):return self.get(e,s['index'])[s['value']:s['value']+s['size']]

def platform_bases(e,plan):
    bases={}
    for g in plan['groups']:
        for m in g['members']:
            sec=e.section(m['input_section'])
            if g['kind']=='code':s=e.symbol(m['name']);base=m['original_va']-s['value']
            else:base=m['original_va']
            assert sec['index'] not in bases or bases[sec['index']]==base
            bases[sec['index']]=base
    return bases

def target_value(e,bases,s,addend=0,extern=None):
    if s['index']==0:
        assert extern is not None and s['name'] in extern,('unmapped external',s['name'])
        return extern[s['name']]+addend
    assert s['index']!=0xfff1,'no invented absolute binding'
    return bases[s['index']]+s['value']+addend

def source_and_history(guards):
    binding_path=M.parent.parent/'evidence/round75-memory-native-binding.json'
    oldbinding_path=OLD.parent.parent/'evidence/round74-memory-native-binding.json'
    frozen_path=M.parent.parent/'evidence/round57-memory-witness.json'
    binding=read(binding_path);oldbinding=read(oldbinding_path);frozen=read(frozen_path)
    guards.extend([binding_path,oldbinding_path,frozen_path])
    assert binding['schema']=='R75-current-native-memory-witness-binding' and len(binding['native_snapshot'])==108
    assert (binding['unchanged_frozen_native_sources'],binding['appended_source_containers'],binding['appended_alias_sources'],binding['appended_executable_sources'])==(41,12,10,2)
    before={x['file']:x for x in oldbinding['native_snapshot']};now={x['file']:x for x in binding['native_snapshot']}
    for file,rec in now.items():
        p=M/file;i=ident(p);assert i['sha256']==rec['sha256'] and i['bytes']==rec['bytes'],file;guards.append(p)
    changed=[];unchanged=[]
    for file,rec in before.items():
        if not file.startswith('src/'):continue
        original=OLD/file;current=M/file
        assert ident(original)['sha256']==rec['sha256'];guards.append(original)
        a=original.read_bytes();b=current.read_bytes()
        if a==b:unchanged.append(file)
        else:
            assert b.startswith(a) and len(b)>len(a);changed.append(file)
    expected={'src/target_dispatch_control.c','src/target_init_check.c','src/target_config_storage.c','src/target_settings_load.c','src/target_rf_queue.c','src/target_board_init.c'}
    assert set(changed)==expected and len(unchanged)==74
    frozen_results=[];append={a['file']:a for a in binding['appended_native_sources']}
    for rec in frozen['native_snapshot']:
        file=rec['file']
        if not file.startswith('src/'):continue
        data=(M/file).read_bytes()
        if sha(data)==rec['sha256']:kind='whole';n=len(data)
        else:
            n=append[file]['frozen_prefix_bytes'];assert sha(data[:n])==rec['sha256'];kind='prefix'
        frozen_results.append({'file':file,'kind':kind,'bytes':n,'sha256':rec['sha256']})
    assert len(frozen_results)==53 and sum(a['kind']=='whole' for a in frozen_results)==41
    assert binding['r73_complete_previous_sources']==oldbinding['r73_complete_previous_sources'],'historical records must not be relabeled'
    histories=[]
    for file in ['src/target_config_storage.c','src/target_ble_platform.c']:
        oldrec=next(a for a in oldbinding['appended_native_sources'] if a['file']==file)
        rec=append[file];assert rec['current_transition']==oldrec['current_transition']
        trans=rec['current_transition'];raw=(M/file).read_bytes();n=trans['prefix_bytes'];end=n+trans['appended_bytes']
        assert rec['historical_container_sha256']==oldrec['current_sha256']==sha(raw[:end])
        assert sha(raw[:n])==trans['prefix_sha256'] and sha(raw[n:end])==trans['appended_sha256']
        histories.append({'file':file,'end':end,'sha256':sha(raw[:end]),'bounded_history':True})
    for trans in binding['r73_complete_previous_sources']:
        raw=(M/trans['file']).read_bytes();n=trans['prefix_bytes'];end=n+trans['appended_bytes']
        assert sha(raw[:n])==trans['prefix_sha256'] and sha(raw[n:end])==trans['appended_sha256'] and sha(raw[:end])==trans['current_sha256']
        histories.append({'file':trans['file'],'end':end,'sha256':sha(raw[:end]),'bounded_history':True})
    feature=append['src/target_feature_init.c']['current_transition'];raw=(M/'src/target_feature_init.c').read_bytes()
    assert sha(raw[:feature['prefix_bytes']])==feature['prefix_sha256']
    histories.append({'file':'src/target_feature_init.c','end':feature['prefix_bytes'],'sha256':feature['prefix_sha256'],'bounded_history':True})
    assert len(histories)==9
    latest=[]
    for trans in binding['r75_complete_previous_sources']:
        file=trans['file'];old=(OLD/file).read_bytes();new=(M/file).read_bytes();n=trans['prefix_bytes']
        assert trans['from_round']==74 and n==len(old) and new[:n]==old and sha(old)==trans['prefix_sha256']
        assert len(new)==n+trans['appended_bytes'] and sha(new[n:])==trans['appended_sha256'] and sha(new)==trans['current_sha256']==now[file]['sha256']
        latest.append({'file':file,'prefix_bytes':n,'prefix_sha256':sha(old),'new_sha256':sha(new),'appended_bytes':len(new)-n})
    assert len(latest)==6 and {a['file'] for a in latest}==expected
    script=(M/'verify-runtime-memory-layout.ps1').read_text()
    assert 'function Memory-HistoricalContainer' in script and '$transition.prefix_bytes+$transition.appended_bytes-1' in script
    assert '$memoryCompletePreviousPrefixes -ne 15' in script
    negative=[]
    for file in ['src/target_config_storage.c','src/target_init_check.c']:
        h=next(a for a in histories if a['file']==file);raw=(M/file).read_bytes();end=h['end']
        assert sha(raw[:end])==h['sha256']
        fake=bytearray(raw);fake[0]^=1;assert sha(fake[:end])!=h['sha256']
        later=raw+b'/* synthetic metadata append */';assert sha(later[:end])==h['sha256']
        negative.append({'file':file,'historical_mutation_rejected':True,'later_append_preserves_history_only':True,'actual_source_modified':False})
    return {'native_guards':108,'old_C_H_unchanged':len(unchanged),'old_C_H_appended':changed,'frozen':frozen_results,
            'bounded_histories':histories,'current_R74_prefixes':latest,'history_checks':15,'finite_countercases':negative}

def host_check(guards):return source_and_history(guards)

def collect():
    h=W/'seventieth-round/independent-memory-implementation-review/audit.py'
    d=W/'seventy-third-round/independent-integration-contract/audit.py'
    elf=loader('retained_ELF_helper',h);dec=loader('retained_RV_decoder',d)
    pre_path=R/'independent-integration-contract/migration-evidence.json'
    pre_seal=read(pre_path.parent/'final-audit.json');pre_guard=next(x for x in pre_seal['members'] if x['file']==pre_path.name)
    assert ident(pre_path)['sha256']==pre_guard['sha256']
    guards=[h,h.parent/'final-audit.json',d,d.parent/'final-audit.json',pre_path,pre_path.parent/'final-audit.json',
            D/'export-manifest.json',R/'code-final-capture.json',R/'validated-final-jump-tables.json']
    assert ident(D/'export-manifest.json')['sha256']==BASE
    sources=source_and_history(guards)
    capture=read(R/'code-final-capture.json');tables=read(R/'validated-final-jump-tables.json');pre=read(pre_path)
    plan=read(M/'layout/known-runtime-layout.json');memory=read(M/'layout/runtime-memory.json')
    oldplan=read(OLD/'layout/known-runtime-layout.json');oldmemory=read(OLD/'layout/runtime-memory.json')
    guards.extend([M/'layout/known-runtime-layout.json',M/'layout/known-runtime-layout.ld',M/'layout/runtime-memory.json',M/'layout/runtime-memory.ld',
                   OLD/'layout/known-runtime-layout.json',OLD/'layout/runtime-memory.json'])
    assert (plan['code_entries'],plan['code_function_names'],len(plan['groups']),plan['readonly_bytes'],plan['undefined'],plan['relocations'],plan['public_exports'],plan['hidden_aliases'])==(581,642,594,2477,108,4333,367,61)
    assert memory['aliases']==oldmemory['aliases'] and memory['ram']==oldmemory['ram'] and memory['initializer']==oldmemory['initializer']
    assert len(memory['aliases'])==38 and memory['remaining_undefined']==70 and not memory['stack_top_bound'] and not memory['ready_to_flash']
    recs={}
    for name in ['unit-c','unit-cpp','platform-c','platform-cpp','layout-c','layout-cpp','memory-c','memory-cpp','host-c','host-cpp']:
        path=R/(name+'.json');assert path.exists(),('receipt not ready',name)
        recs[name]=read(path);guards.append(path);assert recs[name]['passed'],name
        for key in ['original_executed','reconstructed_target_executed','emulation','hardware','network','native_bin']:
            assert not recs[name].get(key,False),(name,key)
    raw_carrier_claims=[]
    for name,rec in recs.items():
        for path,digest in rec.get('source_sha256',{}).items():
            p=Path(path)
            if p.suffix.lower()=='.bin':
                assert digest in ['32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc','650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb']
                raw_carrier_claims.append({'producer':name,'path':p.as_posix(),'claimed_sha256':digest,'opened_by_reviewer':False});continue
            assert ident(p)['sha256']==digest,(name,p);guards.append(p)
    for language in ['c','cpp']:
        host=recs['host-'+language]
        assert host['exit_code']==0 and host['result']['passed'] and host['result']['checks']==2540 and host['result']['failures']==0
        assert host['native_source_guards_checked']==108 and len(host['source_sha256'])==117 and host['complete_previous_container_prefixes_checked']==15
        assert (host['preserved_frozen_native_source_guards'],host['unchanged_frozen_native_source_guards'],host['appended_frozen_source_guards'])==(53,41,12)
    per_language=[];payloads=Payloads();object_guards=[]
    for lang in ['c','cpp']:
        old_path=B/('destination-image-platform-native-'+lang+'.json');oldrec=read(old_path);guards.append(old_path)
        old=elf.ELF(oldrec['object']);unit=elf.ELF(recs['unit-'+lang]['object']);platform=elf.ELF(recs['platform-'+lang]['object'])
        layout=elf.ELF(recs['layout-'+lang]['object']);mem=elf.ELF(recs['memory-'+lang]['object'])
        oldbases=platform_bases(old,oldplan);bases=platform_bases(platform,plan)
        assert len(platform.functions())==642 and len(platform.und())==108 and len(platform.relocs)==4333 and len(publics(platform))==367
        assert len(allocated(platform))==597 and not any(s['flags']&1 for s in allocated(platform))
        assert sum(s['size'] for s in allocated(platform) if s['flags']==2)==2477
        newfuncs=unit.functions();names={b['start']:capture['reference_entry_names'].get(str(b['start']),f'tsl9_runtime_unported_{b["start"]:x}') for b in capture['callbacks']}
        assert set(newfuncs)==set(names.values()) and len(newfuncs)==199 and len(unit.und())==124 and len(unit.relocs)==2111
        assert len(publics(unit))==199 and len(allocated(unit))==209 and sum(s['size'] for s in allocated(unit) if s['flags']==6)==24500
        assert not any(s['flags']&1 for s in allocated(unit))
        ubases={};orig_names={}
        for start,name in names.items():
            s=unit.symbol(name);b=next(b for b in capture['callbacks'] if b['start']==start)
            assert s['binding']==1 and s['type']==2 and s['size']==b['bytes'] and s['value']==0
            assert unit.sections[s['index']]['size']==b['bytes'] and unit.sections[s['index']]['flags']==6
            ubases[s['index']]=start;orig_names[name]=start
            planned=[a for a in members(plan) if a['name']==name]
            assert len(planned)==1 and planned[0]['original_va']==start and planned[0]['bytes']==b['bytes']
        table_by={t['table_base']:t for t in tables['tables']};table_proofs={t['original_va']:t for t in recs['unit-'+lang]['switch_tables']}
        assert len(table_proofs)==10
        for start,t in table_by.items():
            proof=table_proofs[start];s=unit.symbol(proof['name']);sec=unit.sections[s['index']]
            assert s['type']==1 and s['binding']==0 and s['value']==0 and s['size']==t['bytes']
            assert sec['flags']==2 and sec['alignment']==4 and sec['size']==t['bytes']
            ubases[s['index']]=start;orig_names[s['name']]=start
        assert sum(s['size'] for s in allocated(unit) if s['flags']==2)==1036
        global_origins={s['name']:bases[s['index']]+s['value'] for s in platform.symbols if s['index'] in bases and s['binding']==1}
        ram={a['name']:a['origin'] for a in oldmemory['aliases']}
        ram_notypes={a['name']:a['origin'] for a in oldmemory['aliases'] if a['type']==0 and not a['bytes'] and a['section']=='ram'}
        opaque={};used_ram=set();expected_reloc={};expected_transfer={}
        for edge in capture['direct_targets']:
            row=next(r for b in capture['callbacks'] for r in b['rows'] if r['addr']==edge['site'])
            t,rd,typ=dec.transfer(row);assert t==edge['target']
            expected_reloc[row['addr']]=typ;expected_transfer[row['addr']]=t
        expected_pairs={}
        for b in capture['callbacks']:
            for i,row in enumerate(b['rows'][:-1]):
                if row['size']!=4 or dec.word(row)&127!=23:continue
                low=b['rows'][i+1];pair=dec.decode_pair(row,low)
                expected_reloc[row['addr']]=23;expected_reloc[low['addr']]=pair['lo_type'];expected_pairs[row['addr']]=(low['addr'],pair)
        assert len(expected_reloc)==1593 and len(expected_pairs)==510
        actual_code={ubases[r['section']]+r['offset']:r for r in unit.relocs if unit.sections[r['section']]['flags']==6}
        assert len(actual_code)==1593 and {pc:r['type'] for pc,r in actual_code.items()}==expected_reloc
        for pc,target in expected_transfer.items():
            r=actual_code[pc];assert target_value(unit,ubases,r['symbol'],r['addend'],global_origins)==target
        for pc,(lo_pc,proof) in expected_pairs.items():
            hi=actual_code[pc];lo=actual_code[lo_pc];s=hi['symbol'];target=proof['target']
            if s['index']==0:
                if s['name'] in ram:
                    assert ram[s['name']]+hi['addend']==target;used_ram.add(s['name'])
                    assert s['name'] in ram_notypes and abs(ram_notypes[s['name']]-target)==min(abs(v-target) for v in ram_notypes.values()),'actual nearest absolute-point policy'
                elif s['name'] in global_origins:assert global_origins[s['name']]+hi['addend']==target
                else:
                    assert hi['addend']==0 and s['type']==0 and not s['size'] and s['binding']==1
                    assert s['name'] not in opaque or opaque[s['name']]==target;opaque[s['name']]=target
            else:assert target_value(unit,ubases,s,hi['addend'])==target
            assert lo['symbol']['index']==hi['section'] and lo['symbol']['value']==hi['offset'] and lo['addend']==0
        assert len(opaque)==44 and len(set(opaque.values()))==44
        proof_functions=[]
        masks={17:0x00000fff,23:0x00000fff,24:0x000fffff,25:0x01fff07f,45:0xe003}
        for b in capture['callbacks']:
            sym=unit.symbol(names[b['start']]);original=bytearray.fromhex(''.join(r['bytes'] for r in b['rows']));compiled=bytearray(payloads.function(unit,sym))
            for pc,r in actual_code.items():
                if not b['start']<=pc<b['end_exclusive']:continue
                width=2 if r['type']==45 else 4;off=pc-b['start'];mask=masks[r['type']]
                for buf in [original,compiled]:buf[off:off+width]=(int.from_bytes(buf[off:off+width],'little')&mask).to_bytes(width,'little')
            assert original==compiled,hex(b['start'])
            proof_functions.append({'entry':b['start'],'name':sym['name'],'bytes':b['bytes'],'normalized_sha256':sha(compiled)})
        table_cases=0
        for start,t in table_by.items():
            sym=unit.symbol(table_proofs[start]['name']);raw=payloads.get(unit,sym['index'])
            for case in t['case_targets']:
                off=case['ordinal']*4;rr=[r for r in unit.relocs if r['section']==sym['index'] and r['offset']==off]
                assert len(rr)==2 and {r['type'] for r in rr}=={35,39}
                add=next(r for r in rr if r['type']==35);sub=next(r for r in rr if r['type']==39)
                assert target_value(unit,ubases,add['symbol'],add['addend'])==case['target']
                assert target_value(unit,ubases,sub['symbol'],sub['addend'])==start
                assert struct.unpack_from('<I',raw,off)[0]==0
                table_cases+=1
        assert table_cases==259
        # Exact old code/function metadata and known RO preservation.
        old_functions=old.functions();new_functions=platform.functions()
        assert set(old_functions)<=new_functions.keys() and len(old_functions)==433
        for name,s in old_functions.items():
            t=new_functions[name]
            assert all(s[k]==t[k] for k in ['size','type','binding','visibility'])
            assert oldbases[s['index']]+s['value']==bases[t['index']]+t['value']
            assert payloads.function(old,s)==payloads.function(platform,t),name
        preserved_ro=[]
        for g in oldplan['groups']:
            if g['kind']!='readonly':continue
            for m in g['members']:
                before=old.section(m['input_section']);after=platform.section(m['input_section'])
                assert payloads.get(old,before['index'])==payloads.get(platform,after['index'])
                preserved_ro.append({'section':m['input_section'],'bytes':m['bytes']})
        assert sum(a['bytes'] for a in preserved_ro)==1441
        alias_proofs=[]
        old_hidden={s['name'] for s in old.symbols if s['index'] and s['binding']==1 and s['visibility']==2}
        new_hidden={s['name'] for s in platform.symbols if s['index'] and s['binding']==1 and s['visibility']==2}
        assert old_hidden<=new_hidden and len(new_hidden)==61 and len(new_hidden-old_hidden)==10
        for name in sorted(new_hidden-old_hidden):
            s=platform.symbol(name);same=[v for v in platform.functions().values() if v['binding']==0 and v['index']==s['index'] and v['value']==s['value'] and v['size']==s['size']]
            assert len(same)==1 and s['type']==2
            entry=bases[s['index']]+s['value'];assert entry in [a['original_va'] for a in pre['shared_aliases']]
            alias_proofs.append({'name':name,'target':same[0]['name'],'original_va':entry,'bytes':s['size'],'same_body':True})
        closed={name:entry for entry,name in names.items() if name in old.und()};assert len(closed)==111
        expected_und=(old.und()-set(closed))|set(opaque)
        assert platform.und()==expected_und and len(platform.und())==108
        oldnorm=elf.normalize(old,oldbases,closed);newnorm=elf.normalize(platform,bases)
        intervals=[(a['original_va'],a['original_va']+a['bytes']) for g in oldplan['groups'] for a in g['members']]
        old_in_new=[r for r in newnorm if any(lo<=r[0]<hi for lo,hi in intervals)]
        assert len(oldnorm)==len(old_in_new)==2222 and Counter(oldnorm)==Counter(old_in_new)
        # Raw component identities: exactly six alias-only containers change.
        def component_map(rec):return {re.sub(r'-[0-9a-f]{32}\.o$','',Path(a['object']).name):a['object_sha256'] for a in rec['components']}
        oc=component_map(oldrec);nc=component_map(recs['platform-'+lang]);same_raw=[n for n in oc if oc[n]==nc[n]]
        changed_raw={n for n in oc if oc[n]!=nc[n]}
        assert len(oc)==36 and len(nc)==37 and len(same_raw)==30
        assert changed_raw=={'target_dispatch_control','target_init_check','target_config_storage','target_settings_load','target_rf_queue','target_board_init'}
        # Actual layout/memory preserve complete platform semantics.
        for obj,rec,expected_alloc,expected_und_count in [(layout,recs['layout-'+lang],594,108),(mem,recs['memory-'+lang],596,70)]:
            assert len(obj.functions())==642 and len(obj.relocs)==4333 and len(allocated(obj))==expected_alloc and len(obj.und())==expected_und_count
            assert all(s['address']==0 for s in allocated(obj))
            outbases={obj.section(g['output_section'])['index']:g['original_va'] for g in plan['groups']}
            for g in plan['groups']:
                out=obj.section(g['output_section']);assert out['size']==g['bytes'] and out['flags']==(6 if g['kind']=='code' else 2)
                data=payloads.get(obj,out['index'])
                for member in g['members']:
                    inp=platform.section(member['input_section']);raw=payloads.get(platform,inp['index'])
                    assert raw==data[member['output_offset']:member['output_offset']+member['bytes']]
            for name,s in platform.functions().items():
                t=obj.symbol(name);assert all(s[k]==t[k] for k in ['size','type','binding','visibility'])
                assert bases[s['index']]+s['value']==outbases[t['index']]+t['value']
            if obj is layout:
                assert Counter(elf.normalize(platform,bases))==Counter(elf.normalize(layout,outbases))
                assert not any(s['flags']&1 for s in allocated(obj)) and sum(s['size'] for s in allocated(obj) if s['flags']==2)==2477
            else:
                rs=obj.section(memory['ram']['output_section']);init=obj.section(memory['initializer']['output_section'])
                assert (rs['type'],rs['flags'],rs['size'],init['type'],init['flags'],init['size'])==(8,3,35152,1,2,136)
                assert [s for s in allocated(obj) if s['flags']&1]==[rs]
                outbases[rs['index']]=memory['ram']['origin'];outbases[init['index']]=memory['initializer']['origin']
                for point in memory['aliases']:
                    s=obj.symbol(point['name']);sec=rs if point['section']=='ram' else init
                    assert (s['index'],s['value'],s['size'],s['type'],s['binding'])==(sec['index'],point['offset'],point['bytes'],point['type'],1)
                assert obj.und()==platform.und()-set(ram)
                assert Counter(elf.normalize(platform,bases,ram))==Counter(elf.normalize(obj,outbases))
                assert rec['strict_final_link_rejected'] and rec['strict_final_link_exit']!=0 and rec['strict_undefined_fatal']==70
                diagnostic=Path(rec['strict_diagnostic']);guards.append(diagnostic)
                assert ident(diagnostic)['sha256']==rec['strict_diagnostic_sha256']
                errors=set(re.findall(r'undefined symbol: ([^\s]+)',diagnostic.read_text()))
                assert errors==obj.und() and len(errors)==70
                assert {'__tsl9_stack_top','__tsl9_rom_entry'}<=obj.und()
                assert not rec['physical_RAM_proved'] and not rec['ota_verified'] and not rec['provider_callability_verified']
        for obj,rec in [(old,oldrec),(unit,recs['unit-'+lang]),(platform,recs['platform-'+lang]),(layout,recs['layout-'+lang]),(mem,recs['memory-'+lang])]:
            object_guards.append(obj.guard(rec['object_sha256']))
        per_language.append({'language':lang,'new_functions':proof_functions,'switch_cases':259,'aliases':alias_proofs,
            'old_FUNCTION_names_preserved':433,'old_physical_preserved':382,'old_RO_preserved':preserved_ro,'old_relocations_preserved':2222,
            'old_components_raw_SHA_unchanged':same_raw,'old_components_changed_alias_only':sorted(changed_raw),
            'actual_unit_UND':124,'selected_precontract_UND':121,'actual_RAM_point_names':sorted(used_ram),
            'opaque_name_to_original_address':opaque,'closed_prior_UND_names':sorted(closed),'platform_UND':sorted(platform.und()),
            'memory_UND':sorted(mem.und()),'strict_fatal_UND':70,'initializer_payload_independently_read':False})
    unique_guards=[ident(p) for p in sorted(set(guards),key=lambda p:p.as_posix())]
    assert all(ident(Path(g['path']))==g for g in unique_guards),'input drift during review'
    return {'schema':'R75-independent-actual-integration-review','passed':True,'phase':'staged native after complete receipts; actual product remains R74',
        'input_guards':unique_guards,'object_guards':object_guards,'source_and_history':sources,'per_language':per_language,
        'skipped_original_carrier_hash_claims':raw_carrier_claims,'host_receipts':{l:{'checks':2540,'failures':0,'native_guards':108,'inputs':117,'history_checks':15} for l in ['c','cpp']},
        'reviewer_checker_corrections':[{'initial_exit':1,'cause':'Checker initially assumed nearest preceding RAM point; actual generator uses nearest absolute-distance point.',
           'observed_example':'9534 target2000BECC uses feature_state_BED0-4, valid and nearer than timer_state_BEBC.',
           'resolution':'Check actual original target/addend and minimum absolute distance; original/staged artifacts unchanged.'}],
        'counts':{'physical':581,'FUNC_names':642,'public_exports':367,'hidden':61,'platform_UND':108,'memory_UND':70,'relocations':4333,
                  'tables':10,'table_entries':259,'code_only_RO':2477,'memory_RO':2613,'RAM_NOBITS':35152,'opaque_initializer':136,'RAM_bindings':38},
        'opaque_initializer_independent_byte_check':False,'target_ready':False,'target_compiled_by_reviewer':False,'target_executed':False,
        'original_carrier_or_new_opaque_data_read':False,'network':False,'emulation':False,'hardware':False,'native_bin':False}

def main():
    if '--host-only' in sys.argv:
        guards=[];s=host_check(guards);print(json.dumps({'host_metadata_passed':True,'native_guards':s['native_guards'],'bounded_histories':9,'new_prefixes':6}));return
    evidence=collect()
    if '--seal' in sys.argv:
        assert not (HERE/'final-audit.json').exists(),'sealed review must not be modified'
        output('review-evidence.json',evidence)
        ms=[{'file':n,**{k:v for k,v in ident(HERE/n).items() if k!='path'}} for n in ['README.md','audit.py','review-evidence.json']]
        output('final-audit.json',{'schema':'R75-independent-final-integration-seal','passed':True,'phase':evidence['phase'],'non_build_files':4,
            'members':ms,'input_guards':evidence['input_guards'],'object_guards':evidence['object_guards'],'counts':evidence['counts'],
            'target_ready':False,'opaque_initializer_payload_read':False,'reviewer_compiled_or_executed_target':False,'network':False,'hardware':False,
            'self_hash':'reported externally after readback'})
        assert len(list(HERE.iterdir()))==4
        for a in ms:assert {k:v for k,v in ident(HERE/a['file']).items() if k!='path'}=={k:a[k] for k in ['bytes','sha256']}
        print(json.dumps({'sealed':True,'files':4,'final_audit':ident(HERE/'final-audit.json'),'counts':evidence['counts']}))
    else:print(json.dumps({'passed':True,'counts':evidence['counts'],'languages':2,'host_checks_each':2540}))

if __name__=='__main__':main()
