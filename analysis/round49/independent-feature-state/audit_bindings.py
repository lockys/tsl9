"""R49 independently parse full platforms and preserve old bodies/alias identity."""
import hashlib,json,pathlib,subprocess
from elf_feature_state import HERE,BIN,sha,parse,body,own_relocs,target,check_feature_state
ROUND=HERE.parent;OLD=ROUND.parent/"forty-eighth-round"
READELF=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\llvm-readelf.exe")
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def readonly(e):return {e["names"][i]:e["data"][s[4]:s[4]+s[5]] for i,s in enumerate(e["sections"]) if s[1]==1 and s[2]&2 and not s[2]&4 and s[5]}
def reloc_map(e):return sorted((e["names"][r["section"]],r["offset"],r["type"],r["symbol"]["name"],r["addend"]) for r in e["relocs"])
def key(r):return pathlib.Path(r["object"]).name.split("-")[0]
def target_name(e,r):
 q=r["symbol"];v=q["value"]+r["addend"];c=[x["name"] for x in e["symbols"].values() if x["type"]==2 and x["section"]==q["section"]!=0 and x["value"]==v];assert c
 if q["type"]==2:assert q["name"] in c;return q["name"]
 assert len(c)==1;return c[0]
def table(e):
 i=e["names"].index(".tsl9_vectors");s=e["sections"][i];assert s[5]==328;raw=e["data"][s[4]:s[4]+s[5]];rs=[r for r in e["relocs"] if r["section"]==i];assert len(rs)==62;rows=[]
 for r in rs:assert r["offset"]%4==0 and r["type"]==1 and r["addend"]==0;rows.append({"slot":r["offset"]//4,"target":target_name(e,r)})
 return raw,sorted(rows,key=lambda x:x["slot"])
def aliases(e):
 result=[]
 for a,t,size in (("tsl9_internal_rcc_apb1_18e96","tsl9_board_rcc_apb1_enable_18e96",30),("tsl9_internal_rtc_wait_18fc6","tsl9_event_rtc_wait_18fc6",16),("tsl9_internal_scheduler_register_9102","tsl9_sgpio_register_9102",300),("tsl9_internal_periph_clock_81b0","tsl9_periph_clock_81b0",26),("tsl9_internal_can_enqueue_129d8","tsl9_periph_can_enqueue_129d8",92),("tsl9_internal_gpio_setup_9a02","tsl9_sgpio_pin_init_9a02",30),("tsl9_internal_memset_8518","tsl9_tx_memset_8518",168),("tsl9_internal_timer_stop_93cc","tsl9_periph_timer_stop_93cc",34),("tsl9_internal_gate_8214","tsl9_tx_gate_8214",42),("tsl9_internal_scheduler_cancel_908e","tsl9_scheduler_cancel_908e",116),("tsl9_internal_spi_write_16652","tsl9_spi_write_16652",96),("tsl9_internal_spi_wait_16750","tsl9_spi_wait_16750",84),("tsl9_internal_spi_write_reg_167a4","tsl9_spi_write_reg_167a4",76),("tsl9_internal_storage_page_9b6c","tsl9_storage_page_9b6c",64),("tsl9_internal_tx_clear_c634","tsl9_tx_clear_c634",18)):
  x,y=e["symbols"][a],e["symbols"][t];assert x["section"]==y["section"]!=0 and x["value"]==y["value"] and x["bytes"]==y["bytes"]==size and x["type"]==y["type"]==2 and x["bind"]==1 and x["visibility"]==2
  result.append({"alias":a,"target":t,"bytes":size,"strong_GLOBAL_HIDDEN":True,"same_section_value_size_body":True})
 return result
def main():
 guard=[BIN,HERE/"static-evidence.json",HERE/"native-bindings.json",HERE/"elf_feature_state.py",pathlib.Path(__file__).resolve(),HERE/"platform-snapshot-manifest.json",READELF];pairs=[]
 for row in read(HERE/"platform-snapshot-manifest.json")["items"]:
  a,b=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(a)==sha(b)==row["sha256"];guard.extend((a,b))
 for mode in ("c","cpp"):
  p=ROUND/("stage-image-platform-native-"+mode+".json");oldp=OLD/("stage-image-platform-native-"+mode+".json");j,k=read(p),read(oldp);pairs.append((mode,p,j,oldp,k));guard.extend((p,oldp,pathlib.Path(j["object"]),pathlib.Path(k["object"])))
  for raw,d in j["source_sha256"].items():assert sha(pathlib.Path(raw))==d;guard.append(pathlib.Path(raw))
  for row in j["components"]+k["components"]:
   q=pathlib.Path(row["object"]);assert sha(q)==row["object_sha256"] and q.stat().st_size==row["object_bytes"];guard.append(q)
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc";static=read(HERE/"static-evidence.json");bindings=read(HERE/"native-bindings.json");records=[]
 for mode,p,j,oldp,k in pairs:
  obj,oldobj=pathlib.Path(j["object"]),pathlib.Path(k["object"]);e,old=parse(obj),parse(oldobj);assert sha(obj)==j["object_sha256"] and sha(oldobj)==k["object_sha256"]
  assert len(e["exports"])==55 and len(e["undefined"])==55 and len(e["relocs"])==610 and not e["writable"] and not any(r["type"]==51 for r in e["relocs"]);hidden=[n for n in e["exports"] if e["symbols"][n]["visibility"]==2];assert len(hidden)==15
  bodies,pc,edges,mismatches=check_feature_state(e,static,bindings);assert not mismatches and all(r["target_defined"] for r in edges) and set(e["undefined"])==(set(old["undefined"])-set(bindings["unit_exports"]))|set(bindings["data_symbols"].values())|{"tsl9_runtime_unported_aeec"}
  previous=[s for s in old["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(previous)==214 and len({(s["section"],s["value"],s["bytes"]) for s in previous})==200;preserved=[]
  for s in previous:
   n=s["name"];assert n in e["symbols"] and e["symbols"][n]["bytes"]==s["bytes"] and body(e,n)==body(old,n);preserved.append({"symbol":n,"bytes":s["bytes"],"sha256":hashlib.sha256(body(e,n)).hexdigest()})
  current=[s for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(current)==242 and len({(s["section"],s["value"],s["bytes"]) for s in current})==227;alias_proofs=aliases(e)
  oldcalls=[r for r in old["relocs"] if r["symbol"]["name"] in bindings["unit_exports"]];assert {r["symbol"]["name"] for r in oldcalls}==set(bindings["unit_exports"]);callers=[]
  for r in oldcalls:
   assert r["type"] in (17,45) and r["addend"]==0 and not r["symbol"]["section"];cs=[s for s in previous if s["section"]==r["section"] and s["value"]<=r["offset"]<s["value"]+s["bytes"]];assert len(cs)==1;s=cs[0];off=r["offset"]-s["value"];now=next(x for x in own_relocs(e,s["name"]) if x["relative_offset"]==off);assert now["type"]==r["type"] and target(e,now,r["symbol"]["name"]);callers.append({"caller":s["name"],"offset":off,"type":r["type"],"target":r["symbol"]["name"],"now_defined":True})
  now={key(r):r for r in j["components"]};prior={key(r):r for r in k["components"]};assert len(now)==20 and len(prior)==19 and set(prior)<set(now);components=[];changed=[]
  for n,row in prior.items():
   q=now[n];same=row["object_sha256"]==q["object_sha256"];entry={"name":n,"old_object":row["object"],"current_object":q["object"],"old_sha256":row["object_sha256"],"current_sha256":q["object_sha256"],"unchanged":same}
   if not same:
    changed.append(n);a,b=parse(pathlib.Path(row["object"])),parse(pathlib.Path(q["object"]));fn=[s for s in a["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert all(body(a,s["name"])==body(b,s["name"]) for s in fn) and reloc_map(a)==reloc_map(b) and readonly(a)==readonly(b);entry.update({"old_named_functions_preserved":len(fn),"all_old_relocations_and_data_preserved":True})
   components.append(entry)
  assert changed==["target_can_transmit"] and sum(x["unchanged"] for x in components)==18
  raw,mapped=table(e);oldraw,oldmap=table(old);assert raw==oldraw and mapped==oldmap and readonly(e)==readonly(old) and sum(len(x) for x in readonly(e).values())==353
  out=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(p),"old_receipt":str(oldp),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"global_definitions_including_hidden":e["exports"],"hidden_definitions":hidden,"public_definition_count":40,"undefined":e["undefined"],"relocations":len(e["relocs"]),"writable_allocated":e["writable"],"bodies":bodies,"PC_pair_proofs":pc,"direct_edge_proofs":edges,"existing_caller_bindings":callers,"fourteen_new_data_and_one_callback_dependencies_explicit_UND":True,"state_BFB4_negative4_reuses_existing_symbol":True,"protected_constant_referenced_not_read_or_materialized":True,"old_named_function_count":214,"old_physical_body_count":200,"current_named_function_count":242,"current_physical_body_count":227,"old_named_functions_literal_bytes_preserved":preserved,"old_component_comparison":components,"hidden_alias_proofs":alias_proofs,"old_vector_table":{"words":82,"relocations":62,"data_and_target_map_preserved":True,"map":mapped},"allocated_nonexec_data_bytes":353,"all_old_allocated_nonexec_data_preserved_no_new_data":True,"peer_orchestrator_GP_registration_semantics_independently_reviewed":False,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R49-independent-feature-state-platform-bindings","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"operation_on_device":False,"identity_or_excluded_callback_body_inspected":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},separators=(',',':')))
if __name__=="__main__":main()


