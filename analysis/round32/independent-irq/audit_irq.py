"""Fresh offline IRQ decode, canonical resync and bounded initialization lineage."""
import hashlib,json,pathlib,struct,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[4]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
USER_MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
RANGES=(("lle",0x8490,0x8516,64),("bb",0x18492,0x1849e,4),("init",0x922e,0x926e,None),("ble_init_prefix",0x8e82,0x8eaa,None),("lle_pointer_seed",0x19736,0x19744,None))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def arrays(text):
 decoder=json.JSONDecoder();result=[];text=text.strip()
 while text:
  value,n=decoder.raw_decode(text);result.append(value);text=text[n:].lstrip()
 return result
def main():
 guard=(BIN,CANON,R2,USER_MANIFEST,pathlib.Path(__file__).resolve());before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops};image=BIN.read_bytes()
 commands=[];counts=[]
 for name,start,end,count in RANGES:
  count=count or len([o for o in ops if start<=o["addr"]<end]);counts.append(count);commands.append("pdj %d @ 0x%x"%(count,start))
 result=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",";".join(commands),str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
 fresh=arrays(result.stdout);assert len(fresh)==len(RANGES);records=[]
 for (name,start,end,_),count,items in zip(RANGES,counts,fresh):
  assert len(items)==count and items[0]["addr"]==start and items[-1]["addr"]+items[-1]["size"]==end
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(items,items[1:]))
  canonical_matches=0
  for row in items:
   assert image[row["addr"]-0x8000:row["addr"]-0x8000+row["size"]].hex()==row["bytes"]
   if row["addr"] in by:
    assert all(row.get(key)==by[row["addr"]].get(key) for key in ("size","bytes","opcode","type"));canonical_matches+=1
   else:assert name=="lle" and row["addr"]==0x8490
  records.append({"name":name,"start":hex(start),"end_exclusive":hex(end),"instruction_count":count,"bytes":end-start,"binary_bytes_match":True,"canonical_matching_instructions":canonical_matches,"instructions":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in items]})
 lle=fresh[0];bb=fresh[1]
 assert 0x8490 not in by and by[0x848e]["size"]==4 and by[0x848e]["bytes"]=="00001971"
 regs=("ra","tp","t0","t1","t2","s0","s1","a0","a1","a2","a3","a4","a5","a6","a7","s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6")
 assert lle[0]["opcode"]=="addi sp, sp, -128" and lle[-2]["opcode"]=="addi sp, sp, 128" and lle[-1]["opcode"]=="mret"
 saves=lle[1:30];restores=lle[33:62]
 slots=[]
 for i,(reg,store,load) in enumerate(zip(regs,saves,restores),1):
  offset=4*i;assert store["opcode"]=="sw %s, %d(sp)"%(reg,offset);assert load["opcode"]=="lw %s, %d(sp)"%(reg,offset)
  slots.append({"register":reg,"offset":offset,"width":4,"store_va":hex(store["addr"]),"restore_va":hex(load["addr"])})
 assert [row["opcode"] for row in lle[30:33]]==["addi a1, gp, 384","lw a0, 0(a1)","jalr a0"]
 assert [row["opcode"] for row in bb]==["lui a5, 0x20000","lw a5, 4(a5)","jalr a5","mret"]
 jalr32=struct.unpack_from("<I",image,0x84d2-0x8000)[0]
 assert jalr32&127==0x67 and (jalr32>>7)&31==1 and (jalr32>>15)&31==10 and jalr32>>20==0
 cjalr=struct.unpack_from("<H",image,0x18498-0x8000)[0]
 assert cjalr&3==2 and cjalr>>12==9 and (cjalr>>7)&31==15 and (cjalr>>2)&31==0
 assert by[0x9246]["jump"]==0x8e82 and by[0x8ea6]["jump"]==0x19736
 assert [by[a]["opcode"] for a in (0x19736,0x1973a,0x19740)]==["lui a5, 0x20000","lw a5, 8(a5)","sw a5, 384(gp)"]
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R32-independent-irq-static","pass":True,"records":records,"irq_instructions":68,"extra_lineage_instructions":sum(counts[2:]),"canonical_resynchronization":{"missing_start":"0x8490","overlapping_linear_entry":{"addr":"0x848e","size":4,"bytes":"00001971","opcode":by[0x848e]["opcode"]},"fresh_first_instruction":{"bytes":"1971","opcode":lle[0]["opcode"]},"remaining_lle_instructions_match_canonical":63},"lle_frame_bytes":128,"lle_slots":slots,"unwritten_frame_ranges":[[0,4],[120,128]],"lle_gp_pointer_offset":384,"lle_slot_with_gp20004000":"0x20004180","lle_call_operands":{"a0":"loaded function pointer","a1":"gp+384 slot address","link_register":"ra","link_va":"0x84d6"},"bb_pointer_slot":"0x20000004","bb_cjalr_raw_halfword":hex(cjalr),"bb_link_register_from_encoding":"ra","bb_link_va":"0x1849a","r2_esil_link_register_not_trusted":True,"pointer_seed":{"path":["0x922e","0x9246 -> 0x8e82","0x8ea6 -> 0x19736"],"load_site":"0x1973a","source":"0x20000008","store_site":"0x19740","destination":"gp+384","prior_calls_must_return":True,"source_runtime_value_observed":False},"source_tool_sha256":before,"r2_stdout_sha256":hashlib.sha256(result.stdout.encode()).hexdigest(),"guards_unchanged":True,"null_guard_present":False,"software_csr_save_present":False,"hardware_stack_irq_abi_verified":False,"original_executed":False,"emulation":False,"network":False,"hardware":False,"secret_ranges_inspected":False},indent=2))
if __name__=="__main__":main()
