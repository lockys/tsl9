"""R54 exact eight control-support bodies; no target execution/data-content reads."""
import hashlib,json,pathlib,re,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin";CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe");MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
SCOPES=((0x10586,0x105c8),(0x105c8,0x1063c),(0x12820,0x12864),(0x128ec,0x1290a),(0x1291c,0x129d8),(0x16b20,0x16b48),(0x16b48,0x16b78),(0x19944,0x199fa))
TABLES=((0x1a318,28),)
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for x in iter(lambda:f.read(65536),b""):h.update(x)
 return h.hexdigest()
def original(start,size):
 assert any(a<=start<start+size<=b for a,b in SCOPES) or (start,size) in TABLES
 with BIN.open("rb") as f:f.seek(start-0x8000);return f.read(size)
def canonical():
 out={};buf=[];depth=0;quoted=False;escaped=False
 with CANON.open(encoding="utf-8-sig") as f:
  for chunk in iter(lambda:f.read(4096),""):
   for ch in chunk:
    if not depth:
     if ch=="{":depth=1;buf=[ch];quoted=False;escaped=False
     continue
    buf.append(ch)
    if quoted:
     if escaped:escaped=False
     elif ch=="\\":escaped=True
     elif ch=='"':quoted=False
    elif ch=='"':quoted=True
    elif ch=="{":depth+=1
    elif ch=="}":
     depth-=1
     if not depth:
      raw="".join(buf);m=re.search(r'"addr"\s*:\s*(\d+)',raw);assert m;a=int(m.group(1))
      if a>=0x199fa:return out
      if any(lo<=a<hi for lo,hi in SCOPES):out[a]=json.loads(raw)
 return out
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def cj(w):return sx(((w>>12&1)<<11)|((w>>11&1)<<4)|((w>>9&3)<<8)|((w>>8&1)<<10)|((w>>7&1)<<6)|((w>>6&1)<<7)|((w>>3&7)<<1)|((w>>2&1)<<5),12)
def cb(w):return sx(((w>>12&1)<<8)|((w>>10&3)<<3)|((w>>5&3)<<6)|((w>>3&3)<<1)|((w>>2&1)<<5),9)
def main():
 guard=[BIN,CANON,R2,MANIFEST,ROUND/"plan.md",pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc" and before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac"
 product=json.loads(MANIFEST.read_text(encoding="utf-8-sig"));assert len(product["files"])==300 and product["source_model_inputs"]==215
 old=canonical();bodies=[];calls=[];pc=[];branch=[];commands=[];gp=[]
 for start,end in SCOPES:
  argv=[str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",f"pDj {end-start} @ {start}",str(BIN)]
  r=subprocess.run(argv,capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);ops=json.loads(r.stdout);canon=[old[a] for a in sorted(old) if start<=a<end]
  assert len(ops)==len(canon) and ops[0]["addr"]==start and ops[-1]["addr"]+ops[-1]["size"]==end
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(ops,ops[1:]))
  for i,(o,c) in enumerate(zip(ops,canon)):
   assert all(o.get(k)==c.get(k) for k in ("addr","size","bytes","opcode","type")) and original(o["addr"],o["size"]).hex()==o["bytes"]
   a=o["addr"];w=int.from_bytes(bytes.fromhex(o["bytes"]),"little");sz=o["size"]
   if sz==4 and w&127==0x17:
    q=ops[i+1];lo=int.from_bytes(bytes.fromhex(q["bytes"]),"little");rd=w>>7&31;assert q["size"]==4 and lo>>15&31==rd
    imm=sx(lo>>20,12) if lo&127 in (0x13,3) else sx(((lo>>25)<<5)|(lo>>7&31),12)
    target=(a+sx(w&0xfffff000,32)+imm)&0xffffffff
    pc.append({"function":hex(start),"hi_site":hex(a),"lo_site":hex(q["addr"]),"original_target":hex(target),"high_register":rd,"low_opcode":q["opcode"],"hi_type":23,"lo_type":25 if lo&127==0x23 else 24})
   if sz==4 and w&127==0x6f:
    dest=(a+sx(((w>>31)<<20)|((w>>21&1023)<<1)|((w>>20&1)<<11)|((w>>12&255)<<12),21))&0xffffffff;assert dest==o.get("jump");rd=w>>7&31
    calls.append({"function":hex(start),"site":hex(a),"target":hex(dest),"bytes":4,"rd":rd,"type":17,"tail":rd==0,"internal":start<=dest<end})
   elif sz==2 and w&0xe003 in (0x2001,0xa001):
    dest=(a+cj(w))&0xffffffff;assert dest==o.get("jump");rd=1 if w&0xe003==0x2001 else 0
    calls.append({"function":hex(start),"site":hex(a),"target":hex(dest),"bytes":2,"rd":rd,"type":45,"tail":rd==0,"internal":start<=dest<end})
   if sz==2 and w&0xe003 in (0xc001,0xe001):
    dest=(a+cb(w))&0xffffffff;assert dest==o.get("jump") and start<=dest<end;branch.append({"site":hex(a),"target":hex(dest),"opcode":o["opcode"],"internal":True})
   elif sz==4 and w&127==0x63:
    dest=(a+sx(((w>>31)<<12)|((w>>7&1)<<11)|((w>>25&63)<<5)|((w>>8&15)<<1),13))&0xffffffff;assert dest==o.get("jump") and start<=dest<end;branch.append({"site":hex(a),"target":hex(dest),"opcode":o["opcode"],"internal":True})
   if "(gp)" in o["opcode"]:gp.append({"site":hex(a),"opcode":o["opcode"]})
  raw=original(start,end-start);bodies.append({"name":format(start,"x"),"start":hex(start),"end_exclusive":hex(end),"bytes":len(raw),"instructions":len(ops),"raw_hex":raw.hex(),"sha256":hashlib.sha256(raw).hexdigest(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode","type")} for o in ops]})
  commands.append({"argv":argv,"exit":r.returncode,"stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"stderr_sha256":hashlib.sha256(r.stderr.encode()).hexdigest()})
 table_rows=[]
 for base,size in TABLES:
  raw=original(base,size);entries=[]
  for i,(off,) in enumerate(struct.iter_unpack("<i",raw)):
   target=(base+off)&0xffffffff;assert 0x1291c<=target<0x129d8 and any(o["addr"]==target for b in bodies if b["start"]=="0x1291c" for o in b["body"])
   entries.append({"ordinal":i,"offset":off,"target":target})
  assert entries[2]["target"]==entries[3]["target"]==0x129b8
  table_rows.append({"base":base,"bytes":size,"raw_hex":raw.hex(),"entries":entries})
 assert sum(b["instructions"] for b in bodies)==254 and sum(b["bytes"] for b in bodies)==738
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R54-independent-exact-control-raw","pass":True,"instructions":254,"body_bytes":738,"bodies":bodies,"PC_pairs":pc,"tables":table_rows,"direct_edges":calls,"internal_conditional_branches":branch,"GP_accesses":gp,"source_tool_sha256":before,"guards_unchanged":True,"r2_commands":commands,"initial_product_baseline":{"files":300,"model_inputs":215,"manifest_sha256":before[str(MANIFEST)]},"new_original_code_ranges_read":[[hex(a),hex(b)] for a,b in SCOPES],"new_original_data_contents_read":[["0x1a318","0x1a334"]],"downstream_or_protected_bodies_inspected":False,"opaque104AE_or199FC_content_inspected":False,"parent_disclosed_initial104AE_canonical_preview":True,"this_worker_fresh104AE_or199FC_read":False,"vehicle_effect_asserted":False,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()



