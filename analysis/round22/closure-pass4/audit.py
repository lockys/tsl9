"""Read-only completion of RX/setup/GPIO bodies previously labeled ambiguously."""
import importlib.util,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('upstream_callbacks',ROUND/'closure-pass3/audit.py');up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
engine=up.engine;previous_providers=engine.providers

def providers():
 out,files=previous_providers();idxfile=ROUND/'closure-pass3/coverage-index.json';idx=engine.read(idxfile);files.append(idxfile)
 for i in range(idx['group_count']):
  p=ROUND/'closure-pass3'/f'evidence-{i:02d}.json';files.append(p)
  for s in engine.read(p)['scopes']:
   for r in s['ranges']:out.append(dict(lo=r['lo'],hi=r['hi_exclusive'],coverage='fresh_direct_CFG_block',file=p.relative_to(engine.ROOT).as_posix(),name=s['name']))
 return out,files

engine.providers=providers;engine.RESET=[0x16c6c,0x16d22,0x16d6e,0x16dac,0x18cdc];engine.HERE=HERE
if __name__=='__main__':engine.main()
