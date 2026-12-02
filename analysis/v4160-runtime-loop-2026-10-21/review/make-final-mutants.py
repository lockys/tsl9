"""Create three bounded negative fixtures against the explicitly pinned final C."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
p=argparse.ArgumentParser();p.add_argument('--expected-sha',required=True);a=p.parse_args()
source=ROOT/'experiments/tsl9-v4160-runtime-loop/src/runtime_loop.c';raw=source.read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==a.expected_sha
s=raw.decode('utf8').replace('\r\n','\n')
link='    if(!tail)m->r.ra=word(continuation);\n';ready='    if(!ready(m,&q,1))return 0;\n';assert s.count(link)==1 and s.count(ready)==1
late=s.replace(link,'',1).replace(ready,ready+link,1)
mode='                if(!load(m,0x9044,record,&m->r.a[4],1))return m->flow;\n';argument='                if(!load(m,0x9048,add(record,8),&m->r.a[0],0))return m->flow;\n';assert s.count(mode+argument)==1
order=s.replace(mode+argument,argument+mode,1)
at=s.index('static int route(');begin=s.index('{',at)+1
unsafe=s[:begin]+'\n    if(returned.known!=UINT32_MAX&&returned.known==expected.known&&!((returned.value^expected.value)&returned.known)){m->return_target=returned;return 1;}\n'+s[begin:]
folder=HERE/'final-mutants';assert not folder.exists();folder.mkdir();rows=[]
for name,text,tag in [('late-link',late,'m.r.ra.value==0x9258'),('argument-before-mode',order,'f.log[4].pc==0x9044'),('partial-set-as-route',unsafe,'m.boundary_pc==0x928c')]:
    f=folder/(name+'.c');f.write_text(text,encoding='utf8');rows.append({'case':name,'path':f.relative_to(HERE).as_posix(),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'required_failure_text':tag})
(folder/'plan.json').write_text(json.dumps({'original_source_sha256':digest,'fixtures':rows},indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'fixtures':len(rows)}))
