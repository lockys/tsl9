"""R42 RF platform proof and preservation; peer routines are metadata only."""
import hashlib,json,pathlib,subprocess
from elf_rf import HERE,BIN,sha,parse,body,own_relocs,defined_target,check_rf
ROUND=HERE.parent;OLD=ROUND.parent/"forty-first-round"
READELF=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\llvm-readelf.exe")
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def readonly(e):return {e["names"][i]:e["data"][s[4]:s[4]+s[5]] for i,s in enumerate(e["sections"]) if s[1]==1 and s[2]&2 and not s[2]&4 and s[5]}
def target_name(e,r):
 q=r["symbol"];value=q["value"]+r["addend"];c=[x["name"] for x in e["symbols"].values() if x["type"]==2 and x["section"]==q["section"]!=0 and x["value"]==value];assert c
 if q["type"]==2:assert q["name"] in c;return q["name"]
 assert len(c)==1;return c[0]
def table(e):
 i=e["names"].index(".tsl9_vectors");s=e["sections"][i];assert s[5]==328;raw=e["data"][s[4]:s[4]+s[5]];rs=[r for r in e["relocs"] if r["section"]==i];assert len(rs)==62
 result=[]
 for r in rs:assert r["offset"]%4==0 and r["type"]==1 and r["addend"]==0;result.append({"slot":r["offset"]//4,"target":target_name(e,r)})
 return raw,sorted(result,key=lambda x:x["slot"])
def component_key(r):return pathlib.Path(r["object"]).name.split("-")[0]
def main():
 guard=[BIN,HERE/"static-evidence.json",HERE/"elf_rf.py",pathlib.Path(__file__).resolve(),HERE/"platform-snapshot-manifest.json",READELF];pairs=[]
 for row in read(HERE/"platform-snapshot-manifest.json")["items"]:
  a,b=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(a)==sha(b)==row["sha256"];guard.extend((a,b))
 for mode in ("c","cpp"):
  p=ROUND/("stage-image-platform-native-"+mode+".json");oldp=OLD/("stage-image-platform-native-"+mode+".json");j,k=read(p),read(oldp);pairs.append((mode,p,j,oldp,k));guard.extend((p,oldp,pathlib.Path(j["object"]),pathlib.Path(k["object"])))
  for raw,d in j["source_sha256"].items():assert sha(pathlib.Path(raw))==d;guard.append(pathlib.Path(raw))
  now={component_key(x):x for x in j["components"]};prior={component_key(x):x for x in k["components"]};assert len(now)==13 and len(prior)==12 and set(prior)<set(now)
  for name,row in prior.items():
   a,b=pathlib.Path(row["object"]),pathlib.Path(now[name]["object"]);assert sha(a)==row["object_sha256"]==sha(b)==now[name]["object_sha256"];guard.extend((a,b))
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc";static=read(HERE/"static-evidence.json");records=[]
 for mode,p,j,oldp,k in pairs:
  obj,oldobj=pathlib.Path(j["object"]),pathlib.Path(k["object"]);assert sha(obj)==j["object_sha256"] and sha(oldobj)==k["object_sha256"]
  e,old=parse(obj),parse(oldobj);assert len(e["exports"])==28 and len(e["undefined"])==37 and len(e["relocs"])==309 and not e["writable"] and not any(r["type"]==51 for r in e["relocs"])
  hidden=[x for x in e["exports"] if e["symbols"][x]["visibility"]==2];assert len(hidden)==2
  results,pc,edges,mismatches=check_rf(e,static);assert not mismatches and e["undefined"].count("__tsl9_rf_state")==1
  previous=[s for s in old["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];groups={(s["section"],s["value"],s["bytes"]) for s in previous};assert len(previous)==131 and len(groups)==129;preserved=[]
  for s in previous:
   n=s["name"];assert n in e["symbols"] and e["symbols"][n]["bytes"]==s["bytes"] and body(e,n)==body(old,n)
   preserved.append({"symbol":n,"bytes":s["bytes"],"sha256":hashlib.sha256(body(e,n)).hexdigest()})
  oldcalls=[r for r in old["relocs"] if r["symbol"]["name"]=="tsl9_runtime_unported_173bc"];assert len(oldcalls)==1;bindings=[]
  for r in oldcalls:
   assert r["type"]==17 and r["addend"]==0 and not r["symbol"]["section"]
   callers=[s for s in previous if s["section"]==r["section"] and s["value"]<=r["offset"]<s["value"]+s["bytes"]];assert len(callers)==1
   caller=callers[0];off=r["offset"]-caller["value"];current=[s for s in own_relocs(e,caller["name"]) if s["relative_offset"]==off];assert len(current)==1 and current[0]["type"]==17;defined_target(e,current[0],"tsl9_runtime_unported_173bc")
   bindings.append({"caller":caller["name"],"offset":off,"type":17,"target":"tsl9_runtime_unported_173bc","previously_undefined":True,"now_defined":True})
  raw,mapped=table(e);oldraw,oldmapped=table(old);assert raw==oldraw and mapped==oldmapped and readonly(e)==readonly(old)
  readonly_bytes=sum(len(x) for x in readonly(e).values());assert readonly_bytes==353;alias_proofs=[]
  for alias,target in (("tsl9_internal_rcc_apb1_18e96","tsl9_board_rcc_apb1_enable_18e96"),("tsl9_internal_rtc_wait_18fc6","tsl9_event_rtc_wait_18fc6")):
   a,b=e["symbols"][alias],e["symbols"][target];assert a["section"]==b["section"]!=0 and a["value"]==b["value"] and a["bytes"]==b["bytes"] and a["type"]==b["type"]==2 and a["bind"]==1 and a["visibility"]==2
   alias_proofs.append({"alias":alias,"actual_existing_target":target,"same_section_value_size":True,"global_hidden":True,"metadata_only":True})
  old_components=[{"name":component_key(r),"old_sha256":r["object_sha256"],"current_sha256":next(q["object_sha256"] for q in j["components"] if component_key(q)==component_key(r)),"unchanged":True} for r in k["components"]]
  out=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(p),"old_receipt":str(oldp),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"global_definitions_including_hidden":e["exports"],"hidden_definitions":hidden,"public_definition_count":26,"undefined":e["undefined"],"relocations":len(e["relocs"]),"writable_allocated":e["writable"],"bodies":results,"PC_pair_proofs":pc,"direct_edge_proofs":edges,"existing_caller_bindings":bindings,"RF_state_remains_undefined_no_allocation":True,"old_named_function_count":131,"old_physical_body_count":129,"old_named_functions_literal_bytes_preserved":preserved,"old_component_comparison":old_components,"old_vector_table":{"words":82,"relocations":62,"data_and_target_map_preserved":True,"map":mapped},"all_old_allocated_nonexec_data_preserved_no_new_data":True,"completion_retry_producer_semantics_independently_reviewed":False,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest()})
  records[-1].update({"existing_hidden_alias_proofs":alias_proofs,"allocated_nonexec_data_bytes":readonly_bytes,"readonly_components":{"clock":12,"vectors":328,"advertising":13}})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R42-independent-rf-init-platform-bindings","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"parent_artifacts_independently_parsed":True,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"identity_or_excluded_callback_body_inspected":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},indent=2))
if __name__=="__main__":main()
