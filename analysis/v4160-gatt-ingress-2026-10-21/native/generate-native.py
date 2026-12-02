"""Conditional original execution storage; original canonical identities remain UND."""
from pathlib import Path
import hashlib,json,runpy,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup'
SHA=lambda b:hashlib.sha256(b).hexdigest()
BASE=PROJECT/'build/data-anchor-extension-674b00a38c9f45b1a783ca47e4a38b4a/verification.json'
BASE_SHA='e6fa3ef7ea0fc3263a4f9c41659a0936cde86f9cc3aadf501c3e1f3b6f523325'
TRIAGE=HERE/'raw-closure.json'

def main():
    assert SHA(BASE.read_bytes())==BASE_SHA
    baseline=json.loads(BASE.read_text());closure_path=TRIAGE;closure=json.loads(TRIAGE.read_text());assert closure['passed']
    t=dict(source=closure['source'],normal_PCREL_pairs=[],conditional_direct_controls=[],special_AUIPC=[])
    source=Path(t['source']['path']).read_bytes();assert SHA(source)==t['source']['sha256']
    assert baseline['passed']and len(baseline['allocations'])==620
    ELF=runpy.run_path(str(PROJECT/'verify.py'))['ELF'];elf=ELF(Path(baseline['modes']['c']['integrated_object']));witness=ELF(BASE.parent/'c/ADDRESS-WITNESS-ONLY.elf')
    assert SHA(elf.raw)==baseline['modes']['c']['integrated_sha256']and len(elf.relocations)==7308
    und={n:witness.symbol[n]['value']for n in baseline['modes']['c']['undefined_symbols']};assert len(und)==31
    primary_instructions={};primary_graphs=[];graphs=closure['graphs'];instructions={n['va']:n for g in graphs for n in g['instructions']}
    ENTRIES=[0x888c,0x14056];entries=closure['all_dependency_entries'];fragments=[]
    for pc,n in sorted(instructions.items()):
        if not fragments or fragments[-1]['end_exclusive']!=pc:fragments.append(dict(originalVA=pc,end_exclusive=pc+n['bytes']))
        else:fragments[-1]['end_exclusive']=pc+n['bytes']
    for f in fragments:
        f.update(bytes=f['end_exclusive']-f['originalVA'],sha256=SHA(source[f['originalVA']-0x8000:f['end_exclusive']-0x8000]),name='.text.tsl9v4160.gatt_ingress_'+format(f['originalVA'],'x'),kind='code',alignment=2,capture_role='conditional_original_execution_union_no_canonical_provider')
        for old in baseline['allocations'].values():assert max(f['originalVA'],old['originalVA'])>=min(f['end_exclusive'],old['originalVA']+old['bytes'])
    code_bytes=sum(f['bytes']for f in fragments);assert code_bytes==closure['total_unique_new_bytes']
    readonly=[]
    for va,count,relative in [(0x1a6a4,20,True),(0x19dd4,12,False)]:
        readonly.append(dict(name='.rodata.tsl9v4160.gatt_ingress_'+format(va,'x'),originalVA=va,end_exclusive=va+count,bytes=count,sha256=SHA(source[va-0x8000:va-0x8000+count]),kind='RO',alignment=4,pre_relocation_sha256=SHA(bytes(count)if relative else source[va-0x8000:va-0x8000+count]),initial_bytes_are_symbolic_expression_zeros=relative,capture_role='finite_dispatch_table'if relative else'conditional_exact12_source_copy_window_no_original_object_claim'))
    for r in readonly:
        assert all(max(r['originalVA'],a['originalVA'])>=min(r['end_exclusive'],a['originalVA']+a['bytes'])for a in baseline['allocations'].values())
    fragments+=readonly
    providers=[]
    for s in elf.symbols:
        if s['bind']==1 and 0<s['index']<len(elf.sections):
            sec=elf.sections[s['index']]['name']
            if sec in baseline['allocations']:
                providers.append(dict(name=s['name'],originalVA=baseline['allocations'][sec]['originalVA']+s['value'],section=sec,section_value=s['value'],elf_type=s['type'],size=s['size'],bind=1))
    oldcfg_path=PROJECT/'evidence/conditional-runtime-cfg.json';oldcfg_sha='ab1fd505f1e6de0e76d1cc27a5ee2e09c4492bd2cf8573c4941400bd42f42c08'
    assert SHA(oldcfg_path.read_bytes())==oldcfg_sha;oldcfg=json.loads(oldcfg_path.read_text())
    views=[]
    # Recheck actual original instruction boundaries for any old interior use.
    boundaries=set()
    for name,a in baseline['allocations'].items():
        if a['kind']!='code':continue
        pc=a['originalVA']
        while pc<a['originalVA']+a['bytes']:
            boundaries.add(pc);half=int.from_bytes(source[pc-0x8000:pc-0x8000+2],'little');pc+=4 if half&3==3 else 2
        assert pc==a['originalVA']+a['bytes']
    labels={pc:'.Lgatt_ingress_'+format(pc,'08x')for pc in instructions}
    helpers={pc:'__tsl9v4160_gatt_code_'+format(pc,'x')for pc in entries}
    external={};reference_ledger=[];relocs=[]
    canonical16=oldcfg['canonical16_required_to_remain_UND']
    readonly_names={r['originalVA']:'__tsl9v4160_gatt_address_'+format(r['originalVA'],'x')for r in readonly}
    def reference(va,role):
        if va in readonly_names:return readonly_names[va],va,0
        if va in labels:return labels[va],va,0
        # Original31 identities may never be resolved through same-VA storage.
        original=[n for n,v in und.items()if v==va]
        if original:name=sorted(original)[0];base=va;addend=0;identity='original_canonical_identity_preserved_UND';contract=[]
        else:
            real=[]
            if 0x20004000<=va<0x20004000+35160:real=[p for p in providers if p['name']=='__tsl9v4160_ram']
            if not real:real=[p for p in providers if p['originalVA']==va]
            if not real:real=[p for p in providers if p['size']and p['originalVA']<va<p['originalVA']+p['size']]
            if real:
                p=sorted(real,key=lambda p:(p['name']!='__tsl9v4160_ram'if va>=0x20000000 else p['elf_type']!=2,p['size'],p['name']))[0]
                name=p['name'];base=p['originalVA'];addend=va-base;contract=[p]
                if role=='direct_control_target':assert va in boundaries
                identity='existing_actual_RAM_carrier_address_reference'if name=='__tsl9v4160_ram'else('existing_code_section_relative_view_no_storage'if name.startswith('__tsl9v4160_existing_code_')else'existing_actual_section_relative_provider_reference')
            else:
                name='__tsl9v4160_conditional_'+('dependency_'if role=='direct_control_target'else'address_')+format(va,'x');base=va;addend=0;contract=[]
                identity='conditional_direct_dependency_not_proved_current_reachable'if role=='direct_control_target'else'conditional_materialized_address_no_original_type_or_extent'
        if name not in external:external[name]=dict(originalVA=base,role=identity,reference_roles=[],referenced_original_VAs=[],existing_actual_provider_contract=contract,numeric_binding_is_provider=False)
        m=external[name];assert m['originalVA']==base and m['role']==identity
        if role not in m['reference_roles']:m['reference_roles'].append(role)
        if va not in m['referenced_original_VAs']:m['referenced_original_VAs'].append(va)
        reference_ledger.append(dict(target=va,symbol=name,provider_originalVA=base,addend=addend,role=role,identity=identity,actual_provider=contract))
        return name,base,addend
    def section(pc):return next(f for f in fragments if f['originalVA']<=pc<f['end_exclusive'])
    def add(pc,typ,num,target,base,addend=0):
        f=section(pc);relocs.append(dict(section=f['name'],originalPC=pc,offset=pc-f['originalVA'],type=typ,type_number=num,target=target,target_originalVA=base,addend=addend,final_original_target=base+addend))
    controls=[c for c in t['conditional_direct_controls']if c['sourcePC']in primary_instructions]+closure['direct_controls']
    for c in controls:
        pc=c['sourcePC'];n=instructions[pc];bits=int.from_bytes(bytes.fromhex(n['raw_hex']),'little')
        if n['bytes']==4:typ,num=('R_RISCV_JAL',17)if bits&127==0x6f else('R_RISCV_BRANCH',16)
        else:typ,num=('R_RISCV_RVC_JUMP',45)if bits>>13 in(1,5)else('R_RISCV_RVC_BRANCH',44)
        name,base,a=reference(c['target'],'direct_control_target');add(pc,typ,num,name,base,a)
    pairs=[p for p in t['normal_PCREL_pairs']if p['highPC']in primary_instructions]+closure['normal_PCREL_pairs']
    for p in pairs:
        name,base,a=reference(p['target'],'PC_relative_materialized_address_or_load_store');add(p['highPC'],'R_RISCV_PCREL_HI20',23,name,base,a)
        add(p['lowPC'],'R_RISCV_PCREL_LO12_S'if p['low_type']=='S'else'R_RISCV_PCREL_LO12_I',25 if p['low_type']=='S'else 24,labels[p['highPC']],p['highPC'])
    assert len(pairs)==len(closure['normal_PCREL_pairs']) and len(relocs)==len(controls)+2*len(pairs)
    symbols=[dict(name=name,originalVA=pc,type='NOTYPE',elf_type=0,size=0,section=section(pc)['name'],role='private_conditional_execution_storage_identity_no_C_function_type')for pc,name in sorted(helpers.items())]
    for r in readonly:
        symbols.append(dict(name='__tsl9v4160_gatt_readonly_'+format(r['originalVA'],'x'),originalVA=r['originalVA'],type='OBJECT',elf_type=1,size=r['bytes'],section=r['name'],role='finite_observed_RO_carrier_not_original_object_extent'))
        symbols.append(dict(name=readonly_names[r['originalVA']],originalVA=r['originalVA'],type='NOTYPE',elf_type=0,size=0,section=r['name'],role='private_RO_address_view_no_original_object_claim'))
    expressions=[]
    dispatch=next(d for d in closure['finite_dispatches']if d['base_originalVA']==0x1a6a4)
    for entry in dispatch['entries']:
        name,base,a=reference(entry['target'],'relative32_target_operand');pc=entry['word_originalVA'];add(pc,'R_RISCV_ADD32',35,name,base,a);add(pc,'R_RISCV_SUB32',39,readonly_names[0x1a6a4],0x1a6a4)
        expressions.append(dict(section=section(pc)['name'],offset=pc-0x1a6a4,originalPC=pc,initial_u32=0,target_symbol=name,target_originalVA=base,target_addend=a,base_symbol=readonly_names[0x1a6a4],base_originalVA=0x1a6a4,base_addend=0,original_u32=entry['original_u32'],original_target=entry['target'],required_same_site_type_numbers=[35,39],finite_consumer_domain=True))
    fixed_dispatch=next(d for d in closure['finite_dispatches']if d['base_originalVA']==0x1a58c)
    old_ro_name='.rodata.tsl9v4160.observed_fragment_1a547';old_ro=elf.byname[old_ro_name];old_provider=elf.symbol['__tsl9v4160_observed_fragment_1a547'];assert old_ro['size']==old_provider['size']==191 and old_provider['type']==1 and old_ro['flags']==2
    fixed_table=dict(name='existing_original_VA_fixed_table_1a58c',originalVA=0x1a58c,bytes=28,base_symbol=old_provider['name'],old_carrier_sha256=SHA(old_ro['data']),sha256=SHA(source[0x1a58c-0x8000:0x1a5a8-0x8000]),base_provider_originalVA=0x1a547,base_addend=0x45,section=old_ro_name,section_offset=0x45,sourcePC=0x126e6,read_domain=list(range(7)),read_width=4,entries=fixed_dispatch['entries'],new_storage=False,new_RELA_emitted=False,existing_table_RELA_count=0,original_VA_numeric_witness_required=True,generic_target_minus_base_relocation_obligation_closed=False,arbitrary_relocation_safe=False,critical_CFG=dict(raw_closure_sha256=SHA(TRIAGE.read_bytes()),fresh_index_readPC=0x126a8,index_normalization_PCs=[0x126ae,0x126b0],unsigned_guard_PC=0x126b4,highPC=0x126b8,lowPC=0x126bc,index_scale_PC=0x126c0,word_read_PC=0x126c4,base_add_PC=0x126dc,JR_PC=0x126e6))
    tab=next(x for x in elf.sections if x['type']==2);si=next(i for i,x in enumerate(elf.symbols)if x['name']==old_provider['name']);visibility=elf.raw[tab['offset']+16*si+13];assert visibility==0
    required_old_RO=[dict(section=old_ro_name,originalVA=0x1a547,bytes=191,sha256=SHA(old_ro['data']),section_type=1,flags=2,baseline_receipt_sha256=BASE_SHA,baseline_actual_object_sha256=SHA(elf.raw),existing_RELA_count=sum(x['section']==old_ro_name for x in elf.relocations),symbols=[dict(name=old_provider['name'],elf_type=1,bind=1,size=191,section_value=0,visibility=visibility)])]
    indirect={s['sourcePC']:s for g in graphs for s in g['unknown_indirect_sites']}
    cfg=dict(schema='ID2966-GATT-ingress-cfg-proof-v1',passed=True,source=t['source'],baseline_receipt=str(BASE),baseline_receipt_sha256=BASE_SHA,baseline_actual_object=str(Path(baseline['modes']['c']['integrated_object'])),baseline_actual_object_sha256=SHA(elf.raw),existing_allocations=baseline['allocations'],evidence_pins=[dict(path=str(TRIAGE),sha256=SHA(TRIAGE.read_bytes()))],graphs=graphs,instructions=[instructions[pc]for pc in sorted(instructions)],physical_fragments=fragments,baseline_real_symbols=providers,original_canonical_undefined_symbols=und,canonical16_required_to_remain_UND=canonical16,source_entry_admissibility='conditional OTA handler and original necessary dependencies; no resident invocation or C ABI proof',conditional_reference_ledger=reference_ledger,normal_PCREL_pairs=pairs,conditional_direct_controls=controls,special_AUIPC=[p for p in t['special_AUIPC']if p['highPC']in primary_instructions]+closure['special_AUIPC'],unresolved_indirect_sites=[indirect[pc]for pc in sorted(indirect)],native_allocation_selection='conditional OTA handler and necessary original direct dependencies, no hole fill; shared physical instruction bytes once',requested_conditional_entries=ENTRIES,necessary_direct_dependency_entries=[v for v in closure['all_dependency_entries']if v not in [0x13f36,0x13f88]],additional_conditional_callback_seeds=closure['additional_conditional_callback_seeds'],network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
    assert not cfg['special_AUIPC']
    pin_paths=[W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/flash-reachability/flash-route.json',W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/flash-reachability/inspect-flash-route.py',W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/protocol-review/review.json',W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/protocol-review/review-protocol.py',oldcfg_path]
    for path in pin_paths:cfg['evidence_pins'].append(dict(path=str(path),sha256=SHA(path.read_bytes())))
    contract_dir=HERE.parent/'protocol-review';consumer_pins={'contract.json':'5926c7be49df29165fce3396979e30249ccce6325ec21828b990bf615362a2b6','prove-ingress.py':'02a1118de1bdd29f0f41ffd5fd616e9acb94ec328337e4825fe5f2b584eabd1c'}
    for name,digest in consumer_pins.items():
        path=contract_dir/name;assert SHA(path.read_bytes())==digest;cfg['evidence_pins'].append(dict(path=str(path),sha256=digest))
    consumer=json.loads((contract_dir/'contract.json').read_text());assert consumer['passed']and consumer['known_guard_ingress']['producer_raw_graph_sha256']==SHA(TRIAGE.read_bytes())
    for d in consumer['finite_dispatches']:
        own=next(x for x in closure['finite_dispatches']if x['base_originalVA']==d['base_originalVA']);assert len(own['entries'])==len(d['entries'])
        assert all(a['target']==b['target']and a['original_u32']==b['raw_u32']for a,b in zip(own['entries'],d['entries']))
    cp=consumer['copy_request'];assert cp['source']==0x19dd4 and cp['length']==12 and cp['source_sha256']==SHA(source[0x19dd4-0x8000:0x19de0-0x8000])and not cp['current620_storage']
    certificate=dict(path=str(contract_dir/'contract.json'),sha256=consumer_pins['contract.json'],producer_case_CFG_separate=True)
    cfg['independent_dispatch_and_copy_consumer_certificate']=certificate
    cfg['conditional_copy_source_contract']=cp
    fixed_table['critical_consumer_certificate']=certificate
    cfg['existing_code_views']=views
    cfg['existing_original_VA_fixed_tables']=[fixed_table]
    cfg['new_relative32_expressions']=expressions
    cfg['generic_relocation_obligations_closed']=False
    cfg['upstream_resident_GATT_record_consumption_proved']=False
    cfg['source_entry_admissibility']='888C/14056 conditional receiver command CFG, necessary direct callees, and two conditional9124 registry callbacks; no resident invocation or C ABI proof'
    cfg['native_allocation_selection']='original reachable instructions only; no overlap with614 existing allocations; oldactual same-physical-section instruction boundary providers'
    gp=[]
    for pc,n in sorted(instructions.items()):
        v=int.from_bytes(bytes.fromhex(n['raw_hex']),'little')
        if n['bytes']==4 and v&127 in(3,0x13,0x23)and v>>15&31==3:
            imm=((v>>25<<5)|(v>>7&31))if v&127==0x23 else v>>20;imm=imm-4096 if imm&2048 else imm
            gp.append(dict(originalPC=pc,raw_hex=n['raw_hex'],offset=imm,numeric_address=0x20004000+imm,disassembly=n['disassembly'],runtime_value_unknown=True))
    impact=dict(new_direct_targets_into_existing_anchor_consumer=[c for c in controls if 0xf9ec<=c['target']<0xfa24],new_materializations_into_existing_anchor_consumer=[p for p in pairs if 0xf9ec<=p['target']<0xfa24],new_1AB58_materializations=[p for p in pairs if p['target']==0x1ab58],new_relative32_expressions=[],new_indirect_targets_unknown=True,arbitrary_RAM_alias_or_dynamic_incoming_closed=False)
    cfg['existing_data_anchor_static_impact']=impact;cfg['GP_relative_accesses']=gp
    (HERE/'cfg-proof.json').write_text(json.dumps(cfg,indent=2)+'\n')
    asm=['.option push','.option norelax']
    for f in fragments:
        asm+=['.section '+f['name']+',"ax",@progbits','.balign 2']
        if f['kind']=='RO':
            va=f['originalVA'];obj='__tsl9v4160_gatt_readonly_'+format(va,'x');addr=readonly_names[va]
            asm[-2]='.section '+f['name']+',"a",@progbits';asm[-1]='.balign 4'
            asm+=['.globl '+obj,'.type '+obj+',@object',obj+':','.globl '+addr,'.type '+addr+',@notype',addr+':']
            if f['initial_bytes_are_symbolic_expression_zeros']:
                for x in expressions:
                    if x['section']!=f['name']:continue
                    label='.Lgatt_relative_'+format(x['originalPC'],'x');asm+=[label+':','.4byte 0']
                    for r in relocs:
                        if r['originalPC']==x['originalPC']:asm+=['.reloc '+label+','+r['type']+','+r['target']+(' + '+str(r['addend'])if r['addend']else'')]
            else:asm+=['.byte '+','.join(str(v)for v in source[va-0x8000:va-0x8000+f['bytes']])]
            asm+=['.size '+obj+','+str(f['bytes']),'.size '+addr+',0'];continue
        for pc,n in sorted(instructions.items()):
            if not f['originalVA']<=pc<f['end_exclusive']:continue
            if pc in helpers:asm+=['.globl '+helpers[pc],'.type '+helpers[pc]+',@notype',helpers[pc]+':']
            asm+=[labels[pc]+':',('.2byte 'if n['bytes']==2 else'.4byte ')+hex(int.from_bytes(bytes.fromhex(n['raw_hex']),'little'))+' # original PC '+hex(pc)]
            for r in relocs:
                if r['originalPC']==pc:asm.append('.reloc '+labels[pc]+','+r['type']+','+r['target']+(' + '+str(r['addend'])if r['addend']else''))
        for pc,name in helpers.items():
            if f['originalVA']<=pc<f['end_exclusive']:asm.append('.size '+name+',0')
    asm.append('.option pop');src=HERE/'src';src.mkdir(exist_ok=True)
    (src/'gatt_ingress_native.c').write_text('#include "gatt_ingress_native.h"\n/* Conditional original GATT command execution storage and necessary dependencies; no original canonical/ABI providers. */\n__asm__(\n'+'\n'.join('    '+json.dumps(line+'\n')for line in asm)+'\n);\n')
    (src/'gatt_ingress_native.h').write_text('#ifndef TSL9_V4160_GATT_INGRESS_NATIVE_H\n#define TSL9_V4160_GATT_INGRESS_NATIVE_H\n/* ELF NOTYPE byte-storage identities only; no C-callable function signatures. */\n#ifdef __cplusplus\nextern "C" {\n#endif\n'+''.join('extern const unsigned char '+x['name']+'[];\n'for x in symbols)+'#ifdef __cplusplus\n}\n#endif\n#endif\n')
    (HERE/'component.ld').write_text('/* ADDRESS-WITNESS ONLY; not firmware. */\nSECTIONS {\n'+''.join(f['name']+' '+hex(f['originalVA'])+' : { KEEP(*('+f['name']+')) }\n'for f in sorted(fragments,key=lambda f:f['originalVA']))+'/DISCARD/ : { *(.comment) *(.note*) }\n}\n')
    (HERE/'address-witness.ld').write_text('/* Numeric addresses are not implementations. */\n'+''.join(name+' = '+hex(meta['originalVA'])+';\n'for name,meta in sorted(external.items())))
    plan=dict(schema='ID2966-GATT-ingress-native-plan-v1',source_firmware_sha256=t['source']['sha256'],CFG_review_sha256=SHA((HERE/'cfg-proof.json').read_bytes()),baseline_receipt_sha256=BASE_SHA,sections=fragments,defined_symbols=symbols,relocations=sorted(relocs,key=lambda r:r['originalPC']),local_labels=[dict(name=n,originalVA=pc)for pc,n in sorted(labels.items())],expected_undefined_symbols=external,allocated_bytes=code_bytes+32,code_bytes=code_bytes,RO_bytes=32,section_count=len(fragments),entry_count=0,conditional_execution_fragment_count=len(entries),requested_conditional_entry_count=2,necessary_direct_dependency_entries=[v for v in closure['all_dependency_entries']if v not in [0x13f36,0x13f88]],additional_conditional_callback_seeds=closure['additional_conditional_callback_seeds'],total_direct_control_relocations=len(controls),PCREL_pair_count=len(pairs),PCREL_pairs=pairs,relative32_expressions=expressions,existing_code_views=views,required_existing_code_storage=[],fixed_layout_fallthrough_contracts=[],required_existing_readonly_storage=required_old_RO,observed_readonly_domains=[dict(name='conditional_source_copy_19dd4',originalVA=0x19dd4,read_width=1,read_offsets=list(range(12)),original_C_same_object_proved=False),dict(name='relative_dispatch_1a6a4',originalVA=0x1a6a4,read_width=4,read_offsets=list(range(0,20,4)),original_C_same_object_proved=False)],canonical_symbols_required_to_remain_UND=canonical16,all_original_baseline_UND_required_to_remain_UND=sorted(und),canonical_provider_count=0,original_canonical_identities_implemented=False,source_C_ABI_proved=False,full_original_function_extent_proved=False,new_RAM_allocated=False,new_RAM_views=[],dynamic_pointer_obligations=dict(unresolved_indirect_sites=cfg['unresolved_indirect_sites'],runtime_pointer_values_lifetime_and_resident_ABI_proved=False),network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
    plan['independent_dispatch_and_copy_consumer_certificate']=certificate
    plan['conditional_copy_source_contract']=cp
    plan['existing_original_VA_fixed_tables']=[fixed_table]
    plan['generic_relocation_obligations_closed']=False
    plan['component_layout_contract']='original_VA_fixed; existing7word dispatch table has no symbolic target-base RELA'
    plan['GP_RAM_contract']=dict(required_GP=0x20004000,parent_carrier='__tsl9v4160_ram[35160]',new_RAM_allocated=False,sites=gp,runtime_values_unknown=True)
    plan['existing_data_anchor_static_impact']=impact
    (HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps(dict(code=code_bytes,RO=32,sections=len(fragments),instructions=len(instructions),NOTYPE_helpers=len(entries),NOTYPE_globals=sum(x['elf_type']==0 for x in symbols),OBJECT_globals=sum(x['elf_type']==1 for x in symbols),FUNC=0,controls=len(controls),PCREL_pairs=len(pairs),relocations=len(relocs),standalone_UND=len(external),new_unprovided={n:m['originalVA']for n,m in external.items()if not m['existing_actual_provider_contract']},actual_provider_references=len([m for m in external.values()if m['existing_actual_provider_contract']]),indirect=len(cfg['unresolved_indirect_sites']))))

if __name__=='__main__':main()
