"""R43 six queue-init/scheduler consumers: bounded offline static proof only."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
PRIOR=ROUND.parent/"forty-second-round/model-root/experiments/tsl9-contract-model/src"
CALLEE_REPORT=ROUND.parent/"forty-second-round/independent-rf-flow/README.md"
PRIOR_MANIFEST=ROUND/"prior-product/export-manifest.json"
ORIGINAL_STATIC=HERE/"superseded-call-contract/static-evidence.json"
SCOPES=(("cancel",0x908e,0x9102,45),("rf_callback",0x1743a,0x17474,22),("producer",0x17474,0x174cc,30),("start",0x17966,0x17998,17),("toggle",0x17998,0x179ca,17),("init",0x179ca,0x17a22,30))
PAIRS=((0x9090,0x2000be08,"scheduler_slots",0),(0x1745a,0x17474,"callback",None),(0x17484,0x1743a,"callback",None),(0x174ba,0x17474,"callback",None),(0x17976,0x17474,"callback",None),(0x1799c,0x176cc,"callback",None),(0x179be,0x176cc,"callback",None),(0x179e8,0x2000c8a8,"queue_state",0),(0x179f6,0x174cc,"task_callback",None),(0x17a04,0x176cc,"callback",None))
EDGES=((0x17462,0x908e,1),(0x17498,0x1730e,1),(0x174c2,0x9102,1),(0x17984,0x9102,1),(0x179a6,0x908e,1),(0x179b2,0x1775e,0),(0x179c6,0x9102,0),(0x17a0c,0x908e,1),(0x17a14,0x1775e,1),(0x17a1e,0x17966,0))
ROM=((0x90ba,0x90bc,104,"jalr a5"),(0x90e4,0x90ec,92,"jr t1"),(0x1743e,0x17450,88,"jalr a5"),(0x179d2,0x179de,72,"jalr a5"),(0x179e0,0x179f0,72,"jalr a5"),(0x179f2,0x179fe,128,"jalr a5"))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def signed(n,bits):return n-(1<<bits) if n>>(bits-1)&1 else n
def pair(image,site):
 a,b=struct.unpack_from("<II",image,site-0x8000);assert a&127==0x17 and b&127==0x13 and b>>12&7==0 and a>>7&31==b>>7&31==b>>15&31
 return (site+signed(a&0xfffff000,32)+signed(b>>20,12))&0xffffffff,a>>7&31
def jal(image,site):
 w=struct.unpack_from("<I",image,site-0x8000)[0];assert w&127==0x6f;imm=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12)
 return (site+signed(imm,21))&0xffffffff,w>>7&31
def main():
 baseline=ROUND/"source-baseline.json";guard=[BIN,CANON,R2,MANIFEST,PRIOR_MANIFEST,ORIGINAL_STATIC,baseline,PRIOR/"target_scheduler_gpio.c",PRIOR/"target_scheduler_gpio.h",PRIOR/"target_rf_runtime.c",CALLEE_REPORT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc" and before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="a72e130adfb3f618e3c879e801ba6affbfb2e4cd1335a60e0ef95ae5520dcb49" and before[str(PRIOR_MANIFEST)]=="06c2b17e2e93ecc2a65dafeda4a39943407f079472aac02bfc52d9db1d0d69ba" and before[str(baseline)]=="ad352d2cb0d12952ee8f93ebcf85986787829e0b6381bf1a6729903fcc6e28df"
 assert before[str(PRIOR/"target_scheduler_gpio.c")]=="9aa47db0974e52f219ddb621780064df56fc0dc63af7f3026becbc086fca668e" and before[str(PRIOR/"target_scheduler_gpio.h")]=="488184b0f455a5d765643ab1887014c297af100eae3021ece7348c31346cc840"
 base=json.loads(baseline.read_text(encoding="utf-8-sig"));root=pathlib.Path(base["root"]).resolve();assert len(base["files"])==244
 initial=json.loads(ORIGINAL_STATIC.read_text());assert initial["initial_product_baseline"]["files"]==244 and initial["initial_product_baseline"]["all_sizes_hashes_verified_at_static_time"] and initial["source_tool_sha256"][str(baseline)]==sha(baseline) and initial["source_tool_sha256"][str(MANIFEST)]==sha(PRIOR_MANIFEST)
 image=BIN.read_bytes();canonical=json.loads(CANON.read_text(encoding="utf-8-sig"));records=[];by={};stdout_sha=[]
 for name,start,end,count in SCOPES:
  old=[o for o in canonical if start<=o["addr"]<end];r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",f"pdj {count} @ {start}",str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=json.loads(r.stdout)
  assert len(old)==len(fresh)==count and fresh[0]["addr"]==start and fresh[-1]["addr"]+fresh[-1]["size"]==end and all(a["addr"]+a["size"]==b["addr"] for a,b in zip(fresh,fresh[1:]))
  for a,b in zip(fresh,old):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type")) and image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"];by[a["addr"]]=a
  raw=image[start-0x8000:end-0x8000];records.append({"name":name,"start":hex(start),"end_exclusive":hex(end),"instructions":count,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode","type")} for o in fresh]});stdout_sha.append(hashlib.sha256(r.stdout.encode()).hexdigest())
 assert len(by)==161 and sum(x["bytes"] for x in records)==450;pairs=[]
 for site,target,role,addend in PAIRS:
  value,rd=pair(image,site);assert value==target;pairs.append({"hi_site":hex(site),"lo_site":hex(site+4),"original_target":hex(target),"role":role,"data_addend":addend,"destination_register":rd,"consumer_kind":"ADDI","reloc_types":[23,24]})
 edges=[]
 for site,target,rd in EDGES:assert jal(image,site)==(target,rd);edges.append({"site":hex(site),"target":hex(target),"rd":rd,"tail":rd==0,"callee_semantics_in_independent_scope":target in (0x908e,0x1743a,0x17474,0x17966,0x17998,0x179ca)})
 assert {o["addr"] for o in by.values() if o["type"] in ("call","jmp") and o["size"]==4}=={s for s,_,_ in EDGES}
 assert {o["addr"] for o in by.values() if o["type"] in ("ucall","rjmp")}=={c for _,c,_,_ in ROM};calls=[]
 for load,call,offset,opcode in ROM:
  dst="t1" if call==0x90ec else "a5";base="s0" if load>=0x179ca else "a5";assert by[load]["opcode"]==f"lw {dst}, {offset}({base})" and by[call]["opcode"]==opcode
  calls.append({"load_site":hex(load),"call_site":hex(call),"pointer_table_address":hex(0x40000+offset),"fresh_pointer_read":True,"tail":call==0x90ec,"physical_callee_verified":False})
 required=((0x90a2,"li a4, 15"),(0x90a4,"lw a3, 4(a5)"),(0x90b2,"lw a0, 8(a5)"),(0x90c6,"sll a1, a1, s0"),(0x90ca,"lw s0, 8(sp)"),(0x90cc,"lw ra, 12(sp)"),(0x90d0,"lbu a0, 174(gp)"),(0x90dc,"sw zero, 4(s1)"),(0x90e0,"sw zero, 8(s1)"),(0x90ec,"jr t1"),(0x90fc,"li a0, 1"),(0x1744c,"lbu a0, 108(gp)"),(0x17454,"lbu a5, 378(gp)"),(0x17468,"sb a5, 378(gp)"),(0x1747e,"sh a5, 12(sp)"),(0x1748c,"addi a3, sp, 12"),(0x1748e,"li a2, 15"),(0x17490,"li a1, 21"),(0x17496,"sw ra, 28(sp)"),(0x1749e,"lbu a5, 377(gp)"),(0x174a4,"andi a5, a5, 255"),(0x174a8,"sb a5, 377(gp)"),(0x174b4,"li a2, 500"),(0x1796e,"li a3, 0"),(0x17970,"li a2, 100"),(0x17980,"sb zero, 377(gp)"),(0x1798a,"lbu a0, 378(gp)"),(0x17992,"lbu a0, 378(gp)"),(0x179b8,"li a2, 1500"),(0x179da,"addi a0, gp, 376"),(0x179d6,"li a2, 3"),(0x179e2,"li a2, 115"),(0x17a00,"sb a0, 108(gp)"))
 for site,text in required:assert by[site]["opcode"]==text
 callee_anchors=[]
 for site,text in ((0x1730e,"mv a7, a2"),(0x17324,"mv a2, a4"),(0x17352,"mv a1, a3"),(0x17376,"lw a5, 76(s0)"),(0x17382,"jalr a5")):
  o=next(x for x in canonical if x["addr"]==site);assert o["opcode"]==text and image[site-0x8000:site-0x8000+o["size"]].hex()==o["bytes"];callee_anchors.append({k:o[k] for k in ("addr","size","bytes","opcode")})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R43-independent-queue-init-static","pass":True,"instructions":161,"body_bytes":450,"bodies":records,"canonical_matches_fresh_r2":True,"binary_bytes_match":True,"PC_pairs":pairs,"S_form_pairs_in_independent_scope":0,"ROM_calls":calls,"direct_edges":edges,"initial_product_baseline":{"files":244,"all_sizes_hashes_verified_at_static_time":True,"initial_static_attestation":str(ORIGINAL_STATIC),"live_current_files_rechecked_after_copy":False,"root":str(root),"source_baseline_sha256":sha(baseline)},"existing_scheduler_alias_contract":{"original_start":"0x9102","original_end_exclusive":"0x922e","bytes":300,"existing_private_symbol":"tsl9_sgpio_register_9102","one_strong_GLOBAL_HIDDEN_alias_required":True,"duplicate_or_standin_allowed":False,"old_body_semantics_newly_reviewed":False},"scheduler_slots":{"original_base":"0x2000be08","loop_slots":15,"stride":12,"callback_word":4,"payload_word":8,"word0_preserved":True,"allocation_proven":False},"queue":{"original_base":"0x2000c8a8","zero_shaped_length":115,"allocation_proven":False},"producer_stack":{"frame":32,"payload_offset":12,"flags_a2":15,"copy_length_a4":2,"explicit_initialized_payload_bytes":2,"explicit_halfword":"0x62b5","other_stack_bytes_not_initialized_by_this_body":[14,26],"other_stack_bytes_in_proved_copy":False,"saved_ra_offset":28,"producer_call":"0x17498","producer_target":"0x1730e","copy_source_range":[12,13],"extra_zero_fill_or_15_byte_copy_claim":False},"flags":{"gp376":"included in init zero-shaped len3","gp377":"counter low8 increment/reset","gp378":"gate and fresh returned byte","task_id_gp108":"returned registration low8","scheduler_task_id_gp174":"fresh stop-task operand"},"callee_contract_auxiliary_existing_R42_anchors":callee_anchors,"callee_contract_retained_report":str(CALLEE_REPORT),"product_phase":"R43 product copied; R42 baseline attested by original run and immutable prior-product manifest","source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":stdout_sha,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"identity_chain_inspected":False,"excluded_callback_bodies_inspected":False,"peer_queue_semantics_independently_reviewed":False},indent=2))
if __name__=="__main__":main()
