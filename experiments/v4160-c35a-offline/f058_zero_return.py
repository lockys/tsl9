"""Synthetic post-call continuation; no external instruction is executed."""
import hashlib
from writer_projection import MASK, Fault

BIN_SHA256 = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CODE = {0xf09c:'b240', 0xf09e:'8547', 0xf0a0:'17d7ff1f',
        0xf0a4:'2306f7ee', 0xf0a8:'0145', 0xf0aa:'4101', 0xf0ac:'6ff07fd4'}

def code_from_bin(raw):
    if hashlib.sha256(raw).hexdigest() != BIN_SHA256:
        raise ValueError('BIN SHA-256 mismatch')
    return {pc: raw[pc-0x8000:pc-0x8000+len(bytes.fromhex(h))] for pc,h in CODE.items()}

def execute(code, initial, memory, deny_read=(), deny_write=(), _mutant=None):
    """Injected state at f09c; RAM is shared, byte-addressed, accesses atomic."""
    if len(initial) != 32 or any(not isinstance(v, int) or not 0 <= v <= MASK for v in initial):
        raise ValueError('expected 32 RV32 registers')
    r=list(initial); r[0]=0; mem=dict(memory); events=[]; trace=[]; pc=0xf09c
    def fault(reason):
        raise Fault(reason, pc, r, mem, events, trace)
    def access(kind, addr, size, value=0):
        addr &= MASK
        addresses=[(addr+i)&MASK for i in range(size)]
        event=(kind,pc,addr,size,value & ((1 << (8*size))-1)) if kind=='write' else (kind,pc,addr,size)
        if _mutant != 'fault_order': events.append(event)
        denied=deny_write if kind=='write' else deny_read
        if any(a not in mem or a in denied for a in addresses): fault(kind)
        if _mutant == 'fault_order': events.append(event)
        if kind=='read': return sum(mem[a] << (8*i) for i,a in enumerate(addresses))
        for i,a in enumerate(addresses): mem[a]=(value >> (8*i)) & 255
    while True:
        if pc not in CODE or code.get(pc)!=bytes.fromhex(CODE[pc]): fault('instruction')
        if pc==0xf0ac: return pc,tuple(r),mem,tuple(events),tuple(trace)
        trace.append(pc)
        if pc==0xf09c: r[1]=access('read',r[2]+12,4)
        elif pc==0xf09e:
            r[15]=1
            if _mutant=='clobber': r[8]=0
        elif pc==0xf0a0: r[14]=(pc+0x1fffd000)&MASK
        elif pc==0xf0a4: access('write',r[14]-(0x113 if _mutant=='address' else 0x114),1,r[15])
        elif pc==0xf0a8: r[10]=0
        elif pc==0xf0aa: r[2]=(r[2]+16) if _mutant=='wrap' else (r[2]+16)&MASK
        pc=(pc+len(code[pc]))&MASK
