"""R72 independent compiled-implementation audit, no producer invocation.
ELF reads select headers/symbols/relocs/code and old known RO only. The136B
initializer payload is never selected/decoded; whole-artifact hashes are opaque.
"""
import argparse,collections,hashlib,json,pathlib,re,struct,sys
OWN=pathlib.Path(__file__).resolve().parent
W=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
R=OWN.parent;P=W/'apk-analysis/tsl9-function-hardware/seventy-first-round';M=R/'model-root/experiments/tsl9-contract-model'
OLD=R/'prior-product/experiments/tsl9-contract-model';D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
NAME='tsl9_runtime_unported_87c4';RAM='__tsl9_ram_2000bdf8';CONST='__tsl9_ble_const_19a78'
PAIRS=[(0x8870,0x8874,'__tsl9_ble_state'),(0x88ba,0x88be,RAM),(0x891c,0x8920,'__tsl9_ble_state'),(0x8934,0x8938,RAM),(0x8a2a,0x8a2e,CONST)]
GUARDS={}
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h)
 GUARDS[str(p)]=h;return p
def read(p,expected=None):return json.loads(pin(p,expected).read_text('utf-8-sig'))

class ELF:
 def __init__(self,path):
  self.path=pathlib.Path(path);self.payload_sections_selected=set()
  h=self.at(0,64);assert h[:6]==b'\x7fELF\x01\x01'and struct.unpack_from('<HH',h,16)==(1,243)
  off=struct.unpack_from('<I',h,32)[0];sz,n,names=struct.unpack_from('<HHH',h,46);assert sz==40
  b=self.at(off,n*40);self.sections=[struct.unpack_from('<10I',b,i*40)for i in range(n)]
  ns=self.sections[names];strings=self.at(ns[4],ns[5])
  text=lambda b,o:b[o:b.index(0,o)].decode('ascii')
  self.section_names=[text(strings,s[0])for s in self.sections];self.symbols=[];self.tables={}
  for i,s in enumerate(self.sections):
   if s[1]!=2:continue
   assert s[9]==16;data=self.data(i);ss=self.sections[s[6]];st=self.at(ss[4],ss[5]);rows=[]
   for q in range(0,len(data),16):
    name,v,z,info,other,idx=struct.unpack_from('<IIIBBH',data,q)
    row=dict(name=text(st,name),value=v,size=z,type=info&15,binding=info>>4,visibility=other&3,index=idx)
    rows.append(row);self.symbols.append(row)
   self.tables[i]=rows
  self.functions={s['name']:s for s in self.symbols if s['index']and s['type']==2 and s['size']and s['name']}
  self.physical={(s['index'],s['value'],s['size'])for s in self.functions.values()}
 def at(self,off,n):
  with self.path.open('rb')as f:f.seek(off);b=f.read(n)
  assert len(b)==n;return b
 def data(self,i):
  name=self.section_names[i]if hasattr(self,'section_names')else''
  assert name not in('.tsl9_runtime_initializer','.rodata.tsl9_init_image')and self.sections[i][1]!=8,('payload not admitted',name)
  self.payload_sections_selected.add(name);s=self.sections[i];return self.at(s[4],s[5])
 def named(self,n):
  x=[s for s in self.symbols if s['name']==n];assert len(x)==1,n;return x[0]
 def body(self,s):
  sec=self.sections[s['index']];assert sec[2]&4 and s['value']+s['size']<=sec[5]
  return self.data(s['index'])[s['value']:s['value']+s['size']]

def mapping(e,c,output=False,memory=None):
 m=collections.defaultdict(list)
 for g in c['groups']:
  if g['kind']=='code':
   for r in g['members']:
    f=e.named(r['name']);assert f['size']==r['bytes'];m[f['index']].append((f['value'],f['size'],r['original_va']))
  else:
   r=g['members'][0];i=e.section_names.index(g['output_section']if output else r['input_section']);m[i]=[(0,r['bytes'],r['original_va'])]
 if memory:
  for k in('ram','initializer'):
   r=memory[k];m[e.section_names.index(r['output_section'])]=[(0,r['bytes'],r['origin'])]
 return m
def origin(e,m,index,value):
 if index==65521:return value
 assert index in m,(index,e.section_names[index]);rs=sorted(m[index])
 for v,n,a in rs:
  if v<=value<v+n:return a+value-v
 v,n,a=rs[-1]
 if value==v+n:return a+n
 assert len(rs)==1;return a+value-v
def relocations(e,m):
 out=[]
 for i,s in enumerate(e.sections):
  if s[1]!=4:continue
  assert s[9]==12
  b=e.data(i)
  for off in range(0,len(b),12):
   pc,info,add=struct.unpack_from('<IIi',b,off);sym=e.tables[s[6]][info>>8];kind=info&255;place=origin(e,m,s[7],pc)
   if not sym['index']:target=('U',sym['name'],add)
   elif sym['type']==3:target=('D',origin(e,m,sym['index'],sym['value']+add))
   else:target=('D',origin(e,m,sym['index'],sym['value'])+add)
   out.append((place,kind,target))
 return sorted(out,key=repr)
def normalize(b):
 b=bytearray(b)
 for hi,lo,_ in PAIRS:
  for pc,mask in((hi,0xfff),(lo,0xfffff)):
   off=pc-0x87c4;w=struct.unpack_from('<I',b,off)[0];struct.pack_into('<I',b,off,w&mask)
 return bytes(b)
def elf_receipt(q):
 assert q['passed']and not q.get('native_bin',False)and not q.get('linked_image',False)
 pin(q['object'],q['object_sha256']);assert pathlib.Path(q['object']).stat().st_size==q['object_bytes'];return ELF(q['object'])
def audit():
 pin(__file__);pin(sys.executable)
 sealed=R/'independent-callback-contract';f=read(sealed/'final-audit.json','6d88c949350435a1742550a6b23e109bd2fda4f919086d9fbb46ecbec922040a')
 for r in f['members']:pin(sealed/r['file'],r['sha256'])
 historical=read(R/'prior-product/export-manifest.json','699cfc16fcfe0b769b7ad9b8819dbd7578010953d0fbc7af0f0d1bdbf2859854')
 assert(historical['round'],len(historical['files']),historical['source_model_inputs'])==(71,400,264)
 c=read(M/'layout/known-runtime-layout.json');oc=read(OLD/'layout/known-runtime-layout.json')
 a=read(M/'layout/runtime-memory.json');oa=read(OLD/'layout/runtime-memory.json')
 assert len(a['aliases'])==38 and len(oa['aliases'])==37
 assert [x for x in a['aliases']if x['name']!=RAM]==oa['aliases']
 sources=[]
 for name,n,digest,append in(('target_ble_platform.c',27660,'200e6f3fce3e448c1480c7c25b3a52d972f2921077a1df82861fcfc157725de8',15960),('target_runtime_memory.c',6778,'83b93a5a104b6301bf780de5925ba664a950d9ea4b014b7f6457870f69dea4ad',245)):
  old=pin(OLD/'src'/name,digest);new=pin(M/'src'/name)
  assert old.stat().st_size==n and new.stat().st_size==n+append
  with new.open('rb')as src:prefix=hashlib.sha256(src.read(n)).hexdigest()
  assert prefix==digest;sources.append(dict(name=name,prior_bytes=n,prefix_SHA256=digest,appended_bytes=append,whole_source_prefix_equal=True,initializer_not_parsed=True))
 cap=read(R/'callback87c4-code.json','a55d6fb34bff27c6231870a05f3520293be7b5fcb09a9e536cffd67e5380ae5a')
 raw=bytes.fromhex(''.join(q['bytes']for q in cap['rows']));assert len(raw)==632 and hashlib.sha256(raw).hexdigest()=='71282c060369bb59e3914b9f28f1fdf97f40c9800c18ac1d2c8d0dc85a01cd4b'
 records=[]
 for lang in('c','cpp'):
  q={k:read(R/f'{k}-{lang}.json')for k in('unit','platform','layout','memory','host')}
  oldq=read(P/f'destination-image-platform-native-{lang}.json');oldmemq=read(P/f'destination-image-memory-relocatable-{lang}.json')
  old,oldmem=elf_receipt(oldq),elf_receipt(oldmemq)
  unit,now,lay,mem=(elf_receipt(q[k])for k in('unit','platform','layout','memory'))
  for e in(unit,now,lay,mem):
   s=e.named(NAME);assert(s['type'],s['binding'],s['visibility'],s['size'])==(2,1,0,632)and normalize(e.body(s))==normalize(raw)
  assert len(old.physical)==285 and len(old.functions)==329
  assert set(now.functions)==set(lay.functions)==set(mem.functions)==set(old.functions)|{NAME}
  assert len(now.physical)==len(lay.physical)==len(mem.physical)==286 and len(now.functions)==330
  for n,s in old.functions.items():
   for e in(now,lay,mem):
    t=e.named(n);assert all(s[k]==t[k]for k in('size','type','binding','visibility'))and old.body(s)==e.body(t)
  assert len(unit.functions)==6 and all(unit.body(s)==now.body(now.named(n))for n,s in unit.functions.items())
  oldRO=0
  for g in oc['groups']:
   if g['kind']!='readonly':continue
   r=g['members'][0];i=old.section_names.index(r['input_section']);b=old.data(i);assert len(b)==r['bytes'];oldRO+=len(b)
   for e,output in((now,False),(lay,True),(oldmem,True),(mem,True)):
    j=e.section_names.index(g['output_section']if output else r['input_section']);assert e.data(j)==b
  assert oldRO==1441
  for e in(oldmem,mem):
   for k,t,flags,size in(('ram',8,3,35152),('initializer',1,2,136)):
    row=a[k];s=e.sections[e.section_names.index(row['output_section'])];assert(s[1],s[2],s[3],s[5],s[8])==(t,flags,0,size,4)
  for x in oa['aliases']:
   s,t=oldmem.named(x['name']),mem.named(x['name']);assert all(s[k]==t[k]for k in('value','size','type','binding','visibility'))
  idx=mem.section_names.index(a['ram']['output_section']);point=mem.named(RAM)
  assert(point['index'],point['value'],point['size'],point['type'],point['binding'],point['visibility'])==(idx,32248,0,0,1,0)
  for x in a['aliases']:
   s=mem.named(x['name']);row=a[x['section']];j=mem.section_names.index(row['output_section'])
   assert(s['index'],s['value'],s['size'],s['type'])==(j,x['offset'],x['bytes'],x['type'])
  maps=[mapping(old,oc),mapping(now,c),mapping(lay,c,True),mapping(oldmem,oc,True,oa),mapping(mem,c,True,a)]
  br,nr,lr,omr,mr=[relocations(e,m)for e,m in zip((old,now,lay,oldmem,mem),maps)]
  incoming={(pc,23,('U',NAME,0))for pc in(0x8ed0,0x8f5a,0x8f6c)}
  added=[]
  for hi,lo,sym in PAIRS:added.extend([(hi,23,('U',sym,0)),(lo,24,('D',hi))])
  translate=lambda rs:[(pc,t,('D',0x87c4)if(pc,t,x)in incoming else x)for pc,t,x in rs]
  defs={x['name']:x['origin']for x in a['aliases']}
  ma=[(pc,t,('D',defs[x[1]]+x[2])if x[0]=='U'and x[1]in defs else x)for pc,t,x in added]
  assert all(br.count(x)==omr.count(x)==1 for x in incoming)
  assert sorted(translate(br)+added,key=repr)==nr==lr
  assert sorted(translate(omr)+ma,key=repr)==mr and len(nr)==len(mr)==1840
  assert sorted(x for x in nr if 0x87c4<=x[0]<0x8a3c)==sorted(added)
  und=lambda e:{s['name']for s in e.symbols if s['name']and not s['index']}
  assert len(und(old))==217 and len(und(now))==218 and und(now)==und(lay)==und(old)-{NAME}|{RAM,CONST}
  assert len(und(oldmem))==len(und(mem))==180 and und(mem)==und(oldmem)-{NAME}|{CONST}and RAM not in und(mem)
  assert q['memory']['aliases_bound']==38 and q['memory']['strict_undefined_fatal']==180 and q['memory']['strict_final_link_rejected']and not q['memory']['stack_top_bound']
  diag=pin(q['memory']['strict_diagnostic'],q['memory']['strict_diagnostic_sha256'])
  missing=set(re.findall(r'undefined symbol: ([^\r\n]+)',diag.read_text('utf-8')));assert missing==und(mem)and CONST in missing
  parts=lambda r:collections.Counter(x['object_sha256']for x in r['components'])
  assert len(q['platform']['components'])==34 and sum((parts(oldq)&parts(q['platform'])).values())==33
  for x in q['platform']['components']:pin(x['object'],x['object_sha256'])
  h=q['host'];assert h['passed']and h['exit_code']==0 and h['result']['checks']==2540 and h['result']['failures']==0
  pin(h['exe'],h['exe_sha256'])
  selected=set().union(*(e.payload_sections_selected for e in(old,oldmem,unit,now,lay,mem)))
  assert not selected&{'.tsl9_runtime_initializer','.rodata.tsl9_init_image'}
  records.append(dict(language=lang,artifacts={k:dict(path=q[k]['object'],bytes=q[k]['object_bytes'],sha256=q[k]['object_sha256'])for k in('unit','platform','layout','memory')},
   independent=dict(old_physical_bodies_preserved=285,old_FUNC_names_preserved=329,physical=286,FUNC_names=330,
    old_RO_bytes_equal=1441,initializer_section_metadata_bytes=136,initializer_payload_individually_read_or_hashed=False,
    old_RAM_symbols_preserved=37,total_bindings=38,new_RAM_point_offset=32248,new_RAM_point_type=0,new_RAM_point_size=0,
    incoming_HI_U_to_D=3,new_own_HI_LO_pairs=5,relocations=1840,baseline_UND=218,memory_UND=180,
    strict_diagnostic_UND_matches_actual_ELF=True,old_component_raw_SHA_preserved=33),
   retained_producer=dict(host_checks=2540,host_exe_identity_verified=True,host_executed_by_this_worker=False,
    opaque_initializer_preserved_claim=q['memory'].get('opaque_initializer_preserved'),initializer_payload_equality_not_independently_selected=True)))
 assert all(sha(p)==h for p,h in GUARDS.items())
 out=dict(schema='R72-independent-actual-implementation-review',passed=True,findings=[],target_ready=False,
  phase='workspace-stage actual ET_REL audit; historical baseline bound to R72/prior-product, delivery not certified',
  historical_baseline=dict(round=71,files=400,model_inputs=264,manifest_sha256='699cfc16fcfe0b769b7ad9b8819dbd7578010953d0fbc7af0f0d1bdbf2859854'),
  sources_sha256=GUARDS,source_prefixes=sources,languages=records,
  limits=['opaque136B initializer only section metadata, unchanged whole-source prefix and whole-artifact producer identity checked; payload was not separately selected or decoded',
   'host suite equality retained from existing receipts; executable was hashed but never run',
   '180 UND remain fatal; no resident ROM ABI/callback invocation/physical provider/final BIN claim'],
  safety=dict(new_original_BIN_or_canonical_or_initializer_payload_or_descriptor_read=False,compiled=False,linked=False,target_executed=False,
   emulated=False,network=False,hardware=False,parentstage_product_oldseal_or_helper_modified=False))
 path=OWN/'review.json';assert not path.exists();path.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(path),bytes=path.stat().st_size,sha256=sha(path),findings=0,target_ready=False)))

def seal():
 names=['auditor.py','review.json','README.md'];assert set(x.name for x in OWN.iterdir())==set(names)
 r=json.loads((OWN/'review.json').read_text('utf-8'));assert r['passed']and r['findings']==[]and r['target_ready']is False
 for p,h in r['sources_sha256'].items():assert sha(p)==h,(p,'input drift')
 b=(D/'export-manifest.json').read_bytes();live=json.loads(b)
 snapshot=dict(round=live['round'],files=len(live['files']),model_inputs=live['source_model_inputs'],manifest_sha256=hashlib.sha256(b).hexdigest(),delivery_verified_by_this_review=False)
 members=[dict(file=n,path=str(OWN/n),bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
 out=dict(schema='R72-independent-implementation-final-audit',passed=True,sealed=True,findings=[],target_ready=False,
  phase=r['phase'],historical_baseline=r['historical_baseline'],live_product_snapshot_at_seal=snapshot,
  members=members,source_guards=r['sources_sha256'],languages=r['languages'],limitations=r['limits'],safety=r['safety'],
  old_six_file_contract_seal_unchanged=True,non_build_file_count=4,seal_policy='Four files total, stop writes after immediate receipt readback')
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(p.read_text('utf-8'))==out and set(x.name for x in OWN.iterdir())==set(names+['final-audit.json'])
 assert all(sha(x['path'])==x['sha256']for x in members)
 print(json.dumps(dict(passed=True,sealed=True,target_ready=False,path=str(p),bytes=p.stat().st_size,sha256=sha(p),files=4,live_snapshot=snapshot)))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--seal',action='store_true');a=p.parse_args();seal()if a.seal else audit()
