"""R44 seven transmit-front bodies: fresh read-only r2/raw/canonical proof."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
SCOPES=(("clear",0x8202,0x8214,6),("gate",0x8214,0x823e,15),("mutate",0xc544,0xc612,75),("copy",0xc612,0xc634,13),("zero",0xc634,0xc646,6),("dispatch",0x12864,0x128ba,30),("controller",0x189f8,0x18acc,72))
EDGES=((0xc5ec,0x12864,4,0),(0xc632,0xc544,2,0),(0x1286e,0x8214,4,1),(0x128a6,0x189f8,4,1),(0x128b4,0x168f0,4,1))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def signed(n,bits):return n-(1<<bits) if n>>(bits-1)&1 else n
def edge(image,site,size):
 if size==4:
  w=struct.unpack_from("<I",image,site-0x8000)[0];assert w&127==0x6f;v=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12);return (site+signed(v,21))&0xffffffff,w>>7&31,17
 w=struct.unpack_from("<H",image,site-0x8000)[0];assert w&3==1 and w>>13==5;v=(((w>>12)&1)<<11)|(((w>>11)&1)<<4)|(((w>>9)&3)<<8)|(((w>>8)&1)<<10)|(((w>>7)&1)<<6)|(((w>>6)&1)<<7)|(((w>>3)&7)<<1)|(((w>>2)&1)<<5);return (site+signed(v,12))&0xffffffff,0,45
def main():
 baseline=ROUND/"source-baseline.json";guard=[BIN,CANON,R2,MANIFEST,baseline,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc" and before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(MANIFEST)]=="a72e130adfb3f618e3c879e801ba6affbfb2e4cd1335a60e0ef95ae5520dcb49" and before[str(baseline)]=="869f87980d37d6e4e453a6aa42b81f27aaa80b1f4be655c8e4e84fb050d23de0"
 base=json.loads(baseline.read_text(encoding="utf-8-sig"));root=pathlib.Path(base["root"]).resolve();assert len(base["files"])==249
 for row in base["files"]:
  p=(root/row["file"]).resolve();assert p.is_relative_to(root) and p.stat().st_size==row["bytes"] and sha(p)==row["sha256"],row["file"]
 image=BIN.read_bytes();canonical=json.loads(CANON.read_text(encoding="utf-8-sig"));records=[];by={};stdout_sha=[]
 for name,start,end,count in SCOPES:
  old=[o for o in canonical if start<=o["addr"]<end];r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",f"pdj {count} @ {start}",str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=json.loads(r.stdout)
  assert len(old)==len(fresh)==count and fresh[0]["addr"]==start and fresh[-1]["addr"]+fresh[-1]["size"]==end and all(a["addr"]+a["size"]==b["addr"] for a,b in zip(fresh,fresh[1:]))
  for a,b in zip(fresh,old):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type")) and image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"];by[a["addr"]]=a
  raw=image[start-0x8000:end-0x8000];records.append({"name":name,"start":hex(start),"end_exclusive":hex(end),"instructions":count,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode","type")} for o in fresh]});stdout_sha.append(hashlib.sha256(r.stdout.encode()).hexdigest())
 assert len(by)==217 and sum(x["bytes"] for x in records)==616;edges=[]
 for site,dest,size,rd in EDGES:
  actual,actualrd,kind=edge(image,site,size);assert actual==dest and actualrd==rd;edges.append({"site":hex(site),"target":hex(dest),"bytes":size,"rd":rd,"type":kind,"tail":rd==0,"callee_semantics_in_independent_scope":dest!=0x168f0})
 owner={o["addr"]:r["name"] for r in records for o in r["body"]}
 assert {o["addr"] for o in by.values() if o["type"] in ("call","jmp") and (o.get("jump") not in owner or owner[o["addr"]]!=owner[o["jump"]])}=={s for s,_,_,_ in EDGES}
 a,b=struct.unpack_from("<II",image,0xc628-0x8000);assert a&127==0x17 and b&127==0x13 and a>>7&31==b>>7&31==b>>15&31==10;value=(0xc628+signed(a&0xfffff000,32)+signed(b>>20,12))&0xffffffff;assert value==0x2000c28c
 pairs=[{"hi_site":"0xc628","lo_site":"0xc62c","original_target":"0x2000c28c","destination_register":10,"reloc_types":[23,24],"consumer_kind":"ADDI","new_undefined_layout_required":True}]
 calls=[]
 for load,call,dst,offset,opcode in ((0xc616,0xc624,"a5",76,"jalr a5"),(0xc638,0xc644,"t1",72,"jr t1"),(0x12890,0x1289a,"a5",76,"jalr a5")):
  assert by[load]["opcode"]==f"lw {dst}, {offset}(a5)" and by[call]["opcode"]==opcode;calls.append({"load_site":hex(load),"call_site":hex(call),"pointer_table_address":hex(0x40000+offset),"fresh_pointer_read":True,"tail":dst=="t1","physical_callee_verified":False})
 assert {o["addr"] for o in by.values() if o["type"] in ("ucall","rjmp")}=={0xc624,0xc644,0x1289a}
 required=((0x820e,"sb zero, 1(a5)"),(0x8218,"lw a5, 0(a5)"),(0x821a,"lbu a4, 4(a5)"),(0xc548,"lw a5, 0(a4)"),(0xc550,"lw a5, 0(a4)"),(0xc55c,"lw a5, 0(a4)"),(0xc598,"lbu a5, 7(a0)"),(0xc5aa,"andi a5, a5, 255"),(0xc5c0,"lbu a3, 7(a0)"),(0xc5ce,"sb a5, 7(a0)"),(0xc5d2,"lbu a5, 2(a0)"),(0xc5e8,"sb a5, 8(a0)"),(0xc61e,"li a2, 7"),(0xc620,"addi a0, gp, 220"),(0xc63c,"li a2, 7"),(0xc640,"addi a0, gp, 220"),(0x12874,"lbu a5, 11(s0)"),(0x1287a,"lhu a5, 0(s0)"),(0x1287e,"lbu a2, 2(s0)"),(0x12882,"sh zero, 20(sp)"),(0x12886,"sw a5, 12(sp)"),(0x12888,"sb a2, 22(sp)"),(0x12896,"addi a0, sp, 23"),(0x128a2,"addi a0, a0, 1024"),(0x18a26,"sw a4, 384(a5)"),(0x18a4a,"sb a4, 10(a1)"),(0x18a54,"sw a2, 388(a5)"),(0x18a58,"lw a2, 388(a5)"),(0x18aaa,"sw a4, 384(a5)"))
 for site,text in required:assert by[site]["opcode"]==text
 word_reads=[o["addr"] for o in by.values() if 0xc544<=o["addr"]<0xc612 and o["opcode"] in ("lw a5, 4(a4)","lw a3, 4(a4)")];assert word_reads==[0xc562,0xc580,0xc588,0xc594,0xc5d8,0xc5f0,0xc5fe]
 for site,off in ((0x18a62,12),(0x18a66,11),(0x18a6e,13),(0x18a76,14),(0x18a82,16),(0x18a86,15),(0x18a8e,17),(0x18a96,18)):assert by[site]["opcode"] in (f"lbu a2, {off}(a1)",f"lbu a4, {off}(a1)")
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R44-independent-transmit-front-static","pass":True,"instructions":217,"body_bytes":616,"bodies":records,"canonical_matches_fresh_r2":True,"binary_bytes_match":True,"PC_pairs":pairs,"direct_edges":edges,"ROM_calls":calls,"initial_product_baseline":{"files":249,"all_sizes_hashes_verified_at_static_time":True,"root":str(root),"source_baseline_sha256":sha(baseline)},"scratch":{"gp_offset":220,"copy_and_zero_length":7,"actual_second_word_read_span_gp":[224,227],"second_word_consumed_bits":[0,14],"second_word_fresh_reads":[hex(s) for s in word_reads],"8th_scratch_byte_initialized_by_7B_calls":False},"output_record":{"original_address":"0x2000c28c","can_slots_base":"0x2000c034","difference_bytes":600,"nominal32x12_bytes":384,"alias_to_slots_or_new_allocation_proven":False},"dispatch_descriptor":{"frame_bytes":48,"descriptor_offset":12,"saved":{"s0":40,"ra":44},"copy_source":"record+3","copy_destination":"sp+23","copy_length":"raw LBU record+2, no visible clamp","explicit_field_store_order":[{"site":"0x12882","offset":8,"width":2,"value":0},{"site":"0x12886","offset":0,"width":4,"source":"zero-extended record halfword0"},{"site":"0x12888","offset":10,"width":1,"source":"record byte2"}],"controller_payload_read_offsets":[12,11,13,14,16,15,17,18],"controller_payload_bytes_read":8,"descriptor_length_mask":15,"length_clamp8_observed":False},"controller":{"MMIO_base_from_dispatch":"0x40006400","status_offset":8,"fresh_selection_bits":[26,27,28],"selected_indices":[0,1,2],"fallback_scalar":4,"bank_stride":16,"register_offsets":[384,388,392,396],"descriptor_length_byte_mutated":True,"transmit_completion_verified":False},"source_tool_sha256":before,"guards_unchanged":True,"r2_stdout_sha256":stdout_sha,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"CAN_SPI_operation":False,"identity_chain_inspected":False,"excluded_callback_bodies_inspected":False,"peer_SPI_semantics_independently_reviewed":False},indent=2))
if __name__=="__main__":main()
