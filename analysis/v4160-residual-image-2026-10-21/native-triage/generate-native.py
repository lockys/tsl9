"""Conditional original execution storage; original canonical identities remain UND."""
from pathlib import Path
import hashlib,json,runpy,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup'
SHA=lambda b:hashlib.sha256(b).hexdigest()
BASE=PROJECT/'build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json'
BASE_SHA='8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852'
TRIAGE=HERE/'conditional-bodies.json'

def main():
    assert SHA(BASE.read_bytes())==BASE_SHA
    baseline=json.loads(BASE.read_text());closure_path=TRIAGE;closure=json.loads(TRIAGE.read_text());assert closure['passed']
    t=dict(source=closure['source'],normal_PCREL_pairs=[],conditional_direct_controls=[],special_AUIPC=[])
    source=Path(t['source']['path']).read_bytes();assert SHA(source)==t['source']['sha256']
    assert baseline['passed']and len(baseline['allocations'])==638
    ELF=runpy.run_path(str(PROJECT/'verify.py'))['ELF'];elf=ELF(Path(baseline['modes']['c']['integrated_object']));witness=ELF(BASE.parent/'c/ADDRESS-WITNESS-ONLY.elf')
    assert SHA(elf.raw)==baseline['modes']['c']['integrated_sha256']and len(elf.relocations)==8083
    und={n:witness.symbol[n]['value']for n in baseline['modes']['c']['undefined_symbols']};assert len(und)==31
    primary_instructions={};primary_graphs=[];graphs=closure['graphs'];instructions={n['va']:n for g in graphs for n in g['instructions']}
    ENTRIES=[0x85c8,0x8b90];entries=closure['all_dependency_entries'];fragments=[]
    for pc,n in sorted(instructions.items()):
        if not fragments or fragments[-1]['end_exclusive']!=pc:fragments.append(dict(originalVA=pc,end_exclusive=pc+n['bytes']))
        else:fragments[-1]['end_exclusive']=pc+n['bytes']
    for f in fragments:
        f.update(bytes=f['end_exclusive']-f['originalVA'],sha256=SHA(source[f['originalVA']-0x8000:f['end_exclusive']-0x8000]),name='.text.tsl9v4160.residual_callbacks_'+format(f['originalVA'],'x'),kind='code',alignment=2,capture_role='conditional_original_execution_union_no_canonical_provider')
        for old in baseline['allocations'].values():assert max(f['originalVA'],old['originalVA'])>=min(f['end_exclusive'],old['originalVA']+old['bytes'])
    code_bytes=sum(f['bytes']for f in fragments);assert code_bytes==318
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
    labels={pc:'.Lresidual_callbacks_'+format(pc,'08x')for pc in instructions}
    helpers={pc:'__tsl9v4160_residual_code_'+format(pc,'x')for pc in entries}
    external={};reference_ledger=[];relocs=[]
    canonical16=oldcfg['canonical16_required_to_remain_UND']
    def reference(va,role):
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
    assert len(pairs)==0 and len(relocs)==len(controls)+2*len(pairs)
    symbols=[dict(name=name,originalVA=pc,type='NOTYPE',elf_type=0,size=0,section=section(pc)['name'],role='private_conditional_execution_storage_identity_no_C_function_type')for pc,name in sorted(helpers.items())]
    indirect={s['sourcePC']:s for g in graphs for s in g['unknown_indirect_sites']}
    cfg=dict(schema='ID2966-residual-callbacks-cfg-proof-v1',passed=True,source=t['source'],baseline_receipt=str(BASE),baseline_receipt_sha256=BASE_SHA,baseline_actual_object=str(Path(baseline['modes']['c']['integrated_object'])),baseline_actual_object_sha256=SHA(elf.raw),existing_allocations=baseline['allocations'],evidence_pins=[dict(path=str(TRIAGE),sha256=SHA(TRIAGE.read_bytes()))],graphs=graphs,instructions=[instructions[pc]for pc in sorted(instructions)],physical_fragments=fragments,baseline_real_symbols=providers,original_canonical_undefined_symbols=und,canonical16_required_to_remain_UND=canonical16,source_entry_admissibility='conditional role record-entry machine storage; no resident invocation or C ABI proof',conditional_reference_ledger=reference_ledger,normal_PCREL_pairs=pairs,conditional_direct_controls=controls,special_AUIPC=[p for p in t['special_AUIPC']if p['highPC']in primary_instructions]+closure['special_AUIPC'],unresolved_indirect_sites=[indirect[pc]for pc in sorted(indirect)],native_allocation_selection='conditional record-entry reachable machine instructions only; no hole fill or duplicated original storage',requested_conditional_entries=ENTRIES,necessary_direct_dependency_entries=[v for v in closure['all_dependency_entries']if v not in ENTRIES],additional_conditional_callback_seeds=closure['additional_conditional_callback_seeds'],network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
    assert not cfg['special_AUIPC']
    pin_paths=[W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/flash-reachability/flash-route.json',W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/flash-reachability/inspect-flash-route.py',W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/protocol-review/review.json',W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/protocol-review/review-protocol.py',oldcfg_path]
    for path in pin_paths:cfg['evidence_pins'].append(dict(path=str(path),sha256=SHA(path.read_bytes())))
    record_dir=HERE.parent/'registration-contract';record_pins={'contract.json':'58643b60e35a8f8d2af156c2d23e6c2484947fbac1b76312c943f213fcf8c5f9','prove-registration.py':'96b3c990971ea736c1837865993df57f521ebd9bb6061f937c7e0f7639099c7e','candidate-layout.c':'43414db7d919a728186f4f34e7578513f43e0f1e504ce185a49c98036a9fc702'}
    for name,digest in record_pins.items():
        path=record_dir/name;assert SHA(path.read_bytes())==digest;cfg['evidence_pins'].append(dict(path=str(path),sha256=digest))
    record=json.loads((record_dir/'contract.json').read_text());assert record['passed']and record['baseline']['sha256']==BASE_SHA
    assert record['record_words']['role_19de0']==[0x8b90,0,0x85c8]and record['candidate_header']['actual_target_ROM_ABI_proved']is False
    rr=next(r for r in record['records']if r['originalVA']==0x19de0);assert rr['canonical_UND']and not rr['original_ROM_read_domain_proved']and not rr['original_object_extent_proved']
    assert rr['actual_materializations'][0]['HI_PC']==0x887a and rr['actual_materializations'][0]['LOW_PC']==0x887e
    caller=next(r for r in record['calls']if r['PC']==0x8884);assert caller['nominal_slot']==0x401a4 and caller['args']['a1']==0 and caller['args']['a2']==0x19de0
    certificate=dict(path=str(record_dir/'contract.json'),sha256=record_pins['contract.json'],source_record=0x19de0,source_words=[0x8b90,0,0x85c8],registration_HI_PC=0x887a,registration_LOW_PC=0x887e,registration_indirect_call_PC=0x8884,nominal_ROM_slot=0x401a4,original_resident_callback_consumption_proved=False,original_callback_ABI_proved=False,source_table_full_extent_proved=False)
    cfg['conditional_record_entry_certificate']=certificate
    negative_path=HERE/'admission-and-negatives.json';negative=json.loads(negative_path.read_text());assert negative['inventory_sha256']==SHA((HERE/'ingress-inventory.json').read_bytes())and negative['admitted_entries']==ENTRIES
    cfg['evidence_pins'].append(dict(path=str(negative_path),sha256=SHA(negative_path.read_bytes())))
    cfg['existing_code_views']=views
    cfg['original_resident_role_record_consumption_proved']=False
    cfg['source_entry_admissibility']='19DE0 raw record points to85C8 and8B90; execution is conditional on original resident consuming those fields. Candidate SDK callback layout is not original resident invocation or C ABI proof'
    cfg['native_allocation_selection']='two conditional record-sourced execution bodies; no overlap with638 existing allocations; all direct dependencies are actual existing providers'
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
        for pc,n in sorted(instructions.items()):
            if not f['originalVA']<=pc<f['end_exclusive']:continue
            if pc in helpers:asm+=['.globl '+helpers[pc],'.type '+helpers[pc]+',@notype',helpers[pc]+':']
            asm+=[labels[pc]+':',('.2byte 'if n['bytes']==2 else'.4byte ')+hex(int.from_bytes(bytes.fromhex(n['raw_hex']),'little'))+' # original PC '+hex(pc)]
            for r in relocs:
                if r['originalPC']==pc:asm.append('.reloc '+labels[pc]+','+r['type']+','+r['target']+(' + '+str(r['addend'])if r['addend']else''))
        for pc,name in helpers.items():
            if f['originalVA']<=pc<f['end_exclusive']:asm.append('.size '+name+',0')
    asm.append('.option pop');src=HERE/'src';src.mkdir(exist_ok=True)
    (src/'residual_callbacks_native.c').write_text('#include "residual_callbacks_native.h"\n/* Conditional original record-sourced execution storage; no original canonical/ABI providers. */\n__asm__(\n'+'\n'.join('    '+json.dumps(line+'\n')for line in asm)+'\n);\n')
    (src/'residual_callbacks_native.h').write_text('#ifndef TSL9_V4160_RESIDUAL_CALLBACKS_NATIVE_H\n#define TSL9_V4160_RESIDUAL_CALLBACKS_NATIVE_H\n/* ELF NOTYPE byte-storage identities only; no C-callable function signatures. */\n#ifdef __cplusplus\nextern "C" {\n#endif\n'+''.join('extern const unsigned char '+name+'[];\n'for _,name in sorted(helpers.items()))+'#ifdef __cplusplus\n}\n#endif\n#endif\n')
    (HERE/'component.ld').write_text('/* ADDRESS-WITNESS ONLY; not firmware. */\nSECTIONS {\n'+''.join(f['name']+' '+hex(f['originalVA'])+' : { KEEP(*('+f['name']+')) }\n'for f in fragments)+'/DISCARD/ : { *(.comment) *(.note*) }\n}\n')
    (HERE/'address-witness.ld').write_text('/* Numeric addresses are not implementations. */\n'+''.join(name+' = '+hex(meta['originalVA'])+';\n'for name,meta in sorted(external.items())))
    plan=dict(schema='ID2966-residual-callbacks-native-plan-v1',source_firmware_sha256=t['source']['sha256'],CFG_review_sha256=SHA((HERE/'cfg-proof.json').read_bytes()),baseline_receipt_sha256=BASE_SHA,sections=fragments,defined_symbols=symbols,relocations=sorted(relocs,key=lambda r:r['originalPC']),local_labels=[dict(name=n,originalVA=pc)for pc,n in sorted(labels.items())],expected_undefined_symbols=external,allocated_bytes=code_bytes,code_bytes=code_bytes,RO_bytes=0,section_count=len(fragments),entry_count=0,conditional_execution_fragment_count=len(entries),requested_conditional_entry_count=2,necessary_direct_dependency_entries=[v for v in closure['all_dependency_entries']if v not in ENTRIES],additional_conditional_callback_seeds=closure['additional_conditional_callback_seeds'],total_direct_control_relocations=len(controls),PCREL_pair_count=len(pairs),PCREL_pairs=pairs,relative32_expressions=[],existing_code_views=views,required_existing_code_storage=[],fixed_layout_fallthrough_contracts=[],required_existing_readonly_storage=[],observed_readonly_domains=[],canonical_symbols_required_to_remain_UND=canonical16,all_original_baseline_UND_required_to_remain_UND=sorted(und),canonical_provider_count=0,original_canonical_identities_implemented=False,source_C_ABI_proved=False,full_original_function_extent_proved=False,new_RAM_allocated=False,new_RAM_views=[],dynamic_pointer_obligations=dict(unresolved_indirect_sites=cfg['unresolved_indirect_sites'],runtime_pointer_values_lifetime_and_resident_ABI_proved=False),network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
    plan['conditional_record_entry_certificate']=certificate
    plan['nonadmitted_gap_inventory']=dict(path=str(negative_path),sha256=SHA(negative_path.read_bytes()),nonadmitted_bytes=1720)
    plan['GP_RAM_contract']=dict(required_GP=0x20004000,parent_carrier='__tsl9v4160_ram[35160]',new_RAM_allocated=False,sites=gp,runtime_values_unknown=True)
    plan['existing_data_anchor_static_impact']=impact
    (HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps(dict(code=code_bytes,RO=0,sections=len(fragments),instructions=len(instructions),NOTYPE_helpers=len(entries),FUNC=0,controls=len(controls),PCREL_pairs=len(pairs),relocations=len(relocs),standalone_UND=len(external),new_unprovided={n:m['originalVA']for n,m in external.items()if not m['existing_actual_provider_contract']},actual_provider_references=len([m for m in external.values()if m['existing_actual_provider_contract']]),indirect=len(cfg['unresolved_indirect_sites']))))

if __name__=='__main__':main()
