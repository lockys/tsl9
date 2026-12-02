"""R34 fresh offline 8440 context restore and16D22 IRQ instruction/byte audit."""
import hashlib,json,pathlib,struct,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[4]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
SDK=ROOT/"apk-analysis/tsl9-function-hardware/hardware/wch-ch32v20x.h"
USER_MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
RANGES=(("context_restore",0x8440,0x848e,35),("dual_pending_irq",0x16d22,0x16d6e,21))
REGS=("ra","tp","t0","t1","t2","s0","s1","a0","a1","a2","a3","a4","a5","a6","a7","s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def many(text):
 decoder=json.JSONDecoder();out=[];text=text.strip()
 while text:
  value,n=decoder.raw_decode(text);out.append(value);text=text[n:].lstrip()
 return out
def main():
 guard=(BIN,CANON,R2,SDK,USER_MANIFEST,pathlib.Path(__file__).resolve());before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(USER_MANIFEST)]=="13e8b861de630d2e1f17e6107bef7638885319a1191a0aee801006b0252e905f"
 image=BIN.read_bytes();ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops}
 commands=["pdj %d @ 0x%x"%(n,start) for _,start,_,n in RANGES]
 result=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",";".join(commands),str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
 fresh=many(result.stdout);assert len(fresh)==2;records=[]
 for (name,start,end,count),items in zip(RANGES,fresh):
  canonical=[o for o in ops if start<=o["addr"]<end]
  assert len(items)==len(canonical)==count and items[0]["addr"]==start and items[-1]["addr"]+items[-1]["size"]==end
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(items,items[1:]))
  for left,right in zip(items,canonical):
   assert all(left.get(k)==right.get(k) for k in ("addr","size","bytes","opcode","type"))
   assert image[left["addr"]-0x8000:left["addr"]-0x8000+left["size"]].hex()==left["bytes"]
  raw=image[start-0x8000:end-0x8000]
  records.append({"name":name,"start":hex(start),"end_exclusive":hex(end),"instructions":count,"bytes":end-start,"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"canonical_matches_fresh_r2":True,"raw_bytes_match":True,"body":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in items]})
 restore=fresh[0];irq=fresh[1]
 assert [o["opcode"] for o in restore[:4]]==["li a1, 32","csrs 0x804, a1","lw a1, 0(sp)","csrw mepc, a1"]
 slots=[]
 for i,(reg,op) in enumerate(zip(REGS,restore[4:33]),1):
  offset=i*4;assert op["opcode"]=="lw %s, %d(sp)"%(reg,offset);slots.append({"register":reg,"offset":offset,"width":4,"load_va":hex(op["addr"])})
 assert [o["opcode"] for o in restore[-2:]]==["addi sp, sp, 128","mret"]
 csrs=struct.unpack_from("<I",image,0x8444-0x8000)[0]
 assert csrs&127==0x73 and (csrs>>12)&7==2 and (csrs>>7)&31==0 and (csrs>>15)&31==11 and csrs>>20==0x804
 assert by[0x16d32]["jump"]==0x16d46 and by[0x16d56]["jump"]==0x16d6a
 expected=["lui a5, 0x40010","lw a4, 1044(a5)","addi a5, a5, 1024","andi a4, a4, 64","beqz a4, 0x16d46","li a4, 64","sw a4, 20(a5)","lbu a5, 360(gp)","ori a5, a5, 1","sb a5, 360(gp)","lui a5, 0x40010","lw a4, 1044(a5)","addi a5, a5, 1024","andi a4, a4, 128","beqz a4, 0x16d6a","li a4, 128","sw a4, 20(a5)","lbu a5, 360(gp)","ori a5, a5, 2","sb a5, 360(gp)","mret"]
 assert [o["opcode"] for o in irq]==expected
 vectors=struct.unpack_from("<82I",image,0x38);assert vectors[5]==vectors[8]==0x8440 and vectors[39]==0x16d22
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R34-independent-context-static","pass":True,"records":records,"total_instructions":56,"restore_frame_contract":{"entry_sp_already_points_to_frame":True,"allocated_by_this_body":0,"mepc_source":{"load_va":"0x8448","offset":0,"width":4,"write_va":"0x844a"},"csr804":{"site":"0x8444","operation":"CSRRS x0,0x804,a1","set_mask":32,"replaces_whole_csr":False,"raw_word":hex(csrs)},"register_loads":slots,"final_sp_adjust":128,"unread_frame_holes":[[120,128]],"gp_not_loaded":True,"normal_call_abi_verified":False},"irq_contract":{"pending_address":"0x40010414","pending_read_sites":["0x16d26","0x16d4a"],"pending_width":4,"first_mask":64,"first_ack_site":"0x16d38","second_mask":128,"second_ack_site":"0x16d5c","ack_width":4,"second_read_is_fresh":True,"flag_slot":"gp+360","flag_address_if_original_gp":"0x20004168","flag_read_sites":["0x16d3a","0x16d5e"],"flag_write_sites":["0x16d42","0x16d66"],"flag_width":1,"flag_or_masks":[1,2],"stack_frame_or_software_save":False,"return":"mret"},"source_slot_bindings":{"0x8440":[5,8],"0x16d22":[39]},"candidate_sdk_mapping_only":{"header":str(SDK),"irq39":"EXTI9_5_IRQn","peripheral_base_candidate":"EXTI 0x40010400","physical_mcu_or_w1c_semantics_proven":False},"source_tool_sha256":before,"r2_stdout_sha256":hashlib.sha256(result.stdout.encode()).hexdigest(),"guards_unchanged":True,"original_executed":False,"emulation":False,"network":False,"hardware":False,"secret_ranges_inspected":False,"physical_irq_abi_verified":False},indent=2))
if __name__=="__main__":main()
