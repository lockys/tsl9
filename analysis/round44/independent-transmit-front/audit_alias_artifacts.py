"""Independently parse retained genuine alias RED/GREEN units; no compilation/run."""
import argparse,hashlib,json,pathlib,sys
from elf_transmit import HERE,sha,parse,body
OLD=HERE.parent.parent/"forty-third-round"
ALIASES=(("tsl9_internal_periph_clock_81b0","tsl9_periph_clock_81b0",26),("tsl9_internal_can_enqueue_129d8","tsl9_periph_can_enqueue_129d8",92))
def canonical_relocs(e,names):
 functions=[e["symbols"][n] for n in names];rows=[]
 def owner(section,value):
  c=[s for s in functions if s["section"]==section and s["value"]<=value<s["value"]+s["bytes"]];assert len(c)==1;return c[0]
 for r in e["relocs"]:
  source=owner(r["section"],r["offset"]);q=r["symbol"]
  if not q["section"]:dest=("UND",q["name"],r["addend"])
  else:
   v=q["value"]+r["addend"];target=owner(q["section"],v);dest=("body",target["name"],v-target["value"])
  rows.append((source["name"],r["offset"]-source["value"],r["type"],*dest))
 return sorted(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument("--receipt",type=pathlib.Path,required=True);p.add_argument("--cpp",action="store_true");p.add_argument("--red",action="store_true");a=p.parse_args();mode="cpp" if a.cpp else "c";stage="red" if a.red else "green"
 receipt=a.receipt.resolve();j=json.loads(receipt.read_text(encoding="utf-8-sig"));obj=pathlib.Path(j["object"]);assert sha(obj)==j["object_sha256"] and obj.stat().st_size==j["object_bytes"]
 prior_receipt=OLD/("stage-image-platform-native-"+mode+".json");prior=json.loads(prior_receipt.read_text());r=next(x for x in prior["components"] if pathlib.Path(x["object"]).name.startswith("target_peripherals-"));oldobj=pathlib.Path(r["object"]);assert sha(oldobj)==r["object_sha256"]
 guard=[pathlib.Path(__file__).resolve(),HERE/"elf_transmit.py",receipt,obj,prior_receipt,oldobj];identities=[]
 for raw,digest in j["source_sha256"].items():
  leaf=pathlib.Path(raw).name
  if leaf in ("target_peripherals.c","target_peripherals.h"):actual=HERE/("alias-"+stage+"-input/src")/leaf
  elif leaf=="verify-target-peripherals-native.ps1":actual=HERE/("alias-"+stage+"-input")/leaf
  else:actual=pathlib.Path(raw)
  assert sha(actual)==digest;guard.append(actual);identities.append({"reported_path":raw,"actual_frozen_input":str(actual),"sha256":digest})
 before={str(p):sha(p) for p in guard};e,old=parse(obj),parse(oldobj);functions=[s for s in old["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(functions)==6;names={s["name"] for s in functions};preserved=[]
 for s in functions:
  n=s["name"];assert e["symbols"][n]["bytes"]==s["bytes"] and body(e,n)==body(old,n);preserved.append({"symbol":n,"bytes":s["bytes"],"sha256":hashlib.sha256(body(e,n)).hexdigest()})
 assert canonical_relocs(e,names)==canonical_relocs(old,names) and len(e["relocs"])==46 and set(e["undefined"])==set(old["undefined"]) and not e["writable"] and not any(r["type"]==51 for r in e["relocs"])
 assert not sum(s[5] for s in e["sections"] if s[1]==1 and s[2]&2 and not s[2]&4);proofs=[];missing=[]
 for alias,target,size in ALIASES:
  if alias not in e["symbols"]:missing.append(alias);continue
  q,t=e["symbols"][alias],e["symbols"][target];assert q["bind"]==1 and q["visibility"]==2 and q["type"]==t["type"]==2 and q["section"]==t["section"]!=0 and q["value"]==t["value"] and q["bytes"]==t["bytes"]==size
  proofs.append({"alias":alias,"target":target,"bytes":size,"strong_GLOBAL_HIDDEN":True,"same_section_value_size_body":True,"new_physical_body":False})
 assert (len(missing)==2 and not proofs) if a.red else (not missing and len(proofs)==2)
 assert len({(s["section"],s["value"],s["bytes"]) for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]})==6 and before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R44-independent-peripheral-alias-artifacts","pass":not missing,"expected_red":a.red,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"parent_artifact_independently_parsed":True,"native_compilation_performed_by_this_checker":False,"frozen_source_identities":identities,"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"all_six_old_bodies_preserved":preserved,"all_old_relocations_preserved":True,"aliases":proofs,"only_failures":missing,"old_peripheral_semantics_newly_reviewed":False,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"CAN_SPI_operation":False,"native_bin":False,"physical_abi_verified":False},indent=2));sys.exit(1 if missing else 0)
if __name__=="__main__":main()
