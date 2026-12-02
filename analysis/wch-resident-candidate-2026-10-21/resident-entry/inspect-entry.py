"""Static candidate entry/operand review. No instruction execution or emulation.

All RAM instruction views refer to source bytes explicitly copied by candidate
startup; they are hypothetical original-VA views, not a constructed provider.
"""
from pathlib import Path
import argparse, copy, hashlib, json, struct, subprocess, sys
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
SCOPE = OUT.parent
W = SCOPE.parents[1]
CARRIER = SCOPE/'carrier'
MAIN = CARRIER/'REFERENCE-CANDIDATE-ONLY-00040000-0006EC56.bin'
HEX = SCOPE/'original/wchble_rom.hex'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
HEADER = W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h'
TSL = W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,b:x-(1<<b) if x&(1<<(b-1)) else x

def need(ok,why):
    if not ok: raise AssertionError(why)

def ref(p):
    return dict(path=p.relative_to(W).as_posix() if p.is_relative_to(W) else str(p),
                bytes=p.stat().st_size,sha256=SHA(p.read_bytes()))

def load(p): return json.loads(p.read_text(encoding='utf-8'))

def sparse_hex(data):
    """Independent bounded checksum/address verification, no synthesized holes."""
    base=0;memory={};eof=False;types={};starts=[]
    lines=data.decode('ascii').splitlines();need(len(lines)<20000,'bounded IHEX records')
    for line in lines:
        need(not eof and line.startswith(':'),'IHEX line/EOF')
        r=bytes.fromhex(line[1:]);n=r[0];a=int.from_bytes(r[1:3],'big');t=r[3]
        need(len(r)==n+5 and sum(r)%256==0,'IHEX length/checksum')
        d=r[4:4+n];types[str(t)]=types.get(str(t),0)+1
        if t==0:
            for off,value in enumerate(d):
                va=base+a+off;need(0x40000<=va<0x80000 and va not in memory,'bounded nonoverlapping address')
                memory[va]=value
        elif t==2:
            need(n==2 and a==0,'segment extension');base=int.from_bytes(d,'big')<<4
        elif t==4:
            need(n==2 and a==0,'linear extension');base=int.from_bytes(d,'big')<<16
        elif t==3:
            need(n==4 and a==0,'start segment');cs,ip=struct.unpack('>HH',d);starts.append(dict(CS=cs,IP=ip,linear=(cs<<4)+ip))
        elif t==5:
            need(n==4 and a==0,'start linear');starts.append(dict(linear=int.from_bytes(d,'big')))
        elif t==1:need(n==0 and a==0,'EOF shape');eof=True
        else:raise AssertionError('unsupported IHEX record')
    need(eof and len(memory)==191744,'sparse candidate count')
    return memory,types,starts

def take(memory,address,size):
    need(all(address+i in memory for i in range(size)),'no invented source byte')
    return bytes(memory[address+i] for i in range(size))

def coverage(memory,start,size):
    missing=[a for a in range(start,start+size) if a not in memory]
    runs=[]
    for a in missing:
        if runs and runs[-1]['end_exclusive']==a:runs[-1]['end_exclusive']+=1;runs[-1]['bytes']+=1
        else:runs.append(dict(start=a,end_exclusive=a+1,bytes=1))
    return dict(start=start,end_exclusive=start+size,requested_bytes=size,
                captured_bytes=size-len(missing),missing=runs,holes_materialized=False)

def rows(address,size,main_data,ram_view=False,path=MAIN):
    # One continuous candidate segment is mapped to an explicitly described
    # source/virtual-address view. This is disassembly, never a CPU image run.
    mapped_base=0x1ffffd50 if ram_view else 0x40000
    p=subprocess.run([str(R2),'-n','-q','-a','riscv','-b','32','-m',hex(mapped_base),
                      '-c',f'pDj {size} @ {address}','-c','q',str(path)],
                     capture_output=True,encoding='utf-8',timeout=40,check=True)
    result=[]
    for r in json.loads(p.stdout):
        va=r.get('addr',r.get('offset'));offset=va-mapped_base;raw=main_data[offset:offset+r['size']]
        need(0<=offset and len(raw)==r['size'] and raw.hex()==r['bytes'],'fresh r2 byte equality')
        result.append(dict(VA=va,source_flash_VA=0x40000+offset,size=r['size'],raw_hex=raw.hex(),disassembly=r['opcode']))
    need(sum(r['size'] for r in result)==size and result[0]['VA']==address,'bounded full instruction partition')
    need(all(a['VA']+a['size']==b['VA'] for a,b in zip(result,result[1:])),'no instruction holes')
    return result

def flow(row):
    """Decode control fields only, not instruction effects."""
    pc=row['VA'];raw=bytes.fromhex(row['raw_hex']);x=int.from_bytes(raw,'little');size=len(raw);nextpc=pc+size
    kind='linear';edges=[nextpc];call=None;condition=None
    if size==4:
        op=x&127;rd=(x>>7)&31;rs1=(x>>15)&31;rs2=(x>>20)&31;f=(x>>12)&7
        if x==0x30200073:kind='MRET';edges=[]
        elif op==0x6f:
            imm=SX(((x>>31)&1)<<20|((x>>21)&1023)<<1|((x>>20)&1)<<11|((x>>12)&255)<<12,21)
            if rd==0:kind='direct_jump';edges=[pc+imm]
            else:kind='direct_call';call=pc+imm
        elif op==0x63:
            imm=SX(((x>>31)&1)<<12|((x>>25)&63)<<5|((x>>8)&15)<<1|((x>>7)&1)<<11,13)
            kind='branch';edges=[pc+imm,nextpc];condition=dict(funct3=f,rs1=rs1,rs2=rs2)
        elif op==0x67:
            kind='return' if rd==0 and rs1==1 and SX(x>>20,12)==0 else 'indirect_tail' if rd==0 else 'indirect_call'
            if rd==0:edges=[]
    else:
        q=x&3;f=x>>13
        if q==1 and f in [1,5]:
            delta=SX(((x>>12)&1)<<11|((x>>11)&1)<<4|((x>>9)&3)<<8|((x>>8)&1)<<10|((x>>7)&1)<<6|((x>>6)&1)<<7|((x>>3)&7)<<1|((x>>2)&1)<<5,12)
            if f==5:kind='direct_jump';edges=[pc+delta]
            else:kind='direct_call';call=pc+delta
        elif q==1 and f in [6,7]:
            delta=SX(((x>>12)&1)<<8|((x>>10)&3)<<3|((x>>5)&3)<<6|((x>>3)&3)<<1|((x>>2)&1)<<5,9)
            kind='branch';edges=[pc+delta,nextpc];condition=dict(compressed=True,not_equal=f==7,rs1=8+((x>>7)&7),rs2=0)
        elif q==2 and f==4 and ((x>>2)&31)==0:
            r=(x>>7)&31
            if not (x>>12)&1:kind='return' if r==1 else 'indirect_tail';edges=[]
            else:kind='indirect_call'
    return dict(PC=pc,kind=kind,successors=edges,call_target=call,condition=condition)

def local_graph(entry,instructions,known_indirect=None):
    data={x['VA']:x for x in instructions};todo=[entry];visited=set();nodes=[];external=[]
    while todo:
        pc=todo.pop()
        if pc in visited:continue
        if pc not in data:external.append(pc);continue
        visited.add(pc);node=flow(data[pc])
        if known_indirect and pc in known_indirect:node['resolved_numeric_control_target']=known_indirect[pc]
        nodes.append(node);todo.extend(node['successors'])
    need(visited==set(data),'whole captured local CFG, no first-RET truncation')
    need(not external,'no unrecorded local edge')
    return dict(entry=entry,instruction_count=len(visited),bytes=sum(data[x]['size'] for x in visited),
                local_nodes=sorted(nodes,key=lambda x:x['PC']),holes=0,
                calls_presume_return_only_to_describe_continuation=True)

def critical_gate(memory,ram):
    word=lambda va:int.from_bytes(take(memory,va,4),'little')
    rword=lambda va:int.from_bytes(take(ram,va,4),'little')
    # Decode actual unsigned comparisons and registers; never substitute an
    # end-exclusive convention based on a source API name.
    for pc,expected,blob in [(0x20000010,(7,12,11),ram),(0x20000032,(7,14,15),ram)]:
        x=int.from_bytes(take(blob,pc,4),'little')
        need(x&127==0x63 and ((x>>12)&7,(x>>15)&31,(x>>20)&31)==expected,'inclusive unsigned branch '+hex(pc))
    need(word(0x6e0ae)==0x30200073,'outer MRET, not RET')
    x=word(0x6e04e);need(x&127==0x13 and (x>>7)&31==12 and (x>>15)&31==12 and SX(x>>20,12)==-184,'second-copy lastword bound')
    # Raw return instructions/LI inputs are bound independently of the SDK prose.
    need(take(ram,0x20000462,4).hex()=='05458280','literal result1 followed by RET')
    need(take(ram,0x20000486,4).hex()=='01458280','literal result0 followed by RET')
    need(take(ram,0x20000478,2).hex()=='9422','unresolved compressed opcode retained')

def xwchc_lbu(h):
    need((h&3,h>>13)==(0,1),'QK_C_LBU fixed funct3/quadrant')
    return dict(rd=8+((h>>2)&7),rs1=8+((h>>7)&7),
                unsigned_offset=((h>>12)&1)|(((h>>10)&3)<<3)|(((h>>5)&3)<<1),read_bytes=1,
                zero_extension_bits=32,profile='LLVM HasVendorXwchc',physical_CPU_profile_proved=False)

def derive():
    source=HEX.read_bytes();need(SHA(source)=='5a4331c80f71dda3fc28e13481e185bda6877d8be7977cbfa0238c2f0baadf23','candidate identity')
    sealpath=CARRIER/'final-audit.json';need(SHA(sealpath.read_bytes())=='3dae961aea12463a0bf222cabc834572fda131f17ad1b5b752ce075adad43775','carrier sealed audit identity')
    seal=load(sealpath)
    for item in seal['members']:
        p=CARRIER/item['path'];need(p.parent==CARRIER and p.stat().st_size==item['bytes'] and SHA(p.read_bytes())==item['sha256'],'sealed carrier member')
    memory,types,starts=sparse_hex(source);main_data=MAIN.read_bytes()
    need(len(main_data)==191574 and SHA(main_data)=='b02cf8ec6829425a558887bd6bc10d28ae1f0e2e9e1850333f0bab6088e9e941','main segment')
    need(main_data==take(memory,0x40000,len(main_data)),'independent IHEX versus decoded main segment')
    header=HEADER.read_bytes();need(SHA(header)=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e','archived matching candidate header')
    word=lambda pc:int.from_bytes(take(memory,pc,4),'little')
    hi_lo=lambda hi,lo,pc_relative:(((hi if pc_relative else 0)+(word(hi)&0xfffff000)+SX(word(lo)>>20,12))&0xffffffff)
    entry=rows(0x40000,4,main_data);startup=rows(0x6e06e,68,main_data);initializer=rows(0x6dffc,114,main_data)
    seed=rows(0x20000010,48,main_data,True);memcmp=rows(0x20000442,72,main_data,True)
    # Known mapping is arithmetic over explicit copy operands, not an execution.
    ram={0x20000010+i:v for i,v in enumerate(take(memory,0x402c0,48))}
    ram.update({0x20000040+i:v for i,v in enumerate(take(memory,0x402f0,0x2e80))})
    critical_gate(memory,ram)
    root_edge=flow(entry[0]);need(root_edge['kind']=='direct_jump' and root_edge['successors']==[0x6e06e],'entry JAL x0')
    operands=dict(GP=hi_lo(0x6e06e,0x6e072,True),SP=hi_lo(0x6e076,0x6e07a,True),
                  seed_source=hi_lo(0x6e07e,0x6e082,True),seed_destination=hi_lo(0x6e086,0x6e08a,True),
                  seed_end_exclusive=hi_lo(0x6e08e,0x6e092,True),
                  copy1_source=hi_lo(0x6e028,0x6e036,False),copy1_destination=hi_lo(0x6e024,0x6e032,False),
                  copy1_last_word=hi_lo(0x6e020,0x6e02e,False),
                  copy2_source=hi_lo(0x6e04a,0x6e056,False),copy2_destination=hi_lo(0x6e046,0x6e052,False),
                  copy2_last_word=hi_lo(0x6e042,0x6e04e,False),
                  copy_helper_call1=(hi_lo(0x6e03a,0x6e03e,True)&~1),copy_helper_call2=(hi_lo(0x6e05a,0x6e05e,True)&~1),
                  zero_helper_tail=(hi_lo(0x6e066,0x6e06a,True)&~1),
                  RAM_JT_0=hi_lo(0x6dffe,0x6e008,False),RAM_JT_1=hi_lo(0x6e00e,0x6e012,False),RAM_JT_2=hi_lo(0x6e018,0x6e01c,False))
    need(operands==dict(GP=0x20004000,SP=0x20010000,seed_source=0x402c0,seed_destination=0x20000010,seed_end_exclusive=0x20000040,
          copy1_source=0x402f0,copy1_destination=0x20000040,copy1_last_word=0x20002ebc,
          copy2_source=0x6ec94,copy2_destination=0x20002ebc,copy2_last_word=0x20002f48,
          copy_helper_call1=0x20000010,copy_helper_call2=0x20000010,zero_helper_tail=0x20000022,
          RAM_JT_0=0x200007d0,RAM_JT_1=0x20002568,RAM_JT_2=0x20002e80),'all raw entry/initializer operands')
    for pc,offset in [(0x6e00c,0),(0x6e016,4),(0x6e02c,8)]:
        x=int.from_bytes(take(memory,pc,2),'little')
        need(x&3==0 and x>>13==6,'compressed RAM JT SW')
        decoded=((x>>5)&1)<<6|((x>>10)&7)<<3|((x>>6)&1)<<2
        need(decoded==offset and 8+((x>>7)&7)==15 and 8+((x>>2)&7)==14,'RAM JT SW register+offset')
    copy_contracts=[]
    for number in [1,2]:
        dest=operands[f'copy{number}_destination'];last=operands[f'copy{number}_last_word'];src=operands[f'copy{number}_source'];n=last-dest+4
        need(n%4==0 and src%4==0 and dest%4==0,'finite word-copy operands')
        copy_contracts.append(dict(call_PC=0x6e03e if number==1 else 0x6e05e,helper=0x20000010,
          source=coverage(memory,src,n),destination_start=dest,destination_end_exclusive=last+4,
          last_word_start_inclusive=last,word_count=n//4,comparison_funct3=7,
          comparison='unsigned a2 >= a1; continue including equality',
          bytes=n,normal_memory_access_success_assumed=True))
    need(copy_contracts[1]['source']['missing']==[dict(start=0x6ed20,end_exclusive=0x6ed24,bytes=4)],'explicit extra source word absent')
    zero_start=(int.from_bytes(take(ram,0x20000022,4),'little')&0xfffff000)+SX(int.from_bytes(take(ram,0x2000002a,4),'little')>>20,12)
    zero_last=(int.from_bytes(take(ram,0x20000026,4),'little')&0xfffff000)+SX(int.from_bytes(take(ram,0x2000002e,4),'little')>>20,12)
    need((zero_start,zero_last)==(0x20002f48,0x20003664),'zero-helper literal operands')
    # Every prescribed table value is classified against existing capture or
    # explicit initialized-RAM source intervals, not a broad low-RAM guess.
    definitions={0:'VER_LIB',2:'tmos_memcmp',5:'tmos_memset',6:'tmos_memcpy',63:'GATT_RegisterService',80:'GAPRole_SetParameter',92:'GAPRole_PeripheralStartDevice'}
    slots=[]
    for index,name in definitions.items():
        pc=0x40034+4*index;target=word(pc)
        row=dict(slot=index,slot_address=pc,value=target,candidate_header_name=name)
        if target in memory:row.update(classification='captured_flash',source_flash_VA=target)
        elif 0x20000040<=target<0x20002ebc:
            src=0x402f0+target-0x20000040;need(src in memory,'RAM function has captured load source')
            row.update(classification='conditionally_initialized_RAM',source_flash_VA=src,copy_call_PC=0x6e03e)
        else:raise AssertionError('unclassified requested slot')
        row['raw_prefix_hex']=take(memory,row['source_flash_VA'],min(12,0x6ec56-row['source_flash_VA'])).hex()
        slots.append(row)
    version_address=word(0x40034);version=[]
    for i in range(64):
        b=memory[version_address+i]
        if b==0:break
        version.append(b)
    need(bytes(version)==b'CH32V20x_BLE_LIB_V1.40','actual candidate version string')
    # Both null/zero-length early path and result literals are source-bound.
    # The standard r2 FLD rendering is retained. An independently documented
    # vendor profile supplies a separate conditional integer-load meaning.
    x=int.from_bytes(take(ram,0x20000478,2),'little')
    need((x&3,x>>13)==(0,1),'compressed FLD/reserved-under-RV32IMAC encoding')
    td=SCOPE/'instruction-reference/RISCVInstrInfoXwch.td';test=SCOPE/'instruction-reference/xwchc-valid.s'
    td_raw=td.read_bytes();test_raw=test.read_bytes()
    need(SHA(td_raw)=='d18a5c4d0722e20d3d0398f180931118a5125c9ada56a64d32c602ad5bd71490','LLVM Xwchc source pin')
    need(hashlib.sha1(b'blob '+str(len(td_raw)).encode()+b'\0'+td_raw).hexdigest()=='6a40511deb0a8964b16dc06af61575d7cf48b9b6','LLVM source Git blob')
    need(SHA(test_raw)=='d4b64865497e1ecb8a8e3089c5bdc961b54cdedcdb8c3116bf679c70df683b32','LLVM official test pin')
    need(hashlib.sha1(b'blob '+str(len(test_raw)).encode()+b'\0'+test_raw).hexdigest()=='da0a3e44840bfc80efc7e0ee43e73e942a7ca155','LLVM test Git blob')
    for fragment in ['let Predicates = [HasVendorXwchc]', 'def QK_C_LBU : RVInst16CL<0b001, OPC_C0',
                     'let Inst{12} = imm{0}', 'let Inst{11-10} = imm{4-3}', 'let Inst{6-5} = imm{2-1}',
                     'CompressPat<(LBU GPRC:$rd, BasePtrC:$rs1, uimm5:$imm)']:
        need(fragment in td_raw.decode('utf-8'),'source conditional opcode definition')
    official_vectors=[]
    for expected,h in [(0,0x2000),(1,0x3000),(2,0x2020),(4,0x2040),(8,0x2400),(16,0x2800)]:
        decoded=xwchc_lbu(h)
        need((decoded['rd'],decoded['rs1'],decoded['unsigned_offset'])==(8,8,expected),'official encoding crosscheck')
        rawbytes=h.to_bytes(2,'little');test_marker=f'# CHECK-ASM: encoding: [0x{rawbytes[0]:02x},0x{rawbytes[1]:02x}]'
        need(test_marker in test_raw.decode('utf-8'),'actual official test encoding')
        official_vectors.append(dict(raw_hex=rawbytes.hex(),expected_offset=expected,decoded=decoded))
    xwchc=xwchc_lbu(x);need((xwchc['rd'],xwchc['rs1'],xwchc['unsigned_offset'])==(13,13,0),'candidate raw Xwchc operands')
    memgraph=local_graph(0x20000442,memcmp)
    need(not any(n['kind'] in ['direct_call','indirect_call','indirect_tail'] for n in memgraph['local_nodes']),'memcmp no calls')
    for pc,op,rs2 in [(0x20000446,3,None),(0x2000044a,35,0),(0x2000045e,35,14),(0x20000482,35,14)]:
        src=0x402f0+pc-0x20000040;y=word(src)
        imm=SX(y>>20,12) if op==3 else SX(((y>>25)<<5)|((y>>7)&31),12)
        need(y&127==op and (y>>15)&31==15 and imm==524 and (y>>12)&7==2,'memcmp MMIO operand')
        if rs2 is not None:need((y>>20)&31==rs2,'memcmp MMIO source register')
    need(word(0x402f0+0x20000442-0x20000040)&0xfffff000==0x40024000,'memcmp MMIO base')
    need(take(ram,0x2000044e,4).hex()=='0f100000','memcmp FENCE.I')
    need(take(ram,0x20000474,4).hex()=='03480800','first compare input standard LBU')
    for pc,rd,rs1,rs2 in [(0x2000046c,16,10,15),(0x20000470,13,11,15)]:
        x=int.from_bytes(take(ram,pc,4),'little')
        need(x&127==0x33 and x>>25==0 and (x>>12)&7==0 and
             ((x>>7)&31,(x>>15)&31,(x>>20)&31)==(rd,rs1,rs2),'raw input pointer ADD fields')
    for pc,rs1,rs2,target in [(0x20000468,12,15,0x2000045a),(0x2000047a,16,13,0x20000466)]:
        x=int.from_bytes(take(ram,pc,4),'little');node=flow(dict(VA=pc,raw_hex=take(ram,pc,4).hex()))
        need(x&127==0x63 and (x>>12)&7==0 and ((x>>15)&31,(x>>20)&31)==(rs1,rs2) and node['successors'][0]==target,'raw equality branch fields')
    for pc,reg,target,nonzero in [(0x20000452,10,0x2000045a,False),(0x20000454,11,0x2000045a,False),(0x20000458,12,0x2000046c,True)]:
        node=flow(dict(VA=pc,raw_hex=take(ram,pc,2).hex()))
        need(node['successors'][0]==target and node['condition']['rs1']==reg and node['condition']['not_equal']==nonzero,'raw NULL/length guards')
    counterfixtures=[]
    for name,which,pc,mutation in [
      ('exclusive_copy_branch','ram',0x20000010,lambda v:v^(1<<12)),
      ('exclusive_zero_branch','ram',0x20000032,lambda v:v^(1<<12)),
      ('MRET_changed_to_RET','flash',0x6e0ae,lambda v:0x00008067),
      ('second_copy_bound_plus4','flash',0x6e04e,lambda v:(v+(4<<20))&0xffffffff),
      ('return1_inverted','ram',0x20000462,lambda v:v^(1<<2))]:
        mm=memory.copy();rr=ram.copy();target=rr if which=='ram' else mm;size=2 if pc==0x20000462 else 4
        v=int.from_bytes(take(target,pc,size),'little');modified=mutation(v).to_bytes(size,'little')
        for i,b in enumerate(modified):target[pc+i]=b
        try:critical_gate(mm,rr)
        except AssertionError as ex:counterfixtures.append(dict(name=name,rejected=True,gate=str(ex),PC=pc))
        else:raise AssertionError('raw operand mutation accepted')
    tsl=TSL.read_bytes();need(SHA(tsl)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','original runtime identity')
    need(tsl[0x1072c:0x10730].hex()=='73901234' and tsl[0x10730:0x10734].hex()=='6f70120d','original reset MEPC write/JAL x0')
    need(b'CH32V20x_BLE_LIB_V1.3\0' in tsl,'original runtime embedded marker')
    # Historical comparison is optional provenance research, never a replacement
    # source. Derive its own entry and copy source before comparing RAM bytes.
    hp=SCOPE/'carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin';hb=hp.read_bytes()
    need(SHA(hb)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22','historical candidate pin')
    hw=lambda pc:int.from_bytes(hb[pc-0x40000:pc-0x40000+4],'little')
    hhi=lambda hi,lo,relative:(((hi if relative else 0)+(hw(hi)&0xfffff000)+SX(hw(lo)>>20,12))&0xffffffff)
    hstart=flow(dict(VA=0x40000,raw_hex=hb[:4].hex()))['successors'][0]
    need(hstart==0x6de7e,'actual historical initial jump')
    hrows=rows(hstart,68,hb,path=hp);hcall=next(r for r in hrows if r['VA']==hstart+0x3c)
    hinit=flow(hcall)['call_target'];need(hinit==0x6de0c,'actual historical initializer call')
    hirows=rows(hinit,114,hb,path=hp)
    hseed=hhi(hstart+0x10,hstart+0x14,True)
    hsource=hhi(hinit+0x2c,hinit+0x3a,False)
    hdest=hhi(hinit+0x28,hinit+0x36,False)
    hlast=hhi(hinit+0x24,hinit+0x32,False)
    hhelper=(hhi(hinit+0x3e,hinit+0x42,True)&~1)
    htarget=hw(0x4003c);hmemcmp=hsource+htarget-hdest
    need((hseed,hsource,hdest,hhelper,htarget,hmemcmp)==(0x40280,0x402b0,0x20000040,0x20000010,0x20000442,0x406b2),'historical raw own copy mapping')
    need(hb[hseed-0x40000:hseed-0x40000+18]==take(memory,0x402c0,18),'historical copy-helper18B same inclusive code')
    need(hdest<=htarget and htarget+72<=hlast+4,'historical comparison within actual copied domain')
    hbytes=hb[hmemcmp-0x40000:hmemcmp-0x40000+72];mbytes=take(memory,0x406f2,72)
    need(len(hbytes)==72 and hbytes==mbytes,'mapped historical72B exactly equal')
    hv=hw(0x40034);hversion=hb[hv-0x40000:].split(b'\0',1)[0]
    need(hversion==b'CH32V20x_BLE_LIB_V1.31','historical actual marker')
    history=dict(source=ref(hp),entry=hstart,initializer=hinit,seed_source=hseed,
       bootstrap_instructions=hrows,initializer_instructions=hirows,
       copy_source=hsource,copy_destination=hdest,copy_last_word_inclusive=hlast,
       RAM_copy_helper_call_target=hhelper,slot_4003C=htarget,memcmp_source_flash_VA=hmemcmp,
       memcmp_bytes=72,memcmp_sha256=SHA(hbytes),mapped_memcmp_byte_equal_to_main=True,
       same_flash_address_byte_equality_required=False,version_pointer=hv,version=hversion.decode('ascii'),
       first21_marker_bytes_equal_to_runtime_prefix=hversion[:21]==b'CH32V20x_BLE_LIB_V1.3',
       version_NUL_terminated_string_equal_to_runtime=False,
       historical_candidate_is_original_resident_identity_proof=False)
    report=dict(schema='WCH-V140-candidate-resident-entry-static-contract-v1',passed=True,candidate_only=True,
      sources=[ref(HEX),ref(MAIN),ref(CARRIER/'final-audit.json'),ref(HEADER),ref(SCOPE/'public-download.json'),ref(TSL),ref(td),ref(test)],tools=[ref(R2)],
      original_hex_summary=dict(captured_bytes=len(memory),bounding_start=min(memory),bounding_end_exclusive=max(memory)+1,
        sparse_hole_bytes=max(memory)+1-min(memory)-len(memory),record_types=types,start_records=starts),
      header=dict(entry_word=word(0x40000),reserved_40004_word=word(0x40004),
        UUID_u16_at_40008=[struct.unpack_from('<H',take(memory,0x40008,44),i)[0] for i in range(0,44,2)],
        UUID_area_is_version_string=False,function_table_base=0x40034,function_table_complete_extent_proved=False,
        version_pointer=version_address,version_string=bytes(version).decode('ascii'),slots=slots),
      entry=dict(raw_operands=operands,entry_control=root_edge,startup_instructions=startup,initializer_instructions=initializer,
        startup_graph=local_graph(0x6e06e,startup),initializer_graph=local_graph(0x6dffc,initializer,{0x6e03e:0x20000010,0x6e05e:0x20000010,0x6e06a:0x20000022}),
        bootstrap_copy=dict(source=0x402c0,destination=0x20000010,end_exclusive=0x20000040,bytes=48,word_count=12,
          guard_PC=0x6e096,backedge_PC=0x6e0a6,sha256=SHA(take(memory,0x402c0,48))),
        RAM_seed_instructions=seed,RAM_copy_graph=local_graph(0x20000010,seed[:7]),RAM_zero_graph=local_graph(0x20000022,seed[7:]),
        word_copy_contracts=copy_contracts,copy_destination_overlap=dict(start=0x20002ebc,end_exclusive=0x20002ec0,bytes=4,
          later_copy_wins_only_if_memory_transactions_complete=True),
        zero_contract=dict(start=zero_start,last_word_start_inclusive=zero_last,end_exclusive=zero_last+4,
          bytes=zero_last-zero_start+4,words=(zero_last-zero_start)//4+1,
          comparison='unsigned a4 >= a5; zero including equality',
          overwrites_unknown_second_copy_last_word=[0x20002f48,0x20002f4c]),
        uninitialized_low_word_0C_not_written_by_this_entry=True,
        MRET_PC=0x6e0ae,MEPC_modified_by_bounded_entry=False,
        RAM_instruction_visibility_or_coherence_proved=False,interrupt_atomicity_proved=False,
        required_conditions=['candidate flash capture mapped at original addresses','writable/executable low RAM for copied helpers and functions',
          'successful word reads including absent source word6ED20..6ED24, or separately proved nonfaulting platform mapping',
          'writable stack near numeric20010000','instruction-fetch visibility after bootstrap writes','valid MSTATUS/MEPC/vendor MRET semantics',
          'no destructive interleaving while RAM jump table and function image are initialized']),
      memcmp=dict(slot_address=0x4003c,target=0x20000442,source_flash_VA=0x406f2,bytes=72,
        instructions=memcmp,CFG=memgraph,MMIO_address=0x4002420c,
        side_effect_sequence=[dict(PC=0x20000446,operation='LW a4,[address]'),dict(PC=0x2000044a,operation='SW zero,[address]'),
          dict(PC=0x2000044e,operation='FENCE.I'),dict(PCs=[0x2000045e,0x20000482],operation='SW a4,[address] on selected return path')],
        zero_or_null_path=dict(check_PCs=[0x20000452,0x20000454,0x20000458],literal_a0=1,return_PC=0x20000464),
        loop=dict(index_register=15,initial_zero_PC=0x20000456,increment_PC=0x20000466,
          length_equal_exit_PC=0x20000468,first_input_LBU_PC=0x20000474,comparison_PC=0x2000047a,
          vendor_second_input_PC=0x20000478,vendor_raw_hex='9422',
          standard_r2_description='fld fa3, 0(a3)',standard_RV32IMAC_integer_load_proved=False,
          Xwchc_profile_decode=xwchc,second_input_read_width_proved_under_Xwchc=1,
          full_byte_compare_semantics_proved_under_Xwchc=True,physical_ISA_profile_proved=False,
          input_read_order=['uint8 at original_a0+uint32_index','uint8 at original_a1+uint32_index'],
          nonnull_positive_length_index_range='0..original_a2-1, stopping at first mismatch',
          address_arithmetic='uint32 modulo; no subsequent address-wrap/null guard'),
        branch_result_literals=dict(all_equal_or_empty_or_null_path=1,first_mismatch_path=0),
        Boolean_semantics_conditioned_on_Xwchc_and_successful_memory_accesses=True,
        source_opcode_evidence=dict(LLVM_definition=ref(td),definition_lines=[41,52],standard_LBU_CompressPat_lines=[131,133],
          official_tests=ref(test),official_test_vectors=official_vectors,installed_new_toolchain=False),
        original_TSL9_resident_memcmp_equivalence_proved=False),
      original_runtime_context=dict(reset_MEPC_write_PC=0x1872c,reset_MEPC_numeric=0x9008,reset_JALx0_PC=0x18730,resident_numeric_target=0x40000,
        GP_numeric=0x20004000,SP_numeric=0x20010000,
        candidate_shape_can_conditionally_preserve_MEPC_and_MRET_to_9008=True,
        candidate_version='V1.40',runtime_embedded_version='V1.3',identity_or_compatibility_proved=False),
      historical_mapped_callee_comparison=history,
      raw_operand_counterfixtures=counterfixtures,unresolved_custom_instruction_under_standard_RV32IMAC=True,
      vendor_instruction_interpretation_available_under_explicit_Xwchc_profile=True,physical_ISA_profile_proved=False,
      original_TSL9_resident_identity_proved=False,physical_RAM_capacity_proved=False,
      target_executed=False,emulation=False,network=False,hardware=False,provider_generated=False,target_ready=False,OTA_ready=False)
    return report

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
    report=derive();p=OUT/'contract.json';encoded=(json.dumps(report,indent=2)+'\n').encode('utf-8')
    if a.check:
        need(p.read_bytes()==encoded,'readonly rederived contract')
        if (OUT/'seal.json').exists():
            s=load(OUT/'seal.json')
            for name,row in s['files'].items():
                path=OUT/name;need(path.parent==OUT and path.stat().st_size==row['bytes'] and SHA(path.read_bytes())==row['sha256'],'seal '+name)
    else:p.write_bytes(encoded)
    source_map=dict(schema='WCH-candidate-resident-entry-source-map-v1',candidate_only=True,
       primary_inputs=report['sources'],historical_segment=report['historical_mapped_callee_comparison']['source'],
       archived_public_source_URLs=[load(SCOPE/'public-download.json')['source_url'],
         'https://api.github.com/repos/llvm/llvm-project/git/blobs/6a40511deb0a8964b16dc06af61575d7cf48b9b6',
         'https://api.github.com/repos/llvm/llvm-project/git/blobs/da0a3e44840bfc80efc7e0ee43e73e942a7ca155'],
       local_header_line_spans=dict(candidate_version=[1,15],function_and_RAM_table_bases=[2712,2726],
         Boolean_memcmp_declaration=[2771,2777]),
       Xwchc_source_line_spans=dict(predicate_and_LBU_encoding=[41,52],standard_LBU_semantic_compression=[131,133],
         official_offset_encoding_tests=[7,27]),
       mapped_code_ranges=[dict(flash=0x6e06e,bytes=68,role='candidate startup'),
          dict(flash=0x6dffc,bytes=114,role='candidate initializer'),
          dict(flash=0x402c0,conditional_RAM=0x20000010,bytes=48,role='copied copy/zero helpers'),
          dict(flash=0x406f2,conditional_RAM=0x20000442,bytes=72,role='candidate comparator'),
          dict(historical_flash=0x406b2,conditional_RAM=0x20000442,bytes=72,role='historical mapped comparator comparison')],
       fetches_performed_by_this_checker=0,target_executed=False,emulation=False,provider_generated=False,
       physical_ISA_profile_proved=False,original_TSL9_resident_identity_proved=False)
    sp=OUT/'source-map.json';sb=(json.dumps(source_map,indent=2)+'\n').encode('utf-8')
    if a.check:need(sp.read_bytes()==sb,'readonly rederived source map')
    else:sp.write_bytes(sb)
    print(json.dumps(dict(passed=True,check=a.check,entry_target=0x6e06e,entry_bytes=68,initializer_bytes=114,
      extra_source_missing_bytes=4,memcmp_bytes=72,LLVM_Xwchc_profile_decode_proved=True,physical_ISA_profile_proved=False,
      raw_operand_counterfixtures_rejected=len(report['raw_operand_counterfixtures']),candidate_only=True)))

if __name__=='__main__':main()
