"""Capture actual destination/prior phase with byte-identical native copies."""
import json,pathlib,shutil
from elf_mode import HERE,sha
ROOT=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9")
def main():
 r=HERE.parent;paths=[ROOT/"export-manifest.json",ROOT/"verification-local.json",r/"prior-product/export-manifest.json",r/"prior-product/verification-local.json",r/"product-publish-receipt.json",r/"destination-verification.json"]
 paths += [r/("destination-"+n+".json") for n in ("integrity","target-mode-setup-native-c","target-mode-setup-native-cpp","image-platform-native-c","image-platform-native-cpp")]
 rows=[]
 for p in paths:
  sub="current" if p.parent==ROOT else"prior" if p.parent.name=="prior-product" else"destination"
  q=HERE/"phase-input"/sub/p.name;q.parent.mkdir(parents=True,exist_ok=True);h=sha(p)
  if q.exists():assert sha(q)==h
  else:shutil.copyfile(p,q)
  assert sha(q)==sha(p)==h
  rows.append({"source":str(p),"copy":str(q),"bytes":p.stat().st_size,"sha256":h})
 assert sha(ROOT/"export-manifest.json")=="bd9038573c95426030f8ad3f42d9053986979c09507c3c841660a9dc10a6a772"
 assert sha(ROOT/"verification-local.json")==sha(r/"prior-product/verification-local.json")=="7f6743c11927378952de9add555f38541a1fda7f5e364fc4f19800f040eb2a7b"
 print(json.dumps({"schema":"R54-independent-actual-phase-copies","pass":True,"phase":"after-product-copy/before-analysis-copy","items":rows},separators=(",",":")))
if __name__=="__main__":main()





