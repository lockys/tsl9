"""Original-byte conditional dispatcher storage; no canonical provider or C ABI."""
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
PROJECT=W/'experiments/tsl9-v4160-startup'
SHA=lambda b:hashlib.sha256(b).hexdigest()
TRIAGE=HERE.parent/'body-triage/triage.json'
TRIAGE_SHA='3a9aed2516b41f40274f668bb5d1ac4a983a61ab269847ed40bd41c3f85fe7ad'
SECTION='.text.tsl9v4160.conditional_dispatcher_901a'
HELPER='__tsl9v4160_conditional_code_901a'

def main():
    assert SHA(TRIAGE.read_bytes())==TRIAGE_SHA
    t=json.loads(TRIAGE.read_text());g=next(g for g in t['graphs']if g['entry']==0x901a)
    assert g['bytes']==96 and len(g['instructions'])==38 and g['hole_bytes']==0 and not g['old_storage_stop_edges']
    source=Path(t['source']['path']).read_bytes();assert SHA(source)==t['source']['sha256']
    parent=t['parent_independent_901a_disassembly'];assert SHA(Path(parent['path']).read_bytes())==parent['sha256']
    bpath=Path(t['baseline_receipt']['path']);assert SHA(bpath.read_bytes())==t['baseline_receipt']['sha256'];base=json.loads(bpath.read_text())
    import runpy
    ELF=runpy.run_path(str(PROJECT/'verify.py'))['ELF'];be=ELF(Path(base['modes']['c']['integrated_object']))
    ram=be.symbol['__tsl9v4160_ram'];rs=be.sections[ram['index']]
    assert ram['type']==1 and ram['size']==35160 and ram['value']==0 and ram['bind']==1 and rs['name']=='.bss.tsl9v4160.ram' and rs['type']==8
    provider=dict(name=ram['name'],originalVA=0x20004000,elf_type=1,size=35160,section=rs['name'],section_value=0,bind=1)
    cfg=dict(schema='ID2966-conditional-dispatcher-cfg-proof-v1',passed=True,source=t['source'],baseline_receipt=t['baseline_receipt']['path'],baseline_receipt_sha256=t['baseline_receipt']['sha256'],baseline_actual_object=str(Path(base['modes']['c']['integrated_object'])),baseline_actual_object_sha256=base['modes']['c']['integrated_sha256'],existing_allocations=base['allocations'],evidence_pins=[dict(path=str(TRIAGE),sha256=TRIAGE_SHA),parent,t['dispatcher_existing_consumer_certificate']|{}],graphs=[g],instructions=g['instructions'],original_entry_assumption=g['entry_assumption'],original_canonical_provider_proved=False,conditional_registry_consumer_proof=t['dispatcher_existing_consumer_certificate']['registration_to_call'],current_direct_ingress=t['current_direct_ingress_to_hypothetical_union'],current_relative_ingress=t['current_relative32_ingress_to_hypothetical_union'],current_linear_ingress=t['current_linear_or_return_continuation_ingress_to_hypothetical_union'],canonical_symbols_required_to_remain_UND=[x['name']for x in t['current_use_ledger']],RAM_provider_contract=provider,original_C_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
    # Pins contain provenance only; do not copy an entire prior proof into a pin row.
    cfg['evidence_pins']=[{k:p[k]for k in ('path','sha256')}for p in cfg['evidence_pins']]
    (HERE/'cfg-proof.json').write_text(json.dumps(cfg,indent=2)+'\n')
    labels={n['va']:'.Lconditional_dispatcher_'+format(n['va'],'08x')for n in g['instructions']}
    relocs=[]
    def add(pc,typ,num,target,va,addend=0):
        relocs.append(dict(section=SECTION,originalPC=pc,offset=pc-0x901a,type=typ,type_number=num,target=target,target_originalVA=va,addend=addend,final_original_target=va+addend))
    for c in t['conditional_direct_controls']:
        if c['sourcePC'] not in labels:continue
        n=next(n for n in g['instructions']if n['va']==c['sourcePC']);bits=int.from_bytes(bytes.fromhex(n['raw_hex']),'little')
        typ,num=('R_RISCV_BRANCH',16)if n['bytes']==4 else (('R_RISCV_RVC_JUMP',45)if bits>>13 in (1,5)else('R_RISCV_RVC_BRANCH',44))
        assert c['target']in labels;add(c['sourcePC'],typ,num,labels[c['target']],c['target'])
    add(0x9034,'R_RISCV_PCREL_HI20',23,'__tsl9v4160_ram',0x20004000,0x7e08)
    add(0x9038,'R_RISCV_PCREL_LO12_I',24,labels[0x9034],0x9034)
    relocs.sort(key=lambda r:r['originalPC']);assert len(relocs)==7
    asm=['.option push','.option norelax','.section '+SECTION+',"ax",@progbits','.balign 2','.globl '+HELPER,'.type '+HELPER+',@notype',HELPER+':']
    for n in g['instructions']:
        pc=n['va'];asm+=[labels[pc]+':',('.2byte 'if n['bytes']==2 else'.4byte ')+hex(int.from_bytes(bytes.fromhex(n['raw_hex']),'little'))+' # original VA '+hex(pc)]
        for r in relocs:
            if r['originalPC']==pc:asm.append('.reloc '+labels[pc]+','+r['type']+','+r['target']+(' + '+str(r['addend'])if r['addend']else''))
    asm+=['.size '+HELPER+',0','.option pop']
    src=HERE/'src';src.mkdir(exist_ok=True)
    (src/'conditional_dispatcher_native.c').write_text('#include "conditional_dispatcher_native.h"\n/* Original conditional execution fragment. No C-callable prototype or canonical address provider. */\n__asm__(\n'+'\n'.join('    '+json.dumps(line+'\n')for line in asm)+'\n);\n')
    (src/'conditional_dispatcher_native.h').write_text('#ifndef TSL9_V4160_CONDITIONAL_DISPATCHER_NATIVE_H\n#define TSL9_V4160_CONDITIONAL_DISPATCHER_NATIVE_H\n/* Storage identity only; ELF NOTYPE, size zero. No inferred original C ABI. */\n#ifdef __cplusplus\nextern "C" {\n#endif\nextern const unsigned char '+HELPER+'[];\n#ifdef __cplusplus\n}\n#endif\n#endif\n')
    (HERE/'component.ld').write_text('/* Conditional-address witness only; not firmware. */\nSECTIONS { '+SECTION+' 0x901a : { KEEP(*('+SECTION+')) } /DISCARD/ : { *(.comment) *(.note*) } }\n')
    (HERE/'address-witness.ld').write_text('/* Numeric address witness only; no RAM implementation. */\n__tsl9v4160_ram = 0x20004000;\n')
    plan=dict(schema='ID2966-conditional-dispatcher-native-plan-v1',source_firmware_sha256=t['source']['sha256'],CFG_review_sha256=SHA((HERE/'cfg-proof.json').read_bytes()),baseline_receipt_sha256=t['baseline_receipt']['sha256'],sections=[dict(name=SECTION,originalVA=0x901a,bytes=96,sha256=SHA(source[0x101a:0x107a]),kind='code',capture_role='conditional_original_execution_fragment_no_canonical_provider',alignment=2)],defined_symbols=[dict(name=HELPER,originalVA=0x901a,type='NOTYPE',elf_type=0,size=0,section=SECTION,role='new_conditional_execution_fragment_storage_identity_only')],relocations=relocs,local_labels=[dict(name=n,originalVA=pc)for pc,n in labels.items()],expected_undefined_symbols={'__tsl9v4160_ram':dict(originalVA=0x20004000,role='existing_actual_RAM_carrier_address_reference',reference_roles=['PC_relative_materialized_registry_base'],referenced_original_VAs=[0x2000be08],existing_actual_provider_contract=[provider],numeric_binding_is_provider=False)},allocated_bytes=96,code_bytes=96,RO_bytes=0,section_count=1,entry_count=0,conditional_execution_fragment_count=1,PCREL_pair_count=1,PCREL_pairs=[dict(highPC=0x9034,lowPC=0x9038,target=0x2000be08,low_format='I',provider='__tsl9v4160_ram',provider_originalVA=0x20004000,addend=0x7e08)],total_direct_control_relocations=5,relative32_expressions=[],existing_code_views=[],required_existing_code_storage=[],fixed_layout_fallthrough_contracts=[],required_existing_readonly_storage=[],observed_readonly_domains=[],canonical_symbols_required_to_remain_UND=cfg['canonical_symbols_required_to_remain_UND'],canonical_provider_count=0,canonical_address_901a_remains_UND=True,dynamic_pointer_obligations=dict(indirect_call_PC=0x9058,register=13,return_address=0x905a,source='LW slot+4 at9040 guarded nonzero at9042',runtime_pointer_lifetime_and_resident_invocation_proved=False),source_C_ABI_proved=False,full_original_function_extent_proved=False,new_RAM_allocated=False,new_RAM_views=[],network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
    (HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps(dict(code=96,RO=0,section=SECTION,NOTYPE=1,FUNC=0,relocations=7,standalone_UND=['__tsl9v4160_ram'],canonical_provider=False)))

if __name__=='__main__':main()
