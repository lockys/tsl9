"""Conservative backward literal/load provenance; static definitions only, no execution."""
import json,re
from pathlib import Path
OUT=Path(__file__).parent
caller={'ra','t0','t1','t2','t3','t4','t5','t6'}|{'a'+str(i) for i in range(8)}
regs={'zero','ra','sp','gp','tp','s0','s1'}|{'s'+str(i) for i in range(2,12)}|caller
def number(s):return int(s,0) if s.lower().startswith(('0x','-0x')) else int(s)
def write_reg(i):
    d=i['disassembly'];op,*tail=d.split(' ',1)
    if not tail or op in ('sw','sh','sb','beq','bne','blt','bge','bltu','bgeu','beqz','bnez','bgez','blez','bltz','bgtz','j','jr','ret','jal','jalr','mret','csrc','csrs','csrw'):return None
    s=tail[0].split(',')[0].strip();return s if s in regs else None
allrows=[]
for f in sorted(OUT.glob('entry-*.json')):
    x=json.loads(f.read_text());ins=x['instructions'];idx={r['VA']:i for i,r in enumerate(ins)}
    def resolve(reg,before,depth=0):
        if reg=='zero':return dict(kind='literal',value=0)
        if reg=='gp':return dict(kind='fixed_GP_contract',value=0x20004000,physical_mapping_unproved=True)
        if depth>10:return dict(kind='unknown',reason='bounded backward slice')
        assumptions=[]
        for i in reversed(ins[:before]):
            c=i.get('control');d=i['disassembly'];op,*tail=d.split(' ',1)
            if c:
                if c.get('rd')==1 or c['kind'] in ('c.jalr','jalr'):
                    if reg in caller:return dict(kind='unknown',reason='caller-clobbered across prior call')
                    assumptions.append('prior callee preserves '+reg+'; runtime ABI unproved')
                elif 'target' in c:return dict(kind='unknown',reason='branch/jump join not analyzed')
            if write_reg(i)!=reg:continue
            args=[s.strip() for s in tail[0].split(',')];r=dict(definition_PC=i['VA'],definition_bytes=i['bytes'],definition=d)
            if op=='lui':r.update(kind='literal',value=(number(args[1])<<12)&0xffffffff)
            elif op=='auipc':r.update(kind='PC_relative_literal',value=(i['VA']+(number(args[1])<<12))&0xffffffff)
            elif op=='li':r.update(kind='literal',value=number(args[1])&0xffffffff)
            elif op in ('addi','mv'):
                src=resolve(args[1],idx[i['VA']],depth+1);off=number(args[2]) if op=='addi' else 0
                if 'value' in src:r.update(kind='derived_literal',value=(src['value']+off)&0xffffffff,source=src)
                else:r.update(kind='unknown',source=src)
            elif op in ('lw','lhu','lh','lbu','lb'):
                m=re.fullmatch(r'(-?(?:0x[0-9a-f]+|[0-9]+))\(([^)]+)\)',args[1])
                if m:
                    base=resolve(m[2],idx[i['VA']],depth+1);off=number(m[1]);r.update(kind='loaded_runtime_value',base=base)
                    if 'value' in base:r['pointer_or_data_slot_address']=(base['value']+off)&0xffffffff
                else:r.update(kind='unknown')
            else:r.update(kind='unknown',reason='arithmetic/value not inferred')
            if assumptions:r['conditional_register_preservation']=sorted(set(assumptions))
            return r
        return dict(kind='unknown',reason='no local definition',register=reg)
    calls=[];mem=[]
    for pc,r in enumerate(ins):
        c=r.get('control');d=r['disassembly']
        if c and c['kind'] in ('c.jalr','jalr') and not c.get('return_via_ra'):
            reg={1:'ra',5:'t0',6:'t1',7:'t2',8:'s0',9:'s1',**{10+k:'a'+str(k) for k in range(8)},**{18+k:'s'+str(k+2) for k in range(10)},28:'t3',29:'t4',30:'t5',31:'t6'}.get(c['rs1'],'x'+str(c['rs1']))
            calls.append(dict(VA=r['VA'],bytes=r['bytes'],register=reg,provenance=resolve(reg,pc),runtime_pointer_value_body_ABI_unknown=True))
        m=re.fullmatch(r'(lw|sw|lhu|lh|lbu|lb|sh|sb) ([^,]+), (-?(?:0x[0-9a-f]+|[0-9]+))\(([^)]+)\)',d)
        if m:
            base=resolve(m[4],pc);row=dict(VA=r['VA'],bytes=r['bytes'],disassembly=d,base_provenance=base)
            if 'value' in base:
                row['numeric_address']=(base['value']+number(m[3]))&0xffffffff
                row['address_class']='ROM-address-model' if 0x40000<=row['numeric_address']<0x50000 else 'MMIO-address-model' if row['numeric_address']>=0x40000000 else 'RAM-address-model' if row['numeric_address']>=0x20000000 else 'other'
            mem.append(row)
    allrows.append(dict(entry=x['entry'],indirect_transfer_sources=calls,memory_sources=mem,limits=['Conservative backward slices; unresolved joins/arithmetic/caller clobbers remain unknown','Saved-register provenance after prior calls is conditional on preservation; ABI unproved','Loaded values and ROM table callback bodies never inferred','No target execution/emulation or memory effects']))
(OUT/'provenance.json').write_text(json.dumps(dict(schema='ID2966-initialization-static-address-provenance-v1',rows=allrows),indent=2)+'\n')
print(json.dumps([dict(entry=hex(x['entry']),indirect=len(x['indirect_transfer_sources']),slots=[(hex(c['VA']),hex(c['provenance']['pointer_or_data_slot_address']) if 'pointer_or_data_slot_address' in c['provenance'] else 'unknown') for c in x['indirect_transfer_sources']],MMIO=sorted(set(hex(c['numeric_address']) for c in x['memory_sources'] if c.get('address_class')=='MMIO-address-model'))) for x in allrows],indent=2))
