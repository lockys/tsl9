"""Create-only native instruction storage from the sealed conditional code proof."""
import argparse,hashlib,json,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent;CASE=HERE.parent;W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_bytes())
enc=lambda j:(json.dumps(j,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
TYPES={16:'R_RISCV_BRANCH',23:'R_RISCV_PCREL_HI20',24:'R_RISCV_PCREL_LO12_I',45:'R_RISCV_RVC_JUMP'}
MASKS={16:0xfe000f80,23:0xfffff000,24:0xfff00000,45:0x1ffc}

def create():
    proof=CASE/'code/proposal.json';seal=CASE/'code/final-audit.json'
    assert sha(proof)=='e350d7fd3a7b97ea55bbc026d702832127e4f0bba34bd9f6e411e4299024aa61'
    assert sha(seal)=='289056e66fc359ffe0158569aba369839abad4337e3bb906b89b3e723d303087'
    sealed=read(seal);assert sealed['passed']and sealed['sealed']
    for row in sealed['members']:
        p=seal.parent/row['path'];assert p.stat().st_size==row['bytes']and sha(p)==row['sha256']
    proposal=read(proof);stagepath=W/'exports/v4160-reachable-code-stage.json';stage=read(stagepath)
    baselinepath=Path(stage['receipt']);baseline=read(baselinepath)
    assert sha(baselinepath)==stage['receipt_sha256']=='00231f94565e68b5a8d85df6a5c5fbc1a0e2d18a104a39d18415b604e3a67cc6'
    assert baseline['passed']and len(baseline['allocations'])==656 and stage['semantic_RELA']==8267 and stage['named_UND']==23
    fw=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';raw=fw.read_bytes()
    assert sha(fw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    reader=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
    m=runpy.run_path(str(reader),run_name='ELF_metadata_only');obj=m['elf'](Path(baseline['modes']['c']['integrated_object']))
    assert len(obj['relas'])==8267 and len(m['und'](obj))==23
    ram=m['named'](obj,'__tsl9v4160_ram');rs=obj['sections'][ram['section']];ra=baseline['allocations'][rs['name']]
    assert(ram['type'],ram['bind'],ram['size'],ram['value'],ram['other'],ra['originalVA'])==(1,1,35160,0,0,0x20004000)
    roots=proposal['roots'];assert [(x['entry'],x['bytes'])for x in roots]==[(0x10c34,2),(0x10c36,68),(0x10d2e,2),(0x10d30,48)]
    secname=lambda va:f'.text.tsl9v4160.residual_entry_{va:x}'
    label=lambda va:f'.Ltsl9_residual_entry_{va:x}'
    public=lambda va:f'__tsl9v4160_residual_entry_{va:x}'
    sections=[];symbols=[];owners={};instructions=[]
    for root in roots:
        a,b=root['entry'],root['end_exclusive'];name=secname(a)
        assert not any(a<x['originalVA']+x['bytes']and x['originalVA']<b for x in baseline['allocations'].values())
        sections.append(dict(name=name,originalVA=a,bytes=b-a,kind='code',flags=6,alignment=2,sha256=hashlib.sha256(raw[a-0x8000:b-0x8000]).hexdigest(),capture_role='source_pointer_selected_conditional_entry_no_original_C_ABI'))
        symbols.append(dict(name=public(a),originalVA=a,elf_type=0,size=0,section=name,role='private_conditional_instruction_storage_NOTYPE_no_canonical_binding'))
        for pc in root['reachable_instruction_PCs']:owners[pc]=name
    for i in proposal['instructions']:
        instructions.append(dict(va=i['addr'],bytes=i['size'],raw_hex=i['bytes'],disassembly=i['opcode'],flow=i['flow'],successors=i['successors'],section=owners[i['addr']]))
    ins={i['va']:i for i in instructions};relocs=[];pairs=[]
    starts={s['name']:s['originalVA']for s in sections}
    def add(pc,typ,target,addend,base,role):
        name=owners[pc];relocs.append(dict(section=name,offset=pc-starts[name],originalPC=pc,type_number=typ,type=TYPES[typ],target=target,addend=addend,target_originalVA=base,final_original_target=(base+addend)&0xffffffff,role=role))
    for c in proposal['direct_controls']:add(c['pc'],c['relocation_type'],label(c['target']),0,c['target'],'direct_control_target')
    for p in proposal['normal_PCREL_pairs']:
        assert p['HI_type']==23 and p['LOW_type']==24
        add(p['HI_PC'],23,'__tsl9v4160_ram',p['target']-ra['originalVA'],ra['originalVA'],'existing_RAM_carrier_plus_real_offset')
        add(p['LOW_PC'],24,label(p['HI_PC']),0,p['HI_PC'],'own_HI_site_anchor')
        pairs.append(dict(HI_PC=p['HI_PC'],LOW_PC=p['LOW_PC'],target_originalVA=p['target'],LOW_type_number=24))
    relocs.sort(key=lambda x:(x['originalPC'],x['type_number']))
    templates={s['name']:bytearray(raw[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']])for s in sections}
    for r in relocs:
        n=ins[r['originalPC']]['bytes'];data=templates[r['section']];at=r['offset'];word=int.from_bytes(data[at:at+n],'little')
        data[at:at+n]=(word&~MASKS[r['type_number']]).to_bytes(n,'little')
    for s in sections:s['pre_relocation_sha256']=hashlib.sha256(templates[s['name']]).hexdigest()
    for i in instructions:
        offset=i['va']-starts[i['section']];i['pre_relocation_hex']=templates[i['section']][offset:offset+i['bytes']].hex()
    header='''#ifndef TSL9_V4160_RESIDUAL_ENTRY_NATIVE_H\n#define TSL9_V4160_RESIDUAL_ENTRY_NATIVE_H\n/* Private NOTYPE instruction-storage labels only. No C-callable signature,\n * resident ABI, canonical binding, record storage or firmware image. */\n#endif\n'''
    assembly=['.option push','.option norelax']
    for s in sections:
        a=s['originalVA'];sym=public(a)
        assembly += [f'.section {s["name"]},"ax",@progbits','.balign 2',f'.globl {sym}',f'.type {sym},@notype',sym+':']
        for i in instructions:
            if i['section']!=s['name']:continue
            pc=i['va'];assembly += [label(pc)+':',f'.{i["bytes"]}byte 0x{int.from_bytes(bytes.fromhex(i["pre_relocation_hex"]),"little"):x} # originalVA 0x{pc:x}']
            for r in relocs:
                if r['originalPC']==pc:
                    expr=r['target']+(f' + {r["addend"]}'if r['addend'] else'')
                    assembly.append(f'.reloc {label(pc)},{r["type"]},{expr}')
        assembly.append(f'.size {sym},0')
    assembly.append('.option pop')
    source='#include "residual_entry_native.h"\n/* Exact conditional source instructions; all original canonical UND remain open. */\n__asm__(\n'+''.join('    '+json.dumps(line+'\n')+'\n'for line in assembly)+');\n'
    src=HERE/'src/residual_entry_native.c';hdr=HERE/'src/residual_entry_native.h'
    expected={'__tsl9v4160_ram':dict(originalVA=ra['originalVA'],role='existing_actual_section_relative_RAM_carrier_address_only',section=rs['name'],section_offset=0,elf_type=1,size=35160,binding=1,visibility=0,storage_originalVA=ra['originalVA'],storage_bytes=35160,storage_kind='RAM',reference_roles=['PC_relative_address_or_load_store'],referenced_originalVAs=sorted({p['target_originalVA']for p in pairs}),original_ABI_proved=False,canonical_contract_closed=False)}
    plan=dict(schema='ID2966-reachable-code-plan-v1',source='src/residual_entry_native.c',header='src/residual_entry_native.h',source_sha256=hashlib.sha256(source.encode()).hexdigest(),header_sha256=hashlib.sha256(header.encode()).hexdigest(),source_firmware_sha256=sha(fw),baseline_stage=dict(path=stagepath.relative_to(W).as_posix(),sha256=sha(stagepath)),baseline_receipt=baselinepath.relative_to(W).as_posix(),baseline_receipt_sha256=sha(baselinepath),baseline_object=dict(path=Path(baseline['modes']['c']['integrated_object']).relative_to(W).as_posix(),bytes=Path(baseline['modes']['c']['integrated_object']).stat().st_size,sha256=baseline['modes']['c']['integrated_sha256']),proofs=[dict(scope='code',seal='final-audit.json',sha256=sha(seal),ledger='proposal.json',ledger_sha256=sha(proof))],sections=sections,defined_symbols=symbols,relocations=relocs,expected_undefined_symbols=expected,instructions=instructions,local_labels=[dict(name=label(i['va']),originalVA=i['va'],section=i['section'])for i in instructions],PCREL_pairs=pairs,interior_provider_addends=[dict(target_originalVA=p['target_originalVA'],provider='__tsl9v4160_ram',provider_originalVA=ra['originalVA'],addend=p['target_originalVA']-ra['originalVA'],section=rs['name'],role='existing_RAM_carrier_address_only')for p in pairs],existing_original_VA_fixed_tables=[],fixed_layout_fallthrough_contracts=[],conditional_entry_contracts=roots,source_pointer_entry_evidence=proposal['source_pointer_words'],opaque_resident_argument_sites=proposal['opaque_resident_argument_sites'],code_bytes=120,RO_bytes=0,total_semantic_RELA=13,total_direct_control_relocations=5,PCREL_pair_count=4,new_canonical_providers=[],canonical_UND_closure=False,canonical_symbols_required_to_remain_UND=sorted(m['und'](obj)),source_C_ABI_proved=False,original_VA_layout_required=True,arbitrary_relocation_safe=False,new_record_storage_bytes=0,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False,OTA_ready=False)
    assert len(instructions)==42 and len(relocs)==13
    assert not(HERE/'final-audit.json').exists(),'sealed scope is immutable'
    for path,data in[(src,source.encode()),(hdr,header.encode()),(HERE/'residual-entry-plan.json',enc(plan))]:
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb')as f:f.write(data)
    print(json.dumps(dict(passed=True,files={str(p.relative_to(HERE)):sha(p)for p in[src,hdr,HERE/'residual-entry-plan.json']},code_bytes=120,RO_bytes=0,semantic_RELA=13)))

if __name__=='__main__':create()
