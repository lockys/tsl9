"""R38 fresh offline GPIO six-body audit; scheduler semantics are separate."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
RANGES=(("gpio_init",0x9b2c,0x9b6c,23),("gpio_toggle_gate",0x9b14,0x9b2c,7),("gpio_spec_wrapper",0x9a02,0x9a20,12),("gpio_nibble_config",0x18cdc,0x18d9e,61),("gpio_set_gate",0x9ace,0x9ae0,6),("gpio_scheduled_reset",0x9ab0,0x9ac2,6))
CONTEXT=(("original_gp",0x183fe,0x18406,2),)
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
 assert before[str(MANIFEST)]=="af84d871ce67a65d46b74b644aa51714a7547c8b7c1e4e93a06a2bd7cc2ada74"
 image=BIN.read_bytes();ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops};regions=RANGES+CONTEXT
 cmd=";".join("pdj %d @ 0x%x"%(count,lo) for _,lo,_,count in regions)
 r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",cmd,str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=many(r.stdout);assert len(fresh)==len(regions);records=[]
 for i,((name,lo,hi,count),items) in enumerate(zip(regions,fresh)):
  expected=[o for o in ops if lo<=o["addr"]<hi];assert len(expected)==len(items)==count and items[0]["addr"]==lo and items[-1]["addr"]+items[-1]["size"]==hi
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(items,items[1:]))
  for a,b in zip(items,expected):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type"))
   assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
   if a["type"] in ("jmp","cjmp"):assert lo<=a["jump"]<hi or (a["addr"]==0x9b6a and a["jump"]==0x9ace)
  raw=image[lo-0x8000:hi-0x8000];records.append({"name":name,"role":"complete_body" if i<6 else "bounded_context","start":hex(lo),"end_exclusive":hex(hi),"instructions":count,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in items],"canonical_matches_fresh_r2":True,"binary_bytes_match":True})
 assert pc_pair(image,0x9b4c)==0x9ab0 and pc_pair(image,0x183fe)==0x20004000
 assert by[0x9b54]["jump"]==0x9102 and by[0x9b54]["size"]==4 and by[0x9a16]["jump"]==0x18cdc
 assert by[0x9b64]["jump"]==0x9a02 and by[0x9b64]["size"]==2 and by[0x9b6a]["jump"]==0x9ace and by[0x9b6a]["size"]==2
 assert struct.unpack_from("<H",image,0x9b64-0x8000)[0]&0xe003==0x2001 and struct.unpack_from("<H",image,0x9b6a-0x8000)[0]&0xe003==0xa001
 expected=((0x9b2c,"sb zero, 176(gp)"),(0x9b34,"lw a5, 0(a5)"),(0x9b3a,"lbu a5, 3(a5)"),(0x9b3e,"andi a5, a5, 16"),(0x9b46,"addi a2, a2, 904"),(0x9b60,"addi a0, a0, -2048"),(0x9b66,"lw ra, 12(sp)"),(0x9b68,"addi sp, sp, 16"),(0x9a04,"sh a1, 4(sp)"),(0x9a0e,"sh zero, 6(sp)"),(0x9a12,"sw a5, 8(sp)"),(0x9a14,"sw a2, 12(sp)"),(0x9b14,"lbu a5, 176(gp)"),(0x9b1e,"lw a4, -2036(a5)"),(0x9b22,"xori a4, a4, 2"),(0x9b26,"sw a4, -2036(a5)"),(0x9ace,"lbu a5, 176(gp)"),(0x9ada,"sw a4, -2032(a5)"),(0x9ab2,"sb a5, 176(gp)"),(0x9abc,"sw a4, -2028(a5)"))
 for site,opcode in expected:assert by[site]["opcode"]==opcode
 expect=((0x18cdc,"lw a5, 8(a1)"),(0x18ce8,"lw a4, 4(a1)"),(0x18cee,"lhu a1, 0(a1)"),(0x18cf8,"lw a4, 0(a0)"),(0x18d3a,"sw a4, 0(a0)"),(0x18d44,"lw a3, 4(a0)"),(0x18d88,"sw a3, 4(a0)"),(0x18d32,"sw a2, 20(a0)"),(0x18d90,"sw a2, 16(a0)"),(0x18d7e,"sw a7, 20(a0)"),(0x18d98,"sw a7, 16(a0)"))
 for site,opcode in expect:assert by[site]["opcode"]==opcode
 assert by[0x18d36]["jump"]==0x18d0a and by[0x18d84]["jump"]==0x18d56 and by[0x18d92]["jump"]==0x18d34 and by[0x18d9c]["jump"]==0x18d82
 selected=[o for o in ops if any(lo<=o["addr"]<hi for _,lo,hi,_ in RANGES)];assert not any("csr" in o["opcode"] for o in selected)
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R38-independent-GPIO-static","pass":True,"full_body_instructions":115,"full_body_bytes":348,"additional_gp_context_instructions":2,"additional_gp_context_bytes":8,"records":records,"callback_pair":{"hi_site":"0x9b4c","lo_site":"0x9b50","function_offsets":[32,36],"original_target":"0x9ab0","requires_actual_symbolic_callback_definition":True},"direct_flow":[{"site":"0x9b54","offset":40,"target":"0x9102","bytes":4,"rd":1},{"site":"0x9b64","offset":56,"target":"0x9a02","bytes":2,"rd":1},{"site":"0x9b6a","offset":62,"target":"0x9ace","bytes":2,"rd":0},{"site":"0x9a16","offset":20,"target":"0x18cdc","bytes":4,"rd":1}],"state":{"original_gp":"0x20004000","flag":"0x200040b0","feature_ptr_slot":"0x20004054","feature_byte":3,"feature_bit":"0x10","GPIO_port":"0x40010800","output_word":"0x4001080c","set_word":"0x40010810","reset_word":"0x40010814","word_write_mask":"0x2","scheduler_arguments":{"callback":"0x9ab0","a1":0,"a2":5000,"a3":0,"time_unit_verified":False}},"wrapper":{"frame_bytes":32,"spec_stack_offset":4,"pin_width":2,"pad_offset":2,"pad_zero_width":2,"speed_offset":4,"speed_width":4,"speed_value":3,"mode_offset":8,"mode_width":4},"GPIO":{"frame_bytes":0,"calls":0,"spec_read_order":["mode U32@8","conditional speed U32@4 when mode&0x10","pin U16@0"],"low_loop_indices":[0,7],"high_loop_indices":[8,15],"config_word_reads":"one per nonempty half; high fresh read occurs after low writes","config_word_writes":"one final word per nonempty half","selected_mode40_write":"U32 individual pin to port+20 before final config write","selected_mode72_write":"U32 individual pin to port+16 before final config write","mode_or_speed_final_nibble_clamped":False,"a0_port_unchanged":True},"CSR_in_six_body_scope":False,"source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"original_executed":False,"emulation":False,"network":False,"hardware":False,"secret_ranges_inspected":False},indent=2))
if __name__=="__main__":main()
