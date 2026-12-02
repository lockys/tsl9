"""R36 fresh offline four-function polling graph audit; no target execution."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
RANGES=(("main",0x8180,0x81aa,15),("runtime_entry",0x8fe6,0x8ff8,8),("exti_consumer",0x16d6e,0x16dac,21),("can_consumer",0x12a68,0x12b9c,105))
CONTEXT=(("original_gp",0x183fe,0x18406,2),("exti_flag0_producer",0x16d3a,0x16d46,3),("exti_flag1_producer",0x16d5e,0x16d6a,3),("can_slot_producer_pair",0x129e2,0x129ea,2))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def many(t):
 d=json.JSONDecoder();out=[];t=t.strip()
 while t:v,n=d.raw_decode(t);out.append(v);t=t[n:].lstrip()
 return out
def pc_pair(image,site):
 a,b=struct.unpack_from("<II",image,site-0x8000);hi=a&0xfffff000;hi=hi-(1<<32) if hi&(1<<31) else hi;lo=b>>20;lo=lo-4096 if lo&2048 else lo
 assert a&127==0x17 and b&127==0x13 and b>>12&7==0 and (a>>7&31)==(b>>7&31)==(b>>15&31)
 return (site+hi+lo)&0xffffffff
def main():
 guard=[BIN,CANON,R2,MANIFEST,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="2e032b6d56dc65bed51f76ece90f961fd9031cec453039a2e5e9d4989080f403"
 image=BIN.read_bytes();ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops};regions=RANGES+CONTEXT
 assert not any(lo<0x13f04 and hi>0x13e6a for _,lo,hi,_ in regions)
 commands=["pdj %d @ 0x%x"%(count,lo) for _,lo,_,count in regions]
 r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",";".join(commands),str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
 fresh=many(r.stdout);assert len(fresh)==len(regions);records=[]
 for i,((name,lo,hi,count),items) in enumerate(zip(regions,fresh)):
  expected=[o for o in ops if lo<=o["addr"]<hi]
  assert len(items)==len(expected)==count and items[0]["addr"]==lo and items[-1]["addr"]+items[-1]["size"]==hi
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(items,items[1:]))
  for a,b in zip(items,expected):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type"))
   assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
   if i<len(RANGES) and a["type"] in ("jmp","cjmp"):assert lo<=a["jump"]<hi
  raw=image[lo-0x8000:hi-0x8000]
  records.append({"name":name,"role":"full_body" if i<4 else "bounded_context","start":hex(lo),"end_exclusive":hex(hi),"instructions":count,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"canonical_matches_fresh_r2":True,"binary_bytes_match":True,"body":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in items]})
 def expect(items):
  for addr,opcode in items:assert by[addr]["opcode"]==opcode,(hex(addr),by[addr]["opcode"])
 expect(((0x8180,"addi sp, sp, -16"),(0x8182,"sw s0, 8(sp)"),(0x8186,"sw s1, 4(sp)"),(0x8188,"sw s2, 0(sp)"),(0x818a,"sw ra, 12(sp)"),(0x8194,"addi s0, s0, -1366"),(0x8198,"lw a5, 0(s2)"),(0x819c,"jalr a5"),(0x81a6,"sw s0, 0(s1)")))
 assert by[0x819e]["jump"]==0x16d6e and by[0x81a2]["jump"]==0x12a68 and by[0x81a8]["jump"]==0x8198
 expect(((0x8fe6,"addi sp, sp, -16"),(0x8fe8,"sw ra, 12(sp)"),(0x8ff0,"lw ra, 12(sp)"),(0x8ff2,"li a0, 0"),(0x8ff4,"addi sp, sp, 16"),(0x8ff6,"ret")))
 assert by[0x8fea]["jump"]==0x922e and by[0x8fea]["size"]==2 and by[0x8fec]["jump"]==0x8180
 expect(((0x16d70,"lbu a5, 360(gp)"),(0x16d80,"sb a5, 360(gp)"),(0x16d88,"sb zero, 361(gp)"),(0x16d8c,"lbu a5, 360(gp)"),(0x16d9a,"sb a5, 360(gp)"),(0x16da2,"sb zero, 362(gp)")))
 assert by[0x16d84]["jump"]==by[0x16d9e]["jump"]==0x1687e and by[0x16d7a]["jump"]==0x16d8c and by[0x16d94]["jump"]==0x16da6
 assert pc_pair(image,0x12a7e)==pc_pair(image,0x129e2)==0x2000c034
 assert pc_pair(image,0x183fe)==0x20004000
 expect(((0x12a68,"addi sp, sp, -80"),(0x12a86,"li s6, 12"),(0x12a88,"li s2, 136"),(0x12a92,"addi s7, gp, 84"),(0x12a9c,"lhu a5, 0(s0)"),(0x12aa6,"csrc 0x800, s2"),(0x12aaa,"lw a5, 76(s3)"),(0x12aae,"li a2, 12"),(0x12ab0,"mv a1, s0"),(0x12ab2,"addi a0, sp, 8"),(0x12ab4,"jalr a5"),(0x12ab6,"sh zero, 0(s0)"),(0x12aba,"csrs 0x800, s2"),(0x12b68,"lw a5, 76(s3)"),(0x12b6c,"addi a0, sp, 20"),(0x12b6e,"li a2, 12"),(0x12b70,"addi a1, sp, 8"),(0x12b72,"jalr a5"),(0x12b88,"lw a5, 0(s7)"),(0x12b8c,"lbu a5, 4(a5)")))
 assert by[0x12b04]["jump"]==0x12a96 and by[0x12b9a]["jump"]==0x12afe
 calls=[]
 for name,lo,hi,_ in RANGES:
  calls += [{"caller":name,"site":hex(o["addr"]),"bytes":o["size"],"target":hex(o["jump"]) if o["type"]=="call" else "opaque indirect","opcode":o["opcode"]} for o in ops if lo<=o["addr"]<hi and o["type"] in ("call","ucall")]
 external=sorted({int(c["target"],16) for c in calls if c["target"]!="opaque indirect"}-{x[1] for x in RANGES})
 assert external==[0x8202,0x82c8,0x922e,0x9432,0x9b14,0x12864,0x1290a,0x14af8,0x1687e]
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R36-independent-main-static","pass":True,"full_body_instructions":149,"full_body_bytes":430,"additional_context_instructions":10,"additional_context_bytes":40,"records":records,"calls":calls,"distinct_direct_targets_outside_four_body_scope":[hex(x) for x in external],"main":{"frame_bytes":16,"infinite_loop":True,"callback_slot":"0x20000000","fresh_callback_each_iteration":True,"callback_arguments_prepared":False,"null_guard":False,"watchdog_address":"0x40003000","watchdog_write_width":4,"watchdog_value":"0xaaaa"},"shared_state":{"original_gp":"0x20004000","exti_flags":"0x20004168","per_flag_post_call_clears":["0x20004169","0x2000416a"],"can_slots_original":"0x2000c034","producer_consumer_base_matches":True,"required_layout_symbol":"__tsl9_can_rx_slots","slots":32,"stride":12,"can_local_message_stack_offset":8,"can_second_message_stack_offset":20,"can_frame_bytes":80,"can_feature_ptr_slot":"0x20004054","rom_pointer_table_slot":"0x4004c","physical_rom_contract_verified":False,"csr_number":"0x800","csr_clear_set_mask":"0x88","physical_irq_mask_meaning_verified":False},"source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"original_executed":False,"emulation":False,"network":False,"hardware":False,"secret_ranges_inspected":False},indent=2))
if __name__=="__main__":main()
