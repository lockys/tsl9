"""First receiver lookup. Reference ROM, nominal separated stack, no interference.
Helper calls that clear/repost event are assumed to return normally. Stop before payload.
"""
from hashlib import sha256
from collections import ChainMap
from v131_id7_scheduler_selection import check,load,put,scan
Q=0x20003198

def bind(image):
    for i,j,h in [(0x65b4,0x6632,'60fc2670eb8af6cc6ae1dd1d07f68174cd4c3860f554c00069d72a624d592cc1'),(0x4fc,0x584,'5771f29cb783ef341662bdd56d13a702628ba2ce41c39009aa1f66352d2f858e'),(0x319c,0x31ba,'17fe4759b755d24e7d6f1ee920448a0483109c37373e4eb5ec70ae54a2f5a517')]:check(sha256(image[i:j]).hexdigest()==h)
    return observe

def take(m,event):
    if not event&0x8000:return None,None
    dest=m[0x200033ac];node=load(m,Q,4);first=prev=0;seen=set()
    while node:
        check(node not in seen);seen.add(node)
        if m[node-2]==dest:
            if first:break
            first=node
        elif not first:prev=node
        node=load(m,node-8,4)
    if first:
        put(m,Q if first==load(m,Q,4) else prev-8,4,load(m,first-8,4))
        put(m,first-8,4,0);put(m,first-2,1,255)
    return first,bool(node) # second match -> repost, otherwise clear

def observe(mem,after_new=None):
    s=ChainMap({},mem);_,args=scan(s);check(args==(7,0x8000,0x465b4) and s[0x200033ac]==7)
    head=load(s,Q,4);new=load(s,head-8,4) or head
    check(s[new-2]==7 and load(s,new-8,4)==0)
    if head==new:
        check(take(s,args[1])==(new,False) and load(s,Q,4)==0 and s[new-2]==255)
        if after_new is not None:after_new(s,new)
        return 'empty-before-append'
    check(head-2 not in s) # no silently invented old destination
    for dest in (6,7):
        t=ChainMap({head-2:dest},s);picked,more=take(t,args[1]);same=dest==7
        check(picked==(head if same else new) and more==same and load(t,Q,4)==(new if same else head))
        check(t[picked-2]==255 and load(t,picked-8,4)==0 and load(t,load(t,Q,4)-8,4)==0)
    t=ChainMap({head-2:6,0x200033ac:5},s);check(take(t,args[1])==(0,False) and load(t,Q,4)==head and load(t,head-8,4)==new)
    return 'unknown-old-destination'
