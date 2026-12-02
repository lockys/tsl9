"""Read actual ELF/source/probe only; no linking, target execution or mutation."""
import argparse,collections,hashlib,json,runpy,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
STAGE=W/'exports/v4160-residual-entry-stage.json'
READER=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
DECODER=W/'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/gap-code/check-gap.py'
PROBE=HERE.parent/'section-binding-probe/b7d9e2da60a1460aba8460f525f64b05/probe.json'
PROBE_SCRIPT=W/'scripts/probe-v4160-section-bindings.py'
POLICY=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/reconstruction-contract/README.md'
OLD_GATE=ROOT/'verify-residual-entry-extension.py'
TARGETS=[0x901A,0xB0D0,0x11442,0x119C8,0x17476,0x174EE,0x1979A,0x197BE,0x197F0,0x1995C]
SITES={0x901A:0x909A,0xB0D0:0xB128,0x11442:0x12632,0x119C8:0x12546,0x17476:0x1760C,0x174EE:0x17644,0x1979A:0x19A76,0x197BE:0x19A80,0x197F0:0x19A92,0x1995C:0x19B26}
TASK_CALLS={0x901A:0x90A2,0xB0D0:0xB130,0x11442:0x1263A,0x119C8:0x1254E,0x17476:0x17614,0x1995C:0x19B2E}
CONTEXT_NAMES=['901a','b0d0','11442','119c8','17476','174ee','ble_config','1995c','config-prefix-helper','config-resident-transfer']
sha=lambda b:hashlib.sha256(b).hexdigest();load=lambda p:json.loads(p.read_bytes())
enc=lambda j:(json.dumps(j,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
rel=lambda p:Path(p).resolve().relative_to(W).as_posix()
sx=lambda x,n:x-(1<<n)if x&(1<<(n-1))else x

def derive():
    assert sha(READER.read_bytes())=='735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
    assert sha(DECODER.read_bytes())=='124f2676dbec9084a4ab8ad00ec583842e4e7d16b8418ed8b5d37f3a08fd92a0'
    assert sha(PROBE.read_bytes())=='a066bcb0fa2fb3f939630d6ebf8ad80344a05473bb67a5641a063ea4c6a57f0c'
    raw=FW.read_bytes();assert len(raw)==76800 and sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    stage=load(STAGE);receipt=Path(stage['receipt']);assert sha(receipt.read_bytes())==stage['receipt_sha256']=='69f33a420171620676b9beb9e01bcb68800a998764d820767330f11e2f64f074'
    r=load(receipt);alloc=r['allocations'];assert r['passed']and len(alloc)==660 and r['source_coverage_bytes']==76420
    parser=runpy.run_path(str(READER),run_name='sealed_ELF_reader_only');decoder=runpy.run_path(str(DECODER),run_name='sealed_width_decoder_only')
    objectpins={};before=None;witness=None
    for mode in('c','cpp'):
        p=Path(r['modes'][mode]['integrated_object']);wp=p.parent/'ADDRESS-WITNESS-ONLY.elf'
        assert sha(p.read_bytes())==r['modes'][mode]['integrated_sha256']and sha(wp.read_bytes())==r['modes'][mode]['numeric_witness_sha256']
        o=parser['elf'](p);w=parser['elf'](wp);assert o['kind']==1 and len(o['relas'])==8280 and len(parser['und'](o))==23
        objectpins[mode]=dict(object=rel(p),object_sha256=sha(p.read_bytes()),numeric_witness=rel(wp),numeric_witness_sha256=sha(wp.read_bytes()))
        if before is None:before=o;witness=w
    assert objectpins['c']['object_sha256']==objectpins['cpp']['object_sha256']and objectpins['c']['numeric_witness_sha256']==objectpins['cpp']['numeric_witness_sha256']
    original_addresses={n:parser['named'](witness,n)['value']for n in parser['und'](before)}
    starts=set(pc for a in alloc.values()if a['kind']=='code'for pc,n,v in decoder['words'](raw,a['originalVA'],a['originalVA']+a['bytes']))
    contexts={};ops={}
    for n in CONTEXT_NAMES:
        rows=load(HERE/('context-'+n+'.json'));contexts[n]=rows
        for x in rows:
            p=x['addr'];shown=bytes.fromhex(x['bytes']);assert p in starts and shown==raw[p-0x8000:p-0x8000+len(shown)]and len(shown)==x['size']
            if p in ops:assert ops[p]['bytes']==x['bytes']and ops[p]['size']==x['size']
            ops[p]=x
    # Map the original actual ELF records, rather than inferring references from names.
    rela_records={}
    for tab in before['sections']:
        if tab['type']!=4:continue
        owner=before['sections'][tab['info']]['name']
        for off in range(tab['offset'],tab['offset']+tab['size'],12):
            at,info,addend=struct.unpack_from('<IIi',before['raw'],off);sym=before['symbols'][info>>8]
            rela_records[(owner,at,info&255,sym['name'],addend)]=dict(ELF_file_offset=off,raw_RELA_hex=before['raw'][off:off+12].hex())
    hi_sites={alloc[x['section']]['originalVA']+x['offset']:x for x in before['relas']if x['type']==23}
    rows=[];bindingrows=[]
    for va in TARGETS:
        name=f'__tsl9v4160_address_{va:x}';sym=parser['named'](before,name)
        assert(sym['section'],sym['value'],sym['size'],sym['info'],sym['other'])==(0,0,0,16,0)
        refs=[x for x in before['relas']if x['symbol']['name']==name];assert len(refs)==1
        owner=[(n,a)for n,a in alloc.items()if a['kind']=='code'and a['originalVA']<=va<a['originalVA']+a['bytes']];assert len(owner)==1
        section,a=owner[0];offset=va-a['originalVA'];bs=before['byname'][section];ws=witness['byname'][section]
        assert ws['address']==a['originalVA']and ws['data']==raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
        assert va in starts
        private=parser['named'](before,f'__tsl9v4160_conditional_code_{va:x}')
        assert(private['section'],private['value'],private['size'],private['info'],private['other'])==(bs['index'],offset,0,16,0)
        x=refs[0];hi=alloc[x['section']]['originalVA']+x['offset'];assert hi==SITES[va]and x['type']==23 and x['addend']==0
        low=[z for z in before['relas']if z['type']in(24,25)and parser['norm'](before,z,alloc,original_addresses)==hi];assert len(low)==1
        lo=low[0];lowpc=alloc[lo['section']]['originalVA']+lo['offset'];assert lowpc==hi+4 and lo['type']==24 and lo['section']==x['section']
        assert lo['symbol']['section']==before['byname'][x['section']]['index']
        hw,lw=struct.unpack_from('<II',raw,hi-0x8000);rd=(hw>>7)&31
        assert hw&127==0x17 and lw&127==0x13 and(lw>>12)&7==0 and(lw>>15)&31==rd==(lw>>7)&31
        source_value=(hi+sx(hw&0xfffff000,32)+sx(lw>>20,12))&0xffffffff
        assert source_value==original_addresses[name]==va==a['originalVA']+offset
        delta=(va-hi)&0xffffffff
        assert hw&0xfffff000==(delta+0x800)&0xfffff000 and lw&0xfff00000==(delta&0xfff)<<20
        width=4 if raw[va-0x8000]&3==3 else 2
        entry=dict(source_file_offset=va-0x8000,raw_instruction_hex=raw[va-0x8000:va-0x8000+width].hex(),instruction_width=width,verified_current_instruction_start=True,existing_private_anchor=private['name'],private_symbol_type=0,private_symbol_size=0,private_section_offset=offset,entire_current_owner_witness_bytes_match_original=True,original_C_function_extent_or_ABI_proved=False)
        if va in TASK_CALLS:
            call=TASK_CALLS[va];assert ops[call]['bytes']=='8297'and rd==10
            downstream=dict(kind='address_argument_to_unknown_indirect_callee',argument_register='a0',indirect_call_PC=call,indirect_call_raw_hex=ops[call]['bytes'],slot_load_PC=next(o['addr']for o in contexts[f'{va:x}']if o['opcode'].startswith('lw a5, 128(')),nominal_slot=0x40080,nominal_slot_requires_expected_saved_base_register=True,original_C_signature_required_by_the_HI_relocation=False,resident_invocation_or_ABI_proved=False)
        elif va==0x174EE:
            assert rd==15 and ops[0x1764C]['bytes']=='3ec8'and ops[0x17658]['bytes']=='0a85'and ops[0x1765A]['bytes']=='8297'
            downstream=dict(kind='pointer_saved_in_temporary_record_passed_to_unknown_indirect_callee',store_PC=0x1764C,store_raw_hex='3ec8',destination='SP+16',record_base_at_call='SP',record_pointer_setup_PC=0x17658,indirect_call_PC=0x1765A,nominal_slot=0x401C4,original_record_read_extent_or_lifetime_proved=False,resident_invocation_or_ABI_proved=False)
        else:
            pc,spoff,reg={0x1979A:(0x19A7E,72,'a4'),0x197BE:(0x19A88,76,'a4'),0x197F0:(0x19A9E,60,'a5')}[va]
            assert rd==({'a4':14,'a5':15}[reg])and ops[pc]['opcode']==f'sw {reg}, {spoff}(sp)'
            assert ops[0x19AEA]['opcode']=='addi a0, sp, 16'and ops[0x19AEC]['bytes']=='8297'and ops[0x19AE6]['opcode']=='lw a5, 164(a5)'
            downstream=dict(kind='pointer_saved_in_configuration_record_passed_to_unknown_indirect_callee',store_PC=pc,store_raw_hex=ops[pc]['bytes'],destination=f'SP+{spoff}',record_base_at_call='SP+16',record_offset=spoff-16,record_pointer_setup_PC=0x19AEA,indirect_call_PC=0x19AEC,nominal_slot=0x400A4,intervening_direct_helper_PC=0x19AB4,intervening_direct_helper_target=0x18F56,intervening_helper_does_not_call_resident=True,original_record_read_extent_or_lifetime_proved=False,resident_invocation_or_ABI_proved=False)
        source_record=rela_records[(x['section'],x['offset'],x['type'],name,0)]
        low_record=rela_records[(lo['section'],lo['offset'],lo['type'],lo['symbol']['name'],lo['addend'])]
        reference=dict(site=hi,section=x['section'],section_offset=x['offset'],type_number=23,type_name='R_RISCV_PCREL_HI20',addend=0,canonical_symbol_ELF_type=0,raw_HI_hex=raw[hi-0x8000:hi-0x8000+4].hex(),register=rd,**source_record,LOW=dict(site=lowpc,type_number=24,addend=lo['addend'],symbol=lo['symbol']['name'],symbol_section=lo['section'],own_HI_PC=hi,raw_LOW_hex=raw[lowpc-0x8000:lowpc-0x8000+4].hex(),**low_record))
        row=dict(canonical=name,originalVA=va,section=section,section_originalVA=a['originalVA'],section_bytes=a['bytes'],offset=offset,current_canonical=dict(ELF_type=0,size=0,bind=1,other=0,section='SHN_UNDEF',value=0),entry_source_evidence=entry,reference_sites=[reference],downstream=downstream,address_constant_provider_already_available=True,current_references_require_STT_FUNC_or_proven_C_ABI=False,retaining_UND_is_technically_required_for_these_address_references=False,retaining_UND_is_required_by_prior_frozen_policy=True,recommendation='explicit section-relative GLOBAL NOTYPE0 address-only binding; retain all behavior/ROM/lifetime unknowns',binding_math=dict(raw_source_value=source_value,proposed_section_base_plus_offset=va,current_numeric_witness_value=original_addresses[name],exact_same_pointer_bits=True))
        rows.append(row)
        bindingrows.append(dict(canonical=name,originalVA=va,section=section,offset=offset,elf_type=0,size=0,bind=1,other=0,reference_site=hi,low=lowpc,reference_sites=[reference],entry_source_evidence=entry,downstream_evidence=downstream,binding_role='original_instruction_address_constant_only',original_ROM_entry_or_ABI_proved=False))
    # Inspect the parent's real ET_REL linker probe independently. No linker is run here.
    probe=load(PROBE);out=Path(probe['object']);assert sha(out.read_bytes())==probe['output_sha256']=='9952f90244819aa224ccbfd2b3de951b62507d4e6557e7eb75be65fe9cab457f'
    assert probe['input_sha256']==objectpins['c']['object_sha256']
    after=parser['elf'](out);names={x['canonical']for x in rows};assert after['kind']==1 and len(after['relas'])==8280
    assert set(probe['bindings'])==names and len(parser['allocated'](after))==660
    for name,a in alloc.items():
        bs,ns=before['byname'][name],after['byname'][name]
        assert all(bs[k]==ns[k]for k in('type','flags','size','align','address','data'))
    for row in rows:
        s=parser['named'](after,row['canonical']);sec=after['byname'][row['section']]
        assert(s['section'],s['value'],s['type'],s['size'],s['bind'],s['other'])==(sec['index'],row['offset'],0,0,1,0)
        assert probe['bindings'][row['canonical']]==dict(section=row['section'],offset=row['offset'],originalVA=row['originalVA'])
    assert parser['symbol_counter'](before,names)==parser['symbol_counter'](after,names)
    assert parser['role_counter'](before,names)==parser['role_counter'](after,names)
    assert parser['semantic_counter'](before,alloc,original_addresses)==parser['semantic_counter'](after,alloc,original_addresses)
    hi_count,low_count=parser['own_low_check'](after,alloc,original_addresses);assert(hi_count,low_count)==(1116,1114)
    remaining=sorted(parser['und'](before)-names);assert parser['und'](after)==set(remaining)and len(remaining)==13
    policy=POLICY.read_text(encoding='utf-8');gate=OLD_GATE.read_text(encoding='utf-8')
    assert 'every original canonical name remains real GLOBAL NOTYPE0' in policy and 'All original23 canonical contracts stay true UND' in gate
    files=[FW,STAGE,receipt,READER,DECODER,PROBE,PROBE_SCRIPT,POLICY,OLD_GATE,out]+[HERE/('context-'+n+'.json')for n in CONTEXT_NAMES]
    bindingdoc=dict(schema='ID2966-explicit-callback-address-bindings-v1',passed=True,baseline_receipt=rel(receipt),baseline_receipt_sha256=sha(receipt.read_bytes()),baseline_actual_object_sha256=objectpins['c']['object_sha256'],bindings=bindingrows,expected_new_allocated_bytes=0,expected_new_allocated_sections=0,expected_new_RELA=0,expected_callback_address_definitions=10,expected_remaining_named_UND=remaining,binding_is_not_C_ABI_or_resident_proof=True,original_VA_layout_required=True,hardware=False,native_BIN=False,OTA_ready=False)
    report=dict(schema='ID2966-callback-obligation-independent-audit-v1',passed=True,blocking_findings=[],inputs={rel(p):sha(p.read_bytes())for p in files},baseline=dict(stage=rel(STAGE),receipt=rel(receipt),receipt_sha256=sha(receipt.read_bytes()),allocations=660,semantic_RELA=8280,named_UND=23,source_coverage_bytes=76420,modes=objectpins),callbacks=rows,counts=dict(callbacks=10,canonical_references=10,canonical_HI20_references=10,own_LOW12_I_references=10,canonical_direct_control_references=0,canonical_R32_data_references=0,canonical_nonzero_addends=0,existing_code_sections_for_entries=len({x['section']for x in rows}),proposed_new_allocated_bytes=0,proposed_new_RELA=0,probe_remaining_UND=13),probe_review=dict(path=rel(PROBE),sha256=sha(PROBE.read_bytes()),actual_output_object=rel(out),actual_output_sha256=sha(out.read_bytes()),ELF_type=1,actual_named_UND=13,all660_old_allocations_bytes_type_flags_size_align_address_preserved=True,all_old_symbol_occurrences_preserved_except_explicit10_canonical_definitions=True,all_other_raw_RELA_symbol_roles_preserved=True,all8280_semantic_RELA_occurrences_preserved=True,own_HI_count=hi_count,own_LOW_count=low_count,zero_new_storage_or_RELA=True,canonical_types_all_NOTYPE0_section_relative=True,original_C_CPP_input_bytes_equal=True,probe_was_single_parent_link_operation_not_independent_C_CPP_build=True,target_execution_performed=False),judgment=dict(address_constant_binding_supported=True,prior_UND_retention_is_a_deliberate_behavior_model_boundary_not_missing_instruction_storage=True,new_explicit_stage_needed_instead_of_modifying_old_frozen_gates=True,address_resolution_closes_only_the_address_provider_obligation=True,C_ABI_or_record_lifetime_proved=False,resident_installation_or_slot_identity_proved=False,original_callback_invocation_observed=False,IRQ_or_saved_register_contract_proved=False,arbitrary_relocation_or_repacking_safe=False,strict_firmware_link_closed=False),remaining_named_UND=remaining,required_new_gate_conditions=['Fresh old660/8280/23 baseline gate must still pass unchanged before the new binding layer.','Exactly10 listed existing UND may become section-relative GLOBAL NOTYPE/size0/default-visible; reject ABS/FUNC/weak/hidden/wrong section or offset.','Every entry must remain an actual original instruction start at the listed section offset; no new bytes or fabricated function extent.','Preserve every old allocated section and all nonbinding symbol/RELA role multisets, plus every8280 normalized semantic relocation including own-HI anchors.','Keep every old private code anchor unchanged; zero duplicate physical allocations and no synthesized code/ROM provider.','Fresh C and C++ final artifacts and original-VA numeric witnesses must be compared; retain all old fixed tables/read domains/anchor/ingress obligations.','Remaining UND must be exactly old23 minus these10, not merely count13; platform/ABI/lifetime unknowns remain explicit independent metadata.','No BIN, target readiness or physical/hardware inference follows from address-only symbol resolution.'],limits=['Only current original-VA ELF instruction-storage and source pointer construction are proved; no resident or callback was executed.','All ten source references are type23/addend0 address constructions with own LOW; later opaque indirect use is not a source-level C prototype.','The parent probe is real ET_REL artifact evidence; this reviewer did not run a producer/compiler/linker or modify it.','Old sealed requirements are historical model contracts and are not rewritten or reclassified as failed artifact tests.'],ROOT_modified=False,D_modified=False,target_executed=False,emulation=False,network=False,hardware=False,BIN_generated=False)
    return report,bindingdoc

def main():
    ap=argparse.ArgumentParser();g=ap.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=ap.parse_args();report,bindings=derive()
    for name,value in[('report.json',report),('bindings.json',bindings)]:
        p=HERE/name;b=enc(value)
        if a.write:
            assert not(HERE/'final-audit.json').exists(),'sealed scope is immutable';p.write_bytes(b)
        else:assert p.read_bytes()==b,'readonly byte-exact replay: '+name
    print(json.dumps(dict(passed=True,readonly=not a.write,report_sha256=sha(enc(report)),bindings_sha256=sha(enc(bindings)),callbacks=10,probe_actual_remaining_UND=13,native_BIN=False)))
if __name__=='__main__':main()
