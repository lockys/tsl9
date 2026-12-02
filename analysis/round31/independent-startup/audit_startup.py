"""R31 read-only full startup instruction/byte audit; no target execution."""
import hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[4]
R2=pathlib.Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
SPECS=[
 {"name":"runtime","base":0x8000,"start":0x183fe,"end":0x18492,"bin_sha":"32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc","canonical_sha":"82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8","data_load":0x1a7e0,"data_start":0x20004000,"data_end":0x20004088,"zero_end":0x2000c950,"mtvec":0x803b,"mepc":0x8fe6,"init_site":0x18474,"init":0x1849e,"handoff_site":0x18484,"next_body":0x18492},
 {"name":"boot","base":0x1000,"start":0x2bd8,"end":0x2c6c,"bin_sha":"650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb","canonical_sha":"8ac940deb2f9dfcaf32304b67bbf30923b27bb0eb084106cacd0b1ca02887a4e","data_load":0x3e90,"data_start":0x20004000,"data_end":0x20004068,"zero_end":0x200099a0,"mtvec":0x103b,"mepc":0x1a52,"init_site":0x2c4e,"init":0x2c78,"handoff_site":0x2c5e,"next_body":0x2c6c}]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def decode_many(text):
 decoder=json.JSONDecoder();out=[];text=text.strip()
 while text:
  item,n=decoder.raw_decode(text);out.append(item);text=text[n:].lstrip()
 return out
def main():
 guarded=[R2,pathlib.Path(__file__).resolve()]
 for spec in SPECS:
  guarded += [ROOT/("apk-analysis/tsl9-server-current/TSL9-"+spec["name"]+"-api-payload.bin"),ROOT/("apk-analysis/tsl9-reconstruction-analysis/"+spec["name"]+"-linear-disassembly.json")]
 before={str(p):sha(p) for p in guarded}
 records=[]
 for s in SPECS:
  binary=ROOT/("apk-analysis/tsl9-server-current/TSL9-"+s["name"]+"-api-payload.bin")
  canonical=ROOT/("apk-analysis/tsl9-reconstruction-analysis/"+s["name"]+"-linear-disassembly.json")
  assert sha(binary)==s["bin_sha"] and sha(canonical)==s["canonical_sha"]
  ops=json.loads(canonical.read_text(encoding="utf-8-sig"))
  selected=[o for o in ops if s["start"]<=o["addr"]<s["end"]]
  entry=next(o for o in ops if o["addr"]==s["base"])
  next_body=next(o for o in ops if o["addr"]==s["next_body"])
  assert selected[0]["addr"]==s["start"] and selected[-1]["addr"]+selected[-1]["size"]==s["end"]
  assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(selected,selected[1:]))
  result=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m",hex(s["base"]),"-c","pdj %d @ 0x%x;pdj 1 @ 0x%x;pdj 1 @ 0x%x"%(len(selected),s["start"],s["base"],s["next_body"]),str(binary)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
  arrays=decode_many(result.stdout);assert len(arrays)==3
  image=binary.read_bytes()
  for left,right in zip([selected,[entry],[next_body]],arrays):
   assert len(left)==len(right)
   for a,b in zip(left,right):
    assert all(a.get(key)==b.get(key) for key in ("addr","size","bytes","opcode","type"))
    assert image[a["addr"]-s["base"]:a["addr"]-s["base"]+a["size"]].hex()==a["bytes"]
  by={o["addr"]:o for o in selected}
  assert entry["jump"]==s["start"]
  assert by[s["init_site"]]["jump"]==s["init"]
  assert by[s["handoff_site"]]["jump"]==0x40000
  data_bytes=s["data_end"]-s["data_start"];zero_bytes=s["zero_end"]-s["data_end"]
  assert data_bytes%4==0 and zero_bytes%4==0
  assert s["data_load"]-s["base"]+data_bytes<=len(image)
  records.append({"image":s["name"],"start":hex(s["start"]),"end_exclusive":hex(s["end"]),"instruction_count":len(selected),"entry_instruction":{k:entry[k] for k in ("addr","size","bytes","opcode","jump")},"next_separate_body":{k:next_body[k] for k in ("addr","size","bytes","opcode")},"image_bytes":len(image),"canonical_equals_fresh_r2":True,"binary_bytes_match":True,"fresh_r2_stdout_sha256":hashlib.sha256(result.stdout.encode()).hexdigest(),"instructions":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in selected],"static_contract":{"gp":hex(0x20004000),"sp":hex(0x20010000),"data_load":hex(s["data_load"]),"data_start":hex(s["data_start"]),"data_end_exclusive":hex(s["data_end"]),"copy_words":data_bytes//4,"zero_start":hex(s["data_end"]),"zero_end_exclusive":hex(s["zero_end"]),"zero_words":zero_bytes//4,"initialized_plus_zero_bytes":s["zero_end"]-s["data_start"],"remaining_to_initial_sp":0x20010000-s["zero_end"],"csr_writes":{"0xbc0":31,"0x804":3},"mstatus_set_mask":hex(0x1888),"mtvec":hex(s["mtvec"]),"mepc":hex(s["mepc"]),"system_init":{"site":hex(s["init_site"]),"target":hex(s["init"]),"body_inspected":s["name"]=="runtime"},"handoff":{"site":hex(s["handoff_site"]),"target":hex(0x40000),"outside_this_image":not(s["base"]<=0x40000<s["base"]+len(image))}}})
 assert before=={str(p):sha(p) for p in guarded}
 runtime_binary=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
 runtime_canonical=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
 runtime_ops=json.loads(runtime_canonical.read_text(encoding="utf-8-sig"))
 system=[o for o in runtime_ops if 0x1849e<=o["addr"]<0x18588]
 assert system[0]["addr"]==0x1849e and system[-1]["addr"]+system[-1]["size"]==0x18588
 assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(system,system[1:]))
 result=subprocess.run([str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c","pdj %d @ 0x1849e"%len(system),str(runtime_binary)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
 fresh=json.loads(result.stdout);image=runtime_binary.read_bytes();assert len(system)==len(fresh)
 for a,b in zip(system,fresh):
  assert all(a.get(key)==b.get(key) for key in ("addr","size","bytes","opcode","type"))
  assert image[a["addr"]-0x8000:a["addr"]-0x8000+a["size"]].hex()==a["bytes"]
 assert before=={str(p):sha(p) for p in guarded}
 system_record={"start":"0x1849e","end_exclusive":"0x18588","instruction_count":len(system),"canonical_equals_fresh_r2":True,"binary_bytes_match":True,"fresh_r2_stdout_sha256":hashlib.sha256(result.stdout.encode()).hexdigest(),"instructions":[{k:o[k] for k in ("addr","size","bytes","opcode")} for o in system]}
 print(json.dumps({"schema":"R31-independent-startup-static","pass":True,"records":records,"reset_body_instructions":sum(r["instruction_count"] for r in records),"system_init":system_record,"total_body_instructions":sum(r["instruction_count"] for r in records)+len(system),"extra_instructions":4,"source_tool_sha256":before,"guards_unchanged":True,"secret_ranges_inspected":False,"runtime_system_init_body_inspected":True,"boot_system_init_body_inspected":False,"original_executed":False,"emulation":False,"network":False,"hardware":False,"physical_mcu_or_rom_abi_verified":False},indent=2))
if __name__=="__main__":main()
