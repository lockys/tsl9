"""R53 independent ELF32/static bindings; no execution."""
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



NAMES={0x8282:"tsl9_control_limit_8282",0x829e:"tsl9_runtime_unported_829e",0x10564:"tsl9_runtime_unported_10564",0x1063c:"tsl9_control_zero_1063c",0x10642:"tsl9_runtime_unported_10642",0x10692:"tsl9_runtime_unported_10692",0x106b8:"tsl9_runtime_unported_106b8",0x107b2:"tsl9_runtime_unported_107b2",0x8202:"tsl9_runtime_unported_8202",0x105c8:"tsl9_runtime_unported_105c8",0x9102:"tsl9_internal_scheduler_register_9102"}
DATA={0x2000bfb0:("__tsl9_state_bfb4",-4),0x2000c1b4:("__tsl9_state_bfb4",512),0x2000bfb4:("__tsl9_state_bfb4",0),0x1049a:("tsl9_internal_rf_cancel_1049a",0),0x1063c:("tsl9_control_zero_1063c",0),0x1041a:("tsl9_control_reference_1041a",0)}
EXPORTS={NAMES[a] for a in (0x829e,0x10564,0x10642,0x10692,0x106b8,0x107b2)}
UNDEFINED={"__tsl9_state_bfb4","tsl9_runtime_unported_105c8","tsl9_runtime_unported_8202","tsl9_internal_rf_cancel_1049a","tsl9_internal_scheduler_register_9102","tsl9_control_reference_1041a"}
def resolve(e,r,want,addend=0):
 a,b=r["symbol"],e["symbols"][want]
 if not b["section"]:assert a["name"]==want and not a["section"] and r["addend"]==addend;return False
 assert a["section"]==b["section"] and a["value"]+r["addend"]==b["value"]+addend
 if a["name"]==want:assert r["addend"]==addend
 return True
def check_control(e,static,red=False):
 results=[];pairs=[];edges=[];mismatches=[]
 for original in static["bodies"]:
  start=int(original["start"],16);end=int(original["end_exclusive"],16);name=NAMES[start];q=e["symbols"][name];actual=body(e,name)
  assert (start,end) in ((0x8282,0x8294),(0x829e,0x82c8),(0x10564,0x10586),(0x1063c,0x10642),(0x10642,0x10692),(0x10692,0x106b8),(0x106b8,0x106ec),(0x107b2,0x107c0))
  with BIN.open("rb") as f:f.seek(start-0x8000);raw=f.read(end-start)
  assert q["type"]==2;own=own_relocs(e,name);rs={r["relative_offset"]:r for r in own};mask=[];wanted={}
  if red:assert actual==bytes.fromhex("8280") and not own
  else:
   assert len(actual)==len(raw)
   for p in static["PC_pairs"]:
    site=int(p["hi_site"],16)
    if not start<=site<end:continue
    off=site-start;hi,lo=rs[off],rs[off+4];assert hi["type"]==23 and lo["type"]==p["lo_type"]
    assert lo["symbol"]["section"]==q["section"] and lo["symbol"]["value"]+lo["addend"]==q["value"]+off
    want,addend=DATA[int(p["original_target"],16)];defined=resolve(e,hi,want,addend)
    assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
    lm=0x1fff07f if p["lo_type"]==25 else 0xfffff
    assert struct.unpack_from("<I",actual,off+4)[0]&lm==struct.unpack_from("<I",raw,off+4)[0]&lm
    wanted[off]=23;wanted[off+4]=p["lo_type"];mask.append((off,off+8));pairs.append({"symbol":name,"original_site":hex(site),"target":want,"original_numeric_target":p["original_target"],"addend":addend,"hi_type":23,"lo_type":p["lo_type"],"same_actual_AUIPC_anchor":True,"low_opcode_and_all_register_bits_preserved":True,"defined_target":defined,"target_body_or_contents_read":False})
   for edge in static["direct_edges"]:
    site=int(edge["site"],16)
    if edge["internal"] or not start<=site<end:continue
    off=site-start;r=rs[off];assert r["type"]==17 and edge["bytes"]==4;want=NAMES[int(edge["target"],16)];defined=resolve(e,r,want)
    assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
    wanted[off]=17;mask.append((off,off+4));edges.append({"function":name,"site":edge["site"],"original_target":edge["target"],"symbol":want,"rd":edge["rd"],"tail":edge["tail"],"type":17,"defined_target":defined,"callee_body_inspected":False})
   assert len(rs)==len(own) and {off:r["type"] for off,r in rs.items()}==wanted
  a,b=bytearray(actual),bytearray(raw)
  for lo,hi in mask:a[lo:hi]=bytes(hi-lo);b[lo:hi]=bytes(hi-lo)
  match=a==b;assert match!=red
  if not match:mismatches.append(name)
  results.append({"symbol":name,"deep_scope":True,"original_start":hex(start),"original_end_exclusive":hex(end),"bytes":len(actual),"expected_bytes":len(raw),"nonrelocated_bytes_match":match,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own),"raw_returns_counter_wrap_fresh_reads_indirect_registers_and_post_RET_tails_unmasked":True})
 if red:assert len(mismatches)==8 and not e["relocs"]
 else:assert len(pairs)==8 and len(edges)==8 and sum(b-a for x in results for a,b in x["normalization_ranges"])==96
 return {"bodies":results,"PC_pair_proofs":pairs,"direct_edge_proofs":edges,"body_mismatches":mismatches}

