"""Actual C11/C++17 ELF checks for conditional original execution fragments."""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,json,re,runpy,struct,subprocess,sys,uuid
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest()
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
sp=importlib.util.spec_from_file_location('conditional_runtime_ELF',PARSER);host=importlib.util.module_from_spec(sp);sp.loader.exec_module(host)
LLVM=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')

def rawsymbol(e,name):
    k=next(k for k,s in enumerate(e.symbols)if s['name']==name);tab=next(s for s in e.sections if s['type']==2);at=tab['offset']+16*k
    _,value,size,info,other,index=struct.unpack_from('<IIIBBH',e.raw,at)
    return dict(file_offset=at,value=value,size=size,info=info,other=other,index=index)

def full_symbol_multiset(e):
    tab=next(s for s in e.sections if s['type']==2);out=Counter()
    for k,s in enumerate(e.symbols):
        index=s['index'];identity=('UND'if index==0 else'ABS'if index==0xfff1 else e.sections[index]['name'])
        other=e.raw[tab['offset']+16*k+13]
        out[(s['name'],identity,s['value'],s['size'],s['type'],s['binding'],other)]+=1
    return out

def current_ingress(e,alloc,und,source,new_nodes,folder,expected_relative_count,fixed_tables):
    decoder=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
    sp=importlib.util.spec_from_file_location('current_ingress_flow',decoder);flow=importlib.util.module_from_spec(sp);sp.loader.exec_module(flow);flow.B=source
    proof_inputs=[(W/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json','e1cdfc1a97429c24c3fbdbbf058ed32c46d3d39f865575a9513d73b92a22d707'),(W/'apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/consumer-proof/literal-proof.json','3efabf4c99dccf3efbc27f849d7aeb35161dd8f91e8fe92902f740588e3b2322'),(W/'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/read-domains/local-read-proof.json','02cfe1168354229678c1ed0b46eb0b7687719eb07429a307bc70153591d5fc7d')]
    proofs=[]
    for path,digest in proof_inputs:assert SHA(path.read_bytes())==digest;proofs.append(json.loads(path.read_text()))
    protected={'anchor_1ab58':[n for n in proofs[0]['local_consumer']['CFG']],'readonly_1a4f4_10630':proofs[1]['local_CFG']}
    protected.update({'local_read_'+name:rows for name,rows in proofs[2]['complete_local_CFG'].items()})
    for rows in protected.values():
        for n in rows:assert n['raw_hex']==source[n['PC']-0x8000:n['PC']-0x8000+n['bytes']].hex()
    sets={name:{n['PC']for n in rows}for name,rows in protected.items()};sets['new_conditional_union']=set(new_nodes)
    entry={name:min(pcs)for name,pcs in sets.items()}
    direct=[];linear=[];allnodes={};indirect=[]
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            width,kind,edges,call=flow.flow(pc);assert pc+width<=end;allnodes[pc]=dict(bytes=width,kind=kind,section=name)
            ts=([edges[0]]if kind in('conditional_branch','direct_jump')else[])+([call['target']]if call and'target'in call else[])
            for t in ts:direct.append(dict(sourcePC=pc,target=t,kind=kind))
            for t in edges:
                if t==pc+width and kind!='direct_jump':linear.append(dict(sourcePC=pc,target=t,kind=kind))
            if kind in('indirect_call','indirect_tail'):indirect.append(dict(sourcePC=pc,kind=kind,targets_unknown=True))
            pc+=width
    def normal(r):
        s=r['symbol']
        if s['index']==0:return(und[s['name']]if s['name']else 0)+r['addend']
        if s['index']==0xfff1:return s['value']+r['addend']
        return alloc[e.sections[s['index']]['name']]['originalVA']+s['value']+r['addend']
    materialized=[dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],target=normal(r),symbol=r['symbol']['name'],addend=r['addend'])for r in e.relocs if r['type']==23]
    assert len(materialized)==sum(r['type']==23 for r in e.relocs)>0
    same_site={}
    for r in e.relocs:
        if r['type']in(35,39):same_site.setdefault((r['section'],r['offset']),[]).append(r)
    relative=[]
    for (section,off),rows in same_site.items():
        a=[r for r in rows if r['type']==35];b=[r for r in rows if r['type']==39];assert len(a)==len(b)==1
        target=normal(a[0]);base=normal(b[0]);pc=alloc[section]['originalVA']+off;assert(target-base)&0xffffffff==int.from_bytes(source[pc-0x8000:pc-0x8000+4],'little');relative.append(dict(sourcePC=pc,target=target,base=base))
    assert len(relative)==expected_relative_count
    known_self=[dict(sourcePC=0x8556,target=t)for t in range(0x855a,0x8598,4)]+[dict(sourcePC=0x85b6,target=t)for t in range(0x855a,0x8594,4)]
    self_proof=W/'apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/dispatch-review/proof.json'
    assert SHA(self_proof.read_bytes())=='652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9'
    assert len(known_self)==31 and source[0x8556-0x8000:0x855a-0x8000].hex()=='6780a600'and source[0x85b6-0x8000:0x85ba-0x8000].hex()=='e78086fa'
    fixed_edges=[dict(sourcePC=t['sourcePC'],target=x['target'],base=t['originalVA'])for t in fixed_tables for x in t['entries']]
    affected={}
    for name,pcs in sets.items():
        incoming=lambda rows:[r for r in rows if r['target']in pcs and r['sourcePC']not in pcs]
        r=dict(direct=incoming(direct),linear_or_return_continuation=incoming(linear),materialized=incoming(materialized),relative32=incoming(relative),known_self_PC=incoming(known_self),existing_original_VA_fixed_table=incoming(fixed_edges))
        if name!='new_conditional_union':
            r['new_module_incoming']={key:[x for x in rows if x['sourcePC']in new_nodes]for key,rows in r.items()}
            assert not any(r['new_module_incoming'].values()),'new code changes a previously bounded consumer ingress'
        affected[name]=r
    source_bases=[0x1ab58,0x1a4f4,0x19ed8,0x1a018,0x1a078,0x1aae8,0x1ab48]
    base_refs=[r for r in materialized if r['target']in source_bases];new_base_refs=[r for r in base_refs if r['sourcePC']in new_nodes];assert not new_base_refs
    result=dict(schema='ID2966-GATT-ingress-combined-current-ingress-v1',passed=True,actual_object_sha256=SHA(e.raw),allocation_count=len(alloc),actual_RELA=len(e.relocs),actual_instruction_starts=len(allnodes),raw_direct_sites=len(direct),raw_linear_or_return_continuations=len(linear),actual_HI_materializations=len(materialized),actual_relative32_count=len(relative),known_self_PC_edges=known_self,existing_original_VA_fixed_table_edges=fixed_edges,protected_consumers_and_new_union=affected,protected_base_materializations=base_refs,new_protected_base_materializations=new_base_refs,unknown_indirect_sites=indirect,proof_inputs=[dict(path=str(p),sha256=d)for p,d in proof_inputs],current_original_runtime_pointer_values_and_dynamic_aliases_unknown=True,no_arbitrary_dynamic_ingress_closure_claim=True,target_executed=False,emulation=False,network=False)
    path=folder/'combined-current-ingress.json';path.write_text(json.dumps(result,indent=2)+'\n');return dict(path=str(path),sha256=SHA(path.read_bytes()),passed=True)

def raw_relocations(section):
    data=section['data'];base=section['originalVA'];off=0;out=Counter()
    while off<len(data):
        half=struct.unpack_from('<H',data,off)[0];width=4 if half&3==3 else 2;v=int.from_bytes(data[off:off+width],'little');pc=base+off;typ=None;target=None
        if width==4:
            op=v&127
            if op==0x17:
                low=struct.unpack_from('<I',data,off+4)[0];lop=low&127;assert lop in(3,0x13,0x23)and low>>15&31==v>>7&31
                imm=((low>>25<<5)|(low>>7&31))if lop==0x23 else low>>20
                target=(pc+host.SX(v&0xfffff000,32)+host.SX(imm,12))&0xffffffff
                out[(section['name'],off,23,target)]+=1;out[(section['name'],off+4,25 if lop==0x23 else 24,pc)]+=1
            elif op==0x6f:typ=17;target=pc+host.SX(((v>>31)&1)<<20|((v>>21)&1023)<<1|((v>>20)&1)<<11|((v>>12)&255)<<12,21)
            elif op==0x63:typ=16;target=pc+host.SX(((v>>31)&1)<<12|((v>>25)&63)<<5|((v>>8)&15)<<1|((v>>7)&1)<<11,13)
        elif v&3==1 and v>>13 in(1,5,6,7):
            if v>>13 in(1,5):typ=45;target=pc+host.SX(((v>>12)&1)<<11|((v>>11)&1)<<4|((v>>9)&3)<<8|((v>>8)&1)<<10|((v>>7)&1)<<6|((v>>6)&1)<<7|((v>>3)&7)<<1|((v>>2)&1)<<5,12)
            else:typ=44;target=pc+host.SX(((v>>12)&1)<<8|((v>>10)&3)<<3|((v>>5)&3)<<6|((v>>3)&3)<<1|((v>>2)&1)<<5,9)
        if typ is not None:out[(section['name'],off,typ,target)]+=1
        off+=width
    assert off==len(data)
    return out

def inspect(path,plan,source):
    e=host.ELF(Path(path));assert e.kind==1,'actual ET_REL'
    sections={s['name']:s for s in plan['sections']};assert {s['name']for s in e.sections if s['flags']&2 and s['size']}==set(sections),'exact declared storage; no extra bytes'
    rawcounter=Counter()
    for name,s in sections.items():
        a=e.names[name];assert a['flags']==(6 if s['kind']=='code' else 2)and a['type']==1 and a['addr']==0 and a['size']==s['bytes'],'exact section metadata'
        original=source[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]
        assert SHA(original)==s['sha256'],'original source digest'
        if s.get('initial_bytes_are_symbolic_expression_zeros'):
            assert a['data']==bytes(s['bytes'])and SHA(a['data'])==s['pre_relocation_sha256'],'symbolic relative words initially zero, never double encoded'
        else:assert a['data']==original,'exact original instruction/literal bytes'
        if s['kind']=='code':rawcounter+=raw_relocations(dict(a,originalVA=s['originalVA']))
    for x in plan.get('relative32_expressions',[]):
        data=e.names[x['section']]['data'];assert struct.unpack_from('<I',data,x['offset'])[0]==x['initial_u32']==0
        pc=sections[x['section']]['originalVA']+x['offset'];assert pc==x['originalPC']
        assert struct.unpack_from('<I',source,pc-0x8000)[0]==x['original_u32']==(x['target_originalVA']+x['target_addend']-x['base_originalVA']-x['base_addend'])&0xffffffff
        rawcounter[(x['section'],x['offset'],35,x['target_originalVA']+x['target_addend'])]+=1
        rawcounter[(x['section'],x['offset'],39,x['base_originalVA']+x['base_addend'])]+=1
    originals=set(plan['all_original_baseline_UND_required_to_remain_UND'])
    assert not any(s['name']in originals and s['index']!=0 for s in e.symbols),'no canonical definition, alias or same-VA promotion'
    assert {s['name']for s in e.symbols if s['binding']==1 and s['index']!=0}=={s['name']for s in plan['defined_symbols']},'only declared private storage globals'
    for s in plan['defined_symbols']:
        a=e.symbol[s['name']];rr=rawsymbol(e,s['name'])
        assert a['binding']==1 and a['type']==s['elf_type']and a['size']==s['size']and 0<a['index']<len(e.sections)and e.sections[a['index']]['name']==s['section']and a['value']==s['originalVA']-sections[s['section']]['originalVA']and rr['other']==0,'real-section exact typed default visibility identity'
    assert {s['name']for s in e.symbols if s['name']and s['index']==0}==set(plan['expected_undefined_symbols']),'exact undefined identities'
    for name in plan['expected_undefined_symbols']:
        s=e.symbol[name];assert s['type']==s['size']==0 and s['binding']==1 and rawsymbol(e,name)['other']==0
    got=Counter((r['section'],r['offset'],r['type'],host.normalized(e,r,plan))for r in e.relocs)
    want=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])for r in plan['relocations'])
    assert got==want,'exact semantic RELA multiset including same-site multiplicity'
    assert got==rawcounter,'independent raw instruction/PCREL/relative32 target-plus-addend coverage'
    return e


def inspect_view(e,view,source):
    s=e.symbol[view['name']];r=rawsymbol(e,view['name']);sec=e.names[view['section']]
    assert s['binding']==1 and s['type']==s['size']==0 and r['other']==0 and 0<s['index']<len(e.sections),'code-view NOTYPE0 real section/default visibility'
    assert e.sections[s['index']]['name']==view['section']and s['value']==view['offset']==0,'code-view exact old physical section and offset'
    assert sec['flags']==6 and sec['type']==1 and sec['size']==view['section_bytes']and SHA(sec['data'])==view['section_sha256'],'old code-view physical storage unchanged'
    assert sec['data'][:len(bytes.fromhex(view['boundary_raw_hex']))].hex()==view['boundary_raw_hex'],'proved raw instruction boundary'


def inspect_fixed_tables(e,plan,source,alloc):
    boundaries=set()
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            boundaries.add(pc);width=4 if int.from_bytes(source[pc-0x8000:pc-0x8000+2],'little')&3==3 else 2;pc+=width
        assert pc==end
    results=[]
    for t in plan['existing_original_VA_fixed_tables']:
        a=alloc[t['section']];sec=e.names[t['section']];sym=e.symbol[t['base_symbol']];rs=rawsymbol(e,t['base_symbol'])
        assert e.kind==1 and 0<sym['index']<len(e.sections)and e.sections[sym['index']]['name']==t['section']and sym['value']==0
        assert sym['binding']==1 and sym['type']==1 and sym['size']==191 and rs['other']==0,'actual prior RO OBJECT metadata'
        assert sec['size']==191 and sec['flags']==2 and sec['type']==1 and sec['data']==source[a['originalVA']-0x8000:a['originalVA']-0x8000+191],'prior raw RO carrier unchanged'
        assert t['originalVA']==a['originalVA']+sym['value']+t['base_addend']==0x1a58c and t['section_offset']==t['base_addend']==69
        assert sum(r['section']==t['section']for r in e.relocs)==t['existing_table_RELA_count']==0,'no invented legacy table semantic RELA'
        assert t['generic_target_minus_base_relocation_obligation_closed']is False and t['arbitrary_relocation_safe']is False
        for x in t['entries']:
            word=struct.unpack_from('<I',sec['data'],t['section_offset']+4*x['index'])[0]
            assert word==x['original_u32']and (t['originalVA']+word)&0xffffffff==x['target']and x['target']in boundaries,'original-VA fixed table word and actual code boundary'
        results.append(dict(originalVA=t['originalVA'],words=len(t['entries']),passed=True,generic_relocation_obligation_closed=False,arbitrary_relocation_safe=False))
    return results



def inspect_fixed_table_artifacts(object_path,witness_path,plan,source,alloc):
    """Read-only gate usable against the parent's actual fresh stage artifacts."""
    e=host.ELF(Path(object_path));w=host.ELF(Path(witness_path));assert w.kind==2
    results=inspect_fixed_tables(e,plan,source,alloc)
    for t in plan['existing_original_VA_fixed_tables']:
        sec=w.names[t['section']];sym=w.symbol[t['base_symbol']];rr=rawsymbol(w,t['base_symbol'])
        assert 0<sym['index']<len(w.sections)and w.sections[sym['index']]['name']==t['section']and sym['type']==1 and sym['size']==191 and sym['binding']==1 and rr['other']==0
        assert sec['addr']==alloc[t['section']]['originalVA']==sym['value']and sym['value']+t['base_addend']==t['originalVA']
        assert sec['data']==e.names[t['section']]['data']and sec['flags']==2 and sec['type']==1
        for x in t['entries']:
            word=struct.unpack_from('<I',sec['data'],t['section_offset']+4*x['index'])[0];assert(t['originalVA']+word)&0xffffffff==x['target']
            owners=[(name,a)for name,a in alloc.items()if a['kind']=='code'and a['originalVA']<=x['target']<a['originalVA']+a['bytes']];assert len(owners)==1
            name,a=owners[0];targetsec=w.names[name];assert targetsec['addr']==a['originalVA']and targetsec['flags']==6 and targetsec['type']==1
            off=x['target']-a['originalVA'];width=4 if int.from_bytes(source[x['target']-0x8000:x['target']-0x8000+2],'little')&3==3 else 2
            assert targetsec['data'][off:off+width]==source[x['target']-0x8000:x['target']-0x8000+width]
    return dict(passed=True,actual_object_sha256=SHA(e.raw),actual_witness_sha256=SHA(w.raw),tables=results,original_VA_fixed_only=True,generic_relocation_obligations_closed=False,target_execution=False,emulation=False)


def main():
    plan=json.loads((HERE/'plan.json').read_text());cfg=json.loads((HERE/'cfg-proof.json').read_text());assert SHA((HERE/'cfg-proof.json').read_bytes())==plan['CFG_review_sha256']
    frozen_schema=dict(passed=True,new_code_views=plan['existing_code_views'],frozen_parent_entry_unchanged=True)
    assert not plan['existing_code_views']
    source=Path(cfg['source']['path']).read_bytes();assert SHA(source)==cfg['source']['sha256']==plan['source_firmware_sha256']
    for pin in cfg['evidence_pins']:assert SHA(Path(pin['path']).read_bytes())==pin['sha256']
    basepath=Path(cfg['baseline_receipt']);assert SHA(basepath.read_bytes())==cfg['baseline_receipt_sha256']==plan['baseline_receipt_sha256'];base=json.loads(basepath.read_text())
    assert len(base['allocations'])==620 and len(base['modes']['c']['undefined_symbols'])==31
    nodes={n['va']:n for n in cfg['instructions']};covered={v for pc,n in nodes.items()for v in range(pc,pc+n['bytes'])};regions=[]
    for s in plan['sections']:
        if s['kind']!='code':continue
        region=set(range(s['originalVA'],s['originalVA']+s['bytes']));assert not any(region&old for old in regions);regions.append(region)
        for old in base['allocations'].values():assert not region&set(range(old['originalVA'],old['originalVA']+old['bytes']))
    assert set().union(*regions)==covered and len(covered)==plan['code_bytes']and plan['RO_bytes']==sum(s['bytes']for s in plan['sections']if s['kind']=='RO')
    assert all(not(g['outside_edges']or g['limits']or g['unsupported']or g['r2_mismatches']or g['instruction_conflicts'])for g in cfg['graphs'])
    assert len(plan['canonical_symbols_required_to_remain_UND'])==16 and len(plan['all_original_baseline_UND_required_to_remain_UND'])==31
    assert all(s['elf_type']in(0,1)and(s['elf_type']==1 or s['size']==0)for s in plan['defined_symbols'])and not plan['new_RAM_views']
    alloc=base['allocations']|{s['name']:s for s in plan['sections']};work=HERE/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
    missing={n:m['originalVA']for n,m in plan['expected_undefined_symbols'].items()if not m['existing_actual_provider_contract']}
    assert all('address_'in n for n in missing),'unresolved data only; no missing direct code body'
    for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
        folder=work/mode;folder.mkdir();commands=[]
        flags=[LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror']
        def run(args,label,ok=True):
            p=subprocess.run([str(x)for x in args],cwd=folder,capture_output=True,timeout=60);log=p.stdout+p.stderr;(folder/(label+'.log')).write_bytes(log);commands.append(dict(argv=[str(x)for x in args],exit=p.returncode,log_sha256=SHA(log)));assert(p.returncode==0)==ok,(label,log.decode('utf-8','replace'));return log
        obj=folder/'gatt-ingress-native.o';run(flags+['-x',lang,'-std='+std,'-c',HERE/'src/gatt_ingress_native.c','-o',obj],'compile');e=inspect(obj,plan,source)
        partial=folder/'gatt-ingress-partial.o';run([LLVM/'ld.lld.exe','-r',obj,'-o',partial],'partial');inspect(partial,plan,source)
        strict=folder/'STRICT-standalone-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',HERE/'component.ld',obj,'-o',strict],'strict',False);assert not strict.exists()and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(plan['expected_undefined_symbols'])
        witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',HERE/'component.ld','-T',HERE/'address-witness.ld',obj,'-o',witness],'numeric-witness');we=host.ELF(witness)
        for s in plan['sections']:assert we.names[s['name']]['addr']==s['originalVA']and we.names[s['name']]['data']==source[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]
        baseobj=Path(base['modes'][mode]['integrated_object']);assert SHA(baseobj.read_bytes())==base['modes'][mode]['integrated_sha256'];be=host.ELF(baseobj);oldw=host.ELF(basepath.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
        oldund={n:oldw.symbol[n]['value']for n in base['modes'][mode]['undefined_symbols']};und=oldund|missing;assert len(und)==len(oldund)+len(missing)
        merged=folder/'old620-plus-gatt-ingress.o';run([LLVM/'ld.lld.exe','-r',baseobj,obj,'-o',merged],'combine-old');me=host.ELF(merged)
        assert {s['name']for s in me.symbols if s['name']and s['index']==0}==set(und)
        for name in oldund:s=me.symbol[name];assert s['type']==s['size']==s['index']==0
        for name,a in base['allocations'].items():
            old=be.names[name];new=me.names[name];assert all(old[k]==new[k]for k in('type','flags','size','data')),'old allocation unchanged'
        for s in be.symbols:
            if s['binding']!=1 or not 0<s['index']<len(be.sections):continue
            a=me.symbol[s['name']];assert all(s[k]==a[k]for k in('value','size','type','binding'))and be.sections[s['index']]['name']==me.sections[a['index']]['name']and rawsymbol(be,s['name'])['other']==rawsymbol(me,s['name'])['other']
        assert not(full_symbol_multiset(be)-full_symbol_multiset(me)),'all old global/local symbol semantic metadata preserved'
        def normalized(ee,r):
            s=r['symbol']
            if s['index']==0:return(und[s['name']]if s['name']else 0)+r['addend']
            if s['index']==0xfff1:return s['value']+r['addend']
            return alloc[ee.sections[s['index']]['name']]['originalVA']+s['value']+r['addend']
        oldcounter=Counter((r['section'],r['offset'],r['type'],normalized(be,r))for r in be.relocs);newcounter=Counter((r['section'],r['offset'],r['type'],normalized(me,r))for r in me.relocs)
        added=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])for r in plan['relocations']);assert newcounter==oldcounter+added and len(be.relocs)==7308
        layout=folder/'all-original-layout.ld';layout.write_text('/* ADDRESS-WITNESS ONLY. */\nSECTIONS {\n'+''.join(n+' '+hex(a['originalVA'])+' : { KEEP(*('+n+')) }\n'for n,a in sorted(alloc.items(),key=lambda x:x[1]['originalVA']))+'/DISCARD/ : { *(.comment) *(.note*) }\n}\n')
        numeric=folder/'unimplemented-numeric-addresses.ld';numeric.write_text('/* Numeric bindings are not providers. */\n'+''.join(n+' = '+hex(v)+';\n'for n,v in sorted(und.items())))
        strictfull=folder/'STRICT-combined-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',layout,merged,'-o',strictfull],'strict-combined',False);assert not strictfull.exists()and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(und)
        fullw=folder/'COMBINED-ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',layout,'-T',numeric,merged,'-o',fullw],'combined-witness');fe=host.ELF(fullw)
        for name,a in alloc.items():
            if a['kind']=='RAM':continue
            s=fe.names[name];assert s['addr']==a['originalVA']and s['data']==source[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
        fixed_table_audit=inspect_fixed_table_artifacts(merged,fullw,plan,source,alloc)
        for t in plan['existing_original_VA_fixed_tables']:
            assert fe.names[t['section']]['addr']+t['section_offset']==t['originalVA']
            for x in t['entries']:
                word=struct.unpack_from('<I',fe.names[t['section']]['data'],t['section_offset']+4*x['index'])[0];assert (t['originalVA']+word)&0xffffffff==x['target']
        ingress=current_ingress(me,alloc,und,source,nodes,folder,534+len(plan.get('relative32_expressions',[])),plan['existing_original_VA_fixed_tables'])
        negatives=[]
        def reject(tag,path,**meta):
            try:inspect(path,plan,source)
            except(AssertionError,KeyError,StopIteration)as exc:reason=str(exc)
            else:raise AssertionError('actual negative passed: '+tag)
            negatives.append(dict(case=tag,path=str(path),sha256=SHA(path.read_bytes()),rejected_by_same_inspector=True,reason=reason,**meta))
        helper='__tsl9v4160_gatt_code_888c';rr=rawsymbol(e,helper)
        for tag,at,fmt,value in [('promoted_FUNC',rr['file_offset']+12,'B',18),('captured_SHN_ABS',rr['file_offset']+14,'H',0xfff1),('nonzero_size',rr['file_offset']+8,'I',44),('nondefault_visibility',rr['file_offset']+13,'B',2)]:
            bad=bytearray(e.raw);struct.pack_into('<'+fmt,bad,at,value);path=folder/(tag+'.negative-fixture');path.write_bytes(bad);reject(tag,path,original_raw_symbol=rr,mutated_raw_symbol=rawsymbol(host.ELF(path),helper))
        roaddr='__tsl9v4160_gatt_address_1a6a4';roobj='__tsl9v4160_gatt_readonly_1a6a4'
        for tag,name,field,value in [('RO_address_FUNC_promotion',roaddr,'info',18),('RO_OBJECT_wrong_extent',roobj,'size',24)]:
            rr=rawsymbol(e,name);bad=bytearray(e.raw)
            if field=='info':struct.pack_into('<B',bad,rr['file_offset']+12,value)
            else:struct.pack_into('<I',bad,rr['file_offset']+8,value)
            path=folder/(tag+'.negative-fixture');path.write_bytes(bad);reject(tag,path,original_raw_symbol=rr,mutated_raw_symbol=rawsymbol(host.ELF(path),name))
        litsec=next(x for x in plan['sections']if x['kind']=='RO'and not x.get('initial_bytes_are_symbolic_expression_zeros'))
        bad=bytearray(e.raw);bad[e.names[litsec['name']]['offset']]^=1;path=folder/'literal-source-window-byte-changed.negative-fixture';path.write_bytes(bad);reject('literal_source_window_byte_changed',path)
        for tag,typ,kind in [('HI_addend',23,'addend'),('LOW_type',24,'type'),('own_HI_anchor_addend',24,'addend'),('direct_branch_addend',16,'addend'),('missing_direct_RELA',17,'type')]:
            r=next(r for r in e.relocs if r['type']==typ);bad=bytearray(e.raw);at=r['record_file_offset']
            if kind=='type':info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,(info&~255)|(25 if typ==24 else 0))
            else:struct.pack_into('<i',bad,at+8,r['addend']+2)
            path=folder/(tag+'.negative-fixture');path.write_bytes(bad);reject(tag,path)
        # Genuine S-format LOW is also checked, not treated as interchangeable I.
        sr=next((r for r in e.relocs if r['type']==25),None)
        if sr:
            bad=bytearray(e.raw);at=sr['record_file_offset'];info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,(info&~255)|24);path=folder/'LOW_S_changed_to_I.negative-fixture';path.write_bytes(bad);reject('LOW_S_changed_to_I',path)
        bad=bytearray(e.raw);bad[e.names[plan['sections'][0]['name']]['offset']]^=1;path=folder/'changed_instruction.negative-fixture';path.write_bytes(bad);reject('changed_instruction',path)
        dependency='__tsl9v4160_call_81b0';ram=rawsymbol(e,dependency);bad=bytearray(e.raw);struct.pack_into('<I',bad,ram['file_offset']+4,0x81b0);struct.pack_into('<H',bad,ram['file_offset']+14,0xfff1);path=folder/'missing_callee_ABS_masquerade.negative-fixture';path.write_bytes(bad);reject('missing_callee_numeric_ABS_masquerade',path,actual_raw_symbol=rawsymbol(host.ELF(path),dependency))
        canon='__tsl9v4160_address_197be';alias=folder/'canonical-alias.c';alias.write_text((HERE/'src/gatt_ingress_native.c').read_text()+'\n__asm__(".globl '+canon+'\\n.type '+canon+',@notype\\n.set '+canon+','+helper+'\\n.size '+canon+',0\\n");\n');ao=folder/'canonical-alias.o';run(flags+['-I',HERE/'src','-x',lang,'-std='+std,'-c',alias,'-o',ao],'compile-canonical-alias');ae=host.ELF(ao);assert ae.symbol[canon]['index']==ae.symbol[helper]['index']and ae.symbol[canon]['value']==ae.symbol[helper]['value'];reject('canonical_same_section_alias',ao,actual_symbol=ae.symbol[canon])
        extra=folder/'extra-storage.s';extra.write_text('.section .text.unproved_gap,"ax",@progbits\n.byte 0\n');eo=folder/'extra-storage.o';ex=folder/'extra-storage-combined.o';run(flags[:4]+['-x','assembler','-c',extra,'-o',eo],'compile-extra-storage');run([LLVM/'ld.lld.exe','-r',obj,eo,'-o',ex],'combine-extra-storage');reject('unproved_extra_storage_or_hole_padding',ex)
        table=plan['existing_original_VA_fixed_tables'][0]
        bad=bytearray(me.raw);bad[me.names[table['section']]['offset']+table['section_offset']]^=1;path=folder/'legacy-fixed-word-changed.negative-fixture';path.write_bytes(bad)
        try:inspect_fixed_tables(host.ELF(path),plan,source,alloc)
        except AssertionError as exc:reason=str(exc)
        else:raise AssertionError('Changed existing fixed table accepted')
        negatives.append(dict(case='existing_raw_fixed_table_word_changed',path=str(path),sha256=SHA(path.read_bytes()),rejected_by_same_inspector=True,reason=reason))
        first=plan['relative32_expressions'][0]
        for tag,relative_type,field in [('relative_missing_SUB',39,'type'),('relative_target_addend',35,'addend')]:
            r=next(r for r in e.relocs if r['section']==first['section']and r['type']==relative_type);bad=bytearray(e.raw);at=r['record_file_offset']
            if field=='type':info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,info&~255)
            else:struct.pack_into('<i',bad,at+8,r['addend']+2)
            path=folder/(tag+'.negative-fixture');path.write_bytes(bad);reject(tag,path)
        bad=bytearray(e.raw);struct.pack_into('<I',bad,e.names[first['section']]['offset']+first['offset'],first['original_u32']);path=folder/'relative-double-encoded.negative-fixture';path.write_bytes(bad);reject('relative_original_D_doubleencode',path)
        cancel=folder/'relative-extra-cancel-pair.c';cancel.write_text((HERE/'src/gatt_ingress_native.c').read_text()+'\n__asm__(".section '+first['section']+',\\\"a\\\",@progbits\\n.reloc '+first['base_symbol']+',R_RISCV_ADD32,'+helper+'\\n.reloc '+first['base_symbol']+',R_RISCV_SUB32,'+helper+'\\n");\n')
        co=folder/'relative-extra-cancel-pair.o';run(flags+['-I',HERE/'src','-x',lang,'-std='+std,'-c',cancel,'-o',co],'compile-cancel-pair');ce=host.ELF(co)
        rows=[r for r in ce.relocs if r['section']==first['section']and r['offset']==first['offset']];assert Counter(r['type']for r in rows)==Counter({35:2,39:2})
        cw=folder/'CANCEL-PAIR-ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',HERE/'component.ld','-T',HERE/'address-witness.ld',co,'-o',cw],'cancel-pair-numeric-witness');cwe=host.ELF(cw)
        assert all(cwe.names[x['name']]['data']==we.names[x['name']]['data']for x in plan['sections'])
        reject('same_site_extra_cancelling_ADD_SUB_pair',co,numeric_witness_value_unchanged=True,same_site_actual_types=[r['type']for r in rows],numeric_witness_sha256=SHA(cw.read_bytes()))
        for n in negatives:assert SHA(Path(n['path']).read_bytes())==n['sha256']
        modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),partial_object=str(partial),partial_sha256=SHA(partial.read_bytes()),code_bytes=plan['code_bytes'],RO_bytes=plan['RO_bytes'],allocation_sections=len(plan['sections']),NOTYPE_private_storage_labels=sum(s['elf_type']==0 for s in plan['defined_symbols']),FUNC=0,relocations=len(plan['relocations']),undefined_symbols=sorted(plan['expected_undefined_symbols']),strict_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),combined_actual_object=str(merged),combined_actual_object_sha256=SHA(merged.read_bytes()),combined_allocations=len(alloc),combined_RELA=len(me.relocs),combined_undefined_symbols=sorted(und),all_original31_UND_and16opaque_canonical_identities_preserved=True,old620_bytes_and7308_semantic_RELA_and_global_metadata_preserved=True,all_old_global_local_other_binding_size_value_section_metadata_multiset_preserved=True,combined_current_ingress=ingress,existing_original_VA_fixed_table_audit=fixed_table_audit,generic_relocation_obligations_closed=False,combined_strict_rejected=True,combined_numeric_witness=str(fullw),combined_numeric_witness_sha256=SHA(fullw.read_bytes()),numeric_witness_is_firmware=False,negative_fixture_records=negatives,commands=commands)
    for key in('object_sha256','partial_sha256','combined_actual_object_sha256'):assert modes['c'][key]==modes['cpp'][key]
    files=['src/gatt_ingress_native.c','src/gatt_ingress_native.h','plan.json','cfg-proof.json','raw-closure.json','generate-native.py','analyze-closure.py','audit-native.py','component.ld','address-witness.ld']
    result=dict(schema='ID2966-GATT-ingress-actual-audit-v2',passed=True,frozen_engine_code_view_schema_test=frozen_schema,revision_reason='new conditional GATT source body reconstruction; preserves existing original-VA fixed dispatch table constraints',baseline_receipt=str(basepath),baseline_receipt_sha256=SHA(basepath.read_bytes()),source_firmware_sha256=SHA(source),source_files={n:SHA((HERE/n).read_bytes())for n in files},host_parser_sha256=SHA(PARSER.read_bytes()),tools={str(p):SHA(p.read_bytes())for p in[LLVM/'clang.exe',LLVM/'ld.lld.exe']},modes=modes,all_original_bytes_equal=True,canonical_provider_count=0,ROM_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
    (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n');(HERE/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=True,code=plan['code_bytes'],sections=len(plan['sections']),NOTYPE=sum(x['elf_type']==0 for x in plan['defined_symbols']),OBJECT=sum(x['elf_type']==1 for x in plan['defined_symbols']),FUNC=0,relocations=len(plan['relocations']),standalone_UND=len(plan['expected_undefined_symbols']),combined_UND=len(modes['c']['combined_undefined_symbols']),negative_per_mode=len(modes['c']['negative_fixture_records']),C_CPP_equal=True,receipt=str(work/'verification.json'))))

if __name__=='__main__':main()
