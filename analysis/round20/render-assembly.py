"""Render retained static instructions as text; do not execute target bytes."""
import hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
lines=['; TSL9 R20 read-only RV32+C disassembly','; Runtime SHA25632639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc','; VA base0x8000; file_offset=VA-0x8000','; Selected functions and caller windows only; not original source or runtime reachability proof','; Unclosed external functions and hardware effects remain unknown','']
counts={}
for name in ('evidence-core.json','evidence-helpers.json','evidence-windows.json'):
 p=HERE/'native-core'/name;d=json.loads(p.read_text(encoding='utf-8-sig'));count=0
 lines.extend(['; SOURCE '+p.relative_to(HERE).as_posix()+' SHA256 '+sha(p),''])
 for s in d['scopes']:
  lines.append('; '+s['coverage_kind']+' '+s['name']+' '+s['start_va']+'..'+s['end_va_exclusive']+' exclusive')
  for r in s['instructions']:
   lines.append(r['va']+'  '+r['bytes'].ljust(8)+'  '+r['opcode']);count+=1
  lines.append('')
 counts[name]=count
p=HERE/'caller-evidence.json';d=json.loads(p.read_text(encoding='utf-8-sig'));lines.append('; SOURCE caller-evidence.json SHA256 '+sha(p));count=0
for s in d['windows']:
 lines.append('; caller_window target17048 callsite '+hex(s['callsite'])+'; not fullfunction')
 for r in s['records']:
  lines.append(hex(r['va'])+'  '+r['bytes'].ljust(8)+'  '+r['opcode']);count+=1
 lines.append('')
counts['caller-evidence.json']=count
print(json.dumps(dict(text='\n'.join(lines)+'\n',counts=counts)))
