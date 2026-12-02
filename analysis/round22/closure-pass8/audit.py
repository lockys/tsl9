"""Read-only speed-state native writer and direct dependencies."""
import importlib.util,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('upstream_bf34',ROUND/'closure-pass7/audit.py');up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
engine=up.engine;previous_providers=engine.providers
def providers():
 out,files=previous_providers();idxfile=ROUND/'closure-pass7/coverage-index.json';idx=engine.read(idxfile);files.append(idxfile)
 for i in range(idx['group_count']):
  p=ROUND/'closure-pass7'/f'evidence-{i:02d}.json';files.append(p)
  for s in engine.read(p)['scopes']:
   for r in s['ranges']:out.append(dict(lo=r['lo'],hi=r['hi_exclusive'],coverage='fresh_direct_CFG_block',file=p.relative_to(engine.ROOT).as_posix(),name=s['name']))
 return out,files
engine.providers=providers;engine.RESET=[0x1013a,0x10240];engine.HERE=HERE
if __name__=='__main__':engine.main()
