"""R39 six-body Flash-controller static audit; never execute target logic."""
import hashlib,json,pathlib,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
RANGES=(("flash_wrapper",0x9b6c,0x9bac,23),("status_write",0x18be4,0x18bec,3),("key_writes",0x18bec,0x18c0a,10),("control_lock",0x18c0a,0x18c18,6),("erase_page",0x18c18,0x18c46,19),("program_page",0x18c46,0x18caa,38))
CALLS=((0x9b80,0x18bec),(0x9b88,0x18be4),(0x9b8e,0x18c18),(0x9b96,0x18c46),(0x9b9a,0x18c0a))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def many(t):
 d=json.JSONDecoder();out=[];t=t.strip()
 while t:v,n=d.raw_decode(t);out.append(v);t=t[n:].lstrip()
 return out
def main():
 guard=[BIN,CANON,R2,MANIFEST,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="4df9dfa1baa6a4b34371069a85806e1d41701920600434585e8c65cfbc8743b0"
 image=BIN.read_bytes();ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops}
 cmd=";".join("pdj %d @ 0x%x"%(n,lo) for _,lo,_,n in RANGES)
 r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",cmd,str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=many(r.stdout);assert len(fresh)==6;records=[]
 for (name,lo,hi,n),items in zip(RANGES,fresh):
  expected=[o for o in ops if lo<=o["addr"]<hi];assert len(items)==len(expected)==n and items[0]["addr"]==lo and items[-1]["addr"]+items[-1]["size"]==hi
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(items,items[1:]))
  for a,b in zip(items,expected):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type"))
   assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
   if a["type"] in ("jmp","cjmp"):assert lo<=a["jump"]<hi
  raw=image[lo-0x8000:hi-0x8000];records.append({"name":name,"start":hex(lo),"end_exclusive":hex(hi),"instructions":n,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in items],"canonical_matches_fresh_r2":True,"binary_bytes_match":True})
 for s,t in CALLS:assert by[s]["type"]=="call" and by[s]["jump"]==t and by[s]["size"]==4
 assert [o["addr"] for o in ops if 0x9b6c<=o["addr"]<0x9bac and o["type"]=="call"]==[s for s,_ in CALLS]
 expected=((0x9b6c,"addi sp, sp, -32"),(0x9b74,"mv s1, a0"),(0x9b76,"sw a1, 12(sp)"),(0x9b78,"li s0, 136"),(0x9b7c,"csrc 0x800, s0"),(0x9b84,"li a0, 49"),(0x9b92,"lw a1, 12(sp)"),(0x9b9e,"csrs 0x800, s0"),(0x18be8,"sw a0, 12(a5)"),(0x18c0e,"lw a5, 16(a4)"),(0x18c14,"sw a5, 16(a4)"),(0x18c22,"andi a0, a0, -256"),(0x18c2a,"sw a0, 20(a5)"),(0x18c4e,"andi a0, a0, -256"),(0x18c62,"andi a5, a5, 2"),(0x18c6a,"li a2, 256"),(0x18c6e,"add a3, a1, a5"),(0x18c72,"lw a6, 0(a3)"),(0x18c76,"add a3, a0, a5"),(0x18c7a,"sw a6, 0(a3)"),(0x18c7e,"lw a3, 12(a4)"),(0x18c80,"andi a3, a3, 2"),(0x18c84,"addi a5, a5, 4"),(0x18c8c,"lui a3, 0x200"),(0x18c9e,"lw a4, 16(a5)"),(0x18ca0,"lui a3, 0xffff0"),(0x18ca2,"addi a3, a3, -1"))
 for s,text in expected:assert by[s]["opcode"]==text
 polls=((0x18c34,0x18c38,1),(0x18c56,0x18c5a,1),(0x18c60,0x18c64,2),(0x18c7e,0x18c82,2),(0x18c98,0x18c9c,1))
 for load,branch,mask in polls:assert by[branch]["jump"]==load and by[load]["type"]=="load"
 assert by[0x18c86]["jump"]==0x18c6e and by[0x18c3c]["opcode"]=="lui a3, 0xfffe0" and by[0x18c3e]["opcode"]=="addi a3, a3, -1"
 assert ((0xfffe0<<12)-1)&0xffffffff==0xfffdffff and ((0xffff0<<12)-1)&0xffffffff==0xfffeffff
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R39-independent-storage-static","pass":True,"instructions":99,"body_bytes":262,"records":records,"direct_calls":[{"site":hex(s),"target":hex(t),"offset":s-0x9b6c,"width":4} for s,t in CALLS],"wrapper":{"frame_bytes":32,"saved":{"ra":28,"s0":24,"s1":20,"source_a1":12},"CSR":"0x800","mask":"0x88","clear_site":"0x9b7c","set_site":"0x9b9e","prior_CSR_saved":False,"status_argument":"0x31","program_gets_original_destination_again":True,"source_pointer_reloaded_after_erase":True,"returned_a0":"incoming destination AND 0xffffff00"},"controller":{"base":"0x40022000","key_registers":["0x40022004","0x40022024"],"status":"0x4002200c","control":"0x40022010","address":"0x40022014","all_controller_access_widths":4,"erase_set_mask":"0x20000","erase_start_mask":"0x40","erase_clear_mask":"0xfffdffff","program_mode_mask":"0x10000","program_commit_mask":"0x200000","program_clear_mask":"0xfffeffff","lock_or_mask":"0x8000","hardware_semantics_verified":False},"status_polls":[{"load_site":hex(l),"branch_site":hex(b),"mask":hex(m),"fresh_read_each_retry":True,"timeout":False} for l,b,m in polls],"program":{"bytes":256,"word_count":64,"source_read_width":4,"destination_write_width":4,"offsets":[0,252],"offset_increment":4,"offset_seed":"a5 == 0 from completed status&2 poll","per_word_status_uses":"a3, leaving a5 offset intact","source_reads_live":True,"destination_aligned_down_256":True,"source_alignment_checked":False,"source_or_destination_range_checked":False,"forward_alias_effects_preserved":True,"arithmetic":"RV32 additions modulo 2^32","destination_actual_word_addresses_wrap":False,"source_address_additions_can_wrap":True,"error_result_or_timeout":False},"source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"secret_ranges_inspected":False,"identity_chain_inspected":False},indent=2))
if __name__=="__main__":main()
