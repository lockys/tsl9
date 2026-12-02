"""R41 single service initializer offline audit; opaque callbacks not followed."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
PAIRS=((0x12394,0x2000bfd0),(0x123ac,0x2000bfe8),(0x123c8,0x11844),(0x12492,0x2000bfc4),(0x124b4,0x112be))
ROM=((0x12390,0x123a8,72),(0x123aa,0x123bc,72),(0x123be,0x123d0,128),(0x123d6,0x123e0,340),(0x123e2,0x123ea,340),(0x123ec,0x123f6,340),(0x123f8,0x12402,340),(0x1241c,0x12428,360),(0x1242a,0x12436,360),(0x12438,0x12446,360),(0x12448,0x12456,360),(0x12458,0x12466,360),(0x12478,0x12488,196),(0x1248a,0x1249a,200),(0x1249c,0x124a4,80),(0x124a6,0x124ae,72),(0x124b0,0x124bc,128))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pair(image,site):
 a,b=struct.unpack_from("<II",image,site-0x8000);hi=a&0xfffff000;hi=hi-(1<<32) if hi&0x80000000 else hi;lo=b>>20;lo=lo-4096 if lo&2048 else lo
 assert a&127==0x17 and b&127==0x13 and b>>12&7==0 and a>>7&31==b>>7&31==b>>15&31
 return (site+hi+lo)&0xffffffff,a>>7&31
def main():
 guard=[BIN,CANON,R2,MANIFEST,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="a1d57d91ec8772141c70d4cb030bbf7694fa7ac01437a9e024fb4ae296cb62e4"
 image=BIN.read_bytes();allops=json.loads(CANON.read_text(encoding="utf-8-sig"));ops=[o for o in allops if 0x12388<=o["addr"]<0x124d0];by={o["addr"]:o for o in ops}
 r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c","pdj 112 @ 0x12388",str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=json.loads(r.stdout)
 assert len(ops)==len(fresh)==112 and fresh[0]["addr"]==0x12388 and fresh[-1]["addr"]+fresh[-1]["size"]==0x124d0
 assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(fresh,fresh[1:]))
 for a,b in zip(fresh,ops):
  assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type"))
  assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
 assert not any(o["type"] in ("call","jmp","cjmp") for o in ops)
 assert [o["addr"] for o in ops if o["type"]=="ucall"]==[c for _,c,_ in ROM]
 for load,call,offset in ROM:assert by[load]["opcode"]=="lw a5, %d(s0)"%offset and by[call]["opcode"]=="jalr a5"
 pairs=[]
 for site,target in PAIRS:
  value,rd=pair(image,site);assert value==target;pairs.append({"hi_site":hex(site),"lo_site":hex(site+4),"hi_offset":site-0x12388,"lo_offset":site+4-0x12388,"original_target":hex(target),"destination_register":rd})
 expected=((0x12388,"addi sp, sp, -48"),(0x123a4,"li a2, 24"),(0x123b4,"li a2, 36"),(0x123c4,"sh s3, 6(s2)"),(0x123d2,"sb a0, 0(s2)"),(0x12408,"sb a5, 8(sp)"),(0x1240e,"sb a4, 10(sp)"),(0x12412,"sw zero, 12(sp)"),(0x12414,"sb a5, 9(sp)"),(0x12418,"sb a5, 11(sp)"),(0x1246c,"sb a5, 0(s1)"),(0x12470,"sb a5, 12(s1)"),(0x12474,"sb a5, 24(s1)"),(0x1247c,"sh s3, 2(s1)"),(0x12480,"sh s3, 14(s1)"),(0x12484,"sh s3, 26(s1)"),(0x1248e,"lbu a0, 0(s2)"),(0x1249e,"lbu a0, 0(s2)"),(0x124aa,"li a2, 12"),(0x124be,"sb a0, 0(s1)"),(0x124ce,"ret"))
 for site,text in expected:assert by[site]["opcode"]==text
 assert before=={str(p):sha(p) for p in guard};raw=image[0x12388-0x8000:0x124d0-0x8000]
 print(json.dumps({"schema":"R41-independent-service-init-static","pass":True,"instructions":112,"body_bytes":328,"start":"0x12388","end_exclusive":"0x124d0","sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in fresh],"canonical_matches_fresh_r2":True,"binary_bytes_match":True,"PC_pairs":pairs,"ROM_calls":[{"load_site":hex(l),"call_site":hex(c),"pointer_table_address":hex(0x40000+n),"fresh_pointer_read":True,"prototype_or_physical_callee_verified":False} for l,c,n in ROM],"frame":{"bytes":48,"saved":{"s0":40,"ra":44,"s2":32,"s1":36,"s3":28},"stack_write_order":[{"site":"0x12408","offset":8,"width":1,"initial_value":2},{"site":"0x1240e","offset":10,"width":1,"initial_value":3},{"site":"0x12412","offset":12,"width":4,"initial_value":0},{"site":"0x12414","offset":9,"width":1,"initial_value":1},{"site":"0x12418","offset":11,"width":1,"initial_value":1}]},"RAM_layout_candidates":[{"original_address":"0x2000bfd0","first_call_length":24},{"original_address":"0x2000bfe8","first_call_length":36},{"original_address":"0x2000bfc4","first_call_length":12}],"state_writes":{"first_24_byte_region_halfword6":"0xfffe before callback registration","first_task_byte0":"returned a0 low8","36_byte_region_byte_offsets":[0,12,24],"36_byte_region_byte_value":"0x80","36_byte_region_halfword_offsets":[2,14,26],"36_byte_region_halfword_value":"0xfffe","all_three_byte_writes_precede_all_three_halfwords":True,"two_task_byte_reads":["0x1248e","0x1249e"],"secondary_pointer_rebind_before_call_site":"0x1249a","secondary_task_byte0":"returned final a0 low8","returned_a0":"raw final ROM result"},"source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"identity_chain_inspected":False,"opaque_callback_bodies_inspected":False},indent=2))
if __name__=="__main__":main()
