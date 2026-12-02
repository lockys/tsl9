"""APP, V1.31 reference, rasm2. Eight inherited states; modeled returning RF inputs, not live hardware."""
from collections import ChainMap
from pathlib import Path
import runpy
here=Path(__file__).resolve().parent
prefix=runpy.run_path(str(here/'check_v4160_inherited_role_prefix.py'));s=prefix['s'];code=s['code'];ck=s['ck']
rf=runpy.run_path(str(here/'check_v131_outer_count_rf.py'))
records=runpy.run_path(str(here/'v4160_role_record_ledger.py'))['records']

verify_gate=runpy.run_path(str(here/'v4160_role_count_forks.py'))['verify']

gate=runpy.run_path(str(here/'v4160_role_count_forks.py'))['gate']
outcomes=runpy.run_path(str(here/'v131_count_alloc_neighbor.py'))['outcomes']
rf['g']['window'](rf['g']['b'],0x40000,0x4db18,0x4db60)
fill=runpy.run_path(str(here/'v131_count_fill_next.py'))['check']
second_replay=runpy.run_path(str(here/'v131_second_record_replay.py'))['replay']
third=runpy.run_path(str(here/'v131_third_request_handoff.py'))['request']
allocate=runpy.run_path(str(here/'v131_count_alloc_neighbor.py'))['follow']
third_fill=runpy.run_path(str(here/'v131_third_record_fill.py'))['check']
registration=runpy.run_path(str(here/'v131_after_third_registration.py'))['trace']
caller=runpy.run_path(str(here/'check_v131_role_status_caller.py'))['trace']
init_task=runpy.run_path(str(here/'check_v131_role_id_frame_survival.py'))['trace']
readback=runpy.run_path(str(here/'v131_selector_id_readback.py'))['verify']
msg_gate=runpy.run_path(str(here/'v131_id7_message_gate.py'))['verify']
for lo,hi in [(0x4e2ee,0x4e362),(0x43208,0x43242)]:rf['g']['window'](rf['g']['b'],0x40000,lo,hi)
import sys
from check_v131_message_alloc_append import run as append_message, windows as message_windows
message_code={**rf['g']['code'],**message_windows(s['b'],sys.argv[3])}
from v131_id7_pending_post import verify as verify_post
post_results=[]
from v131_id7_scheduler_selection import bind
select_id=bind(s['b']);scan_results=[]
from v131_id7_dequeue_identity import bind as bind_receiver
receive=bind_receiver(s['b']);received=[]
from check_v131_id7_message_header import bind as bind_header
from check_v131_a2_key_route import bind as bind_a2
from check_v131_a2_after_return import bind as bind_after_a2
after_a2=bind_after_a2(s['b']);release_args=[]
header=bind_header(s['b']);a2route=bind_a2(s['b']);header_reads=[];a2_results=[]
from v131_a2_release_replay import replay as release_message
from v131_id7_empty_return import run as empty_return
for lo,hi in [(0x4660c,0x46632),(0x46674,0x46686),(0x4358a,0x435ce),(0x439a8,0x43a14)]:rf['g']['window'](rf['g']['b'],0x40000,lo,hi)
rf['g']['window'](rf['g']['b'],0x20000000-0x270,0x2000028c,0x20000332)
empty_code=rf['g']['code'];empty_results=[]
from v131_id7_return_merge import bind as bind_merge
merge=bind_merge(s['b']); merge_checks=[]
from v131_id7_cursor_hook import bind as bind_cursor_hook
from collections import Counter, ChainMap
cursor_hook=bind_cursor_hook(s['b']); cursor_results=Counter()
from v131_scheduler_end_scan import bind as bind_end
end_scan=bind_end(s['b']);end_results=Counter()
from v131_timer_service_trace import trace as service
rf['g']['window'](rf['g']['b'],0x20000000-0x270,0x200004fa,0x2000061a)
service_results=Counter();due_posts=Counter();due_nodes=Counter();due_scan=Counter()
from v131_due_next_scan import bind_due
next_scan=bind_due(s['b']);app_inputs=Counter()
def inspect_end(m,r):
    pending=lambda mem:mem[0x20004876]+256*mem[0x20004877]
    ck(m[0x2000319c]==8);old=pending(m)
    kind,dest,after=end_scan(m,r);ck(after[0x2000319c]==0 and pending(after)==old)
    ck((kind,dest)==('call',0x200004fa) and old in (0,0x47))
    ck(all(after[0x200031ac+i]==m[0x20003238+i] for i in range(4)))
    end_results[kind,hex(dest),hex(old),m[0x2000351d]]+=1
    word=lambda a:sum(after[a+i]<<(8*i) for i in range(4))
    head=word(0x200031e8); clock=word(0x200031e0)
    deadline=word(head+8) if head else None
    for now in ((None,deadline,deadline-1) if head else (None,)):
        exit_,stores,calls,out=service(empty_code,after,r,now)
        ck(all(p+4<=0x20004876 or p>=0x20004878 for _,p,_ in stores) and pending(out)==old)
        ck(head in (0,0x200043b4) and clock==0x191c6)
        expected=('return',0x20000874) if not head or now==deadline-1 else ('call',clock if now is None else 0x4354a)
        ck(exit_==expected and calls==([] if not head else [(0x20000560,clock)]+([(0x20000588,0x4354a)] if now==deadline else [])))
        ck([p for _,p,_ in stores[:10]]==[r['sp']-n for n in (12,8,4,16,20,24,28,32,36,40)])
        if head and now==deadline:
            dst=word(0x200031e4)+6; io=0x4002420c
            def half(mem,p):return mem[p]+256*mem[p+1]
            prior=half(after,dst);seen=[]
            def watch(at,target,regs,mem):
                if at==0x20000588:seen.append((target,regs['a0'],regs['a1'],regs['ra'],mem[0x2000319d]))
            for count,pre in ((8,prior),(8,0x42),(3,prior)):
                fork=ChainMap({dst:pre&255,dst+1:pre>>8,0x2000319d:count},after) if (count,pre)!=(8,prior) else after
                ret,wr,cc,post=service(ChainMap(empty_code,message_code),fork,r,now,True,watch)
                ok=count>3
                ck(ret==('post-return',0 if ok else 3) and cc==calls)
                ck(wr[len(stores):]==[(0x43552,io,0)]+([(0x43578,dst,pre|8192)] if ok else [])+[(0x4357a if ok else 0x43582,io,word(io))])
                ck(half(post,dst)==(pre|8192 if ok else pre) and pending(post)==old)
                due_posts[count,pre,old,ret[1]]+=1
            ck(seen==[(0x4354a,3,8192,0x2000058c,n) for n in (8,8,3)])
            ck(word(head+4)==0 and word(head+12)==0)
            for period in (0,1):
                fork=after if not period else ChainMap({head+4:period},after)
                release=[]
                def watch_release(at,target,regs,mem):
                    if at==0x20000550:release.append((target,regs['a0'],sum(mem[0x200031e8+i]<<(8*i) for i in range(4))))
                ret,wr,cc,end=service(ChainMap(empty_code,message_code),fork,r,now,True,watch_release,True)
                u32=lambda p:sum(end[p+i]<<(8*i) for i in range(4))
                ck(ret==('return',0x20000874) and pending(end)==old and half(end,dst)==prior|8192)
                ck(u32(0x200031e8)==(head if period else 0))
                if period:ck(not release and cc==calls and (0x200005a8,head+8,deadline+1) in wr and u32(head+8)==deadline+1)
                else:ck(release==[(0x20000110,head,0)] and cc==calls+[(0x20000550,0x20000110)] and (0x200005e0,0x200031e8,0) in wr)
                due_nodes[period,old]+=1
                if not period:
                    due_scan[next_scan(end)]+=1
                    known=lambda p,n: sum(end[p+i]<<(8*i) for i in range(n)) if all(p+i in end for i in range(n)) else None
                    rows=[known(0x2000c038+12*i,2) for i in range(32)]
                    ck(known(0x20004168,1) is None and rows==[None]*32 and known(0x20000000,4) is None)
                    ck(all(0x2000c038+12*i+j not in end for i in range(32) for j in range(2)))
                    ck(all(0x20000000+i not in end for i in range(4)))
                    app_inputs[known(0x20004168,1),rows.count(0),rows.count(None),known(0x20000000,4)]+=1
        if not head:ck(len(stores)==10)
        service_results[hex(head),hex(clock),str(None if now is None else now-deadline),exit_]+=1
    for flag,state,provider,expected in [(0,0,0,('epilogue',0x2000094e)),(1,0,0,('call',0x63dd0)),(1,1,1,('call',0x200004fa))]:
        p={0x2000351d:flag,0x2000351b:state,**{0x200031e0+i:(provider if i==0 else 0) for i in range(4)},**{0x20003238+i:17+i for i in range(4)}}
        k,d,a=end_scan(ChainMap(p,m),r);ck((k,d)==expected and pending(a)==old)
        if d==0x200004fa:ck(bytes(a[0x200031ac+i] for i in range(4))==bytes(range(17,21)))
        elif d==0x63dd0:ck(a[0x2000351d]==0)
def check_cursor(m,r):
    cur=0x2000319c; slot=0x200031c8
    ck(m[cur]==7 and m[cur+1]==8)
    cursor_results[cursor_hook(m,r,at_end=inspect_end)]+=1
    for i,hook,want in [(7,0,(8,'no-call',0x2000084c)),(0,0,(0,'no-call',0x2000094e)),(255,0,(0,'no-call',0x2000094e)),(7,0x55481,(8,'call',0x55480))]:
        patch={cur:i,**{slot+k:hook>>(8*k)&255 for k in range(4)}}
        ck(cursor_hook(ChainMap(patch,m),r)==want)
def on_handler_return(ram,regs):
    slot=0x20004876
    expected=(0,0x47)[regs['a0']==5]
    ck(merge(ram,regs,after=check_cursor)==(slot,expected))
    # A newly posted bit 15 survives; suppression applies only to handler bits.
    ck(merge(ram,regs,[(slot,2,0x8002),(0x200031dc,2,0x8001)])==(slot,0x8002|(regs['a0']&4)))
    merge_checks.append(expected)
def after_release(ram):
    empty_results.append((empty_return(empty_code,ram,0x8000,after=on_handler_return),empty_return(empty_code,ram,0x8005,0x8042,after=on_handler_return)))
release_observations=[]
def after_new(ram,p):
    ck(header(ram,p)==(0x4572c,(33,65535,p),0x2000324b))
    header_reads.append(ram.get(0x2000324b));keys,k,result=a2route(ram,33,65535,p);a2_results.append((tuple(keys),k,result))
    ck(result==('return',1) and after_a2(result[1],ram[0x2000324b],p,ram[p-2])==('release-call',p));release_args.append(p);release_observations.append(release_message(code,ram,p,after_release))
def after_post(ram):
    scan_results.append(select_id(ram));received.append(receive(ram,after_new))
def observe_post(code,r,m):post_results.append(verify_post(code,r,m,after_post))
reader_counts=[];msg_counts=[];heap_appends=[]
third_sizes=[]; placements=set(); registrations=[]; caller_results=[]; init_results=[]
def next_task(code,r,m):
    n=m[0x2000319d]; cap=m[0x2000319e]; status=r['a0']
    before=bytes(m[0x20003358+i] for i in range(48));sp=r['sp']
    path,writes,r,m=caller(status,n,cap,inherited=(r,m))
    ck(bytes(m[0x20003358+i] for i in range(48))==before)
    ck(before==(0x4d916).to_bytes(4,'little')*(1 if status==0 else 12)+bytes(44 if status==0 else 0))
    ck(int.from_bytes(bytes(m[sp-20+i] for i in range(4)),'little')==r['a0'])
    task=r['a0']; sample=int.from_bytes(bytes(m[0x4002420c+i] for i in range(4)),'little')
    counts=init_task(sp,task,sample,inherited=(r,m))
    ck(bytes(m[0x20003358+i] for i in range(48))==before)
    reader_counts.append(readback(s['b'],m));msg_counts.append(msg_gate(rf['g']['code'],m))
    heap_appends.append(tuple(append_message(message_code,None,old,None,inherited=m,heap=allocate,post=observe_post) for old in (0,0x21001000)))
    init_results.append((status,task,counts))
    return path,writes,n,cap,task
def check_third(code,r,m,ptr):
    c=0x200033b4
    ck(m[c]==5 and int.from_bytes(bytes(m[0x20002f98+i] for i in range(4)),'little')==ptr)
    ck(m[0x20002fa0]==(255 if ptr else 0))
    req=third(code,r,m);z=req['a0'];ck(z==60);third_sizes.append((bool(ptr),z))
    for changed in (0,1,255):
        ck(third(code,r,ChainMap({c:changed},m))['a0']==12*changed)
    n=m[0x20002fa3]; first=int.from_bytes(bytes(m[0x20003310+i] for i in range(4)),'little')
    q=allocate(code,req,m,return_pc=0x4dba0)
    ck(q==0x200049e0+(16*n+8 if n>=4 else 0)+(4088 if ptr else 0))
    ck(q>=first+16*n and (not ptr or q>=ptr+4080))
    third_fill(code,req,m,q);placements.add((bool(ptr),q))
    registrations.append(tuple(registration(code,req,m,k) for k in (0,1,11,12)))
    a,b=(registration(code,req,m,k,after=next_task) for k in (0,12))
    ck(a==b);caller_results.append(tuple(a[2:]))
def second(code,r,m,p,n):
    return second_replay(code,r,m,p,n,check_third)
for lo,hi in ((0x4db60,0x4dbf2),(0x4efd8,0x4f00c)):
    rf['g']['window'](rf['g']['b'],0x40000,lo,hi)
returns=[]
def fill_check(code,r,m,p,n,b):
    q=fill(code,r,m,p,n,b,second)
    if q is not None:returns.append((b,n,q))

def count_boundary(pc,r,m,log):
    n=records(pc,r,m,log)
    verify_gate(rf['g']['code'],r,m)
    result=outcomes(rf['g']['code'],gate,r,m,fill_check)
    ck(result==[0x200043b4 if control else 0x200043cc]*3+[0x200049e0]*252)
    return n

for entry,clock in [(0x2000ffc0,0x101),(0x2000ffd0,0x5555)]:
    for equal in (False,True):
        pc,r,m=s['base']['run'](code,s['a'],s['b'],bytes(range(6)),equal,entry,clock,outer=True)
        s['base']['calibrate'](code,pc,r,m)
        for control in (False,True):
            rr,mm=r.copy(),m.copy();s['mod']['follow'](code,s['b'],rr,mm,control);s['ns']['advance'](code,s['b'],rr,mm,control)
            ck(s['target'](code,s['b'],rr)==(0x401a0,0x6dd16) and prefix['follow'](rr,mm)==(0x660e8,0x40025048,4))
            ck(rf['trace'](0,5,0,False,14,resume=(rr,mm),record_exit=count_boundary)==419)
ck(len(returns)==64 and sum(q==0 and b==251 for b,n,q in returns)==32 and sum(q!=0 and b==250 for b,n,q in returns)==32)
ck(third_sizes.count((False,60))==32 and third_sizes.count((True,60))==32)
ck(registrations==[(0,0,0,19)]*64 and len(caller_results)==64)
ck(init_results==[(v,7,(75,14,11,20)) for _ in range(64) for v in (0,19)])
ck([p for p,_ in release_observations]==[first for first,_ in heap_appends]);print('PASS: inherited message release size/delta/store PCs',set(z for _,z in release_observations))
print('TIMER SERVICE',service_results);print('DUE POSTS',due_posts);print('DUE NODES',due_nodes);print('DUE SCAN',due_scan);print('APP INPUTS',app_inputs)
print('END SCAN',end_results)
ck(cursor_results=={(8,'no-call',0x2000084c):256});print('PASS: 256 post-merge cursors 7->8, null hook, next PC 0x2000084c; 1024 cursor/hook controls')
ck(merge_checks==[0,0x47]*128);print('PASS: 128 inherited merges, 128 split-mask merges, 256 late-post controls')
ck(empty_results==[((0,0),(5,0x42))]*128);print('PASS: 128 post-release empty returns and 128 distinct pending/return mask controls')
ck(len(release_args)==128);print('PASS: 128 inherited A2 caller branches reach release-call(M)')
ck(len(header_reads)==len(a2_results)==128 and set(a2_results)=={((65535,)*5,0,('return',1))});print('PASS: 128 A2 routes: five FFFF keys, class 0, return 1')
print('PASS: 128 inherited new messages: tag 162, call 4572c(33,65535,M); s4 sample values:',set(header_reads))
ck(received.count('empty-before-append')==received.count('unknown-old-destination')==128)
print('PASS: 128 new message returns; 128 missing old destinations, 256 older/newer selection controls and 128 no-match controls')
ck(len(scan_results)==256 and set(scan_results)=={(0,(7,0x8000,0x465b4))})
print('PASS: 256 post-to-scan projections, 2048 isolated-slot controls, 256 earlier-task and 256 combined-event controls:',set(scan_results))
ck(len(post_results)==256)
print('PASS: 256 inherited posts, 256 pre-set masks, 256 count rejects:', sorted({tuple(map(hex,z)) for z in post_results}))
ck(len(heap_appends)==128 and all(p==q and p!=0 for p,q in heap_appends))
print('PASS: 256 inherited heap allocations through append; actual P:', sorted({hex(p) for p,q in heap_appends}))
ck(reader_counts==[4]*128 and msg_counts==[3]*128)
print('PASS: 128 null returns without send; 128 (7,message) entries pass count 8; 128 count-7 controls stop at reject')
print('PASS: 128 inherited records, 512 conditional selector/ID projections; changed high selector byte and changed ID honored')
print('PASS: 64 initializer pairs to 6dd3e; live saved ID 7 -> 200033ac and 2000332e; selector 5; distinct tables unchanged')
print('PASS: 64 paired caller continuations, callback tables remain distinct; (entry count, capacity, saved ID):',sorted(set(caller_results)))
print('PASS: 64 inherited first-slot registrations; 192 occupied-prefix controls; all return to 6dd2e without reading third allocation')
print('PASS: 64 third allocations and 60 ordered zero stores each; addresses by second outcome:',[(b,hex(q)) for b,q in sorted(placements)])
print('PASS: 64 inherited third requests of 60 bytes/tag 4c06; 192 changed-count controls; only 200033b4 sampled at join')
print('PASS: 32 zero-sized null returns; 32 allocations of 4080 bytes initialize 255 records each; both branches reach 4efd8')
print('PASS: 160 inherited fill traces; 16*N ordered zero stores; next request 16*low8(5+neighbor), tag 0x4c05')
print('PASS: 2040 allocator returns; 24 small-pool and 2016 large-pool pointers; all stop on missing neighbor at 4db2a; 8 separate null-return controls skip it')
print('PASS: 8 inherited missing-count stops; 8 zero skips, 2040 nonzero allocation requests; no neighbor load at gate')
print('PASS: 8 continuous synthetic RF returns reach the real 300-byte request and P=0x200048ac; 419 post-return stores each through five records and caller clears, neither count byte written before its first load')
