"""APP V131 rasm2. Last inherited entrance fixture, all 7 RF mask paths. No device IO."""
from pathlib import Path
import runpy
q=runpy.run_path(str(Path(__file__).with_name('check_v4160_inherited_rf_mask_paths.py')))
s,code,ck,M=(q[k] for k in ('s','code','ck','M')); H=0x20002df2; marker=0x20003588
for lo,hi in [(0x641fc,0x6424a),(0x6645c,0x665b4),(0x67190,0x67198),(H,H+54)]:s['ns']['win'](s['b'],0x40000 if lo!=H else 0x20000000-0x270,lo,hi)

fields=(0x20002fa6,0x20002fa7,0x20003595,0x2000358c,0x20003594,0x20003584)
loads=(0x66506,0x66510,0x6654a,0x66556,0x66592,0x6659e)
raw=(0xaaaa0021,0xbbbb1000,0xcccc0022,0xdddd1400,0xeeee0023,0xffff1800)

def run(r,m,eq,ticks,extend=False):
    pc=0x641fc; ram=m.copy();r=r.copy();old=ram[q['state']];initial_sp=r['sp'];saved={};sample=0;waits=0;inputs=[]
    ck(all(marker+i not in ram for i in range(4)))
    def v(k):return r[k] if k in r else int(k,0)
    writes=[];calls=[]
    for _ in range(420):
        if pc==0x665b0 or (not extend and pc==0x66500):break
        at=pc;n,o,x=code[at];pc+=n;t=x[0]
        if at in (0x6650e,0x6651a):
            ck(s['b'][at-0x40000:at-0x40000+2]==(b'\x98\xa0' if at==0x6650e else b'\x98\xa2'));o='sb';x=['a4','0(s1)' if at==0x6650e else '0(a3)'];t=x[0] # conditional Xwchc byte store
        if o in ('sw','lw','sb'):
            d,k=x[1][:-1].split('(');p=(r[k]+int(d))&M
            if at==0x664c2:ck(p==marker and o=='lw');r[t]='unknown RAM word'
            elif 0x40024000<=p<0x40026000:
                if o=='lw':
                    inputs.append((at,p));sample+=1
                    if at==H+24:r[t]=0 # first status sample bit26 clear -> timer sample
                    elif at==H+48:r[t]=ticks[min(waits,len(ticks)-1)];waits+=1
                    elif at in loads:
                        ck(p==0x40025000+(144 if loads.index(at)%2==0 else 148));r[t]=raw[loads.index(at)]
                    else:r[t]=('rf',sample,M,0)
            elif o=='sb':ram[p]=r[t]&255;writes.append((p,ram[p]))
            elif o=='sw':
                if isinstance(r[t],tuple):
                    ck(at==0x66470 and p==initial_sp-24);saved[p]=r[t]
                else:ram.update({p+i:r[t]>>(8*i)&255 for i in range(4)})
            else:r[t]=s['word'](ram,p)
        elif o in ('and','andi','or','ori'):
            a=r[x[1]];b=v(x[2])&M
            if isinstance(a,tuple):
                tag,i,f,z=a;r[t]=(tag,i,f&b,z&b) if o.startswith('and') else (tag,i,f&~b,z|b)
            else:r[t]=a&b if o.startswith('and') else a|b
        elif o in ('li','lui','addi','auipc','slli','srli'):
            a=v(x[1]);b=v(x[2]) if len(x)>2 else 0;r[t]=(a if o=='li' else a<<12 if o=='lui' else at+(a<<12) if o=='auipc' else a<<b if o=='slli' else a>>b if o=='srli' else a+b)&M
        elif o=='beq':ck(at==0x664d0 and r[t]=='unknown RAM word' and r[x[1]]==0x12345678);pc=v(x[-1]) if eq else pc
        elif o=='bgez':ck(at==H+32 and r[t]==0);pc=v(x[-1])
        elif o=='bnez':
            ck(at==H+50);pc=v(x[-1]) if r[t] else pc
            if waits==len(ticks) and r[t]:break
        elif o in ('jal','jalr','ret','j'):
            if o=='jalr':d,k=t[:-1].split('(');dest=r[k]+int(d)
            else:dest=r['ra'] if o=='ret' else v(x[-1])
            if o in ('jal','jalr'):r['ra']=pc
            pc=dest&~1
            if pc==H:calls.append(r['ra'])
        else:raise ValueError((hex(at),o))
    else:raise ValueError('step bound')
    ck(ram[q['state']]==old and s['word'](ram,s['HOOK'])==0 and saved=={initial_sp-24:r['s4']})
    if extend:
        ck(calls==([0x66500,0x66542,0x6658e][:len(calls)] if not eq else []))
        values=(33,68,34,69,35,70);n=0 if eq else 6 if ticks[-1]==0 else 2*(len(calls)-1)
        ck(writes==list(zip(fields[:n],values[:n])) and [ram.get(p) for p in fields[n:]]==[m.get(p) for p in fields[n:]])
        ck([at for at,p in inputs if at in loads]==list(loads[:n]))
        ck(pc==(0x665b0 if eq or ticks[-1]==0 else H+24))
        ck((eq or len(calls)==(3 if ticks[-1]==0 else len(ticks))) and (not eq or s['word'](ram,marker)==0));return pc
    if eq:ck(pc==0x665b0 and s['word'](ram,marker)==0 and waits==0)
    else:
        ck(pc==(0x66500 if ticks[-1]==0 else H+24) and all(marker+i not in ram for i in range(4)))
        ck([p for at,p in inputs if at==H+48]==[0x40024264]*waits)
    return pc

for mask in range(4):
    for bit in range(2 if mask else 1):
        r,m=q['follow'](q['rr'],q['mm'],mask,bit,keep=True)
        ck([run(r,m,eq,ticks) for eq,ticks in [(True,()),(False,(0,)),(False,(1,1,0)),(False,(1,1,1))]]==[0x665b0,0x66500,0x66500,H+24])
        ck([run(r,m,eq,ticks,True) for eq,ticks in [(True,()),(False,(0,0,0)),(False,(0,1)),(False,(0,0,1))]]==[0x665b0,0x665b0,H+24,H+24])
print('PASS: join at 665b0: 7 bypasses preserve fields, 7 three-return traces write six sampled bytes, 14 cutoffs with two or four writes')
print('PASS: 7 inherited masks x 4 continuations: 7 marker matches, 14 first timer returns, 7 bounded busy prefixes; state byte preserved')
