"""Offline finite intraprocedural raw-bit inventory, not target emulation."""
import ast,collections,hashlib,json,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
decoder=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/clock-review/inspect-clock.py'
t=ast.parse(decoder.read_text(encoding='utf-8'));exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),str(decoder),'exec'))
raw=FW.read_bytes();assert sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
entries=[0x18834,0x9a42,0x1973c,0x9f4c,0x131c2,0x8e88,0x9b4e,0x9958,0x9f12,0x12d92,0x14c8a,0x154a6,0x17040,0x173a2,0x17002,0x12c58]
baseline_path=W/'experiments/tsl9-v4160-startup/build/dependencies-38c2437f62de4add89e8cc4a99cd9a58/verification.json'
alloc=json.loads(baseline_path.read_text())['allocations']
entry_set=set(entries)|{0x17bf6,0x9250,0x8180}|{s['originalVA'] for s in alloc.values() if s['kind']=='code'}
def data(pc,n):return raw[pc-0x8000:pc-0x8000+n]
def stackdelta(b):
    w=int.from_bytes(b,'little')
    if len(b)==4 and w&0xfffff==0x10113:return sx(w>>20,12)
    if len(b)==2 and w&3==1 and (w>>7&31)==2:
        f=w>>13
        if f==0:return sx(((w>>12)&1)<<5|((w>>2)&31),6)
        if f==3:
            v=((w>>12)&1)<<9|((w>>6)&1)<<4|((w>>5)&1)<<6|((w>>3)&3)<<7|((w>>2)&1)<<5
            return sx(v,10)
    return 0
def ranges(pcs,inst):
    groups=[]
    for pc in sorted(pcs):
        if groups and groups[-1][1]==pc:groups[-1][1]=pc+inst[pc]['size']
        else:groups.append([pc,pc+inst[pc]['size']])
    return groups
rows=[]
for entry in entries:
    work=[(entry,0,False)];seen=set();inst={};edges=[];calls=[];exits=[];limits=[]
    while work:
        pc,sp,frame=work.pop()
        if (pc,sp,frame) in seen:continue
        if len(inst)>=1600 or abs(pc-entry)>0x1800 or not 0x8000<=pc<0x1ac00:
            limits.append(dict(pc=pc,reason='finite budget/address bound'));continue
        seen.add((pc,sp,frame));h=int.from_bytes(data(pc,2),'little');n=4 if h&3==3 else 2;b=data(pc,n);w=int.from_bytes(b,'little')
        if h in (0,0xffff):limits.append(dict(pc=pc,reason='zero/ffff instruction not accepted'));continue
        c=decode_control(b,pc);sd=stackdelta(b);ns=sp+sd;nf=frame or sd<0
        inst[pc]=dict(VA=pc,size=n,bytes=b.hex(),control=c,SP_delta_from_entry=sp)
        if c and 'target' in c:
            target=c['target'];kind=c['kind'];link=c.get('rd')==1
            if link:
                calls.append(dict(sourcePC=pc,bytes=b.hex(),target=target,kind=kind,conditional_return_PC=pc+n));edges.append(dict(source=pc,target=pc+n,kind='conditional-call-return'));work.append((pc+n,ns,nf))
            elif kind in ('c.j','jal'):
                terminal=(target!=entry and target in entry_set) or (nf and ns==0)
                if terminal:
                    exits.append(dict(sourcePC=pc,bytes=b.hex(),target=target,kind='direct-tail-or-cross-entry-transfer',frame_restored=(nf and ns==0)))
                    edges.append(dict(source=pc,target=target,kind='external-direct-transfer'))
                else:edges.append(dict(source=pc,target=target,kind='direct-local-transfer'));work.append((target,ns,nf))
            else:
                edges.extend([dict(source=pc,target=target,kind='conditional-branch'),dict(source=pc,target=pc+n,kind='branch-fallthrough')]);work.extend([(target,ns,nf),(pc+n,ns,nf)])
        elif c:
            if c['kind']=='c.jalr' or c['kind']=='jalr' and c.get('rd')==1:
                calls.append(dict(sourcePC=pc,bytes=b.hex(),target=None,kind=c['kind'],conditional_return_PC=pc+n,register=c['rs1']));edges.append(dict(source=pc,target=pc+n,kind='conditional-indirect-call-return'));work.append((pc+n,ns,nf))
            elif c.get('return_via_ra') or c['kind']=='jalr' and c.get('rd')==0 and c.get('rs1')==1 and c.get('imm')==0:
                exits.append(dict(sourcePC=pc,bytes=b.hex(),target=None,kind='return-via-ra',SP_delta=ns))
            else:exits.append(dict(sourcePC=pc,bytes=b.hex(),target=None,kind='unknown-indirect-tail',register=c.get('rs1'),SP_delta=ns))
        elif w in (0x30200073,0x10200073):exits.append(dict(sourcePC=pc,bytes=b.hex(),kind='privileged-return'))
        else:edges.append(dict(source=pc,target=pc+n,kind='fallthrough'));work.append((pc+n,ns,nf))
    rr=ranges(inst,inst);pretty={};replay=[]
    for start,end in rr:
        args=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c',f'e scr.color=0; pDj {end-start} @ {hex(start)}; q',str(FW)]
        proc=subprocess.run(args,capture_output=True,check=True);ops=json.loads(proc.stdout);replay.append(args)
        for op in ops:
            if op['addr'] not in inst:continue
            r=inst[op['addr']];assert (op['bytes'],op['size'])==(r['bytes'],r['size']);r['disassembly']=op['disasm'];pretty[op['addr']]=op
    assert set(pretty)==set(inst)
    pcrel=[];gp=[];memory=[];csrs=[];literal=[]
    for pc,r in sorted(inst.items()):
        b=bytes.fromhex(r['bytes']);w=int.from_bytes(b,'little');d=r['disassembly']
        if d.startswith(('lw ','sw ','lbu ','lb ','lhu ','lh ','sb ','sh ','c.lw','c.sw')):memory.append(dict(VA=pc,bytes=r['bytes'],disassembly=d))
        if d.startswith(('csr','csrr','csrs','csrc')):csrs.append(dict(VA=pc,bytes=r['bytes'],disassembly=d))
        if len(b)==4 and w&127==0x37:literal.append(dict(VA=pc,bytes=r['bytes'],rd=w>>7&31,numeric_upper=w&0xfffff000))
        if len(b)==4 and w&127==0x17 and pc+4 in inst:
            lo=int.from_bytes(bytes.fromhex(inst[pc+4]['bytes']),'little');op=lo&127
            if w>>7&31==lo>>15&31 and op in (3,0x13,0x23,0x67):
                imm=sx(((lo>>25)<<5)|((lo>>7)&31),12) if op==0x23 else sx(lo>>20,12)
                pcrel.append(dict(highPC=pc,lowPC=pc+4,raw_hex=r['bytes']+inst[pc+4]['bytes'],decoded_address=(pc+sx(w&0xfffff000,32)+imm)&0xffffffff,low_opcode=op,physical_mapping_or_type_proved=False))
        if len(b)==4 and w>>15&31==3 and w&127 in (3,0x13,0x23):
            imm=sx(((w>>25)<<5)|((w>>7)&31),12) if w&127==0x23 else sx(w>>20,12)
            gp.append(dict(VA=pc,bytes=r['bytes'],disassembly=d,fixed_GP=0x20004000,displacement=imm,decoded_address=(0x20004000+imm)&0xffffffff))
    contained=[n for n,s in alloc.items() if s['kind']!='RAM' and s['originalVA']<=entry<s['originalVA']+s['bytes']]
    adjacent=[n for n,s in alloc.items() if s['kind']!='RAM' and entry==s['originalVA']+s['bytes']]
    row=dict(entry=entry,already_captured=contained,adjacent_after_existing_capture=adjacent,reachable_ranges=[dict(start=a,end_exclusive=z,bytes=z-a,sha256=sha(data(a,z-a))) for a,z in rr],instruction_count=len(inst),reachable_bytes=sum(r['size'] for r in inst.values()),local_CFG_bounded_without_budget_cutoff=not limits,budget_or_decode_limits=limits,calls=sorted({(c['sourcePC']):c for c in calls}.values(),key=lambda c:c['sourcePC']),exits=sorted({(c['sourcePC']):c for c in exits}.values(),key=lambda c:c['sourcePC']),PCREL_data_or_address_pairs=pcrel,fixed_GP_sites=gp,memory_instruction_inventory=memory,CSR_instruction_inventory=csrs,LUI_numeric_inventory=literal,instructions=[inst[pc] for pc in sorted(inst)],edges=edges,replay_commands=replay,limits=['Calls followed only by hypothetical normal-return continuation, not by callee execution','External direct transfers retained as obligations; no recursive callee closure','Reachable intervals are static instruction sets; gaps are not captured as function bytes','No source-level function extent/ABI proof from bounded view alone'])
    (OUT/(f'entry-{entry:05x}.json')).write_text(json.dumps(row,indent=2)+'\n');rows.append(row)
report=dict(schema='ID2966-initialization-one-level-inventory-v1',source_sha256=sha(raw),model_base=0x8000,decoder_sha256=sha(decoder.read_bytes()),r2_sha256=sha(R2.read_bytes()),baseline_receipt_sha256=sha(baseline_path.read_bytes()),requested_direct_entries=entries,tail17bf6_owned_by_other_agent=True,overview=[{k:r[k] for k in ('entry','already_captured','adjacent_after_existing_capture','reachable_ranges','instruction_count','reachable_bytes','local_CFG_bounded_without_budget_cutoff','budget_or_decode_limits','calls','exits','PCREL_data_or_address_pairs','fixed_GP_sites')} for r in rows],network=False,target_execution=False,emulation=False,hardware=False,source_generation=False,D_mutation=False)
(OUT/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps([dict(entry=hex(r['entry']),ranges=[(hex(z['start']),hex(z['end_exclusive'])) for z in r['reachable_ranges']],bytes=r['reachable_bytes'],instructions=r['instruction_count'],direct_calls=len([c for c in r['calls'] if c['target'] is not None]),indirect_calls=len([c for c in r['calls'] if c['target'] is None]),exits=[(hex(e['sourcePC']),e['kind'],hex(e['target']) if e.get('target') else None) for e in r['exits']],limits=r['budget_or_decode_limits']) for r in rows],indent=2))
