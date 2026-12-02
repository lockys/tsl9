"""R40 integrated BLE-init/const13 proof and prior R39 preservation only."""
import hashlib,json,pathlib,struct,subprocess
from elf_ble_init import HERE,ROOT,BIN,sha,parse,body,check_two
ROUND=HERE.parent;OLD=ROUND.parent/"thirty-ninth-round"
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
def readonly(e):
 return {e["names"][i]:e["data"][s[4]:s[4]+s[5]] for i,s in enumerate(e["sections"]) if s[1]==1 and s[2]&2 and not s[2]&4 and s[5]}
def main():
 static=read(HERE/"static-evidence.json");guard=[BIN,HERE/"static-evidence.json",pathlib.Path(__file__).resolve(),HERE/"elf_ble_init.py",READELF];pairs=[]
 for mode in ("c","cpp"):
  a=ROUND/("stage-image-platform-native-"+mode+".json");b=OLD/("stage-image-platform-native-"+mode+".json");j,k=read(a),read(b);pairs.append((mode,a,j,b,k));guard += [a,b,pathlib.Path(j["object"]),pathlib.Path(k["object"])]
  for raw,digest in j["source_sha256"].items():
   p=pathlib.Path(raw);assert sha(p)==digest;guard.append(p)
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc";records=[]
 layout={"__tsl9_data_load","__tsl9_data_start","__tsl9_data_end","__tsl9_bss_start","__tsl9_bss_end","__tsl9_rom_entry","__tsl9_can_rx_slots","__tsl9_timer_state","__tsl9_scheduler_slots","__tsl9_config_records","__tsl9_ble_state","__tsl9_ble_service_callbacks"}
 for mode,path,j,oldpath,k in pairs:
  obj=pathlib.Path(j["object"]);oldobj=pathlib.Path(k["object"]);assert sha(obj)==j["object_sha256"] and sha(oldobj)==k["object_sha256"]
  e=parse(obj);old=parse(oldobj);assert len(e["exports"])==22 and len(e["undefined"])==33 and len(e["relocs"])==218 and not e["writable"]
  assert layout<=set(e["undefined"]) and all(n in layout or n.startswith("tsl9_runtime_unported_") for n in e["undefined"]) and not any(r["type"]==51 for r in e["relocs"])
  bodies,proof,mismatches=check_two(e,static);assert not mismatches
  oldcalls={r["relative_offset"]:r for r in own_relocs(old,"tsl9_entry_init_922e")};now={r["relative_offset"]:r for r in own_relocs(e,"tsl9_entry_init_922e")};name="tsl9_runtime_unported_8e82"
  matches=[(o,r) for o,r in oldcalls.items() if r["symbol"]["name"]==name];assert len(matches)==1;offset,prior=matches[0];r=now[offset];want=e["symbols"][name]
  assert prior["type"]==45 and prior["addend"]==0 and not prior["symbol"]["section"]
  assert r["type"]==45 and r["addend"]==0 and r["symbol"]["name"]==name and r["symbol"]==want and want["section"] and want["type"]==2 and want["bytes"]==356
  assert struct.unpack_from("<H",body(e,"tsl9_entry_init_922e"),offset)[0]&0xe003==0x2001
  adv=e["symbols"]["tsl9_ble_advertising_19a84"];assert adv["type"]==1 and adv["bytes"]==13 and adv["section"]
  sec=e["sections"][adv["section"]];assert sec[1]==1 and sec[2]&2 and not sec[2]&1
  data=e["data"][sec[4]+adv["value"]:sec[4]+adv["value"]+13];assert data.hex()==static["readonly_data"]["hex"]
  assert not any(r["section"]==adv["section"] and adv["value"]<=r["offset"]<adv["value"]+13 for r in e["relocs"])
  before_ro,after_ro=readonly(old),readonly(e)
  assert all(name in after_ro and after_ro[name]==raw for name,raw in before_ro.items())
  added=set(after_ro)-set(before_ro);assert added=={e["names"][adv["section"]]} and len(after_ro[e["names"][adv["section"]]])==13
  for opaque in ("tsl9_runtime_unported_19736","tsl9_runtime_unported_1986a","tsl9_runtime_unported_12388","tsl9_runtime_unported_173bc","tsl9_runtime_unported_87c4","tsl9_runtime_unported_85e2","__tsl9_ble_state","__tsl9_ble_service_callbacks"):
   assert not e["symbols"][opaque]["section"]
  prior_functions=[q for q in old["symbols"].values() if q["section"] and q["type"]==2 and q["bytes"]];assert len(prior_functions)==110;preserved=[]
  for q in prior_functions:
   n=q["name"];assert n in e["symbols"] and e["symbols"][n]["bytes"]==q["bytes"]
   a,b=body(e,n),body(old,n);assert a==b;preserved.append({"symbol":n,"bytes":len(a),"sha256":hashlib.sha256(a).hexdigest()})
  oldraw,oldmap=table(old);raw,mapped=table(e);assert oldraw==raw and oldmap==mapped
  out=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(path),"old_receipt":str(oldpath),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"exports":e["exports"],"undefined":e["undefined"],"relocations":len(e["relocs"]),"writable_allocated":e["writable"],"two_BLE_bodies":bodies,"six_flow_seven_pair_proofs":proof,"existing_caller_binding":{"caller":"tsl9_entry_init_922e","offset":offset,"type":45,"bytes":2,"rd":1,"stable_target":"tsl9_runtime_unported_8e82","previously_undefined":True,"now_defined":True},"readonly13":{"symbol":"tsl9_ble_advertising_19a84","type":"STT_OBJECT","bytes":13,"sha256":hashlib.sha256(data).hexdigest(),"readonly":True,"no_relocations":True,"only_new_allocated_nonexec_data_bytes":13,"opaque_service_table_not_copied":True},"opaque_callbacks_and_layout_remain_undefined":True,"old_function_count":len(preserved),"old_functions_literal_bytes_preserved":preserved,"old_vector_table":{"words":82,"relocations":62,"data_and_target_map_preserved":True,"map":mapped},"scheduler_semantics_independently_reviewed":False,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R40-independent-BLE-init-platform-bindings","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"parent_artifacts_independently_parsed":True,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"identity_or_opaque_callback_body_inspected":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},indent=2))
if __name__=="__main__":main()
