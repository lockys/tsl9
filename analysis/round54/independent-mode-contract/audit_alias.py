"""Four genuine missing-alias RED/GREEN groups; no old original code reads."""
import json,pathlib,subprocess,uuid
from elf_mode import HERE,sha,parse,body
from verify_native import TOOLS,flags
from verify_platform import readonly,reloc_map,read,NEW_ALIASES
GROUPS={"target_feature_init":(27,27,59,NEW_ALIASES[:3]),"target_can_filters":(5,5,9,NEW_ALIASES[3:6]),"target_scheduler_gpio":(9,7,10,NEW_ALIASES[6:7]),"target_dispatch_control":(8,8,24,NEW_ALIASES[7:8])}
def main():
 guard=[pathlib.Path(__file__).resolve(),HERE/"elf_mode.py",HERE/"verify_native.py",HERE/"verify_platform.py",HERE/"input-snapshot.json",TOOLS/"clang.exe",TOOLS/"ld.lld.exe"]
 for row in read(HERE/"input-snapshot.json")["items"]:
  p,q=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(p)==sha(q)==row["sha256"];guard.extend((p,q))
 before={str(p):sha(p) for p in guard};records=[];build=HERE/"build-alias";build.mkdir(exist_ok=True)
 for group,(names,physical,relocs,wants) in GROUPS.items():
  for cpp in (False,True):
   mode="cpp" if cpp else"c";ref=read(HERE/"parent-receipts"/("alias-red-"+group+"-"+mode+".json"));prior=parse(pathlib.Path(ref["object"]));old=[s for s in prior["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]]
   assert len(old)==names and len({(s["section"],s["value"],s["bytes"]) for s in old})==physical and len(prior["relocs"])==relocs
   for red in (True,False):
    prefix="red" if red else"green";source=HERE/"alias-red-input"/group/"src"/(group+".c") if red else HERE/"green-input/src"/(group+".c")
    raw=build/(group+"-"+prefix+"-"+mode+"-"+uuid.uuid4().hex+".o");obj=build/(group+"-linked-"+prefix+"-"+mode+"-"+uuid.uuid4().hex+".o")
    subprocess.run([str(TOOLS/"clang.exe"),*flags(cpp),"-I",str(HERE/"platform-input/src"),"-c",str(source),"-o",str(raw)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
    subprocess.run([str(TOOLS/"ld.lld.exe"),"-r","--no-relax",str(raw),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
    parent=read(HERE/"parent-receipts"/("alias-"+prefix+"-"+group+"-"+mode+".json"));assert sha(obj)==parent["object_sha256"];e=parse(obj)
    assert all(body(e,s["name"])==body(prior,s["name"]) and all(e["symbols"][s["name"]][a]==s[a] for a in ("bytes","type","bind","visibility")) for s in old) and reloc_map(e)==reloc_map(prior) and readonly(e)==readonly(prior) and not e["writable"] and len(e["relocs"])==relocs
    proofs=[]
    for alias,target,size in wants:
     present=alias in e["symbols"];assert present!=red
     if present:
      a,b=e["symbols"][alias],e["symbols"][target];assert a["section"]==b["section"]!=0 and a["value"]==b["value"] and a["bytes"]==b["bytes"]==size and a["type"]==b["type"]==2 and a["bind"]==1 and a["visibility"]==2
     proofs.append({"alias":alias,"target":target,"bytes":size,"present":present,"same_strong_hidden_body":present})
    fns=[s for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len({(s["section"],s["value"],s["bytes"]) for s in fns})==physical and len(fns)==names+(0 if red else len(wants))
    records.append({"group":group,"mode":mode,"expected_missing_alias_red":red,"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"raw_component":str(raw),"raw_component_sha256":sha(raw),"parent_alias_exact_SHA_match":True,"old_named_functions_preserved":names,"old_physical_bodies_preserved":physical,"all_relocations_and_data_preserved":True,"old_relocations":relocs,"alias_proofs":proofs,"checker_pass":not red,"missing_alias_failure_count":len(wants) if red else 0})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R54-independent-eight-alias-artifacts","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"original_old_bodies_read":False,"original_or_authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"native_bin":False},separators=(",",":")))
if __name__=="__main__":main()

