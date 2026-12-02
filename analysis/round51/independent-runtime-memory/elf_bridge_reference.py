"""Independent ELF32 and bridge-reference relocation checking; no execution."""
import hashlib,pathlib,struct
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(65536),b""):h.update(b)
 return h.hexdigest()
def cstr(d,p):return d[p:d.index(b"\0",p)].decode()
def parse(obj):
 data=obj.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data);assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0
 ss=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])];ns=ss[h[13]];names=[cstr(data,ns[4]+s[0]) for s in ss];tables={};symbols={};exports=[];undefined=[];writable=[]
 for i,s in enumerate(ss):
  if s[2]&3==3 and s[5]:writable.append(names[i])
  if s[1]==2:
   st=ss[s[6]];t=[]
   for off in range(s[4],s[4]+s[5],16):
    r=struct.unpack_from("<IIIBBH",data,off);n=cstr(data,st[4]+r[0]);q={"name":n,"value":r[1],"bytes":r[2],"type":r[3]&15,"bind":r[3]>>4,"visibility":r[4]&3,"section":r[5]};t.append(q)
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
def own_relocs(e,name):
 q=e["symbols"][name];return [dict(r,relative_offset=r["offset"]-q["value"]) for r in e["relocs"] if r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+q["bytes"]]
def target(e,r,want,addend=0):
 a,b=r["symbol"],e["symbols"][want]
 if not b["section"]:assert a["name"]==want and not a["section"] and r["addend"]==addend;return False
 assert b["type"]==2 and a["section"]==b["section"] and a["value"]+r["addend"]==b["value"]+addend
 if a["type"]==2:assert a["name"]==want and r["addend"]==addend
 return True



def check_bridge_reference(e,selector,peer,bindings,red=False):
 results=[];pairs=[];edges=[];errors=[]
 for original in selector["bodies"]+peer["bodies"]:
  name=bindings["bodies"][original["name"]];q=e["symbols"][name];start=int(original["start"],16);end=int(original["end_exclusive"],16);actual=body(e,name);raw=bytes.fromhex(original["raw_hex"])
  assert len(raw)==end-start and q["type"]==2 and len(actual)==len(raw)
  rs={r["relative_offset"]:r for r in own_relocs(e,name)};wanted={};mask=[]
  for p in selector["PC_pairs"]+peer["PC_pairs"]:
   site=int(p["hi_site"],16)
   if not start<=site<end:continue
   off=site-start;hi,lo=rs[off],rs[off+4];assert hi["type"]==23 and lo["type"]==24
   assert lo["symbol"]["section"]==q["section"] and lo["symbol"]["value"]+lo["addend"]==q["value"]+off
   expected=bindings["data_symbols"][p["original_target"]];actual_symbol=hi["symbol"]["name"]
   if actual_symbol!=expected:
    assert red and site==0x82e8 and actual_symbol=="__tsl9_bridge_slots_c790" and expected=="__tsl9_config_records"
    errors.append({"site":"0x82e8","kind":"symbol-reference-only","expected":expected,"actual":actual_symbol})
   assert not target(e,hi,actual_symbol,p["addend"])
   assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
   assert struct.unpack_from("<I",actual,off+4)[0]&0xfffff==struct.unpack_from("<I",raw,off+4)[0]&0xfffff
   wanted[off]=23;wanted[off+4]=24;mask.append((off,off+8));pairs.append({"function":name,"original_site":hex(site),"hi_offset":off,"lo_offset":off+4,"hi_type":23,"lo_type":24,"expected_target":expected,"actual_target":actual_symbol,"symbol_matches":actual_symbol==expected,"addend":hi["addend"],"same_actual_AUIPC_anchor":True,"original_target":p["original_target"],"numeric_origin_unchanged":True,"target_data_dereferenced":False})
  for edge in selector["direct_edges"]:
   site=int(edge["site"],16)
   if not start<=site<end:continue
   off=site-start;r=rs[off];assert r["type"]==17 and edge["bytes"]==4 and target(e,r,bindings["targets"][edge["target"]])
   assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
   wanted[off]=17;mask.append((off,off+4));edges.append({"function":name,"original_site":hex(site),"type":17,"rd":1,"target":bindings["targets"][edge["target"]],"target_defined":True})
  assert {off:r["type"] for off,r in rs.items()}==wanted
  a,b=bytearray(actual),bytearray(raw)
  for lo,hi in mask:a[lo:hi]=bytes(hi-lo);b[lo:hi]=bytes(hi-lo)
  assert a==b
  results.append({"symbol":name,"original_start":hex(start),"original_end_exclusive":hex(end),"bytes":len(actual),"historical_original_code_oracle":"R50 independently sealed raw bytes","nonrelocated_bytes_match":True,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"body_relocations":len(rs),"new_semantic_review_of_this_body":False})
 assert len(pairs)==2 and len(edges)==1 and sum(x["bytes"] for x in results)==470 and sum(hi-lo for x in results for lo,hi in x["normalization_ranges"])==20
 assert len(errors)==(1 if red else 0)
 return results,pairs,edges,errors

