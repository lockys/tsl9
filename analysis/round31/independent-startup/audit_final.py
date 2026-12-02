"""Read-only R31 receipt/live source/emitted artifact audit."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 names=("static-evidence","compile-evidence","host-c","host-cpp","sc-native-evidence","reset-native-evidence","host-final-c","host-final-cpp","sc-native-final","reset-native-final")
 historic=[];artifacts=0
 for name in names:
  receipt=json.loads((HERE/(name+".json")).read_text(encoding="utf-8"))
  for key in ("source_tool_sha256","source_sha256"):
   for file,digest in receipt.get(key,{}).items():
    path=pathlib.Path(file)
    if sha(path)!=digest:
     old={"startup_clock.c":"18a2c72ccff4e1307c6ec1234dc1baea5c8add4cf5b3f241884abb3169499ffd","startup_clock.h":"1fe693bdfbfc0c2a35caba2c4dd1cf441a38985c3770c484142ce961a39151b0"}
     assert path.name in old and digest==old[path.name],(name,file,digest,sha(path))
     path=HERE/"prior-native"/path.name;assert sha(path)==digest
     historic.append({"receipt":name,"exact_prior_source":str(path),"sha256":digest})
  if "exe" in receipt:
   assert sha(pathlib.Path(receipt["exe"]))==receipt["exe_sha256"]
   assert sha(pathlib.Path(receipt["compiler"]))==receipt["compiler_sha256"];artifacts+=1
  def walk(value):
   nonlocal artifacts
   if isinstance(value,dict):
    if all(key in value for key in ("path","sha256","bytes")):
     path=pathlib.Path(value["path"]);assert sha(path)==value["sha256"] and path.stat().st_size==value["bytes"];artifacts+=1
    for child in value.values():walk(child)
   elif isinstance(value,list):
    for child in value:walk(child)
  walk(receipt.get("records",[]))
 manifest={str(p.relative_to(HERE)):sha(p) for p in sorted(HERE.rglob("*")) if p.is_file() and not any(part.startswith("build-") or part=="__pycache__" for part in p.relative_to(HERE).parts) and p.name!="final-audit.json"}
 print(json.dumps({"schema":"R31-independent-startup-final-audit","pass":True,"checked_receipts":list(names),"emitted_artifacts_checked":artifacts,"historic_source_matches":historic,"sha256_manifest":manifest,"original_executed":False,"emulation":False,"network":False,"hardware":False,"native_bin":False,"physical_abi_verified":False},indent=2))
if __name__=="__main__":main()
