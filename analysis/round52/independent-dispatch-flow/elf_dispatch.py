"""R52 independent ELF32/static bindings; no execution."""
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



def resolve(e,r,want,addend=0):
 a,b=r["symbol"],e["symbols"][want]
 if not b["section"]:assert a["name"]==want and not a["section"] and r["addend"]==addend;return False
 assert a["section"]==b["section"] and a["value"]+r["addend"]==b["value"]+addend
 if a["name"]==want:assert r["addend"]==addend
 return True
def edge_symbol(address):
 a=int(address,16)
 return "tsl9_dispatch_mode_8294" if a==0x8294 else "tsl9_internal_tx_apply_c544" if a==0xc544 else "tsl9_runtime_unported_"+format(a,"x")
def pair_symbol(p):
 a=int(p["original_target"],16)
 return "__tsl9_state_bfb4" if a==0x2000bfb1 else "tsl9_dispatch_mode_table_1a33c" if a==0x1a33c else "tsl9_dispatch_bits_table_1a358" if a==0x1a358 else "tsl9_dispatch_reference_1051c"
def check_dispatch(e,static,red=False):
 results=[];pairs=[];edges=[];mismatches=[]
 for original in static["bodies"]:
  name="tsl9_dispatch_mode_8294" if original["name"]=="mode" else "tsl9_runtime_unported_14af8"
  q=e["symbols"][name];start=int(original["start"],16);end=int(original["end_exclusive"],16);actual=body(e,name)
  assert (start,end) in ((0x8294,0x829e),(0x14af8,0x1524e))
  with BIN.open("rb") as f:f.seek(start-0x8000);raw=f.read(end-start)
  assert q["type"]==2;own=own_relocs(e,name);rs={r["relative_offset"]:r for r in own};mask=[];wanted={}
  if red and original["name"]=="dispatch":
   assert actual==bytes.fromhex("8280") and not own
  else:
   assert len(actual)==len(raw)
   for p in static["PC_pairs"]:
    site=int(p["hi_site"],16)
    if not start<=site<end:continue
    off=site-start;hi,lo=rs[off],rs[off+4];assert hi["type"]==23 and lo["type"]==24
    assert lo["symbol"]["section"]==q["section"] and lo["symbol"]["value"]+lo["addend"]==q["value"]+off
    want=pair_symbol(p);defined=resolve(e,hi,want,p["addend"])
    assert defined==(p["role"]=="branch-table")
    assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
    assert struct.unpack_from("<I",actual,off+4)[0]&0xfffff==struct.unpack_from("<I",raw,off+4)[0]&0xfffff
    wanted[off]=23;wanted[off+4]=24;mask.append((off,off+8));pairs.append({"symbol":name,"original_site":hex(site),"target":want,"original_numeric_target":p["original_target"],"addend":p["addend"],"same_actual_AUIPC_anchor":True,"low_opcode_and_all_register_bits_preserved":True,"defined_target":defined,"opaque_target_body_or_content_read":False})
   for edge in static["external_edges"]:
    site=int(edge["site"],16)
    if not start<=site<end:continue
    off=site-start;r=rs[off];assert r["type"]==17 and edge["bytes"]==4
    want=edge_symbol(edge["target"]);defined=resolve(e,r,want)
    assert struct.unpack_from("<I",actual,off)[0]&0xfff==struct.unpack_from("<I",raw,off)[0]&0xfff
    wanted[off]=17;mask.append((off,off+4));edges.append({"site":edge["site"],"original_target":edge["target"],"symbol":want,"rd":edge["rd"],"tail":edge["tail"],"type":17,"defined_target":defined,"callee_body_inspected":False})
   assert len(rs)==len(own) and {off:r["type"] for off,r in rs.items()}==wanted
  a,b=bytearray(actual),bytearray(raw)
  for lo,hi in mask:a[lo:hi]=bytes(hi-lo);b[lo:hi]=bytes(hi-lo)
  match=a==b
  if not match:mismatches.append(name)
  assert match==(not red or original["name"]=="mode")
  results.append({"symbol":name,"deep_scope":True,"original_start":hex(start),"original_end_exclusive":hex(end),"bytes":len(actual),"expected_bytes":len(raw),"nonrelocated_bytes_match":match,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own),"raw_returns_GP_fresh_load_store_internal_branches_unmasked":True})
 tableproof=[]
 root=e["symbols"]["tsl9_runtime_unported_14af8"]
 for t in static["tables"]:
  name="tsl9_dispatch_mode_table_1a33c" if t["base"]==0x1a33c else "tsl9_dispatch_bits_table_1a358"
  q=e["symbols"][name];s=e["sections"][q["section"]];assert q["type"]==1 and q["bytes"]==t["bytes"] and s[1]==1 and s[2]&2 and not s[2]&5 and q["value"]+q["bytes"]<=s[5]
  emitted=body(e,name);trs=own_relocs(e,name);entries=[]
  for ent in t["entries"]:
   off=ent["ordinal"]*4;rr=[r for r in trs if r["relative_offset"]==off];word=struct.unpack_from("<I",emitted,off)[0]
   if red:assert not rr and word==ent["offset"]&0xffffffff;ok=False
   else:
    assert len(rr)==2 and sorted(r["type"] for r in rr)==[35,39] and word==0
    ar=next(r for r in rr if r["type"]==35);sr=next(r for r in rr if r["type"]==39)
    assert ar["symbol"]["section"]==root["section"] and ar["symbol"]["value"]+ar["addend"]==root["value"]+ent["target"]-0x14af8
    assert sr["symbol"]["section"]==q["section"] and sr["symbol"]["value"]+sr["addend"]==q["value"]
    ok=True
   entries.append({"ordinal":ent["ordinal"],"original_destination":hex(ent["target"]),"case_offset":ent["target"]-0x14af8,"ADD32_case_SUB32_actual_table_base":ok,"original_literal_offset_accepted_as_relocatable":False})
  assert len(trs)==(0 if red else 2*len(entries))
  tableproof.append({"symbol":name,"bytes":t["bytes"],"entries":entries,"table_binding_check_only":True,"table_expression_deep_peer_scope":True})
 if red:assert mismatches==["tsl9_runtime_unported_14af8"] and len(e["relocs"])==2
 else:assert len(pairs)==6 and len(edges)==79 and sum(b-a for x in results for a,b in x["normalization_ranges"])==364
 return {"bodies":results,"PC_pair_proofs":pairs,"direct_edge_proofs":edges,"table_binding_proofs":tableproof,"body_mismatches":mismatches,"table_entry_fixup_failures":15 if red else 0}

