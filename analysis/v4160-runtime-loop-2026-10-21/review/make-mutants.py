"""Creates only two bounded negative C fixtures in this review directory."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
p=ROOT/'experiments/tsl9-v4160-runtime-loop/src/runtime_loop.c';raw=p.read_bytes();s=raw.decode('utf8').replace('\r\n','\n')
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(raw)=='0198f211fb03494771c648162915a4be22eaaeb1d9ffcc6a19794eecfd120619'
link='    if(!tail)m->r.ra=word(continuation);\n';ready='    if(!ready(m,&q,1))return 0;\n'
assert s.count(link)==1 and s.count(ready)==1
late=s.replace(link,'',1).replace(ready,ready+link,1)
a='                if(!load(m,0x9044,record,&m->r.a[4],1))return m->flow;\n'
b='                if(!load(m,0x9048,add(record,8),&m->r.a[0],0))return m->flow;\n'
assert s.count(a+b)==1
order=s.replace(a+b,b+a,1)
rows=[]
for name,text,tag in [('late-link',late,'m.r.ra.value==0x9258'),('argument-before-mode',order,'f.log[4].pc==0x9044')]:
    f=HERE/'mutants'/(name+'.c');f.parent.mkdir(exist_ok=True);f.write_text(text,encoding='utf8')
    rows.append({'case':name,'path':f.relative_to(HERE).as_posix(),'sha256':sha(f.read_bytes()),'required_failure_text':tag})
(HERE/'mutants'/'plan.json').write_text(json.dumps({'original_source_sha256':sha(raw),'fixtures':rows},indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'fixtures':len(rows)}))
