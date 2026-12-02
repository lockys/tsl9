"""Capture actual destination/prior phase with byte-identical native copies."""
import json,pathlib,shutil
from elf_control import HERE,sha
ROOT=pathlib.Path(r"C:\Users\locky\Documents\projects\re-tsl9")
def main():
 r=HERE.parent;paths=[ROOT/"export-manifest.json",ROOT/"verification-local.json",r/"prior-product/export-manifest.json",r/"prior-product/verification-local.json",r/"product-copy-receipt.json",r/"destination-verification.json"]
 paths += [r/("destination-"+n+".json") for n in ("integrity","target-dispatch-control-native-c","target-dispatch-control-native-cpp","image-platform-native-c","image-platform-native-cpp")]
 rows=[]
 for p in paths:
  sub="current" if p.parent==ROOT else"prior" if p.parent.name=="prior-product" else"destination"
  q=HERE/"phase-input"/sub/p.name;q.parent.mkdir(parents=True,exist_ok=True);h=sha(p)
  if q.exists():assert sha(q)==h
  else:shutil.copyfile(p,q)
  assert sha(q)==sha(p)==h
  rows.append({"source":str(p),"copy":str(q),"bytes":p.stat().st_size,"sha256":h})
 assert sha(ROOT/"export-manifest.json")=="41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac"
 assert sha(ROOT/"verification-local.json")==sha(r/"prior-product/verification-local.json")=="ec9ef8b790d4942438fb5f1949fedcb9541764c0a056206eb585af26df5a5335"
 print(json.dumps({"schema":"R53-independent-actual-phase-copies","pass":True,"phase":"after-product-copy/before-analysis-copy","items":rows},separators=(",",":")))
if __name__=="__main__":main()



