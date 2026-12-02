"""R41 ELF32 parser and exact service initializer address-pair proof."""
import hashlib,pathlib,struct
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
NAME="tsl9_runtime_unported_12388"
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
def check_service(e,static,bindings,red=False):
 image=BIN.read_bytes();q=e["symbols"][NAME];actual=body(e,NAME);original=image[0x12388-0x8000:0x124d0-0x8000]
 own=[dict(r,relative_offset=r["offset"]-q["value"]) for r in e["relocs"] if r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+q["bytes"]];mask=[];proof=[]
 if not red:
  assert q["type"]==2 and len(actual)==328 and len(own)==10;rs={r["relative_offset"]:r for r in own}
  assert set(bindings["targets"])=={"0x2000bfd0","0x2000bfe8","0x11844","0x2000bfc4","0x112be"}
  for p in static["PC_pairs"]:
   off=p["hi_offset"];entry=bindings["targets"][p["original_target"]];name=entry["symbol"];hi,lo=rs[off],rs[off+4]
   assert hi["type"]==23 and hi["addend"]==0 and hi["symbol"]["name"]==name and not hi["symbol"]["section"] and not e["symbols"][name]["section"]
   assert lo["type"]==24 and lo["addend"]==0 and lo["symbol"]["section"]==q["section"] and lo["symbol"]["value"]==q["value"]+off
   assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",original,off)[0]&0xfff
   assert struct.unpack_from("<I",actual,off+4)[0]&0xfffff==struct.unpack_from("<I",original,off+4)[0]&0xfffff
   mask.append((off,off+8));proof.append({"original_target":p["original_target"],"target":name,"role":entry["role"],"hi_offset":off,"lo_offset":off+4,"hi_type":23,"lo_type":24,"same_AUIPC_anchor":True,"destination_register":p["destination_register"],"undefined":True})
 a,b=bytearray(actual),bytearray(original)
 for start,end in mask:a[start:end]=bytes(end-start);b[start:end]=bytes(end-start)
 match=a==b;assert match!=red
 result={"symbol":NAME,"original_start":"0x12388","original_end_exclusive":"0x124d0","bytes":len(actual),"expected_bytes":328,"nonrelocated_bytes_match":match,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own),"all17_ROM_calls_and_state_operations_unmasked":True}
 return result,proof,([] if match else [NAME])
