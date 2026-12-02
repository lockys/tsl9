"""Bounded, byte-checked RV32 projection; stops before either external edge."""
from writer_projection import MASK, START, CALL, Fault

# Closed instruction vocabulary at their original PCs. External JALs are checked,
# but intentionally not executed.
CODE = {
 0xbd6e:'4111', 0xbd70:'06c6', 0xbd72:'97070020', 0xbd76:'2380a71a',
 0xbd7a:'ef30e02d', 0xf058:'15c9', 0xf05a:'93874105', 0xf05e:'9c43',
 0xf060:'0547', 0xf062:'6546', 0xf064:'83c73700', 0xf068:'9983',
 0xf06a:'6389e700', 0xf06e:'0d47', 0xf070:'13068002', 0xf074:'6384e700',
 0xf078:'13060002', 0xf07c:'8146', 0xf07e:'8545', 0xf080:'17050000',
 0xf084:'130525d7', 0xf088:'6fa0cf89', 0xf08c:'4111', 0xf08e:'17050000',
 0xf092:'130545d6', 0xf096:'06c6', 0xf098:'efa08f81'}

def execute(code, initial, memory, deny_read=(), deny_write=(), _mutant=None):
    """code maps PC to instruction bytes; RAM is shared and byte addressed.

    Accesses are logged before failure; missing or denied bytes fault atomically.
    No alignment traps or executable RAM are modeled.
    """
    r=list(initial); r[0]=0; mem=dict(memory); events=[]; trace=[]; pc=START
    def fault(reason):
        raise Fault(reason,pc,r,mem,events,trace)
    def access(kind, addr, size, value=0):
        addr &= MASK
        event=(kind,pc,addr,size,value & ((1 << (8*size))-1)) if kind=='write' else (kind,pc,addr,size)
        if _mutant != 'fault_order': events.append(event)
        addresses=[(addr+i)&MASK for i in range(size)]
        denied=deny_write if kind=='write' else deny_read
        if any(a not in mem or a in denied for a in addresses): fault(kind)
        if _mutant == 'fault_order': events.append(event)
        if kind=='write':
            for i,a in enumerate(addresses): mem[a]=(value>>(8*i))&255
        else: return sum(mem[a]<<(8*i) for i,a in enumerate(addresses))
    for _ in range(32):
        expected=CODE.get(pc)
        if expected is None or code.get(pc)!=bytes.fromhex(expected): fault('instruction')
        if pc in (0xf088,0xf098): return pc,tuple(r),mem,tuple(events),tuple(trace)
        trace.append(pc); nxt=pc+len(code[pc])
        if pc in (0xbd6e,0xf08c): r[2]=(r[2]-16)&MASK
        elif pc in (0xbd70,0xf096): access('write',r[2]+12,4,r[1])
        elif pc==0xbd72: r[15]=0x2000bd72
        elif pc==0xbd76: access('write',r[15]+416,1,r[10])
        elif pc==CALL: r[1]=pc+4; nxt=0xf058
        elif pc==0xf058:
            if (r[10]&255 if _mutant=='condition' else r[10])==0: nxt=0xf08c
        elif pc==0xf05a: r[15]=(r[3]+84)&MASK
        elif pc==0xf05e: r[15]=access('read',r[15],4)
        elif pc==0xf060: r[14]=1
        elif pc==0xf062: r[12]=24 if _mutant=='immediate' else 25
        elif pc==0xf064: r[15]=access('read',r[15]+3,1)
        elif pc==0xf068: r[15] >>= 6
        elif pc in (0xf06a,0xf074):
            if r[15]==r[14]: nxt=0xf07c
        elif pc==0xf06e: r[14]=3
        elif pc==0xf070: r[12]=40
        elif pc==0xf078: r[12]=32
        elif pc==0xf07c: r[13]=0
        elif pc==0xf07e: r[12 if _mutant=='register' else 11]=1
        elif pc in (0xf080,0xf08e): r[10]=pc
        elif pc==0xf084: r[10]=(r[10]-654)&MASK
        elif pc==0xf092: r[10]=(r[10]-668)&MASK
        else: fault('unimplemented')
        pc=nxt&MASK
    fault('budget')
