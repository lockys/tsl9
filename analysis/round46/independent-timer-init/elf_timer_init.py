"""Independent ELF32 and six-body Timer-init relocation checking; no execution."""
import hashlib,pathlib,struct
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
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


def check_timer_init(e,static,bindings,red=False):
 image=BIN.read_bytes();results=[];pairs=[];edges=[];mismatches=[]
 for original in static["bodies"]:
  name=bindings["bodies"][original["name"]];q=e["symbols"][name];start=int(original["start"],16);end=int(original["end_exclusive"],16);actual=body(e,name);raw=image[start-0x8000:end-0x8000];own=own_relocs(e,name);rs={r["relative_offset"]:r for r in own};mask=[]
  if not red:
   assert q["type"]==2 and len(actual)==len(raw);wanted={}
   for p in static["PC_pairs"]:
    site=int(p["hi_site"],16)
    if not start<=site<end:continue
    off=site-start;hi,lo=rs[off],rs[off+4];assert hi["type"]==23 and lo["type"]==p["lo_type"]
    assert lo["symbol"]["section"]==q["section"] and lo["symbol"]["value"]+lo["addend"]==q["value"]+off
    want=bindings["pair_symbols"][p["role"]];defined=target(e,hi,want,p["addend"]);assert defined==(p["role"]=="self")
    assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
    lowmask=0x01fff07f if p["low_is_store"] else 0x000fffff
    assert struct.unpack_from("<I",actual,off+4)[0]&lowmask==struct.unpack_from("<I",raw,off+4)[0]&lowmask
    wanted[off]=23;wanted[off+4]=p["lo_type"];mask.append((off,off+8));pairs.append({"function":name,"original_site":hex(site),"hi_offset":off,"lo_offset":off+4,"hi_type":23,"lo_type":p["lo_type"],"target":want,"addend":hi["addend"],"same_actual_AUIPC_anchor":True,"high_register":p["high_register"],"low_opcode":p["low_opcode"],"low_register_opcode_bits_preserved":True,"defined_target":defined,"original_target":p["original_target"],"self_reference_real_HI_LO_relocations":p["role"]=="self"})
   for edge in static["direct_edges"]:
    site=int(edge["site"],16)
    if not start<=site<end:continue
    off=site-start;r=rs[off];size=edge["bytes"];assert r["type"]==edge["type"];want=bindings["targets"][edge["target"]];defined=target(e,r,want)
    if size==4:assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
    else:assert size==2 and struct.unpack_from("<H",actual,off)[0]&0xe003==struct.unpack_from("<H",raw,off)[0]&0xe003==(0x2001 if edge["rd"]==1 else 0xa001)
    wanted[off]=edge["type"];mask.append((off,off+size));edges.append({"function":name,"original_site":hex(site),"offset":off,"type":edge["type"],"bytes":size,"target":want,"rd":edge["rd"],"tail":edge["tail"],"target_defined":defined,"callee_semantics_in_deep_scope":edge["callee_semantics_in_deep_scope"]})
   assert {off:r["type"] for off,r in rs.items()}==wanted
  a,b=bytearray(actual),bytearray(raw)
  for lo,hi in mask:a[lo:hi]=bytes(hi-lo);b[lo:hi]=bytes(hi-lo)
  match=a==b;assert match!=red
  if not match:mismatches.append(name)
  results.append({"symbol":name,"original_start":hex(start),"original_end_exclusive":hex(end),"bytes":len(actual),"expected_bytes":len(raw),"nonrelocated_bytes_match":match,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own),"ROM_MMIO_state_stack_branch_operations_unmasked":True})
 if not red:
  assert len(pairs)==12 and len(edges)==8 and sum(x["bytes"] for x in results)==466 and sum(b-a for x in results for a,b in x["normalization_ranges"])==114
  assert sum(p["lo_type"]==24 for p in pairs)==4 and sum(p["lo_type"]==25 for p in pairs)==8 and sum(p["self_reference_real_HI_LO_relocations"] for p in pairs)==1
 return results,pairs,edges,mismatches
