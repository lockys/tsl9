"""Independent ELF32 and bridge-selector relocation checking; no execution."""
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



def check_bridge_selector(e,static,bindings,red=False):
 import json
 peer=json.loads((HERE/"peer-byte-evidence.json").read_text());assert peer["pass"] and peer["canonical_complete_direct_file_verified"]
 results=[];pairs=[];edges=[];mismatches=[]
 for original in static["bodies"]+peer["bodies"]:
  deep=original["name"]=="selector";name=bindings["bodies"][original["name"]];q=e["symbols"][name];start=int(original["start"],16);end=int(original["end_exclusive"],16);actual=body(e,name)
  assert (start,end) in ((0x82c8,0x8386),(0x8cfa,0x8e12))
  with BIN.open("rb") as f:f.seek(start-0x8000);raw=f.read(end-start)
  own=own_relocs(e,name);rs={r["relative_offset"]:r for r in own};mask=[]
  if not red:
   assert q["type"]==2 and len(actual)==len(raw);wanted={}
   for p in static["PC_pairs"]+peer["PC_pairs"]:
    site=int(p["hi_site"],16)
    if not start<=site<end:continue
    off=site-start;hi,lo=rs[off],rs[off+4];assert hi["type"]==23 and lo["type"]==24 and p["lo_type"]==24
    assert lo["symbol"]["section"]==q["section"] and lo["symbol"]["value"]+lo["addend"]==q["value"]+off
    want=bindings["data_symbols"][p["original_target"]];defined=target(e,hi,want,p["addend"]);assert not defined
    assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
    assert struct.unpack_from("<I",actual,off+4)[0]&0xfffff==struct.unpack_from("<I",raw,off+4)[0]&0xfffff
    wanted[off]=23;wanted[off+4]=24;mask.append((off,off+8));pairs.append({"function":name,"deep_scope":deep,"original_site":hex(site),"hi_offset":off,"lo_offset":off+4,"hi_type":23,"lo_type":24,"target":want,"addend":hi["addend"],"same_actual_AUIPC_anchor":True,"high_register":p["high_register"],"low_register_opcode_bits_preserved":True,"defined_target":False,"original_target":p["original_target"],"target_data_dereferenced":False})
   for edge in static["direct_edges"]:
    site=int(edge["site"],16)
    if not start<=site<end:continue
    off=site-start;r=rs[off];assert r["type"]==17 and edge["bytes"]==4
    want=bindings["targets"][edge["target"]];defined=target(e,r,want);assert defined
    assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
    wanted[off]=17;mask.append((off,off+4));edges.append({"function":name,"original_site":hex(site),"offset":off,"type":17,"bytes":4,"target":want,"rd":edge["rd"],"tail":edge["tail"],"target_defined":defined,"callee_semantics_in_deep_scope":False})
   assert {off:r["type"] for off,r in rs.items()}==wanted
  a,b=bytearray(actual),bytearray(raw)
  for lo,hi in mask:a[lo:hi]=bytes(hi-lo);b[lo:hi]=bytes(hi-lo)
  match=a==b;assert match!=red
  if not match:mismatches.append(name)
  results.append({"symbol":name,"deep_semantic_scope":deep,"peer_byte_binding_only":not deep,"original_start":hex(start),"original_end_exclusive":hex(end),"bytes":len(actual),"expected_bytes":len(raw),"nonrelocated_bytes_match":match,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own),"ROM_RAM_stack_branch_operations_unmasked":True})
 if not red:assert len(pairs)==2 and len(edges)==1 and sum(x["bytes"] for x in results)==470 and sum(b-a for x in results for a,b in x["normalization_ranges"])==20 and sum(x["bytes"] for x in results if x["deep_semantic_scope"])==190
 return results,pairs,edges,mismatches

