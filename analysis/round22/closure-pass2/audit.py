"""Read-only second closure pass: real event siblings and complete transport CFGs."""
import importlib.util,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent
sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('closure_engine',ROUND/'action-closure/audit.py');engine=importlib.util.module_from_spec(sp);sp.loader.exec_module(engine)
original_providers=engine.providers
EXTRA=[0x935c,0x9312,0x9e0a,0xa906,0xab1c,0xc200,0xcb2c,0xcb60,0xd4ec,0xd8c0,0x10090,0x1532c,0x17ebc,0x181b2,0x1822c,0x189f8,0x168f0,0x169e6,0x16b20,0x16a38,0x16b48,0x18acc,0x165cc,0x16652,0x166b2,0x16750,0x167a4,0x167f0,0x1687e,0x168c4,0x16bf4,0x18b70,0x18d9e,0x19418,0x19472]

def providers():
 old,files=original_providers()
 # Parameter11 memset is a source-bound imported contract. All other previously
 # ambiguous transport helper labels are recaptured as actual direct CFGs.
 out=[x for x in old if x['coverage']not in('full_body_or_parameter_bound_helper','parameter_bound_path')or x['lo']==0x8518]
 first=ROUND/'action-closure/coverage-index.json';idx=engine.read(first);files.append(first)
 for i in range(idx['group_count']):
  p=ROUND/'action-closure'/f'evidence-{i:02d}.json';files.append(p)
  for s in engine.read(p)['scopes']:
   for r in s['ranges']:out.append(dict(lo=r['lo'],hi=r['hi_exclusive'],coverage='fresh_direct_CFG_block',file=p.relative_to(engine.ROOT).as_posix(),name=s['name']))
 p=ROUND/'action-closure/evidence-supplemental.json';files.append(p)
 for s in engine.read(p)['scopes']:
  out.append(dict(lo=s['lo'],hi=s['hi_exclusive'],coverage=s['coverage'],file=p.relative_to(engine.ROOT).as_posix(),name=s['name']))
 return out,files

engine.providers=providers;engine.RESET=EXTRA;engine.HERE=HERE
if __name__=='__main__':engine.main()
