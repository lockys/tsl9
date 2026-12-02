"""R54 independent ELF32/static bindings; no execution."""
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



NAMES={0x10586:"tsl9_mode_clear_10586",0x105c8:"tsl9_runtime_unported_105c8",0x12820:"tsl9_mode_filters_clear_12820",0x128ec:"tsl9_mode_channel_clear_128ec",0x1291c:"tsl9_runtime_unported_1291c",0x16b20:"tsl9_mode_channel_flags_16b20",0x16b48:"tsl9_mode_channel_mask_16b48",0x19944:"tsl9_runtime_unported_19944",0xfee4:"tsl9_internal_feature_init_fee4",0x1049a:"tsl9_internal_rf_cancel_1049a",0x9ace:"tsl9_internal_sgpio_idle_9ace",0x908e:"tsl9_internal_scheduler_cancel_908e",0xd0cc:"tsl9_internal_feature_init_d0cc",0xaf18:"tsl9_internal_feature_init_af18",0x8202:"tsl9_runtime_unported_8202",0x9102:"tsl9_internal_scheduler_register_9102",0x13b5c:"tsl9_runtime_unported_13b5c",0x188f6:"tsl9_internal_can_filter_regs_188f6",0x12780:"tsl9_internal_can_filter_fill_12780",0x1290a:"tsl9_runtime_unported_1290a",0x16a38:"tsl9_internal_spi_filters_16a38"}
DATA={0x2000bfb4:("__tsl9_state_bfb4",0),0x9b14:("tsl9_runtime_unported_9b14",0),0x1063c:("tsl9_internal_control_zero_1063c",0),0x2000bfb0:("__tsl9_state_bfb4",-4),0x2000bfb1:("__tsl9_state_bfb4",-3),0x104ae:("tsl9_mode_reference_104ae",0),0x1a318:("tsl9_mode_table_1a318",0),0x199fc:("tsl9_mode_reference_199fc",0)}
EXPORTS={NAMES[a] for a in (0x105c8,0x1291c,0x19944)}
def resolve(e,r,want,addend=0):
 a,b=r["symbol"],e["symbols"][want]
 if not b["section"]:assert a["name"]==want and not a["section"] and r["addend"]==addend;return False
 assert a["section"]==b["section"] and a["value"]+r["addend"]==b["value"]+addend
 if a["name"]==want:assert r["addend"]==addend
 return True
def check_mode(e,static,red=False):
 results=[];pairs=[];edges=[];mismatches=[]
 for original in static["bodies"]:
  start=int(original["start"],16);end=int(original["end_exclusive"],16);name=NAMES[start];q=e["symbols"][name];actual=body(e,name)
  assert (start,end) in ((0x10586,0x105c8),(0x105c8,0x1063c),(0x12820,0x12864),(0x128ec,0x1290a),(0x1291c,0x129d8),(0x16b20,0x16b48),(0x16b48,0x16b78),(0x19944,0x199fa))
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
  results.append({"symbol":name,"deep_scope":True,"original_start":hex(start),"original_end_exclusive":hex(end),"bytes":len(actual),"expected_bytes":len(raw),"nonrelocated_bytes_match":match,"normalization_ranges":mask,"emitted_sha256":hashlib.sha256(actual).hexdigest(),"normalized_sha256":hashlib.sha256(a).hexdigest(),"function_relocations":len(own),"raw_mode_prefix_stack_channel_copy_order_and_post_RET_tails_unmasked":True})
 tableproof=[];root=e["symbols"][NAMES[0x1291c]]
 for t in static["tables"]:
  name="tsl9_mode_table_1a318";q=e["symbols"][name];s=e["sections"][q["section"]];assert q["type"]==1 and q["bytes"]==28 and s[1]==1 and s[2]&2 and not s[2]&5 and q["value"]+q["bytes"]<=s[5]
  emitted=body(e,name);trs=own_relocs(e,name);entries=[]
  for ent in t["entries"]:
   off=ent["ordinal"]*4;rr=[r for r in trs if r["relative_offset"]==off];word=struct.unpack_from("<I",emitted,off)[0]
   if red:assert not rr and word==ent["offset"]&0xffffffff;ok=False
   else:
    assert len(rr)==2 and sorted(r["type"] for r in rr)==[35,39] and word==0
    ar=next(r for r in rr if r["type"]==35);sr=next(r for r in rr if r["type"]==39)
    assert ar["symbol"]["section"]==root["section"] and ar["symbol"]["value"]+ar["addend"]==root["value"]+ent["target"]-0x1291c
    assert sr["symbol"]["section"]==q["section"] and sr["symbol"]["value"]+sr["addend"]==q["value"]
    ok=True
   entries.append({"ordinal":ent["ordinal"],"original_destination":hex(ent["target"]),"case_offset":ent["target"]-0x1291c,"ADD32_case_SUB32_actual_table_base":ok,"literal_original_offset_accepted_as_relocatable":False})
  assert len(trs)==(0 if red else 14)
  tableproof.append({"symbol":name,"bytes":28,"entries":entries,"table_byte_and_binding_scope":True,"table_expression_deep_peer_scope":True})
 if red:assert len(mismatches)==8 and not e["relocs"]
 else:assert len(pairs)==9 and len(edges)==30 and sum(b-a for x in results for a,b in x["normalization_ranges"])==192
 return {"bodies":results,"PC_pair_proofs":pairs,"direct_edge_proofs":edges,"table_binding_proofs":tableproof,"body_mismatches":mismatches,"table_entry_fixup_failures":7 if red else 0}

