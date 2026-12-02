"""R42 RF initializer/task/status only: fresh offline raw/canonical/r2 proof."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
R9=ROOT/"apk-analysis/tsl9-function-hardware/ninth-round/rom"
SCOPES=(("init",0x173bc,0x1743a,44),("task",0x1724a,0x172c2,43),("status",0x172c2,0x1730e,22))
PAIRS=((0x173c8,0x2000c79c,"rf_state",0),(0x173e0,0x1724a,"task_callback",None),(0x17418,0x172c2,"status_callback",None),(0x17296,0x2000c7a5,"rf_state_byte",9),(0x1729e,0x2000c7a6,"rf_payload_address",10),(0x172ea,0x2000c7a6,"rf_state_byte",10),(0x172fa,0x2000c7a7,"rf_state_byte",11))
ROM=((0x173c4,0x173da,72),(0x173dc,0x173e8,128),(0x173ee,0x173f8,72),(0x17428,0x1742e,452),(0x17262,0x17264,108),(0x17268,0x1726a,104),(0x17284,0x17288,464),(0x1728a,0x172a6,460))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def signed(n,bits):return n-(1<<bits) if n>>(bits-1)&1 else n
def pair(image,site):
 a,b=struct.unpack_from("<II",image,site-0x8000);assert a&127==0x17 and b&127 in (0x13,0x03) and a>>7&31==b>>15&31
 assert (b&127==0x13 and b>>12&7==0) or (b&127==0x03 and b>>12&7==4)
 return (site+signed(a&0xfffff000,32)+signed(b>>20,12))&0xffffffff,a>>7&31,b>>7&31,"ADDI" if b&127==0x13 else "LBU"
def jal_target(image,site):
 w=struct.unpack_from("<I",image,site-0x8000)[0];assert w&127==0x6f
 imm=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12)
 return (site+signed(imm,21))&0xffffffff,w>>7&31
def main():
 guard=[BIN,CANON,R2,MANIFEST,pathlib.Path(__file__).resolve()]+[R9/n for n in ("findings.md","official-header.json","config-layout.json","contracts.json")];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="c7b422430d22f48e28fbd3495665f398195d23fbaebbbb5ec3efc228d24173d8"
 image=BIN.read_bytes();allops=json.loads(CANON.read_text(encoding="utf-8-sig"));records=[];by={};stdout_hashes=[]
 for name,start,end,count in SCOPES:
  ops=[o for o in allops if start<=o["addr"]<end]
  result=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",f"pdj {count} @ {start}",str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=json.loads(result.stdout)
  assert len(ops)==len(fresh)==count and fresh[0]["addr"]==start and fresh[-1]["addr"]+fresh[-1]["size"]==end
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(fresh,fresh[1:]))
  for a,b in zip(fresh,ops):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type"))
   assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
   by[a["addr"]]=a
  raw=image[start-0x8000:end-0x8000];records.append({"name":name,"start":hex(start),"end_exclusive":hex(end),"instructions":count,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode","type")} for o in fresh]});stdout_hashes.append(hashlib.sha256(result.stdout.encode()).hexdigest())
 assert len(by)==109 and sum(r["bytes"] for r in records)==322
 pairs=[]
 for site,target,role,addend in PAIRS:
  value,base,dest,kind=pair(image,site);assert value==target;pairs.append({"hi_site":hex(site),"lo_site":hex(site+4),"original_target":hex(target),"role":role,"rf_state_addend":addend,"base_register":base,"destination_register":dest,"consumer_kind":kind,"reloc_types":[23,24]})
 edges=[]
 for site,target,rd in ((0x172b8,0x171c2,1),(0x172d8,0x17216,0),(0x17308,0x171c2,0)):
  assert jal_target(image,site)==(target,rd);edges.append({"site":hex(site),"target":hex(target),"rd":rd,"tail":rd==0,"callee_body_in_this_scope":False})
 assert {o["addr"] for o in by.values() if o["type"] in ("call","jmp") and o["size"]==4}=={int(e["site"],16) for e in edges}
 assert {o["addr"] for o in by.values() if o["type"]=="ucall"}=={c for _,c,_ in ROM}
 calls=[]
 for load,call,offset in ROM:
  base="s1" if load<0x173bc else "s0";assert by[load]["opcode"]==f"lw a5, {offset}({base})" and by[call]["opcode"]=="jalr a5"
  calls.append({"load_site":hex(load),"call_site":hex(call),"pointer_table_address":hex(0x40000+offset),"fresh_pointer_read":True,"physical_callee_verified":False})
 required=((0x1724c,"slli a5, a1, 0x10"),(0x17256,"srai a5, a5, 0x10"),(0x17258,"mv s0, a1"),(0x1726e,"xor a0, a0, s0"),(0x17278,"ret"),(0x1728e,"li a3, 255"),(0x17292,"li a2, 255"),(0x172a8,"xori a0, s0, 1"),(0x172b6,"li a0, 1"),(0x172bc,"xori a0, s0, 2"),(0x172c8,"bltu a0, a5, 0x1730c"),(0x172cc,"addi a0, a0, -17"),(0x172ce,"andi a0, a0, 255"),(0x172de,"lbu a5, 1(a2)"),(0x172e6,"lbu a4, 2(a2)"),(0x172f6,"lbu a4, 3(a2)"),(0x17306,"li a0, 0"),(0x1730c,"ret"),(0x173d2,"li a2, 268"),(0x173ea,"sb a0, 0(s1)"),(0x17402,"sw a5, 8(sp)"),(0x1740c,"sw a5, 12(sp)"),(0x17414,"sh a5, 0(sp)"),(0x17420,"sw a5, 16(sp)"),(0x17424,"sb a5, 25(sp)"),(0x17438,"ret"))
 for site,text in required:assert by[site]["opcode"]==text
 header=json.loads((R9/"official-header.json").read_text());layout=json.loads((R9/"config-layout.json").read_text());rf=next(x for x in layout["layouts"] if x["name"]=="rfConfig_t");assert rf["size"]==32
 assert any("typedef void (*pfnRFStatusCB_t)( uint8_t sta, uint8_t rsr, uint8_t *rxBuf );" in x.get("lines",[]) for x in header["callback_typedefs"])
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R42-independent-rf-init-static","pass":True,"instructions":109,"body_bytes":322,"bodies":records,"canonical_matches_fresh_r2":True,"binary_bytes_match":True,"PC_pairs":pairs,"S_form_pairs_in_independent_scope":0,"ROM_calls":calls,"direct_edges":edges,"RF_RAM_base":"0x2000c79c","RF_RAM_allocation_or_extent_proven":False,"init_first_ROM_length":268,"descriptor":{"bytes":32,"explicit_store_order":[{"site":"0x17402","offset":8,"width":4,"value":"0x8e89bed6"},{"site":"0x1740c","offset":12,"width":4,"value":"0x00555555"},{"site":"0x17414","offset":0,"width":2,"value":"0x2501"},{"site":"0x17420","offset":16,"width":4,"callback_candidate":"0x172c2"},{"site":"0x17424","offset":25,"width":1,"value":4}],"preceding_zero_shaped_ROM_call":"0x173f8","physical_zero_effect_proven":False},"task_frame":{"bytes":16,"saved":{"ra":12,"s0":8,"s1":4},"post_RET_tail_included":True,"raw32_events_preserved_in_s0":True},"status_frame_bytes":0,"official_header":{"retained_local_source":header["source"],"rf_descriptor_layout":rf,"callback_void_uint8_uint8_pointer":True,"physical_ROM_binding_proven":False},"source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":stdout_hashes,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"identity_chain_inspected":False,"opaque_callback_bodies_inspected":False},indent=2))
if __name__=="__main__":main()
