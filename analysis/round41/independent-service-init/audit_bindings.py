"""R41 service platform proof and preservation; RTC/aliases are metadata only."""
import hashlib,json,pathlib,struct,subprocess
from elf_service import HERE,ROOT,BIN,NAME,sha,parse,body,check_service,cstr
ROUND=HERE.parent;OLD=ROUND.parent/"fortieth-round"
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
def readonly(e):return {e["names"][i]:e["data"][s[4]:s[4]+s[5]] for i,s in enumerate(e["sections"]) if s[1]==1 and s[2]&2 and not s[2]&4 and s[5]}
def visibility(e,name):
 for s in e["sections"]:
  if s[1]==2:
   st=e["sections"][s[6]]
   for pos in range(s[4],s[4]+s[5],16):
    r=struct.unpack_from("<IIIBBH",e["data"],pos)
    if cstr(e["data"],st[4]+r[0])==name:return {"bind":r[3]>>4,"visibility":r[4]&3}
 raise AssertionError(name)

def component_key(row):return pathlib.Path(row["object"]).name.split("-")[0]

def comparable_relocs(e):
 return sorted((e["names"][r["section"]],r["offset"],r["type"],r["symbol"]["name"],r["addend"]) for r in e["relocs"])

def old_components(current,previous,guard):
 now={component_key(r):r for r in current["components"]};old={component_key(r):r for r in previous["components"]};assert len(now)==12 and len(old)==11 and set(old)<set(now);records=[];changed=[]
 for name,row in old.items():
  n=now[name];a,b=pathlib.Path(row["object"]),pathlib.Path(n["object"]);guard.extend((a,b));assert sha(a)==row["object_sha256"] and sha(b)==n["object_sha256"]
  if sha(a)==sha(b):records.append({"name":name,"sha256_unchanged":True,"old_sha256":sha(a),"current_sha256":sha(b)});continue
  changed.append(name);x,y=parse(a),parse(b);functions=[s for s in x["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]]
  assert all(s["name"] in y["symbols"] and s["bytes"]==y["symbols"][s["name"]]["bytes"] and body(x,s["name"])==body(y,s["name"]) for s in functions)
  assert comparable_relocs(x)==comparable_relocs(y) and readonly(x)==readonly(y)
  records.append({"name":name,"sha256_unchanged":False,"old_sha256":sha(a),"current_sha256":sha(b),"existing_function_bodies_preserved":len(functions),"all_existing_relocations_preserved":True,"allocated_nonexec_data_preserved":True})
 assert sorted(changed)==["target_board_init","target_events"] and sum(x["sha256_unchanged"] for x in records)==9
 return records
def main():
 static=read(HERE/"static-evidence.json");bindings=read(HERE/"native-bindings.json");guard=[BIN,HERE/"static-evidence.json",HERE/"native-bindings.json",pathlib.Path(__file__).resolve(),HERE/"elf_service.py",READELF,HERE/"platform-snapshot-manifest.json"];pairs=[]
 for row in read(HERE/"platform-snapshot-manifest.json")["items"]:
  a,b=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(a)==sha(b)==row["sha256"];guard.extend((a,b))
 for mode in ("c","cpp"):
  a=ROUND/("stage-image-platform-native-"+mode+".json");b=OLD/("stage-image-platform-native-"+mode+".json");j,k=read(a),read(b);pairs.append((mode,a,j,b,k));guard += [a,b,pathlib.Path(j["object"]),pathlib.Path(k["object"])]
  for raw,digest in j["source_sha256"].items():
   p=pathlib.Path(raw);assert sha(p)==digest;guard.append(p)
 component_records={mode:old_components(j,k,guard) for mode,path,j,oldpath,k in pairs}
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc";records=[]
 for mode,path,j,oldpath,k in pairs:
  obj=pathlib.Path(j["object"]);oldobj=pathlib.Path(k["object"]);assert sha(obj)==j["object_sha256"] and sha(oldobj)==k["object_sha256"]
  e=parse(obj);old=parse(oldobj);assert len(e["exports"])==26 and len(e["undefined"])==37 and len(e["relocs"])==257 and not e["writable"] and not any(r["type"]==51 for r in e["relocs"])
  b,p,m=check_service(e,static,bindings);assert not m;bound=[]
  oldcalls={r["relative_offset"]:r for r in own_relocs(old,"tsl9_runtime_unported_8e82")};now={r["relative_offset"]:r for r in own_relocs(e,"tsl9_runtime_unported_8e82")}
  for name in (NAME,"tsl9_runtime_unported_1986a"):
   found=[(offset,r) for offset,r in oldcalls.items() if r["symbol"]["name"]==name];assert len(found)==1;offset,prior=found[0];r=now[offset];want=e["symbols"][name]
   assert prior["type"]==17 and prior["addend"]==0 and not prior["symbol"]["section"]
   assert r["type"]==17 and r["addend"]==0 and r["symbol"]["name"]==name and r["symbol"]==want and want["section"] and want["type"]==2
   bound.append({"caller":"tsl9_runtime_unported_8e82","offset":offset,"type":17,"target":name,"previously_undefined":True,"now_defined":True,"RTC_metadata_only":name!=NAME})
  aliases=[]
  for alias,target in (("tsl9_internal_rcc_apb1_18e96","tsl9_board_rcc_apb1_enable_18e96"),("tsl9_internal_rtc_wait_18fc6","tsl9_event_rtc_wait_18fc6")):
   a,t=e["symbols"][alias],e["symbols"][target];vis=visibility(e,alias)
   assert a["section"]==t["section"]!=0 and a["value"]==t["value"] and a["bytes"]==t["bytes"] and a["type"]==t["type"]==2 and vis=={"bind":1,"visibility":2}
   aliases.append({"alias":alias,"actual_existing_target":target,"same_section_value_and_size":True,"global_hidden":True,"metadata_only":True})
  for entry in bindings["targets"].values():assert not e["symbols"][entry["symbol"]]["section"]
  prior_functions=[q for q in old["symbols"].values() if q["section"] and q["type"]==2 and q["bytes"]];assert len(prior_functions)==114;preserved=[]
  for q in prior_functions:
   n=q["name"];assert n in e["symbols"] and e["symbols"][n]["bytes"]==q["bytes"]
   a,c=body(e,n),body(old,n);assert a==c;preserved.append({"symbol":n,"bytes":len(a),"sha256":hashlib.sha256(a).hexdigest()})
  oldraw,oldmap=table(old);raw,mapped=table(e);assert oldraw==raw and oldmap==mapped and readonly(old)==readonly(e)
  out=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(path),"old_receipt":str(oldpath),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"global_definitions_including_hidden":e["exports"],"undefined":e["undefined"],"relocations":len(e["relocs"]),"writable_allocated":e["writable"],"service_body":b,"five_PC_pair_proofs":p,"existing_caller_bindings":bound,"shared_aliases":aliases,"three_layouts_two_callbacks_remain_undefined":True,"old_function_count":len(preserved),"old_functions_literal_bytes_preserved":preserved,"old_component_comparison":component_records[mode],"old_vector_table":{"words":82,"relocations":62,"data_and_target_map_preserved":True,"map":mapped},"all_old_allocated_nonexec_data_preserved_no_new_data":True,"RTC_semantics_independently_reviewed":False,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R41-independent-service-platform-bindings","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"parent_artifacts_independently_parsed":True,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"identity_or_opaque_callback_body_inspected":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},indent=2))
if __name__=="__main__":main()
