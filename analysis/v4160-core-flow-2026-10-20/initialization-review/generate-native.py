"""Generate the sixteen raw-bit-reviewed captures, no unknown body or storage."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).parent;W=ROOT.parents[2];N=ROOT/'native';N.mkdir(exist_ok=True)
SHA=lambda b:hashlib.sha256(b).hexdigest()
inventory=json.loads((ROOT/'inventory.json').read_text());raw=(W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
assert SHA(raw)==inventory['source_sha256']
graphs=[json.loads((ROOT/f'entry-{g["entry"]:05x}.json').read_text()) for g in inventory['overview']]
sections=[];defined=[];entries={};labels={};instructions={}
for g in sorted(graphs,key=lambda x:x['entry']):
    assert g['local_CFG_bounded_without_budget_cutoff'] and len(g['reachable_ranges'])==1
    r=g['reachable_ranges'][0];assert r['start']==g['entry'] and r['bytes']==g['reachable_bytes']
    va=g['entry'];name='.text.tsl9v4160.init_'+format(va,'x');sym='__tsl9v4160_call_'+format(va,'x');entries[va]=sym
    sections.append(dict(name=name,originalVA=va,bytes=r['bytes'],sha256=r['sha256'],kind='code'))
    defined.append(dict(name=sym,originalVA=va,elf_type=2,type='FUNC',size=r['bytes'],section=name))
    for i in g['instructions']:instructions[i['VA']]=(sections[-1],i);labels[i['VA']]='.Linit_'+format(i['VA'],'08x')
assert sum(s['bytes'] for s in sections)==2594 and len(instructions)==845 and len(sections)==16
assert all(a['originalVA']+a['bytes']<=b['originalVA'] for a,b in zip(sections,sections[1:]))
unknown={};relocs=[]
types={'R_RISCV_JAL':17,'R_RISCV_BRANCH':16,'R_RISCV_RVC_BRANCH':44,'R_RISCV_RVC_JUMP':45,'R_RISCV_PCREL_HI20':23,'R_RISCV_PCREL_LO12_I':24}
def ref(va,role):
    if va in entries:return entries[va]
    if va in labels:return labels[va]
    if role=='code':name='__tsl9v4160_call_'+format(va,'x');r='unimplemented_direct_code_entry_no_ABI_proof'
    elif 0x20000000<=va<0x30000000:name='__tsl9v4160_data_'+format(va,'x');r='data_address_reference_no_storage_value_or_semantic_extent_provider'
    else:name='__tsl9v4160_address_'+format(va,'x');r='materialized_address_reference_code_or_data_semantics_unknown'
    assert name not in unknown or unknown[name]['originalVA']==va
    unknown[name]=dict(originalVA=va,role=r,numeric_binding_is_provider=False);return name
def rel(sec,pc,typ,target,va):relocs.append(dict(section=sec['name'],originalPC=pc,offset=pc-sec['originalVA'],type=typ,type_number=types[typ],target=target,target_originalVA=va,addend=0))
for pc,(sec,i) in sorted(instructions.items()):
    c=i.get('control')
    if c and 'target' in c:
        typ= 'R_RISCV_JAL' if c['kind']=='jal' else 'R_RISCV_BRANCH' if c['kind'] in ('beq','bne','blt','bge','bltu','bgeu') else 'R_RISCV_RVC_BRANCH' if c['kind'] in ('c.beqz','c.bnez') else 'R_RISCV_RVC_JUMP'
        rel(sec,pc,typ,ref(c['target'],'code'),c['target'])
for g in graphs:
    for pair in g['PCREL_data_or_address_pairs']:
        pc,low,va=pair['highPC'],pair['lowPC'],pair['decoded_address'];sec=instructions[pc][0]
        assert pair['low_opcode'] in (3,0x13) and instructions[low][0]==sec
        rel(sec,pc,'R_RISCV_PCREL_HI20',ref(va,'address'),va)
        rel(sec,low,'R_RISCV_PCREL_LO12_I',labels[pc],pc)
relocs.sort(key=lambda r:r['originalPC']);assert len(relocs)==187 and len(unknown)==91
assembly=['.option push','.option norelax']
for s in sections:
    fun=entries[s['originalVA']];assembly+=['.section '+s['name']+',"ax",@progbits','.balign 2','.globl '+fun,'.type '+fun+',@function',fun+':']
    for pc,(sec,i) in sorted(instructions.items()):
        if sec!=s:continue
        value=int.from_bytes(bytes.fromhex(i['bytes']),'little');assembly+=[labels[pc]+':',('.4byte ' if i['size']==4 else '.2byte ')+hex(value)+' # sourceVA'+format(pc,'x')]
        for r in relocs:
            if r['originalPC']==pc:assembly.append('.reloc '+labels[pc]+', '+r['type']+', '+r['target'])
    assembly.append('.size '+fun+','+str(s['bytes']))
assembly.append('.option pop');src=N/'src';src.mkdir(exist_ok=True)
(src/'initialization_native.c').write_text('#include "initialization_native.h"\n/* Exact ID2966 instruction captures; no portable C/IRQ ABI or hardware claim. */\n__asm__(\n'+'\n'.join('    '+json.dumps(line+'\n') for line in assembly)+'\n);\n')
(src/'initialization_native.h').write_text('#ifndef TSL9_V4160_INITIALIZATION_NATIVE_H\n#define TSL9_V4160_INITIALIZATION_NATIVE_H\n/* Assembly FUNC entry labels and extents are listed in plan.json.\n * No C-callable prototypes, inferred types, unknown bodies or storage provided. */\n#endif\n')
(N/'component.ld').write_text('OUTPUT_ARCH(riscv)\nENTRY(__tsl9v4160_call_18834)\nSECTIONS {\n'+''.join(' '+s['name']+' '+hex(s['originalVA'])+' : { KEEP(*('+s['name']+')) }\n ASSERT(SIZEOF('+s['name']+')=='+str(s['bytes'])+', "source extent")\n' for s in sections)+' /DISCARD/ : { *(.comment) *(.note.GNU-stack) }\n}\n')
(N/'address-witness.ld').write_text('/* ADDRESS WITNESS ONLY: unknown external numbers, not implementations/storage. */\n'+''.join(n+' = '+hex(p['originalVA'])+';\n' for n,p in sorted(unknown.items())))
plan=dict(schema='ID2966-native-initialization-plan-v1',source_firmware_sha256=SHA(raw),CFG_review_sha256=SHA((ROOT/'inventory.json').read_bytes()),CFG_per_entry_sha256={f.name:SHA(f.read_bytes()) for f in ROOT.glob('entry-*.json')},sections=sections,defined_symbols=defined,relocations=relocs,local_labels=[dict(name=n,originalVA=va) for va,n in sorted(labels.items())],expected_undefined_symbols=unknown,allocated_bytes=2594,section_count=16,instruction_count=845,parent_GP_contract=dict(numeric_GP=0x20004000,fixed_raw_GP_displacements=True,arbitrary_relocation_proved=False),indirect_calls=[c for g in graphs for c in g['calls'] if c['target'] is None],all_29_AUIPC_pairs_preserved=True,unknown_runtime_targets_preserved=True,source_types_or_IRQ_ABI_proved=False,physical_hardware_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
(N/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
print(json.dumps(dict(generated=True,bytes=2594,sections=16,relocations=187,undefined_symbols=91)))
