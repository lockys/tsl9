"""R39 independent ELF32 parser and six storage-body byte proof."""
import hashlib,pathlib,struct
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
FUNCTIONS=(("tsl9_storage_page_9b6c",0x9b6c,0x9bac),("tsl9_storage_status_18be4",0x18be4,0x18bec),("tsl9_storage_unlock_18bec",0x18bec,0x18c0a),("tsl9_storage_lock_18c0a",0x18c0a,0x18c18),("tsl9_storage_erase_18c18",0x18c18,0x18c46),("tsl9_storage_program_18c46",0x18c46,0x18caa))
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
 image=BIN.read_bytes();bodies=[];proof=[];mismatches=[];targets={lo:name for name,lo,_ in FUNCTIONS}
 for name,lo,hi in FUNCTIONS:
  q=e["symbols"][name];actual=body(e,name);original=image[lo-0x8000:hi-0x8000]
  own=[dict(r,relative_offset=r["offset"]-q["value"]) for r in e["relocs"] if r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+q["bytes"]];mask=[]
  if not red:
   assert q["type"]==2 and len(actual)==hi-lo
   if lo==0x9b6c:
    assert len(own)==5;rs={r["relative_offset"]:r for r in own}
    for call in static["direct_calls"]:
     offset=call["offset"];target=targets[int(call["target"],16)];r=rs[offset];want=e["symbols"][target];got=r["symbol"]
     assert r["type"]==17 and r["addend"]==0 and want["section"] and want["type"]==2
     assert got["name"]==target or (got["section"]==want["section"] and got["value"]==want["value"])
     assert struct.unpack_from("<I",actual,offset)[0]&0xfff==0xef
     mask.append((offset,offset+4));proof.append({"site":call["site"],"offset":offset,"type":17,"actual_target":target,"defined":True,"ra_link_operand":True})
   else:assert not own
  a,b=bytearray(actual),bytearray(original)
  for start,end in mask:a[start:end]=bytes(end-start);b[start:end]=bytes(end-start)
  match=a==b
  bodies.append({"symbol":name,"original_start":hex(lo),"original_end_exclusive":hex(hi),"bytes":len(actual),"expected_bytes":hi-lo,"nonrelocated_bytes_match":match,"literal_exact":match and not mask,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own)})
  if not match:mismatches.append(name)
 assert len(mismatches)==(6 if red else 0)
 return bodies,proof,mismatches
