"""Read-only shared BF34 record consumer and input observer closure."""
import importlib.util,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('upstream_record_writers',ROUND/'closure-pass6/audit.py');up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
engine=up.engine;previous_providers=engine.providers

def providers():
 out,files=previous_providers();idxfile=ROUND/'closure-pass6/coverage-index.json';idx=engine.read(idxfile);files.append(idxfile)
 for i in range(idx['group_count']):
  p=ROUND/'closure-pass6'/f'evidence-{i:02d}.json';files.append(p)
  for s in engine.read(p)['scopes']:
   for r in s['ranges']:out.append(dict(lo=r['lo'],hi=r['hi_exclusive'],coverage='fresh_direct_CFG_block',file=p.relative_to(engine.ROOT).as_posix(),name=s['name']))
 return out,files

engine.providers=providers;engine.RESET=[0xcd1e,0xcd3a];engine.HERE=HERE
if __name__=='__main__':engine.main()
