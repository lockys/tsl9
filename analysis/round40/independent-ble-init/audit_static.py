"""R40 bounded BLE-init/wrapper audit; opaque identity callbacks not followed."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
GP_EVIDENCE=ROOT/"apk-analysis/tsl9-function-hardware/thirty-eighth-round/independent-gpio/static-evidence.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
RANGES=(("BLE_init",0x8e82,0x8fe6,117),("parameter773",0x85c0,0x85e2,12))
PAIRS=((0x8e9c,0x2000b18c),(0x8ed0,0x87c4),(0x8ef6,0x19a84),(0x8f5a,0x87c4),(0x8f6c,0x87c4),(0x8f94,0x19a94),(0x8fca,0x85e2))
CALLS=((0x8ea6,0x19736,4),(0x8eaa,0x1986a,4),(0x8eae,0x9058,2),(0x8eee,0x85c0,4),(0x8fb4,0x12388,4),(0x8fb8,0x173bc,4))
ROM=((0x8e8a,0x8ea4,72),(0x8eb0,0x8ebc,416),(0x8ebe,0x8ec4,428),(0x8ec6,0x8eca,448),(0x8ecc,0x8ed8,128),(0x8ef2,0x8f04,372),(0x8f06,0x8f12,372),(0x8f14,0x8f22,372),(0x8f24,0x8f2e,340),(0x8f30,0x8f3a,340),(0x8f40,0x8f4e,360),(0x8f50,0x8f54,196),(0x8f56,0x8f62,128),(0x8f68,0x8f78,128),(0x8f7e,0x8f8e,312),(0x8f90,0x8fa4,304),(0x8fa6,0x8fb2,80),(0x8fbc,0x8fc4,72),(0x8fc6,0x8fd2,128),(0x85ca,0x85da,372))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def many(t):
 d=json.JSONDecoder();out=[];t=t.strip()
 while t:v,n=d.raw_decode(t);out.append(v);t=t[n:].lstrip()
 return out
def pair(image,site):
 a,b=struct.unpack_from("<II",image,site-0x8000);hi=a&0xfffff000;hi=hi-(1<<32) if hi&0x80000000 else hi;lo=b>>20;lo=lo-4096 if lo&2048 else lo
 assert a&127==0x17 and b&127==0x13 and b>>12&7==0 and a>>7&31==b>>7&31==b>>15&31
 return (site+hi+lo)&0xffffffff,a>>7&31
def main():
 guard=[BIN,CANON,GP_EVIDENCE,R2,MANIFEST,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="94c790cde3b0653856f0c9fa39c810b5b2a240cae1502bbf07979ed716bffda2"
 gp=json.loads(GP_EVIDENCE.read_text());assert gp["pass"] and gp["state"]["original_gp"]=="0x20004000" and gp["source_tool_sha256"][str(BIN)]==before[str(BIN)]
 image=BIN.read_bytes();ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops}
 cmds=["pdj %d @ 0x%x"%(n,lo) for _,lo,_,n in RANGES]+["pxj 13 @ 0x19a84"]
 r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",";".join(cmds),str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=many(r.stdout);assert len(fresh)==3;records=[]
 for (name,lo,hi,n),items in zip(RANGES,fresh[:2]):
  expected=[o for o in ops if lo<=o["addr"]<hi];assert len(items)==len(expected)==n and items[0]["addr"]==lo and items[-1]["addr"]+items[-1]["size"]==hi
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(items,items[1:]))
  for a,b in zip(items,expected):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type"))
   assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
  raw=image[lo-0x8000:hi-0x8000];records.append({"name":name,"start":hex(lo),"end_exclusive":hex(hi),"instructions":n,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in items],"canonical_matches_fresh_r2":True,"binary_bytes_match":True})
 data=image[0x19a84-0x8000:0x19a91-0x8000];assert bytes(fresh[2])==data and data.hex()=="0201060302f0ff050954534c39"
 pairs=[]
 for site,target in PAIRS:
  value,rd=pair(image,site);assert value==target;pairs.append({"hi_site":hex(site),"lo_site":hex(site+4),"hi_offset":site-0x8e82,"lo_offset":site+4-0x8e82,"original_target":hex(target),"destination_register":rd})
 for site,target,width in CALLS:assert by[site]["type"]=="call" and by[site]["jump"]==target and by[site]["size"]==width
 assert struct.unpack_from("<H",image,0x8eae-0x8000)[0]&0xe003==0x2001
 assert [o["addr"] for o in ops if 0x8e82<=o["addr"]<0x8fe6 and o["type"]=="call"]==[s for s,_,_ in CALLS]
 assert sorted(o["addr"] for o in ops if any(lo<=o["addr"]<hi for _,lo,hi,_ in RANGES) and o["type"]=="ucall")==sorted(c for _,c,_ in ROM)
 for load,call,offset in ROM:assert by[load]["type"]=="load" and by[call]["opcode"]=="jalr a5" and ("%d("%offset) in by[load]["opcode"]
 expected=((0x8e82,"addi sp, sp, -48"),(0x8e90,"addi a2, a2, -1972"),(0x8eb4,"addi s2, gp, 165"),(0x8eb8,"addi s1, gp, 156"),(0x8edc,"sb a0, 0(s2)"),(0x8ee0,"sh a5, 12(sp)"),(0x8eea,"sh a5, 14(sp)"),(0x8f3c,"sb zero, 14(sp)"),(0x8f64,"sb a0, 0(s1)"),(0x8f74,"sh s3, 2(s1)"),(0x8f7a,"sb a0, 4(s1)"),(0x8f84,"addi a1, gp, 136"),(0x8f8a,"sh s3, 6(s1)"),(0x8fa0,"mv a0, gp"),(0x8fa8,"lbu a0, 0(s2)"),(0x8fae,"addi s1, gp, 152"),(0x8fbe,"mv a0, s1"),(0x8fc0,"li a2, 3"),(0x8fc2,"li a1, 0"),(0x8fd4,"sb a0, 0(s1)"),(0x85c0,"addi sp, sp, -32"),(0x85c2,"sb a0, 15(sp)"),(0x85ce,"sw ra, 28(sp)"),(0x85d0,"addi a2, sp, 15"),(0x85d4,"li a1, 1"),(0x85d6,"li a0, 773"))
 for site,text in expected:assert by[site]["opcode"]==text
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R40-independent-BLE-init-static","pass":True,"instructions":129,"body_bytes":390,"records":records,"original_gp":"0x20004000","reused_gp_evidence":str(GP_EVIDENCE),"PC_pairs":pairs,"direct_calls":[{"site":hex(s),"target":hex(t),"bytes":w,"offset":s-0x8e82} for s,t,w in CALLS],"ROM_calls":[{"load_site":hex(l),"call_site":hex(c),"pointer_table_address":hex(0x40000+o),"fresh_pointer_read":True,"argument_prototype_or_physical_callee_verified":False} for l,c,o in ROM],"readonly_data":{"start":"0x19a84","end_exclusive":"0x19a91","bytes":13,"hex":data.hex(),"sha256":hashlib.sha256(data).hexdigest(),"fresh_r2_bytes_match":True},"state":{"original_address":"0x2000b18c","initial_call_a1":0,"initial_call_a2":2124,"required_layout_symbol":"__tsl9_ble_state","physical_zero_effects_verified":False},"opaque_service_callbacks":{"original_address":"0x19a94","required_layout_symbol":"__tsl9_ble_service_callbacks","bytes_read":0,"extent_or_ABI_inferred":False,"call_operands":{"a0":"gp","a1":4,"a2":16,"a3":"opaque table pointer"}},"stack":{"main_frame_bytes":48,"u16_at12_initial":6,"u16_at14_initial":1000,"later_zero_write_at14_width":1,"u8_at15_not_cleared_by_that_write":True,"wrapper_frame_bytes":32,"wrapper_payload_byte_offset":15,"wrapper_payload_width":1,"wrapper_payload_low8_incoming_a0":True,"returned_a0":"raw final ROM-call result"},"source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"identity_chain_inspected":False,"opaque_callback_bodies_inspected":False},indent=2))
if __name__=="__main__":main()
