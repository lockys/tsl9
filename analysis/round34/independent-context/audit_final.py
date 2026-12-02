"""Read-only R34 exact receipt/snapshot/compiler/platform artifact identity audit."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 names=("static-evidence","red-c","red-cpp","green-c","green-cpp","bindings-evidence");artifacts=[]
 for name in names:
  j=json.loads((HERE/(name+".json")).read_text(encoding="utf-8"))
  for file,digest in j["source_tool_sha256"].items():assert sha(pathlib.Path(file))==digest,(name,file)
  if "object" in j:
   obj=pathlib.Path(j["object"]);assert sha(obj)==j["object_sha256"] and obj.stat().st_size==j["object_bytes"]
   assert len(j["body_mismatches"])==(2 if j["expected_red"] else 0)
   artifacts.append({"receipt":name,"sha256":j["object_sha256"],"bytes":j["object_bytes"]})
  if name=="bindings-evidence":
   for row in j["records"]:
    obj=pathlib.Path(row["object"]);assert sha(obj)==row["object_sha256"] and obj.stat().st_size==row["object_bytes"];artifacts.append({"receipt":name+"-"+row["mode"],"sha256":row["object_sha256"],"bytes":row["object_bytes"]})
 snapshots=json.loads((HERE/"snapshot-manifest.json").read_text())
 for row in snapshots["files"]:assert sha(pathlib.Path(row["source"]))==sha(pathlib.Path(row["snapshot"]))==row["sha256"]
 manifest={str(p.relative_to(HERE)):sha(p) for p in sorted(HERE.rglob("*")) if p.is_file() and not any(part.startswith("build-") or part=="__pycache__" for part in p.relative_to(HERE).parts) and p.name!="final-audit.json"}
 print(json.dumps({"schema":"R34-independent-context-final-audit","pass":True,"checked_receipts":list(names),"emitted_artifacts":artifacts,"snapshot_files":len(snapshots["files"]),"sha256_manifest":manifest,"original_executed":False,"authored_code_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_irq_abi_verified":False},indent=2))
if __name__=="__main__":main()
