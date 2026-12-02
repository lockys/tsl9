"""Independent ELF32 parser and four-body relocation-aware checks for R36."""
import hashlib,pathlib,struct
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
FUNCTIONS=(("tsl9_entry_main_8180",0x8180,0x81aa),("__tsl9_runtime_entry",0x8fe6,0x8ff8),("tsl9_entry_exti_consume_16d6e",0x16d6e,0x16dac),("tsl9_entry_can_consume_12a68",0x12a68,0x12b9c))
DEFINED={0x8180:"tsl9_entry_main_8180",0x8fe6:"__tsl9_runtime_entry",0x16d6e:"tsl9_entry_exti_consume_16d6e",0x12a68:"tsl9_entry_can_consume_12a68",0x922e:"tsl9_entry_init_922e"}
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
def check_four(e,static,red=False):
 image=BIN.read_bytes();bodies=[];proof=[];mismatches=[]
 for name,lo,hi in FUNCTIONS:
  q=e["symbols"][name];actual=body(e,name);original=image[lo-0x8000:hi-0x8000];own=[dict(r,relative_offset=r["offset"]-q["value"]) for r in e["relocs"] if r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+q["bytes"]]
  mask=[]
  if not red:
   assert q["type"]==2 and len(actual)==hi-lo
   calls=[c for c in static["calls"] if lo<=int(c["site"],16)<hi and c["target"]!="opaque indirect"]
   rs={r["relative_offset"]:r for r in own};assert len(own)==len(calls)+(2 if lo==0x12a68 else 0)
   for c in calls:
    off=int(c["site"],16)-lo;target=int(c["target"],16);width=c["bytes"];r=rs[off];expected=DEFINED.get(target,"tsl9_runtime_unported_%x"%target)
    assert r["type"]==(45 if width==2 else 17) and r["addend"]==0
    got=r["symbol"];defined=target in DEFINED
    if defined:
     want=e["symbols"][expected];assert want["section"] and (got["name"]==expected or (got["section"]==want["section"] and got["value"]==want["value"]))
    else:assert got["name"]==expected and not got["section"]
    if width==2:assert struct.unpack_from("<H",actual,off)[0]&0xe003==0x2001
    else:assert struct.unpack_from("<I",actual,off)[0]&0xfff==0xef
    mask.append((off,off+width));proof.append({"function":name,"offset":off,"bytes":width,"original_target":hex(target),"actual_symbol":expected,"defined":defined,"relocation_type":r["type"]})
   if lo==0x12a68:
    a,b=rs[22],rs[26]
    assert a["type"]==23 and a["symbol"]["name"]=="__tsl9_can_rx_slots" and not a["symbol"]["section"] and a["addend"]==0
    assert b["type"]==24 and b["symbol"]["section"]==q["section"] and b["symbol"]["value"]==q["value"]+22 and b["addend"]==0
    assert struct.unpack_from("<I",actual,22)[0]&0xfff==struct.unpack_from("<I",original,22)[0]&0xfff
    assert struct.unpack_from("<I",actual,26)[0]&0xfffff==struct.unpack_from("<I",original,26)[0]&0xfffff
    mask.append((22,30));proof.append({"function":name,"hi_offset":22,"hi_type":23,"lo_offset":26,"lo_type":24,"target":"__tsl9_can_rx_slots","same_auipc_anchor":True,"undefined_layout":True})
  a,b=bytearray(actual),bytearray(original)
  for start,end in mask:a[start:end]=bytes(end-start);b[start:end]=bytes(end-start)
  match=a==b
  bodies.append({"symbol":name,"original_start":hex(lo),"original_end_exclusive":hex(hi),"bytes":len(actual),"expected_bytes":hi-lo,"nonrelocated_bytes_match":match,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own)})
  if not match:mismatches.append(name)
 assert len(mismatches)==(4 if red else 0)
 return bodies,proof,mismatches
