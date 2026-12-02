"""Bounded static raw capture and explicitly pinned host-source countercases."""
import argparse,hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MODEL=ROOT/'experiments/tsl9-v4160-system-clock-query'
parser=argparse.ArgumentParser();parser.add_argument('--raw-only',action='store_true');args=parser.parse_args()
def sha(b):return hashlib.sha256(b).hexdigest()
fw=ROOT/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
raw=fw.read_bytes();assert len(raw)==76800 and sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
out=subprocess.run([str(r2),'-q','-a','riscv','-b','32','-m','0x8000','-c','pdj 58 @ 0x18834;pdj 11 @ 0x1973c;q',str(fw)],capture_output=True,text=True,encoding='utf8');assert out.returncode==0
rows=[json.loads(x) for x in out.stdout.splitlines() if x.startswith('[')]
assert len(rows)==2
flat=[r for group in rows for r in group]
for r in flat:
 b=bytes.fromhex(r['bytes']);pc=r.get('addr',r.get('offset'));assert isinstance(pc,int) and raw[pc-0x8000:pc-0x8000+len(b)]==b
assert len(flat)==69 and sum(r['size'] for r in flat)==214
for group,lo,hi in [(rows[0],0x18834,0x188e2),(rows[1],0x1973c,0x19764)]:
 assert group[0].get('addr',group[0].get('offset'))==lo and sum(r['size'] for r in group)==hi-lo
(HERE/'raw-r2.json').write_text(json.dumps({'tool':str(r2),'tool_sha256':sha(r2.read_bytes()),'firmware_sha256':sha(raw),'arguments':['pdj 58 @ 0x18834','pdj 11 @ 0x1973c'],'raw_instruction_groups':rows,'original_executed':False,'ISA_emulation':False},indent=2)+'\n')
if args.raw_only:
 print(json.dumps({'passed':True,'raw_instructions':len(flat),'raw_bytes':sum(r['size'] for r in flat)}));raise SystemExit
source=MODEL/'src/system_clock_query.c';s=source.read_text();digest=sha(source.read_bytes())
mutants=HERE/'mutants';assert not mutants.exists();mutants.mkdir()
a='            if(!load(m,0x18882,plus(m->r.a[4],4),&m->r.a[5],0))return m->flow;'
b='m->r.a[5]=divide_8m(m->r.a[5]);m->r.a[5]=mask(m->r.a[5],255);'
c='static ri_value variable_right(ri_value a,ri_value shift){'
assert s.count(a)==1 and s.count(b)==1 and s.count(c)==1
cases=[('reuse-first-rcc',s.replace(a,'            /* incorrect synthetic snapshot reuse */',1),'f.writes[0]==288000000'),('omit-and255',s.replace(b,'m->r.a[5]=divide_8m(m->r.a[5]);',1),'f.writes[0]==24'),('clamp-shift',s.replace(c,c+'\n    if(shift.known==UINT32_MAX&&shift.value>=32)return right(a,31);',1),'f.writes[1]==0x40000000')]
plan=[]
for name,text,tag in cases:
 p=mutants/(name+'.c');p.write_text(text,encoding='utf8');plan.append({'case':name,'path':p.relative_to(HERE).as_posix(),'sha256':sha(p.read_bytes()),'required_failure_text':tag})
(mutants/'plan.json').write_text(json.dumps({'original_source_sha256':digest,'fixtures':plan},indent=2)+'\n')
print(json.dumps({'passed':True,'raw_instructions':len(flat),'raw_bytes':sum(r['size'] for r in flat),'mutants':len(plan),'source_sha256':digest}))
