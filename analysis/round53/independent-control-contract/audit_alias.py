"""Independent RFtimer same-body alias RED/GREEN; original RF bodies not read."""
import json,pathlib,subprocess,uuid
from elf_control import HERE,sha,parse,body
from verify_native import TOOLS,flags
from verify_platform import readonly,reloc_map,read
def main():
 guard=[pathlib.Path(__file__).resolve(),HERE/"elf_control.py",HERE/"verify_native.py",HERE/"verify_platform.py",HERE/"input-snapshot.json",TOOLS/"clang.exe",TOOLS/"ld.lld.exe"]
 for row in read(HERE/"input-snapshot.json")["items"]:
  p,q=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(p)==sha(q)==row["sha256"];guard.extend((p,q))
 before={str(p):sha(p) for p in guard};records=[];build=HERE/"build-alias";build.mkdir(exist_ok=True)
 for cpp in (False,True):
  mode="cpp" if cpp else"c";ref=read(HERE/"parent-receipts"/("native-alias-red-"+mode+".json"));prior=parse(pathlib.Path(ref["object"]));old=[s for s in prior["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(old)==12 and len(prior["relocs"])==45
  for red in (True,False):
   prefix="red" if red else"green";source=HERE/("alias-red-input" if red else"green-input")/"src/target_rf_timer.c";raw=build/("rf-"+prefix+"-"+mode+"-"+uuid.uuid4().hex+".o");obj=build/("rf-linked-"+prefix+"-"+mode+"-"+uuid.uuid4().hex+".o")
   subprocess.run([str(TOOLS/"clang.exe"),*flags(cpp),"-I",str(HERE/"platform-input/src"),"-c",str(source),"-o",str(raw)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
   subprocess.run([str(TOOLS/"ld.lld.exe"),"-r","--no-relax",str(raw),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
   parent=read(HERE/"parent-receipts"/("native-alias-"+prefix+"-"+mode+".json"));assert sha(obj)==parent["object_sha256"];e=parse(obj)
   assert all(body(e,s["name"])==body(prior,s["name"]) for s in old) and reloc_map(e)==reloc_map(prior) and readonly(e)==readonly(prior) and not e["writable"] and len(e["relocs"])==45
   alias="tsl9_internal_rf_cancel_1049a";present=alias in e["symbols"];assert present!=red
   if present:
    a,b=e["symbols"][alias],e["symbols"]["tsl9_rf_cancel_1049a"];assert a["section"]==b["section"]!=0 and a["value"]==b["value"] and a["bytes"]==b["bytes"]==20 and a["type"]==b["type"]==2 and a["bind"]==1 and a["visibility"]==2
   records.append({"mode":mode,"expected_missing_alias_red":red,"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"raw_component":str(raw),"raw_component_sha256":sha(raw),"parent_alias_exact_SHA_match":True,"old12_bodies_and45_relocations_literal_preserved":True,"no_new_readonly_or_writable_data":True,"alias":alias,"present":present,"same_strong_hidden20B":present,"checker_pass":not red,"missing_alias_failure_count":1 if red else 0})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R53-independent-RF-alias-artifacts","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"original_RF_body_read":False,"original_or_authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"native_bin":False},separators=(",",":")))
if __name__=="__main__":main()

