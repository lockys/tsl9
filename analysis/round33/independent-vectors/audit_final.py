"""Read-only R33 receipt/live-source/emitted-object identity audit."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 names=("static-evidence","red-c","red-cpp","green-c","green-cpp");artifacts=[]
 for name in names:
  j=json.loads((HERE/(name+".json")).read_text(encoding="utf-8"))
  for file,expected in j["source_tool_sha256"].items():assert sha(pathlib.Path(file))==expected,(name,file)
  if "object" in j:
   obj=pathlib.Path(j["object"]);assert sha(obj)==j["object_sha256"] and obj.stat().st_size==j["object_bytes"]
   if j["expected_red"]:assert not j["pass"] and len(j["primitive_mismatches"])==52 and j["primitive_matches"]==1
   else:assert j["pass"] and not j["primitive_mismatches"] and j["primitive_matches"]==53
   artifacts.append({"receipt":name,"sha256":j["object_sha256"],"bytes":j["object_bytes"]})
 manifest={str(p.relative_to(HERE)):sha(p) for p in sorted(HERE.rglob("*")) if p.is_file() and not any(part.startswith("build-") or part=="__pycache__" for part in p.relative_to(HERE).parts) and p.name!="final-audit.json"}
 print(json.dumps({"schema":"R33-independent-vectors-final-audit","pass":True,"checked_receipts":list(names),"emitted_artifacts":artifacts,"sha256_manifest":manifest,"original_executed":False,"authored_code_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_table_extent_verified":False},indent=2))
if __name__=="__main__":main()
