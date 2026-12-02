"""R35 complete CAN IRQ/decode/producer fixed-image offline static audit."""
import hashlib,json,pathlib,struct,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[4]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
SDK=ROOT/"apk-analysis/tsl9-function-hardware/hardware"
USER_MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
RANGES=(("can_irq",0x12a34,0x12a68,17),("can_decode",0x18acc,0x18b70,53),("slot_producer",0x129d8,0x12a34,32))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def many(text):
 d=json.JSONDecoder();out=[];text=text.strip()
 while text:
  v,n=d.raw_decode(text);out.append(v);text=text[n:].lstrip()
 return out
def main():
 guard=[BIN,CANON,R2,USER_MANIFEST,pathlib.Path(__file__).resolve()]+[SDK/n for n in ("wch-ch32v20x.h","wch-ch32v20x_can.h","wch-ch32v20x_can.c","official-source-manifest.json")]
 before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(USER_MANIFEST)]=="fd08acfb43aef10579aec4e047698409b41bd20f15c466f4394ba3dbb05c72df"
 image=BIN.read_bytes();ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops}
 commands=["pdj %d @ 0x%x"%(count,start) for _,start,_,count in RANGES]
 r=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",";".join(commands),str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True);fresh=many(r.stdout);assert len(fresh)==3;records=[]
 for (name,start,end,count),items in zip(RANGES,fresh):
  expected=[o for o in ops if start<=o["addr"]<end]
  assert len(items)==len(expected)==count and items[0]["addr"]==start and items[-1]["addr"]+items[-1]["size"]==end
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(items,items[1:]))
  for a,b in zip(items,expected):
   assert all(a.get(k)==b.get(k) for k in ("addr","size","bytes","opcode","type"))
   assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
   if a["type"] in ("jmp","cjmp"):assert start<=a["jump"]<end
  raw=image[start-0x8000:end-0x8000];records.append({"name":name,"start":hex(start),"end_exclusive":hex(end),"instructions":count,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"raw_hex":raw.hex(),"canonical_matches_fresh_r2":True,"binary_bytes_match":True,"body":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in items]})
 assert by[0x12a40]["jump"]==0x12a64 and by[0x12a48]["jump"]==0x18acc and by[0x12a5a]["jump"]==0x129d8
 assert [by[a]["opcode"] for a in (0x12a42,0x12a44,0x12a46,0x12a4c,0x12a50,0x12a54,0x12a58,0x12a5e)]==["addi sp, sp, -32","addi a2, sp, 12","li a1, 0","lbu a2, 22(sp)","lhu a0, 12(sp)","addi a1, sp, 23","li a3, 0","addi sp, sp, 32"]
 assert by[0x18adc]["jump"]==0x18b5c and by[0x18b64]["jump"]==0x18ae6 and by[0x18b50]["jump"]==0x18b66
 assert [by[a]["opcode"] for a in (0x18ade,0x18ae2,0x18ae4,0x18b5c,0x18b60,0x18b62)]==["lw a4, 432(a5)","srli a4, a4, 0x15","sw a4, 0(a2)","lw a4, 432(a5)","srli a4, a4, 0x3","sw a4, 4(a2)"]
 hiword=struct.unpack_from("<I",image,0x129e2-0x8000)[0];loword=struct.unpack_from("<I",image,0x129e6-0x8000)[0]
 hi=hiword&0xfffff000;hi=hi-(1<<32) if hi&(1<<31) else hi;lo=loword>>20;lo=lo-4096 if lo&2048 else lo
 assert hiword&127==0x17 and (hiword>>7)&31==17 and loword&127==0x13 and (loword>>7)&31==17 and (loword>>15)&31==17
 slots_base=(0x129e2+hi+lo)&0xffffffff;assert slots_base==0x2000c034
 assert [by[a]["opcode"] for a in (0x129ea,0x129ec,0x129f8,0x12a06,0x12a0a,0x12a12,0x12a16,0x12a18,0x12a1c,0x12a1e)]==["li t3, 12","li t1, 32","lhu a6, 0(s0)","sh a0, 0(s0)","sb a2, 2(s0)","lw a5, 76(a5)","mv s1, a3","add a0, a7, a4","jalr a5","sb s1, 11(s0)"]
 cjalr=struct.unpack_from("<H",image,0x12a1c-0x8000)[0];assert cjalr==0x9782
 assert struct.unpack_from("<I",image,0x38+36*4)[0]==0x12a34
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R35-independent-can-static","pass":True,"records":records,"total_instructions":102,"total_body_bytes":308,"irq":{"base":"0x40006400","pending_address":"0x4000640c","pending_mask":3,"message_stack_offset":12,"message_bytes":20,"frame_bytes":32,"producer_id_read":{"site":"0x12a50","width":2,"stack_offset":12},"producer_length_read":{"site":"0x12a4c","width":1,"stack_offset":22},"producer_source_stack_offset":23,"producer_metadata":0,"hardware_save_abi_verified":False},"decode":{"all_mmio_reads_width":4,"fifo_stride":16,"relative_registers":{"identifier":432,"length_filter":436,"data_low":440,"data_high":444},"message_layout":{"standard_id":{"offset":0,"width":4,"shift":21,"only_standard_path":True},"extended_id":{"offset":4,"width":4,"shift":3,"only_extended_path":True},"ide":{"offset":8,"mask":4},"rtr":{"offset":9,"mask":2},"dlc":{"offset":10,"mask":15},"data":{"offset":11,"bytes":8,"always_written_regardless_dlc":True},"filter_index":{"offset":19,"width":1,"shift":8}},"independent_data_word_reads":8,"fifos_release_offsets":[12,16],"release_read_modify_or_mask":32,"opposite_id_field_initialized":False},"producer":{"original_slots_base":hex(slots_base),"original_auipc_site":"0x129e2","auipc_immediate":hex(hi&0xffffffff),"addi_immediate":lo,"slot_count":32,"slot_stride":12,"slot_range_end_exclusive":hex(slots_base+32*12),"free_tag_width":2,"free_tag_value":0,"id_store_width":2,"length_store_offset":2,"length_store_width":1,"payload_offset":3,"metadata_offset":11,"metadata_width":1,"rom_pointer_table_address":"0x4004c","rom_pointer_load_site":"0x12a12","rom_call_site":"0x12a1c","rom_arguments":{"a0":"selected slot+3","a1":"incoming payload source","a2":"incoming raw32 length","a3":"incoming metadata"},"physical_rom_function_or_abi_verified":False,"recommended_layout_symbol":"__tsl9_can_rx_slots","required_pcrel_relocations":{"hi20_offset":10,"lo12_i_offset":14,"hi20_target":"__tsl9_can_rx_slots","lo12_anchor":"same AUIPC site"},"dummy_ram_allocation":False},"constraints":{"extended_path_does_not_write_standard_id_read_by_irq":True,"dlc_clamped_to_8":False,"id_zero_is_stored_as_free_tag_zero":True,"callback_return_or_coherence_preconditions_verified":False},"source_tool_sha256":before,"r2_stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"guards_unchanged":True,"original_executed":False,"emulation":False,"network":False,"hardware":False,"secret_ranges_inspected":False},indent=2))
if __name__=="__main__":main()
