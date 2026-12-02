"""R73 capture-only callback contract; static decode, never target execution.
No original BIN/canonical/data/ROM or new downstream body is opened.
"""
import hashlib,json,pathlib,runpy,sys
OWN=pathlib.Path(__file__).resolve().parent
W=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
R=OWN.parent;P=W/'apk-analysis/tsl9-function-hardware/seventy-second-round'
D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');GUARDS={}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h)
 GUARDS[str(p)]=h;return p
def read(p,expected=None):return json.loads(pin(p,expected).read_text('utf-8-sig'))

def main():
 pin(__file__);pin(sys.executable)
 m=read(D/'export-manifest.json','1a4aec9ab80b05e4715f1fa09a66d464c98c5a0293116958da8c7a6632a98751')
 assert(m['round'],len(m['files']),m['source_model_inputs'])==(72,403,264)
 v=read(D/'verification-local.json','d825dd35fa76aba15898ec3e569f1e6d2f643e129e54fc15a5dc2fb2f354b3a4');assert v['passed']and v['memory_layer_undefined']==180
 prior=P/'independent-callback-contract';f=read(prior/'final-audit.json','6d88c949350435a1742550a6b23e109bd2fda4f919086d9fbb46ecbec922040a')
 h=next(x['sha256']for x in f['members']if x['file']=='analyze.py');pin(prior/'analyze.py',h)
 U=runpy.run_path(str(prior/'analyze.py'));edge=U['edge'];memory=U['memory'];sx=U['sx']
 cap=read(R/'callback-cluster-code.json','244ae8694cfd71fb9f12cee7fdb879a95ede78bf0c4ff8cc7cdf401eaf4beddf')
 assert cap['passed']and cap['total_code_bytes']==470 and cap['total_instructions']==164
 expected=[(0x13b5c,0x13be8,140,46,'2b42b085403437c308cdaf8d5189508ddb1ca4ebe0ebc7fef2eeced5062823a4'),
  (0x16c6c,0x16d22,182,65,'e6aa1d9a8c8fd1055229ca02035517e9332ea8231ac22c81c7fc8c26aed656df'),
  (0x170e2,0x17176,148,53,'dbce3ebd77a8e1d30fe9dd85e6eb119633b0e2b8ef1b23cad3b0479610de7c67')]
 funcs=[];alltransfers=[];allpairs=[]
 for f,(start,end,n,ops,digest)in zip(cap['callbacks'],expected):
  assert(f['start'],f['end_exclusive'],f['bytes'],f['instructions'])==(start,end,n,ops)
  raw=b''.join(bytes.fromhex(q['bytes'])for q in f['rows']);assert len(raw)==n and hashlib.sha256(raw).hexdigest()==f['raw_scope_sha256']==digest
  pc=start;by={q['addr']:q for q in f['rows']};succ={};transfers=[];mem=[];pairs=[]
  for i,q in enumerate(f['rows']):
   assert q['addr']==pc and len(bytes.fromhex(q['bytes']))==q['size'];b=bytes.fromhex(q['bytes']);e=edge(pc,b);z=memory(b)
   if e:transfers.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],opcode=q['opcode'],**e))
   if z:mem.append(dict(pc=pc,opcode=q['opcode'],**z))
   if e and e['kind']=='conditional':ns=[e['target'],pc+q['size']]
   elif e and e['kind']=='direct':ns=[pc+q['size']]if e['rd']==1 else[e['target']]if start<=e['target']<end else[]
   elif e and e['kind']=='indirect'and e['rd']==0:ns=[]
   else:ns=[pc+q['size']]
   assert all(a in by for a in ns);succ[pc]=ns
   w=int.from_bytes(b,'little')
   if len(b)==4 and w&127==23:
    lo=f['rows'][i+1];lw=int.from_bytes(bytes.fromhex(lo['bytes']),'little');op=lw&127;reg=(w>>7)&31
    assert lo['addr']==pc+4 and lo['size']==4 and op in(3,19)and(lw>>15)&31==reg
    if op==19:assert(lw>>12)&7==0
    else:assert(lw>>12)&7==5
    target=(pc+(w&0xfffff000)+sx(lw>>20,12))&0xffffffff
    pairs.append(dict(HI_pc=pc,LO_pc=lo['addr'],HI_register=reg,LO_form='I-load-LHU'if op==3 else'I-address-ADDI',
     use='read'if op==3 else'address',access_bytes=2 if op==3 else 0,original_target=target,HI_type=23,LO_type=24,own_anchor_required=True))
   pc+=q['size']
  assert pc==end and len(by)==ops
  seen=set();todo=[start]
  while todo:
   a=todo.pop()
   if a in seen:continue
   seen.add(a);todo.extend(succ[a])
  assert seen==set(by)
  edges=[[a,b]for a,ns in succ.items()for b in ns]
  assert sorted(edges)==sorted(f['edges'])
  funcs.append(dict(start=start,end_exclusive=end,bytes=n,instructions=ops,raw_scope_sha256=digest,rows=f['rows'],
   CFG=dict(nodes=ops,edges=edges,edge_count=len(edges),all_reachable=True,abstraction='calls return; external rd0 tails terminal'),
   transfers=transfers,memory=mem,PC_pairs=pairs))
  alltransfers+=transfers;allpairs+=pairs
 assert len(funcs)==3 and sum(x['bytes']for x in funcs)==470 and sum(x['instructions']for x in funcs)==164
 external_direct=[q for f in funcs for q in f['transfers']if q['kind']=='direct'and not f['start']<=q['target']<f['end_exclusive']]
 assert len(external_direct)==18 and all(q['size']==4 for q in external_direct)
 assert sum(q['rd']==1 for q in external_direct)==16 and sum(q['rd']==0 for q in external_direct)==2
 assert[(q['pc'],q['target'])for q in external_direct if q['rd']==0]==[(0x13bb2,0x9102),(0x13bd6,0x13160)]
 ind=[q for q in alltransfers if q['kind']=='indirect'and q['rd']==1];assert len(ind)==1 and ind[0]['pc']==0x16d1e and ind[0]['size']==2
 assert[(q['HI_pc'],q['LO_pc'],q['original_target'])for q in allpairs]==[(0x13b66,0x13b6a,0x2000c792),(0x13b70,0x13b74,0x2000c790),(0x13ba8,0x13bac,0x13160)]
 by={q['addr']:q for f in funcs for q in f['rows']}
 keys={0x13b60:'jal ra, 0x133fa',0x13b84:'beqz a4, 0x13b9c',0x13b9c:'beqz a0, 0x13bb6',
  0x13bc8:'bleu a5, a4, 0x13bda',0x13bce:'sw a0, 344(gp)',0x16c82:'andi a5, a5, 255',
  0x16cbe:'andi a5, a5, 255',0x16ca8:'bnez a0, 0x16c90',0x16cee:'beqz a5, 0x16c94',
  0x170f2:'jal ra, 0x16f4a',0x170fa:'lw a5, 0(a5)',0x17106:'andi s1, s1, 15',
  0x17114:'bne a0, a5, 0x17126',0x17122:'andi s1, a5, 255',0x17160:'beqz a0, 0x1714e'}
 for pc,op in keys.items():assert by[pc]['opcode']==op
 # Retained initializer callers supply the three addresses; no new helper body.
 callers=[]
 for lang in('c','cpp'):
  rp=P/f'destination-image-platform-native-{lang}.json';r=read(rp);assert r['passed']
  for target,caller in((0x13b5c,0x17048),(0x16c6c,0x16dac),(0x170e2,0x17176)):
   found=[]
   for key,rs in r.items():
    if not(key.endswith('_bodies')and isinstance(rs,list)):continue
    for j,b in enumerate(rs):
     if not isinstance(b,dict)or b.get('original_va')!=caller:continue
     for k,q in enumerate(b.get('pc_relative_pairs',[])):
      if q['original_target']==target:found.append(dict(language=lang,caller=caller,HI_pc=caller+q['hi_offset'],LO_pc=caller+q['lo_offset'],
       record=q,receipt=str(rp),pointer=f'/{key}/{j}/pc_relative_pairs/{k}'))
   assert len(found)==1 and found[0]['record']['anchor_verified'];callers+=found
   assert found[0]['record']['symbol']in r['undefined_symbols']
 assert all(sha(p)==h for p,h in GUARDS.items())
 out=dict(schema='R73-independent-initializer-callback-contract',passed=True,
  baseline=dict(round=72,files=403,model_inputs=264,memory_layer_UND=180,manifest_sha256=GUARDS[str(D/'export-manifest.json')],verification_sha256=GUARDS[str(D/'verification-local.json')]),
  sources_sha256=GUARDS,capture=dict(path=str(R/'callback-cluster-code.json'),sha256=GUARDS[str(R/'callback-cluster-code.json')],bytes=470,instructions=164),
  functions=funcs,external_direct_transfers=external_direct,indirect_calls=ind,PC_pairs=allpairs,retained_caller_address_references=callers,
  decode_scope='control immediates, memory widths/registers/offsets and PCpairs independently decoded; other arithmetic mnemonics retained from capture',
  expected_native=dict(not_compiled=True,three_callback_JAL17_relocations=18,HI23=3,LO24=3,total_three_callback_symbolic_relocations=24,
   direct_target_addresses=sorted({x['target']for x in external_direct}),callee_bodies_not_followed=True),
  discovery_note=dict(initial_metadata_query_expected_rows_at_top_level=True,actual_container='callbacks',query_wrote_files=False,producer_or_capture_modified=False),
  safety=dict(new_original_BIN_canonical_data_ROM_or_downstream_body_read=False,compiled=False,target_executed=False,emulated=False,
   network=False,hardware=False,product_parentstage_oldseal_or_helpers_modified=False))
 path=OWN/'static-evidence.json';assert not path.exists();path.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(path),bytes=path.stat().st_size,sha256=sha(path),code_bytes=470,instructions=164,
  callback_summary=[dict(start=hex(x['start']),nodes=x['CFG']['nodes'],edges=x['CFG']['edge_count'])for x in funcs],JAL17=18,call_rd1=16,tail_rd0=2,indirect_calls=1,PCpairs=3)))
if __name__=='__main__':main()
