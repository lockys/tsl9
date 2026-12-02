"""R45 initial destination files: read-only sizes and SHA guards."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent;BASE=HERE.parent/'source-baseline.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 before=sha(BASE);j=json.loads(BASE.read_text(encoding='utf-8-sig'));root=pathlib.Path(j['root']).resolve();assert len(j['files'])==254
 for row in j['files']:
  f=(root/row['file']).resolve();assert f.is_relative_to(root) and f.stat().st_size==row['bytes'] and sha(f)==row['sha256'],row['file']
 assert before==sha(BASE)
 print(json.dumps({'schema':'R45-independent-initial-product-baseline','pass':True,'files':254,'root':str(root),'baseline':str(BASE),'baseline_sha256':before,'manifest':str(root/'export-manifest.json'),'manifest_sha256':sha(root/'export-manifest.json'),'script':str(pathlib.Path(__file__).resolve()),'script_sha256':sha(pathlib.Path(__file__).resolve()),'product_writes':False,'network':False,'target_executed':False},indent=2))
if __name__=='__main__':main()
