"""R37 bounded fresh Runtime clock/reset/interrupt-init static audit."""
import hashlib,json,pathlib,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
SDK=ROOT/"apk-analysis/tsl9-function-hardware/hardware/wch-ch32v20x.h"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
RANGES=(("board_init",0x9a20,0x9ab0,46),("word18_helper",0x18e78,0x18e96,12),("word1c_helper",0x18e96,0x18eb4,12),("word0c_helper",0x18eb4,0x18ed2,12),("word10_helper",0x18ed2,0x18ef0,12))
CALLS=((0x9a3c,0x18e96,0x02020006,1),(0x9a48,0x18e78,0x101d,1),(0x9a52,0x18ed2,0x02020006,1),(0x9a5c,0x18ed2,0x02020006,0),(0x9a66,0x18eb4,0x101d,1),(0x9a70,0x18eb4,0x101d,0))
WRITES=((0x9a78,0xe000e42d,1,0),(0x9a7e,0xe000e104,4,0x2000),(0x9a86,0xe000e424,1,0x20),(0x9a8c,0xe000e104,4,0x10),(0x9a94,0xe000e427,1,0x30),(0x9a9c,0xe000e104,4,0x80))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def many(t):
 d=json.JSONDecoder();out=[];t=t.strip()
 while t:v,n=d.raw_decode(t);out.append(v);t=t[n:].lstrip()
 return out
def main():
 guard=[BIN,CANON,SDK,R2,MANIFEST,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="77ebab4ba25d41f7610b8d3c821cd932447cc9b541eb82efe7a7bfeea62e048a"
 image=BIN.read_bytes();ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops}
 cmd=";".join("pdj %d @ 0x%x"%(count,lo) for _,lo,_,count in RANGES)
 r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",cmd,str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=many(r.stdout);assert len(fresh)==5;records=[]
 for (name,lo,hi,count),items in zip(RANGES,fresh):
  expected=[o for o in ops if lo<=o["addr"]<hi];assert len(expected)==len(items)==count and items[0]["addr"]==lo and items[-1]["addr"]+items[-1]["size"]==hi
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(items,items[1:]))
  for a,b in zip(items,expected):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type"))
   assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
   if a["type"] in ("jmp","cjmp"):assert lo<=a["jump"]<hi
  raw=image[lo-0x8000:hi-0x8000];records.append({"name":name,"start":hex(lo),"end_exclusive":hex(hi),"instructions":count,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in items],"canonical_matches_fresh_r2":True,"binary_bytes_match":True})
 for site,target,mask,enable in CALLS:assert by[site]["type"]=="call" and by[site]["jump"]==target and by[site]["size"]==4
 assert [o["addr"] for o in ops if 0x9a20<=o["addr"]<0x9ab0 and o["type"]=="call"]==[c[0] for c in CALLS]
 expected=((0x9a20,"addi sp, sp, -16"),(0x9a22,"sw s2, 0(sp)"),(0x9a24,"sw ra, 12(sp)"),(0x9a26,"sw s0, 8(sp)"),(0x9a28,"sw s1, 4(sp)"),(0x9a2a,"li s2, 136"),(0x9a2e,"csrc 0x800, s2"),(0x9a32,"lui s1, 0x2020"),(0x9a40,"lui s0, 0x1"),(0x9aa0,"csrs 0x800, s2"),(0x9aa4,"lw ra, 12(sp)"),(0x9aa6,"lw s0, 8(sp)"),(0x9aa8,"lw s1, 4(sp)"),(0x9aaa,"lw s2, 0(sp)"),(0x9aac,"addi sp, sp, 16"),(0x9aae,"ret"))
 for site,opcode in expected:assert by[site]["opcode"]==opcode
 for lo,offset in ((0x18e78,24),(0x18e96,28),(0x18eb4,12),(0x18ed2,16)):
  assert by[lo]["opcode"]=="beqz a1, 0x%x"%(lo+14) and by[lo]["jump"]==lo+14
  assert by[lo+6]["opcode"]=="lw a5, %d(a4)"%offset and by[lo+8]["opcode"]=="or a0, a0, a5" and by[lo+10]["opcode"]=="sw a0, %d(a4)"%offset and by[lo+12]["opcode"]=="ret"
  assert by[lo+18]["opcode"]=="lw a4, %d(a5)"%offset and by[lo+20]["opcode"]=="not a0, a0" and by[lo+24]["opcode"]=="and a0, a0, a4" and by[lo+26]["opcode"]=="sw a0, %d(a5)"%offset and by[lo+28]["opcode"]=="ret"
 assert [by[s]["opcode"] for s,_,_,_ in WRITES]==["sb zero, 1069(a5)","sw a4, 260(a5)","sb a4, 1060(a5)","sw a4, 260(a5)","sb a4, 1063(a5)","sw a4, 260(a5)"]
 assert not any(o["type"]=="load" for o in ops if 0x9a74<=o["addr"]<0x9aa0)
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R37-independent-clock-static","pass":True,"instructions":94,"body_bytes":264,"records":records,"calls":[{"site":hex(s),"target":hex(t),"a0_mask":hex(m),"a1":e,"width":4} for s,t,m,e in CALLS],"interrupt_writes":[{"site":hex(s),"address":hex(a),"width":w,"value":hex(v)} for s,a,w,v in WRITES],"helper_contract":{"flag_predicate":"raw a1 == 0 selects clear; every nonzero selects set","read_width":4,"write_width":4,"set_formula":"fresh word OR incoming raw32 mask","clear_formula":"fresh word AND complement incoming raw32 mask","return_a0":"the same actual written word","registers_clobbered":["a0","a4","a5"],"stack_frame":0,"calls":0,"hardware_semantics_verified":False},"init_contract":{"frame_bytes":16,"saved":{"s2":0,"s1":4,"s0":8,"ra":12},"csr":"0x800","csr_clear_site":"0x9a2e","csr_set_site":"0x9aa0","csr_mask":"0x88","previous_csr_saved":False,"return_a0":"final helper actual written word at 0x4002100c","mmio_readback_after_calls":False},"cached_sdk_candidate":{"path":str(SDK),"word18":"APB2PCENR","word1c":"APB1PCENR","word0c":"APB2PRSTR","word10":"APB1PRSTR","physical_MCU_identity_verified":False,"all_raw_mask_bits_attributed":False},"source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"original_executed":False,"emulation":False,"network":False,"hardware":False,"secret_ranges_inspected":False},indent=2))
if __name__=="__main__":main()
