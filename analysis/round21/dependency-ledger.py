"""Source-bound interval/call frontier inventory, not a semantic closure claim."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RAW=(ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin').read_bytes()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def num(x):return int(x,0) if isinstance(x,str) else x
def walk(d):
 if isinstance(d,dict):
  if 'bytes'in d and 'opcode'in d and 'size'in d and ('addr'in d or 'va'in d):yield d
  else:
   for x in d.values():yield from walk(x)
 elif isinstance(d,list):
  for x in d:yield from walk(x)

def build():
 intervals=[];tables=[];allrows={}
 sources=list(HERE.rglob('*evidence*.json'))+[HERE.parent/'twentieth-round/native-core'/f for f in ['evidence-core.json','evidence-helpers.json','evidence-windows.json']]
 for p in sorted(sources):
  d=read(p);source=p.relative_to(ROOT).as_posix()
  for r in walk(d):
   va=num(r.get('addr',r.get('va')));old=allrows.get(va)
   if old:assert (old['size'],old['bytes'],old['opcode'])==(r['size'],r['bytes'],r['opcode'])
   allrows[va]=r
  if not isinstance(d,dict):continue
  for s in d.get('scopes',d.get('regions',[])):
   a=s.get('start_va',s.get('start',s.get('lo')));b=s.get('end_va_exclusive',s.get('end_exclusive',s.get('hi_exclusive')))
   if a is None or b is None:continue
   kind=s.get('coverage_kind',s.get('coverage',s.get('kind','unknown')))
   if kind not in ('full_function','full_body_envelope','complete_instruction_interval','full_body_or_parameter_bound_helper','parameter_bound_path'):continue
   intervals.append(dict(name=s['name'],start=num(a),end_exclusive=num(b),coverage=kind,source=source))
  for t in d.get('tables',[]):
   va=num(t['va']);raw=t.get('raw_hex',t.get('raw'));length=t.get('size',len(bytes.fromhex(raw)))
   assert RAW[va-0x8000:va-0x8000+length].hex()==raw
   assert hashlib.sha256(bytes.fromhex(raw)).hexdigest()==t['sha256']
   targets=[]
   for i,e in enumerate(t.get('relative_targets',t.get('entries',[]))):
    target=num(e.get('target_va',e.get('target')));offset=int.from_bytes(bytes.fromhex(raw)[i*4:i*4+4],'little',signed=True)
    assert target==(va+offset)&0xffffffff
    targets.append(dict(index=i,target=target))
   tables.append(dict(name=t['name'],start=va,bytes=length,sha256=t['sha256'],targets=targets,source=source))
 # Deduplicate envelopes; an interval being present proves decoded-byte coverage,
 # not relevant data-flow, arbitrary dynamic target resolution or physical effect.
 unique={}
 partial=('full_body_or_parameter_bound_helper','parameter_bound_path')
 for s in intervals:
  key=(s['start'],s['end_exclusive']);old=unique.get(key)
  if old is None or old['coverage'] in partial and s['coverage'] not in partial:unique[key]=s
 intervals=sorted(unique.values(),key=lambda s:(s['start'],s['end_exclusive']))
 def owners(va):return [s['start'] for s in intervals if s['start']<=va<s['end_exclusive']]
 edges=[];indirect=[]
 for va,r in sorted(allrows.items()):
  own=owners(va)
  if not own:continue
  if 'jump'in r and r.get('type')in('call','jmp','cjmp'):
   dst=num(r['jump']);destination=owners(dst)
   if r.get('type')=='call' or not any(s['start']<=va<s['end_exclusive'] and s['start']<=dst<s['end_exclusive'] for s in intervals):
    kinds=[s['coverage'] for s in intervals if s['start'] in destination]
    status=('partial_or_parameter_bound_interval' if all(k in ('full_body_or_parameter_bound_helper','parameter_bound_path') for k in kinds) else 'instruction_interval_present') if destination else 'uncovered_in_BIN' if 0x8000<=dst<0x1ac00 else 'outside_BIN'
    edges.append(dict(site=va,source_intervals=own,target=dst,type=r['type'],target_intervals=destination,status=status))
  if r['opcode'].startswith(('jalr ','jr ')):
   indirect.append(dict(site=va,source_intervals=own,opcode=r['opcode'],status='requires_source_bound_resolution_not_proven_by_coverage'))
 for t in tables:
  for e in t['targets']:e['target_intervals']=owners(e['target']);assert e['target_intervals'],(t['name'],e)
 frontier={}
 for e in edges:
  if e['status']!='instruction_interval_present':frontier.setdefault(e['target'],[]).append(e['site'])
 return dict(schema='R21-static-interval-frontier-v1',runtime_sha256=hashlib.sha256(RAW).hexdigest(),intervals=intervals,direct_edges=edges,indirect_transfers=indirect,tables=tables,uncovered_targets=[dict(target=k,sites=v) for k,v in sorted(frontier.items())],limits=['An instruction interval is not a semantic dependency closure proof.','Mixed dispatchers include unrelated branches; feature relevance must be separately justified.','Indirect transfers are not solved by this inventory. ROM and arbitrary RAM values remain distinct.'])

if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False,separators=(',',':')))
