#!/usr/bin/env python3
"""Check CPU state immediately before a synthetic failing first MMIO read.

No exception handler, bus transaction, asynchronous interrupt or physical trap
is modeled. Uses the existing limited, exact-encoding instruction decoder.
"""
import probe
import trace

MASK=0xffffffff

def require(condition,msg):
    if not condition: raise ValueError(msg)

def until_first_load(data,code,enable):
    regs=[0]*32
    regs[10]=0x40; regs[11]=enable; regs[12]=0x12121212; regs[13]=0x13131313
    pc=0x19124; sequence=[]
    for _ in range(8):
        raw,op=trace.decode(data,pc,code)
        sequence.append((pc,raw.hex(),op))
        if op[0]=='load':
            address=(regs[op[2]]+op[3])&MASK
            return pc,address,tuple(regs),tuple(sequence)
        old=pc; pc+=len(raw)
        if op[0]=='beqz':
            if regs[op[1]]==0: pc=old+op[2]
        elif op[0]=='lui': regs[op[1]]=op[2]
        else: raise ValueError('unexpected pre-load instruction')
    raise ValueError('no bounded load')

def check(data,code,enable):
    original=until_first_load(data,None,enable)
    candidate=until_first_load(data,code,enable)
    expected_pc=0x19136 if enable==0 else 0x1912a
    require(original[0]==expected_pc and candidate[0]==0x19128,'load PC')
    require(original[1]==candidate[1]==0x40021018,'effective MMIO address')
    require(original[2][12:14]==(0x12121212,0x13131313),'original a2/a3')
    require(candidate[2][12:14]==(0x40021000,0x13131313),'candidate a2/a3')
    require(original[3][0][2][0]=='beqz' and candidate[3][0][2][0]=='lui', 'branch order')
    require([s[2][0] for s in original[3]]==['beqz','lui','load'],'original prefix')
    require([s[2][0] for s in candidate[3]]==['lui','load'],'candidate prefix')
    return original,candidate

def main():
    data=probe.BIN.read_bytes(); probe.check_identity(data)
    for name in probe.WINDOWS: probe.check_window(data,name)
    altered=bytearray(data); altered[0x19124-probe.BASE:0x19126-probe.BASE]=b'\x00\x00'
    try: until_first_load(altered,None,1)
    except ValueError as exc: require('unhandled instruction' in str(exc),'wrong original mutation failure')
    else: raise ValueError('mutated original accepted')
    for mode,code in trace.built_candidates():
        for enable in (0,1,2,MASK):
            orig,cand=check(data,code,enable)
            print(mode,'a1=%#x'%enable,'original PC=%#x'%orig[0],
                  'candidate PC=%#x'%cand[0],'address=%#x'%orig[1],
                  'a2 original=%#x candidate=%#x'%(orig[2][12],cand[2][12]))
        # Mutate the exact candidate bytes that are subsequently decoded.
        mutated=bytes.fromhex('0000')+code[2:]
        try: check(data,mutated,1)
        except ValueError as exc: require('unhandled instruction' in str(exc),'wrong mutation failure')
        else: raise ValueError('mutated candidate accepted')
    print('PASS: both compiled candidates, four a1 values, bad-entry controls')
    print('Synthetic pre-load state only; no real MMIO or trap outcome established.')
if __name__=='__main__': main()
