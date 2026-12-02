"""Capture actual destination/prior phase with byte-identical native copies."""
import json,pathlib,shutil
from elf_dispatch import HERE,sha
ROOT=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9")
def main():
 r=HERE.parent;paths=[ROOT/"export-manifest.json",ROOT/"verification-local.json",r/"prior-product/export-manifest.json",r/"prior-product/verification-local.json",r/"product-copy-receipt.json",r/"destination-verification.json"]
 paths += [r/("destination-"+n+".json") for n in ("integrity","target-dispatch-native-c","target-dispatch-native-cpp","image-platform-native-c","image-platform-native-cpp")]
 rows=[]
 for p in paths:
  sub="current" if p.parent==ROOT else"prior" if p.parent.name=="prior-product" else"destination"
  q=HERE/"phase-input"/sub/p.name;q.parent.mkdir(parents=True,exist_ok=True);h=sha(p)
  if q.exists():assert sha(q)==h
  else:shutil.copyfile(p,q)
  assert sha(q)==sha(p)==h
  rows.append({"source":str(p),"copy":str(q),"bytes":p.stat().st_size,"sha256":h})
 assert sha(ROOT/"export-manifest.json")=="5cdd19911baf3caab35127fa5f481433e6c82fc7f57d97b5bd8dd78821574125"
 assert sha(ROOT/"verification-local.json")==sha(r/"prior-product/verification-local.json")=="8f77fc839fccfcb55262959691812f716dd3722339ed756d72f21f1f1d71d8c8"
 print(json.dumps({"schema":"R52-independent-actual-phase-copies","pass":True,"phase":"after-product-copy/before-analysis-copy","items":rows},separators=(",",":")))
if __name__=="__main__":main()

