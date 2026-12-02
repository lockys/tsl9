"""R51 independently parse full platforms and preserve old bodies/alias identity."""
import hashlib,json,pathlib,subprocess
from elf_bridge_reference import HERE,BIN,sha,parse,body,own_relocs,target,check_bridge_reference
ROUND=HERE.parent;OLD=ROUND.parent/"fiftieth-round"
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
 guard=[HERE/"origin-evidence.json",HERE/"prior-bridge-static-evidence.json",HERE/"prior-framer-byte-evidence.json",HERE/"native-bindings.json",HERE/"elf_bridge_reference.py",pathlib.Path(__file__).resolve(),HERE/"platform-snapshot-manifest.json",READELF]
 snapshot=read(HERE/"platform-snapshot-manifest.json")
 for row in snapshot["items"]+snapshot["auxiliary"]:
  p,q=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(p)==sha(q)==row["sha256"];guard.extend((p,q))
 inputs=[]
 for mode in ("c","cpp"):
  p=ROUND/("stage-image-platform-native-"+mode+".json");op=OLD/("stage-image-platform-native-"+mode+".json");j,k=read(p),read(op);inputs.append((mode,p,j,op,k));guard.extend((p,op,pathlib.Path(j["object"]),pathlib.Path(k["object"])))
  for path,digest in j["source_sha256"].items():assert sha(pathlib.Path(path))==digest;guard.append(pathlib.Path(path))
  for row in j["components"]+k["components"]:
   q=pathlib.Path(row["object"]);assert sha(q)==row["object_sha256"] and q.stat().st_size==row["object_bytes"];guard.append(q)
 before={str(p):sha(p) for p in guard};origins=read(HERE/"origin-evidence.json");assert origins["pass"] and origins["all43_names_resolved"]
 selector=read(HERE/"prior-bridge-static-evidence.json");peer=read(HERE/"prior-framer-byte-evidence.json");bindings=read(HERE/"native-bindings.json");records=[]
 for mode,p,j,op,k in inputs:
  obj,oldobj=pathlib.Path(j["object"]),pathlib.Path(k["object"]);e,old=parse(obj),parse(oldobj);assert sha(obj)==j["object_sha256"] and sha(oldobj)==k["object_sha256"]
  assert set(e["exports"])==set(old["exports"]) and len(e["exports"])==56 and len(e["undefined"])==54 and len(e["relocs"])==615 and not e["writable"] and not any(r["type"]==51 for r in e["relocs"])
  hidden=[n for n in e["exports"] if e["symbols"][n]["visibility"]==2];assert len(hidden)==15
  assert set(e["undefined"])==set(old["undefined"])-{"__tsl9_bridge_slots_c790"} and "__tsl9_config_records" in old["undefined"] and "__tsl9_config_records" in e["undefined"]
  data_names=sorted(n for n in e["undefined"] if n.startswith("__tsl9_"));assert data_names==origins["corrected_layout_data_names"] and len(data_names)==42
  bodies,pc,edges,errors=check_bridge_reference(e,selector,peer,bindings,False);assert not errors
  previous=[s for s in old["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(previous)==244 and len({(s["section"],s["value"],s["bytes"]) for s in previous})==229;preserved=[]
  for s in previous:
   n=s["name"];t=e["symbols"][n];assert all(t[a]==s[a] for a in ("type","bind","visibility","bytes")) and body(e,n)==body(old,n);preserved.append({"symbol":n,"bytes":s["bytes"],"sha256":hashlib.sha256(body(e,n)).hexdigest()})
  current=[s for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(current)==244 and len({(s["section"],s["value"],s["bytes"]) for s in current})==229
  oldmap=reloc_map(old);newmap=reloc_map(e);renamed=[(section,off,kind,"__tsl9_config_records" if symbol=="__tsl9_bridge_slots_c790" else symbol,add) for section,off,kind,symbol,add in oldmap]
  assert sorted(renamed)==newmap and sum(row[3]=="__tsl9_bridge_slots_c790" for row in oldmap)==1
  site=next(r for r in own_relocs(e,"tsl9_runtime_unported_82c8") if r["relative_offset"]==32);assert site["type"]==23 and site["symbol"]["name"]=="__tsl9_config_records" and site["addend"]==0 and not site["symbol"]["section"]
  now={key(r):r for r in j["components"]};prior={key(r):r for r in k["components"]};assert len(now)==len(prior)==21 and set(now)==set(prior);comparison=[];changed=[]
  for n,row in prior.items():
   q=now[n];same=row["object_sha256"]==q["object_sha256"];entry={"name":n,"old_object":row["object"],"current_object":q["object"],"old_sha256":row["object_sha256"],"current_sha256":q["object_sha256"],"unchanged":same}
   if not same:
    changed.append(n);a,b=parse(pathlib.Path(row["object"])),parse(pathlib.Path(q["object"]));fn=[s for s in a["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]]
    assert len(fn)==2 and all(body(a,s["name"])==body(b,s["name"]) for s in fn) and readonly(a)==readonly(b)
    rm=[(sec,off,ty,"__tsl9_config_records" if sym=="__tsl9_bridge_slots_c790" else sym,add) for sec,off,ty,sym,add in reloc_map(a)];assert sorted(rm)==reloc_map(b)
    entry.update({"two_old_bodies_all470B_preserved":True,"only_symbol_reference_renamed":True,"original_numeric_origin":"0x2000c790","no_new_data_allocation":True})
   comparison.append(entry)
  assert changed==["target_bridge_frame"] and sum(x["unchanged"] for x in comparison)==20
  raw,mapped=table(e);oldraw,oldmapped=table(old);assert raw==oldraw and mapped==oldmapped and readonly(e)==readonly(old) and sum(len(x) for x in readonly(e).values())==353
  out=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(p),"old_receipt":str(op),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"global_definitions_including_hidden":e["exports"],"public_definition_count":41,"hidden_definitions":hidden,"undefined":e["undefined"],"layout_data_UND_names":data_names,"layout_data_UND_count":42,"relocations":615,"writable_allocated":e["writable"],"bodies":bodies,"PC_pair_proofs":pc,"direct_edge_proofs":edges,"symbol_reference_errors":errors,"all_old_named_functions_literal_bytes_preserved":preserved,"old_named_function_count":244,"old_physical_body_count":229,"current_named_function_count":244,"current_physical_body_count":229,"old_component_comparison":comparison,"all615_relocations_preserved_except_single_C790_symbol_rename":True,"reference_correction":{"site":"0x82e8","removed":"__tsl9_bridge_slots_c790","reused":"__tsl9_config_records","original_numeric_origin":"0x2000c790","existing_UND_not_allocation":True},"hidden_alias_proofs":aliases(e),"old_vector_table":{"words":82,"relocations":62,"data_and_target_map_preserved":True,"map":mapped},"allocated_nonexec_data_bytes":353,"all_old_allocated_nonexec_data_preserved_no_new_data":True,"IRQ_and_reset_MEPC_old_bodies_preserved":True,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R51-independent-symbol-reference-platform","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"initialized_data_or_original_table_payload_read":False,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"operation_on_device":False,"linked_image":False,"native_bin":False},separators=(",",":")))
if __name__=="__main__":main()

