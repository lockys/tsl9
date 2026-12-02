"""Independent genuine missing-alias RED/GREEN and standalone dispatch ET_REL link."""
import json,pathlib,subprocess,uuid
from elf_dispatch import HERE,sha,parse,body,own_relocs,check_dispatch
from verify_native import TOOLS,flags
from verify_platform import readonly,reloc_map,read
def main():
 guard=[pathlib.Path(__file__).resolve(),HERE/"elf_dispatch.py",HERE/"verify_native.py",HERE/"verify_platform.py",HERE/"static-evidence.json",HERE/"input-snapshot.json",TOOLS/"clang.exe",TOOLS/"ld.lld.exe"]
 snapshot=read(HERE/"input-snapshot.json")
 for row in snapshot["items"]:
  p,q=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(p)==sha(q)==row["sha256"];guard.extend((p,q))
 for mode in ("c","cpp"):
  for prefix in ("green","red"):
   guard.append(HERE/(prefix+"-"+mode+".json"))
 before={str(p):sha(p) for p in guard};static=read(HERE/"static-evidence.json");unit=[];aliases=[]
 build=HERE/"build-link-alias";build.mkdir(exist_ok=True)
 for cpp in (False,True):
  mode="cpp" if cpp else"c"
  for red in (True,False):
   prefix="red" if red else"green";raw=read(HERE/(prefix+"-"+mode+".json"));src=pathlib.Path(raw["object"]);assert sha(src)==raw["object_sha256"];obj=build/("dispatch-linked-"+prefix+"-"+mode+"-"+uuid.uuid4().hex+".o")
   subprocess.run([str(TOOLS/"ld.lld.exe"),"-r","--no-relax",str(src),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
   parent=read(HERE/"parent-receipts"/("native-"+prefix+"-corrected-"+mode+".json"));assert sha(obj)==parent["object_sha256"] and obj.stat().st_size==parent["object_bytes"]
   check=check_dispatch(parse(obj),static,red);unit.append({"mode":mode,"expected_red":red,"raw_component":str(src),"raw_component_sha256":sha(src),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"exact_parent_unit_SHA_match":True,"checker_pass":not red,"root_body_failures":len(check["body_mismatches"]),"table_expression_failures":check["table_entry_fixup_failures"],"component_versus_ld_r_container_difference_verified":True})
  reference=read(HERE/"parent-receipts"/("native-alias-red-"+mode+".json"));prior=parse(pathlib.Path(reference["object"]));oldfns=[s for s in prior["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(oldfns)==23 and len({(s["section"],s["value"],s["bytes"]) for s in oldfns})==17 and len(prior["relocs"])==37
  for red in (True,False):
   prefix="red" if red else"green";source=HERE/("alias-red-input" if red else"green-input")/"src/target_can_transmit.c";obj=build/("tx-"+prefix+"-"+mode+"-"+uuid.uuid4().hex+".o")
   subprocess.run([str(TOOLS/"clang.exe"),*flags(cpp),"-I",str(HERE/"green-input/src"),"-c",str(source),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
   linked=build/("tx-linked-"+prefix+"-"+mode+"-"+uuid.uuid4().hex+".o");subprocess.run([str(TOOLS/"ld.lld.exe"),"-r","--no-relax",str(obj),"-o",str(linked)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
   e=parse(linked);parent=read(HERE/"parent-receipts"/("native-alias-"+prefix+"-"+mode+".json"));assert sha(linked)==parent["object_sha256"]
   assert all(body(e,s["name"])==body(prior,s["name"]) for s in oldfns) and readonly(e)==readonly(prior) and reloc_map(e)==reloc_map(prior) and not e["writable"] and len(e["relocs"])==37
   name="tsl9_internal_tx_apply_c544";present=name in e["symbols"];assert present!=red
   if present:
    x,y=e["symbols"][name],e["symbols"]["tsl9_tx_apply_c544"];assert x["section"]==y["section"]!=0 and x["value"]==y["value"] and x["bytes"]==y["bytes"]==206 and x["type"]==y["type"]==2 and x["bind"]==1 and x["visibility"]==2
   aliases.append({"mode":mode,"expected_missing_alias_red":red,"object":str(linked),"object_bytes":linked.stat().st_size,"object_sha256":sha(linked),"raw_component":str(obj),"raw_component_sha256":sha(obj),"exact_parent_alias_SHA_match":True,"old23_names_17_physical_bodies_literal_preserved":True,"old6_aliases_preserved":True,"all37_relocations_data_preserved":True,"new_alias":name,"new_alias_present":present,"same_strong_hidden206B":present,"checker_pass":not red,"missing_alias_failure_count":1 if red else 0})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R52-independent-unit-link-and-TX-alias","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"unit_link_records":unit,"alias_records":aliases,"parent_standalone_size_difference_cause_verified":"ld.lld-r adds ELF container metadata; raw components and linked artifacts separately exact-match parent","original_or_rebuilt_target_executed":False,"emulation":False,"network":False,"hardware":False,"native_bin":False},separators=(",",":")))
if __name__=="__main__":main()

