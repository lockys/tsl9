"""R40 ELF parser, two BLE-body proofs and exact readonly13-byte object."""
import hashlib,pathlib,struct
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
FUNCTIONS=(("tsl9_runtime_unported_8e82",0x8e82,0x8fe6),("tsl9_ble_param_85c0",0x85c0,0x85e2))
CALL_TARGETS={0x19736:("tsl9_runtime_unported_19736",False),0x1986a:("tsl9_runtime_unported_1986a",False),0x9058:("tsl9_ble_scheduler_init_9058",True),0x85c0:("tsl9_ble_param_85c0",True),0x12388:("tsl9_runtime_unported_12388",False),0x173bc:("tsl9_runtime_unported_173bc",False)}
PAIR_TARGETS={0x2000b18c:("__tsl9_ble_state",False),0x87c4:("tsl9_runtime_unported_87c4",False),0x19a84:("tsl9_ble_advertising_19a84",True),0x19a94:("__tsl9_ble_service_callbacks",False),0x85e2:("tsl9_runtime_unported_85e2",False)}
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
def matching(e,got,name,defined):
 want=e["symbols"][name]
 if defined:assert want["section"] and (got["name"]==name or (got["section"]==want["section"] and got["value"]==want["value"]))
 else:assert got["name"]==name and not got["section"] and not want["section"]
 return want
def data_proof(e,static,red=False):
 name="tsl9_ble_advertising_19a84"
 if red and name not in e["symbols"]:return {"symbol":name,"present":False,"expected_in_RED":False}
 q=e["symbols"][name];assert q["type"]==1 and q["section"] and q["bytes"]==13
 s=e["sections"][q["section"]];assert s[2]&2 and not s[2]&1 and s[1]==1
 actual=e["data"][s[4]+q["value"]:s[4]+q["value"]+13];assert actual.hex()==static["readonly_data"]["hex"]
 assert not any(r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+13 for r in e["relocs"])
 ro=[{"section":e["names"][i],"bytes":s[5]} for i,s in enumerate(e["sections"]) if s[1]==1 and s[2]&2 and not s[2]&4 and s[5]]
 assert sum(q["bytes"] for q in ro)==13
 return {"symbol":name,"present":True,"bytes":13,"section":e["names"][q["section"]],"readonly_allocated":True,"type":"STT_OBJECT","hex":actual.hex(),"sha256":hashlib.sha256(actual).hexdigest(),"no_data_relocations":True,"allocated_nonexec_data":ro,"opaque_service_table_not_copied":True}
def check_two(e,static,red=False):
 image=BIN.read_bytes();bodies=[];proof=[];mismatches=[]
 for name,lo,hi in FUNCTIONS:
  q=e["symbols"][name];actual=body(e,name);original=image[lo-0x8000:hi-0x8000]
  own=[dict(r,relative_offset=r["offset"]-q["value"]) for r in e["relocs"] if r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+q["bytes"]];mask=[]
  if not red:
   assert q["type"]==2 and len(actual)==hi-lo
   if lo==0x8e82:
    assert len(own)==20;rs={r["relative_offset"]:r for r in own}
    for c in static["direct_calls"]:
     off=c["offset"];width=c["bytes"];target,defined=CALL_TARGETS[int(c["target"],16)];r=rs[off]
     assert r["type"]==(45 if width==2 else 17) and r["addend"]==0;want=matching(e,r["symbol"],target,defined)
     if defined:assert want["type"]==2 and want["bytes"]>0
     if width==2:assert struct.unpack_from("<H",actual,off)[0]&0xe003==0x2001
     else:assert struct.unpack_from("<I",actual,off)[0]&0xfff==0xef
     mask.append((off,off+width));proof.append({"kind":"direct_call","site":c["site"],"offset":off,"bytes":width,"rd":1,"type":r["type"],"target":target,"defined":defined})
    for p in static["PC_pairs"]:
     off=p["hi_offset"];target,defined=PAIR_TARGETS[int(p["original_target"],16)];a,b=rs[off],rs[off+4]
     assert a["type"]==23 and a["addend"]==0;matching(e,a["symbol"],target,defined)
     assert b["type"]==24 and b["addend"]==0 and b["symbol"]["section"]==q["section"] and b["symbol"]["value"]==q["value"]+off
     assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",original,off)[0]&0xfff
     assert struct.unpack_from("<I",actual,off+4)[0]&0xfffff==struct.unpack_from("<I",original,off+4)[0]&0xfffff
     mask.append((off,off+8));proof.append({"kind":"PC_pair","hi_offset":off,"lo_offset":off+4,"hi_type":23,"lo_type":24,"same_AUIPC_anchor":True,"target":target,"defined":defined,"original_operand_register":p["destination_register"]})
   else:assert not own
  a,b=bytearray(actual),bytearray(original)
  for start,end in mask:a[start:end]=bytes(end-start);b[start:end]=bytes(end-start)
  match=a==b;bodies.append({"symbol":name,"original_start":hex(lo),"original_end_exclusive":hex(hi),"bytes":len(actual),"expected_bytes":hi-lo,"nonrelocated_bytes_match":match,"literal_exact":match and not mask,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own)})
  if not match:mismatches.append(name)
 assert len(mismatches)==(2 if red else 0)
 return bodies,proof,mismatches
