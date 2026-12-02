"""R33 offline vector bytes/classification and fresh primitive decoding, no target run."""
import collections,hashlib,json,pathlib,re,struct,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[4]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
SDK=ROOT/"apk-analysis/tsl9-function-hardware/hardware/wch-ch32v20x.h"
PROVENANCE=ROOT/"apk-analysis/tsl9-function-hardware/hardware/official-source-manifest.json"
USER_MANIFEST=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def many(text):
 decoder=json.JSONDecoder();out=[];text=text.strip()
 while text:
  item,n=decoder.raw_decode(text);out.append(item);text=text[n:].lstrip()
 return out
def main():
 guard=(BIN,CANON,R2,SDK,PROVENANCE,USER_MANIFEST,pathlib.Path(__file__).resolve());before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 assert before[str(SDK)]=="f7afdff0cca29cea10ea104915a5a21675e49c980f07af789daf37ea80fd142b"
 image=BIN.read_bytes();vector_bytes=image[0x38:0x180];words=struct.unpack("<82I",vector_bytes)
 counts=collections.Counter(words);distinct=set(words)-{0}
 assert len(words)==82 and counts[0]==20 and sum(v!=0 for v in words)==62 and len(distinct)==61
 ops=json.loads(CANON.read_text(encoding="utf-8-sig"));by={o["addr"]:o for o in ops}
 unported={0x8440,0x977c,0x12a34,0x16d22,0x19928};irq={0x8490:"lle",0x18492:"bb"}
 primitives=sorted(va for va in distinct if va!=0x8000 and va not in unported and va not in irq)
 assert len(primitives)==53
 sdk=SDK.read_text(encoding="utf-8-sig");enum=sdk.split("typedef enum IRQn",1)[1].split("} IRQn_Type",1)[0]
 base=enum.split("#ifdef CH32V20x_D6",1)[0];d8w=enum.split("#elif defined(CH32V20x_D8W)",1)[1].split("#endif",1)[0]
 candidate={int(value):name for name,value in re.findall(r"(\w+_IRQn)\s*=\s*(\d+)",base+d8w)}
 assert candidate[63]=="BB_IRQn" and candidate[64]=="LLE_IRQn"
 provenance=next(x for x in json.loads(PROVENANCE.read_text(encoding="utf-8-sig")) if x.get("filename")=="wch-ch32v20x.h")
 assert provenance["sha256"]==sha(SDK)
 commands=["p8 328 @ 0x8038"]+["pdj 1 @ 0x%x"%va for va in primitives]+["pdj 1 @ 0x8000","pdj 13 @ 0x8004","pdj 4 @ 0x18464","pdj 1 @ 0x8180"]
 result=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",";".join(commands),str(BIN)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
 table_hex,remainder=result.stdout.strip().split("\n",1);assert bytes.fromhex(table_hex.strip())==vector_bytes
 arrays=many(remainder);assert len(arrays)==len(primitives)+4
 primitive_rows=[];loop_targets=set();return_targets=set()
 for va,items in zip(primitives,arrays):
  assert len(items)==1;op=items[0];assert op["addr"]==va
  assert all(op.get(key)==by[va].get(key) for key in ("addr","size","bytes","opcode","type"))
  raw=image[va-0x8000:va-0x8000+op["size"]];assert raw.hex()==op["bytes"]
  if op["opcode"]=="mret":assert va==0x1848c and raw==bytes.fromhex("73002030");kind="mret";return_targets.add(va)
  else:assert op["opcode"]=="j 0x%x"%va and op.get("jump")==va and raw==bytes.fromhex("01a0");kind="self_loop";loop_targets.add(va)
  primitive_rows.append({"target":hex(va),"bytes":len(raw),"raw_hex":raw.hex(),"opcode":op["opcode"],"kind":kind,"binary_matches":True,"canonical_matches":True})
 assert len(loop_targets)==52 and len(return_targets)==1
 extra=[]
 for name,items in zip(("image_entry","entry_prefix","mtvec_setup","code_boundary"),arrays[len(primitives):]):
  for op in items:
   va=op["addr"];assert all(op.get(key)==by[va].get(key) for key in ("addr","size","bytes","opcode","type"));assert image[va-0x8000:va-0x8000+op["size"]].hex()==op["bytes"]
  extra.append({"name":name,"instructions":[{key:op[key] for key in ("addr","size","bytes","opcode")} for op in items]})
 assert arrays[-4][0]["jump"]==0x183fe and arrays[-4][0]["size"]==4
 assert [o["opcode"] for o in arrays[-3]]==["nop"]*12+["ebreak"]
 assert [o["opcode"] for o in arrays[-2]]==["auipc t0, 0xffff0","addi t0, t0, -1068","ori t0, t0, 3","csrw mtvec, t0"]
 assert arrays[-1][0]["addr"]==0x8180 and arrays[-1][0]["opcode"]=="addi sp, sp, -16"
 slots=[]
 for i,va in enumerate(words):
  if not va:kind="zero"
  elif va==0x8000:kind="image_entry"
  elif va in loop_targets:kind="self_loop"
  elif va in return_targets:kind="mret"
  elif va in irq:kind=irq[va]
  else:assert va in unported;kind="unported"
  slots.append({"index":i,"slot_va":hex(0x8038+4*i),"target":hex(va),"kind":kind,"candidate_sdk_name":candidate.get(i)})
 assert counts[0x8440]==2 and all(counts[v]==1 for v in distinct if v!=0x8440)
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R33-independent-vectors-static","pass":True,"start":"0x8038","end_exclusive":"0x8180","words":82,"vector_bytes":328,"vector_sha256":hashlib.sha256(vector_bytes).hexdigest(),"raw_table_matches_fresh_r2":True,"zero_words":20,"nonzero_words":62,"distinct_nonzero_targets":61,"slots":slots,"primitive_bodies":primitive_rows,"self_loop_distinct":52,"mret_distinct":1,"unported_distinct":[hex(v) for v in sorted(unported)],"unported_8440_reused_slots":[5,8],"extra_evidence":extra,"extra_instruction_count":19,"candidate_irq_enum":{"source":str(SDK),"cached_provenance":provenance,"branch":"CH32V20x_D8W","mapping_is_candidate_only":True},"source_tool_sha256":before,"r2_stdout_sha256":hashlib.sha256(result.stdout.encode()).hexdigest(),"guards_unchanged":True,"physical_mcu_verified":False,"physical_pfic_or_table_extent_verified":False,"zero_slot_role_verified":False,"original_executed":False,"emulation":False,"network":False,"hardware":False,"secret_ranges_inspected":False},indent=2))
if __name__=="__main__":main()
