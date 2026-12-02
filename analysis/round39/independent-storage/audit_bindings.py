"""R39 Flash-body platform audit; configuration and identity semantics excluded."""
import hashlib,json,pathlib,subprocess
from elf_storage import HERE,ROOT,BIN,sha,parse,body,check_six
ROUND=HERE.parent;OLD=ROUND.parent/"thirty-eighth-round"
READELF=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\llvm-readelf.exe")
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def own_relocs(e,name):
 q=e["symbols"][name];return [dict(r,relative_offset=r["offset"]-q["value"]) for r in e["relocs"] if r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+q["bytes"]]
def target_name(e,r):
 q=r["symbol"];value=q["value"]+r["addend"];c=[x["name"] for x in e["symbols"].values() if x["type"]==2 and x["section"]==q["section"]!=0 and x["value"]==value]
 assert c
 if q["type"]==2:assert q["name"] in c;return q["name"]
 assert len(c)==1;return c[0]
def table(e):
 i=e["names"].index(".tsl9_vectors");s=e["sections"][i];assert s[5]==82*4;raw=e["data"][s[4]:s[4]+s[5]]
 rs=[r for r in e["relocs"] if r["section"]==i];assert len(rs)==62;m=[]
 for r in rs:assert r["offset"]%4==0 and r["type"]==1 and r["addend"]==0;m.append({"slot":r["offset"]//4,"target":target_name(e,r),"type":1})
 return raw,sorted(m,key=lambda q:q["slot"])
def main():
 static=read(HERE/"static-evidence.json");guard=[BIN,HERE/"static-evidence.json",pathlib.Path(__file__).resolve(),HERE/"elf_storage.py",READELF];pairs=[]
 for mode in ("c","cpp"):
  a=ROUND/("stage-image-platform-native-"+mode+".json");b=OLD/("stage-image-platform-native-"+mode+".json");j,k=read(a),read(b);pairs.append((mode,a,j,b,k));guard += [a,b,pathlib.Path(j["object"]),pathlib.Path(k["object"])]
  for raw,digest in j["source_sha256"].items():
   p=pathlib.Path(raw);assert sha(p)==digest;guard.append(p)
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc";records=[]
 layout={"__tsl9_data_load","__tsl9_data_start","__tsl9_data_end","__tsl9_bss_start","__tsl9_bss_end","__tsl9_rom_entry","__tsl9_can_rx_slots","__tsl9_timer_state","__tsl9_scheduler_slots","__tsl9_config_records"}
 for mode,path,j,oldpath,k in pairs:
  obj=pathlib.Path(j["object"]);oldobj=pathlib.Path(k["object"]);assert sha(obj)==j["object_sha256"] and sha(oldobj)==k["object_sha256"]
  e=parse(obj);old=parse(oldobj);assert len(e["exports"])==21 and len(e["undefined"])==26 and len(e["relocs"])==192 and not e["writable"]
  assert layout<=set(e["undefined"]) and all(n in layout or n.startswith("tsl9_runtime_unported_") for n in e["undefined"]) and not any(r["type"]==51 for r in e["relocs"])
  bodies,proof,mismatches=check_six(e,static);assert not mismatches;bound=[]
  oldcalls={r["relative_offset"]:r for r in own_relocs(old,"tsl9_entry_init_922e")};now={r["relative_offset"]:r for r in own_relocs(e,"tsl9_entry_init_922e")}
  for name in ("tsl9_runtime_unported_9e2c","tsl9_runtime_unported_14a54"):
   matches=[(o,r) for o,r in oldcalls.items() if r["symbol"]["name"]==name];assert len(matches)==1;offset,prior=matches[0];r=now[offset];want=e["symbols"][name]
   assert prior["type"]==17 and prior["addend"]==0 and not prior["symbol"]["section"]
   assert r["type"]==17 and r["addend"]==0 and r["symbol"]["name"]==name and r["symbol"]==want and want["section"] and want["type"]==2
   bound.append({"caller":"tsl9_entry_init_922e","offset":offset,"type":17,"stable_asm_target":name,"previously_undefined":True,"now_defined":True,"metadata_only":True})
  opaque=e["symbols"]["tsl9_runtime_unported_935c"];assert not opaque["section"]
  opaque_refs=[r for r in own_relocs(e,"tsl9_runtime_unported_9e2c") if r["symbol"]["name"]=="tsl9_runtime_unported_935c"]
  assert len(opaque_refs)==1 and opaque_refs[0]["type"]==17 and opaque_refs[0]["addend"]==0 and not opaque_refs[0]["symbol"]["section"]
  assert not e["symbols"]["__tsl9_config_records"]["section"]
  prior=[q for q in old["symbols"].values() if q["section"] and q["type"]==2 and q["bytes"]];assert len(prior)==100;preserved=[]
  for q in prior:
   name=q["name"];assert name in e["symbols"] and e["symbols"][name]["bytes"]==q["bytes"]
   a,b=body(e,name),body(old,name);assert a==b;preserved.append({"symbol":name,"bytes":len(a),"sha256":hashlib.sha256(a).hexdigest()})
  oldraw,oldmap=table(old);raw,mapped=table(e);assert oldraw==raw and oldmap==mapped
  out=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(path),"old_receipt":str(oldpath),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"exports":e["exports"],"undefined":e["undefined"],"relocations":len(e["relocs"]),"writable_allocated":e["writable"],"six_storage_bodies":bodies,"five_JAL_proofs":proof,"existing_caller_bindings":bound,"opaque_935c":{"symbol":"tsl9_runtime_unported_935c","undefined":True,"JAL_references_from_config_init":1,"inspected_body_or_downstream":False},"config_records_layout":{"symbol":"__tsl9_config_records","undefined":True,"record_semantics_independently_reviewed":False},"old_function_count":len(preserved),"old_functions_literal_bytes_preserved":preserved,"old_vector_table":{"words":82,"relocations":62,"data_and_target_map_preserved":True,"map":mapped},"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R39-independent-storage-platform-bindings","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"parent_artifacts_independently_parsed":True,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"Flash_operation":False,"identity_chain_inspected":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},indent=2))
if __name__=="__main__":main()
