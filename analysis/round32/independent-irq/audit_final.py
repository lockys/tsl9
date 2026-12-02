"""Read-only R32 receipt, exact-source and emitted-object identity audit."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 names=("static-evidence","native-evidence")
 artifacts=[]
 for name in names:
  j=json.loads((HERE/(name+".json")).read_text(encoding="utf-8"))
  for file,expected in j["source_tool_sha256"].items():assert sha(pathlib.Path(file))==expected,(name,file)
  if name=="native-evidence":
   for row in j["records"]:
    p=pathlib.Path(row["object"]);assert sha(p)==row["object_sha256"] and p.stat().st_size==row["object_bytes"];artifacts.append({"mode":row["mode"],"object_sha256":row["object_sha256"],"bytes":row["object_bytes"]})
 manifest={str(p.relative_to(HERE)):sha(p) for p in sorted(HERE.rglob("*")) if p.is_file() and not any(part.startswith("build-") or part=="__pycache__" for part in p.relative_to(HERE).parts) and p.name!="final-audit.json"}
 print(json.dumps({"schema":"R32-independent-irq-final-audit","pass":True,"checked_receipts":list(names),"emitted_artifacts":artifacts,"sha256_manifest":manifest,"original_executed":False,"authored_irq_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_irq_abi_verified":False},indent=2))
if __name__=="__main__":main()
