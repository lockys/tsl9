import json
from pathlib import Path
base = Path(__file__).resolve().parent
prev = json.loads((base.parent/'v4160-b0b0-next-real-providers/evidence.json').read_bytes())
data = json.loads((base/'evidence.json').read_bytes())
for old, current in zip(prev['modes'],data['modes']):
    rows = [(Path(s['source']).stem,s['provider_definition_records'],s['provider_undefined_relocations']) for s in old['stages']]
    rows += [(Path(s['source']).stem,s['definition_records'],s['provider_undefined_relocations']) for s in current['extra_stages']]
    owners = {}
    for label,defs,refs in rows:
        for name in defs: owners.setdefault(name,[]).append(label)
    labels = {label for label,_,_ in rows}
    edges = {(label,owner,r['name']) for label,defs,refs in rows for r in refs for owner in owners.get(r['name'],[])}
    reach = {label:{label} for label in labels}
    for a,b,_ in edges: reach[a].add(b)
    for k in sorted(labels):
        for i in sorted(labels):
            if k in reach[i]: reach[i] |= reach[k]
    remaining = set(labels); components=[]
    while remaining:
        a=min(remaining); c={b for b in remaining if b in reach[a] and a in reach[b]}; remaining-=c
        if len(c)>1: components.append(sorted(c))
    print(current['mode'],len(labels),len(edges),components)
    print('callback edges:',sorted(x for x in edges if x[0] in ('callback_flow','callback_gate_family') or x[1] in ('callback_flow','callback_gate_family')))
