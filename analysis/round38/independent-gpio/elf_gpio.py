"""R38 independent ELF parser and six GPIO-body relocation proofs."""
import hashlib,pathlib,struct
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
FUNCTIONS=(("tsl9_runtime_unported_9b2c",0x9b2c,0x9b6c),("tsl9_runtime_unported_9b14",0x9b14,0x9b2c),("tsl9_sgpio_pin_init_9a02",0x9a02,0x9a20),("tsl9_sgpio_config_18cdc",0x18cdc,0x18d9e),("tsl9_sgpio_idle_9ace",0x9ace,0x9ae0),("tsl9_sgpio_expire_9ab0",0x9ab0,0x9ac2))
TARGETS={lo:name for name,lo,_ in FUNCTIONS};TARGETS[0x9102]="tsl9_sgpio_register_9102"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cstr(d,p):return d[p:d.index(b"\0",p)].decode()
def parse(obj):
 data=obj.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data)
 assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0
 ss=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])];ns=ss[h[13]];names=[cstr(data,ns[4]+s[0]) for s in ss];tables={};symbols={};exports=[];undefined=[];writable=[]
 for i,s in enumerate(ss):
  if s[2]&3==3 and s[5]:writable.append(names[i])
  if s[1]==2:
   st=ss[s[6]];t=[]
   for off in range(s[4],s[4]+s[5],16):
    r=struct.unpack_from("<IIIBBH",data,off);n=cstr(data,st[4]+r[0]);q={"name":n,"value":r[1],"bytes":r[2],"type":r[3]&15,"section":r[5]};t.append(q)
    if n:symbols[n]=q
    if n and not r[5]:undefined.append(n)
    if n and r[5] and r[3]>>4==1:exports.append(n)
   tables[i]=t
 relocs=[]
 for s in ss:
  if s[1] in (4,9):
   assert s[1]==4 and s[9]==12
   for off in range(s[4],s[4]+s[5],12):
    pos,info,add=struct.unpack_from("<IIi",data,off);relocs.append({"section":s[7],"offset":pos,"type":info&255,"symbol":tables[s[6]][info>>8],"addend":add})
 return {"data":data,"sections":ss,"names":names,"symbols":symbols,"exports":exports,"undefined":undefined,"writable":writable,"relocs":relocs}
def body(e,name):
 q=e["symbols"][name];s=e["sections"][q["section"]];return e["data"][s[4]+q["value"]:s[4]+q["value"]+q["bytes"]]
def check_six(e,static,red=False):
 image=BIN.read_bytes();bodies=[];proof=[];mismatches=[]
 for name,lo,hi in FUNCTIONS:
  q=e["symbols"][name];actual=body(e,name);original=image[lo-0x8000:hi-0x8000]
  own=[dict(r,relative_offset=r["offset"]-q["value"]) for r in e["relocs"] if r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+q["bytes"]];mask=[]
  if not red:
   assert q["type"]==2 and len(actual)==hi-lo
   flow=[c for c in static["direct_flow"] if lo<=int(c["site"],16)<hi];rs={r["relative_offset"]:r for r in own}
   assert len(own)==len(flow)+(2 if lo==0x9b2c else 0)
   for call in flow:
    offset=int(call["site"],16)-lo;target=TARGETS[int(call["target"],16)];r=rs[offset];want=e["symbols"][target];got=r["symbol"];width=call["bytes"]
    assert r["type"]==(45 if width==2 else 17) and r["addend"]==0 and want["section"] and want["type"]==2 and want["bytes"]>0
    assert got["name"]==target or (got["section"]==want["section"] and got["value"]==want["value"])
    if width==2:assert struct.unpack_from("<H",actual,offset)[0]&0xe003==(0x2001 if call["rd"]==1 else 0xa001)
    else:assert struct.unpack_from("<I",actual,offset)[0]&0xfff==(0xef if call["rd"]==1 else 0x6f)
    mask.append((offset,offset+width));proof.append({"site":call["site"],"offset":offset,"bytes":width,"rd":call["rd"],"relocation_type":r["type"],"actual_target":target,"defined":True})
   if lo==0x9b2c:
    a,b=rs[32],rs[36];want=e["symbols"]["tsl9_sgpio_expire_9ab0"];got=a["symbol"]
    assert a["type"]==23 and a["addend"]==0 and want["section"] and (got["name"]==want["name"] or (got["section"]==want["section"] and got["value"]==want["value"]))
    assert b["type"]==24 and b["addend"]==0 and b["symbol"]["section"]==q["section"] and b["symbol"]["value"]==q["value"]+32
    assert struct.unpack_from("<I",actual,32)[0]&0xfff==struct.unpack_from("<I",original,32)[0]&0xfff
    assert struct.unpack_from("<I",actual,36)[0]&0xfffff==struct.unpack_from("<I",original,36)[0]&0xfffff
    mask.append((32,40));proof.append({"function":name,"hi_offset":32,"hi_type":23,"lo_offset":36,"lo_type":24,"same_AUIPC_anchor":True,"actual_callback":"tsl9_sgpio_expire_9ab0","defined":True})
  a,b=bytearray(actual),bytearray(original)
  for start,end in mask:a[start:end]=bytes(end-start);b[start:end]=bytes(end-start)
  match=a==b
  bodies.append({"symbol":name,"original_start":hex(lo),"original_end_exclusive":hex(hi),"bytes":len(actual),"expected_bytes":hi-lo,"nonrelocated_bytes_match":match,"literal_exact":match and not mask,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own)})
  if not match:mismatches.append(name)
 assert len(mismatches)==(6 if red else 0)
 return bodies,proof,mismatches
