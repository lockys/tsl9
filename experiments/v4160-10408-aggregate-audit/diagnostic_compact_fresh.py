#!/usr/bin/env python3
"""Offline selected-link experiment. Temporary ELF files are not firmware."""
import argparse, hashlib, json, re, runpy, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / 'experiments'
SIX = EXP / 'v4160-six-leaf-aggregate'
RUN = SIX / 'run-01'
SEVEN = EXP / 'v4160-seven-leaf-aggregate'
SEVEN_RUN = SEVEN / 'run-normal'
EIGHT_RUN = EXP / 'v4160-eight-leaf-aggregate/run-fresh-audit-20261115-01'
FOUR = EXP / 'v4160-four-leaf-pic-aggregate/run-01'
PINS = {
 'v4160-six-leaf-aggregate/audit.py':'da810a6e5b61a1c77d28bda22936323b236199d72ac3b59b1b8af4e9b3c04df9',
 'v4160-four-leaf-pic-aggregate/audit.py':'26a0835f0168798914919a609740e1bb33ca513745646f96a339ea4406d8897f',
 'v4160-four-leaf-pic-link/probe.py':'c681b0eb6c9098b31b5d918c9aaa3174ecf6b650a4f2bf7524ad0ef17e4d9d14',
 'v4160-four-leaf-relax-ab/probe.py':'cc7894026feb65cffabb2d69a021e8585785d553b6f8cc93c8a8519c00294a2a',
 'v4160-six-leaf-aggregate/run-01/tree/src/native/tx_candidate/postpass/elf32.py':'00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
 'v4160-four-leaf-pic-aggregate/run-01/tree/src/native/tx_candidate/postpass/elf32.py':'00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
 'v4160-four-leaf-pic-aggregate/run-01/tree/src/compact-layout.json':'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
 'v4160-four-leaf-pic-aggregate/run-01/reference.bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
 'v4160-six-leaf-aggregate/run-01/reference.bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
OBJECTS = {'six': {'candidate-aliases-c':'9a5368213d2e66aa87b9d79de0915808d4c372925b5ed3691f341b36d888a19e','candidate-aliases-cpp':'206ff24c6a2a6f85cb701391f7b6860cad70d3896cb3417f701864b8d0f50000','unplaced-c':'23487ceb83acf8b34a9748d6731e55c332dc0de347e03849e2023d49b14f961e','unplaced-cpp':'f082f6664f0bf544cb139f6a2aff2fdf741a305c5d542b1923e5005e680b705f'},
 'four': {'candidate-aliases-c':'3120c2b0d8fd51939cb478e1f229bbf51e929153bb192c935ce8119d61ad6dc2','candidate-aliases-cpp':'48c18b1137f37078c288fbd76d12ef6cd56c7ed9e4b0aa240d7884b61bd73d17','unplaced-c':'9257daa74aa374e6389b10c8d1027733f71e2b08bd69e7d47504564e3a99ce24','unplaced-cpp':'3be9b3029457a92797186b4a3f3f568c96ff3f4abc30bbfff3639b88c48a3ba0'}}
PINS['v4160-seven-leaf-aggregate/run-normal/tree/src/native/tx_candidate/postpass/elf32.py']='00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
PINS.update({'v4160-seven-leaf-aggregate/audit.py':'aa29a26f39aeb6d19f932ecf1816d044932b72502318615ba45e00a06173cc20', 'v4160-seven-leaf-aggregate/probe.py':'663aea179d535e9e39c7527608cadf85a221f64f4bc46df452576c6290828d45', 'v4160-d754-pure-c/leaf.c':'006c12006fe3e77e5f57789c7a8eb7e2d378e6a61265ad9163924f091b9fba53'})
OBJECTS['seven']={'candidate-aliases-c':'13510b3a3f28de73aaacdaa7d8d23eb962b1a9d7dd2dc20aabcc0e1b1de87058','candidate-aliases-cpp':'8b498700ff23f42d10383a87b4cef562b08b5c6db8c81c31077f395672be507f','unplaced-c':'e74f1a46c80c3454b88105c1a127b3b1795144d1b0d8ae029a8523abec166eb6','unplaced-cpp':'b376e8f29d5872ae4590c24e661b5a093be4dcb140470c093ef197120df91502'}
OBJECTS['eight']={'candidate-aliases-c': 'b141de29dccd8af198d4cbe38af122130926e6cf5c2d1539af34177c9e79fee8', 'candidate-aliases-cpp': 'ac8428cb0fec3108a8953bb383ac4de58d9025b184a6de782a0a6d56d9ed505f', 'unplaced-c': '4b030344c9d14a8f1ebc0854740f1741054446e5c90b06b83180b5a7ee5f60c5', 'unplaced-cpp': '60805a406e263e18be992acd21e04b6c3a953f3b1ae5c2e87c897265b28f794c'}
def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok, msg):
 if not ok: raise ValueError(msg)
def obj(root, name): return root / 'aggregate' / ('NOT-FLASHABLE-'+name+'.o')
def compare_original(snapshot, reference):
 diffs=[]
 for section_name, (_, start, size, data) in snapshot.items():
  expected=reference[start-0x8000:start-0x8000+size]
  need(start>=0x8000 and len(expected)==size and len(data)==size,'original BIN range')
  indexes=[i for i,(actual,original) in enumerate(zip(data,expected)) if actual!=original]
  if indexes:
   diffs.append({'section':section_name,'start':start,'count':len(indexes),
                 'first_address':start+indexes[0],'last_address':start+indexes[-1],
                 'bytes':[{'address':start+i,'candidate':data[i],'original':expected[i]} for i in indexes]})
 return {'different_bytes':sum(d['count'] for d in diffs), 'different_sections':len(diffs), 'sections':diffs}
def check_10408_original_sections(snapshot, reference):
 for name,start,size in (('.text.tsl9_events_139a6',0x139a6,8),
                         ('.text.tsl9_state_leaf_entry_10408',0x10408,6)):
  need(name in snapshot,'original section missing '+name)
  _,actual_start,actual_size,data=snapshot[name]
  need((actual_start,actual_size,len(data))==(start,size,size),'original section placement '+name)
  expected=reference[start-0x8000:start-0x8000+size]
  need(len(expected)==size and data==expected,'original section bytes '+name)

def main():
 p=argparse.ArgumentParser(); p.add_argument('--linker',required=True,type=Path); a=p.parse_args()
 result={'passed':False,'modes':{},'eight_et_rel_audit':'eight ET_REL NOT AUDITED; seven audit applies only to seven objects', 'audit_subprocesses':{}}
 try:
  for path,pin in PINS.items(): need(sha((EXP/path).read_bytes())==pin,'pin: '+path)
  for label,root in [('six',RUN),('four',FOUR),('seven',SEVEN_RUN),('eight',EIGHT_RUN)]:
   for name,pin in OBJECTS[label].items(): need(sha(obj(root,name).read_bytes())==pin,'pin: '+label+'/'+name)
  ld=a.linker.resolve(); result['linker']=str(ld); result['linker_sha256']=sha(ld.read_bytes())
  result['linker_version']=subprocess.run([str(ld),'--version'],capture_output=True,text=True,check=True).stdout.strip()
  def run_audit(label, script, work):
   with tempfile.TemporaryDirectory() as td:
    marker=Path(td)/'optimize.json'
    wrapper='import json,runpy,sys; from pathlib import Path; Path(sys.argv[1]).write_text(json.dumps(sys.flags.optimize)); sys.argv=sys.argv[2:]; runpy.run_path(sys.argv[0],run_name="__main__")'
    cmd=[sys.executable,'-'+'O'*sys.flags.optimize] if sys.flags.optimize else [sys.executable]
    cmd+=['-B','-c',wrapper,str(marker),str(script),'--work',str(work)]
    r=subprocess.run(cmd,capture_output=True,text=True)
    record={'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'child_optimize':json.loads(marker.read_text()) if marker.exists() else None}
    result['audit_subprocesses'][label]=record
    need(record['child_optimize']==sys.flags.optimize, label+' child optimize')
    need(r.returncode==0 and r.stderr=='',label+' audit failed or unexpected stderr')
    return json.loads(r.stdout)
  result['six_audit']=run_audit('six',SIX/'audit.py',RUN)
  result['seven_partial_audit']=run_audit('seven',SEVEN/'audit.py',SEVEN_RUN)
  base=runpy.run_path(str(EXP/'v4160-four-leaf-pic-link/probe.py'))
  ab=runpy.run_path(str(EXP/'v4160-four-leaf-relax-ab/probe.py'))
  ELF=runpy.run_path(str(FOUR/'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
  # Independently audit the exact seven/eight input objects before linking.
  import importlib.util
  audit_path=ROOT/'experiments/v4160-10408-aggregate-audit/audit_saved.py'
  audit_sha=sha(audit_path.read_bytes())
  audit_spec=importlib.util.spec_from_file_location('bounded_10408_audit', audit_path)
  audit=importlib.util.module_from_spec(audit_spec); audit_spec.loader.exec_module(audit)
  result['eight_et_rel_audit']='bounded audit: alloc sections, symbols, nonleaf and leaf relocations; not provenance or complete ELF validation'
  result['audit_sha256']=audit_sha
  W=dict(base['W'],address_witness=0x200040e8,load_witness=0x20004115,d754_witness=0x200040fc,tsl9_witness_10408=0x20004052)
  result['expected_witnesses']=W
  mapping=json.loads((FOUR/'tree/src/compact-layout.json').read_text()); ref=(FOUR/'reference.bin').read_bytes()
  with tempfile.TemporaryDirectory(prefix='six-link-') as td:
   tmp=Path(td)
   for mode in ('c','cpp'):
    old=obj(SEVEN_RUN,'candidate-aliases-'+mode); new=obj(EIGHT_RUN,'candidate-aliases-'+mode)
    input_files=[obj(root,stage+'-'+mode) for root in (SEVEN_RUN,EIGHT_RUN) for stage in ('unplaced','candidate-aliases')]
    input_hashes={str(path):sha(path.read_bytes()) for path in input_files}
    for stage in ('unplaced','candidate-aliases'):
     audit.check(ELF(obj(EIGHT_RUN,stage+'-'+mode)),ELF(obj(SEVEN_RUN,stage+'-'+mode)),stage=='candidate-aliases')
    selected=[]
    for s in ELF(obj(FOUR,'candidate-aliases-'+mode)).sections:
     if not (s['flags'] & 2 and s['size']) or s['type']==8 or s['name'] in mapping['exclude_sections']: continue
     m=re.search(r'_([0-9a-f]+)$',s['name'])
     if s['name'] in mapping['exceptions']: start=mapping['exceptions'][s['name']]
     elif m: start=int(m[1],16)
     else: continue
     end=start+s['size']
     if not 0x8000 <= start < end <= 0x1ac00: continue
     need(all(end<=lo or start>=hi for lo,hi in ((0x14056,0x14c8a),(0x1a69c,0x1a6a0))),'excluded range')
     need(re.fullmatch(r'[.A-Za-z0-9_]+',s['name']),'section name')
     selected.append((start,end,s['name']))
    selected.sort()
    need(len(selected)==mapping['expected_sections']==6266 and sum(b-a for a,b,_ in selected)==mapping['expected_bytes']==73672 and len({n for _,_,n in selected})==len(selected) and all(b<=c for (_,b,_),(c,_,_) in zip(selected,selected[1:])), 'layout coverage')
    replacement={0xd190:'.leaf_d190',0xf992:'.leaf_f992',0xd754:'.leaf_d754'}
    def script(six):
     lines=['OUTPUT_ARCH(riscv)','PHDRS { evidence PT_NULL FLAGS(0); }','SECTIONS {']
     lines += [f' .output_{i} 0x{start:x} : SUBALIGN(1) {{ KEEP(*({replacement.get(start,name)})) }} :NONE' for i,(start,_,name) in enumerate(selected)]
     lines += [' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }','}']
     path=tmp/(mode+str(six)+'.ld'); path.write_text('\n'.join(lines)+'\n'); return path
    scripts={False:script(False),True:script(True)}
    def link(tag, six, flags, witnesses, gp=0x20004000):
     dest=tmp/(mode+tag+'.elf'); cmd=[str(ld),'--no-undefined',*flags,'--error-limit=0','-T',str(scripts[six]),str(new if six else old),'--defsym=__global_pointer$='+hex(gp),*['--defsym='+k+'='+hex(v) for k,v in witnesses.items()],'-o',str(dest)]
     return subprocess.run(cmd,capture_output=True,text=True),dest
    def missing(r): return set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)',r.stderr))
    strict,_=link('strict',True,['--no-relax'],{})
    entry={'strict_undefined':sorted(missing(strict))}; result['modes'][mode]=entry
    need(strict.returncode!=0 and missing(strict)==set(W),'strict undefined inventory: '+strict.stderr)
    for name in ('address_witness','load_witness','d754_witness','tsl9_witness_10408'):
     r,_=link('missing'+name,True,['--no-relax','--no-check-sections'],{k:v for k,v in W.items() if k!=name})
     entry.setdefault('missing_diagnostics',{})[name]={'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
     leaf={'address_witness':'d190','load_witness':'f992','d754_witness':'d754','tsl9_witness_10408':'10408'}[name]
     expected='ld.lld: error: undefined hidden symbol: '+name+'\n'+('>>> referenced by return_leaf.c\n>>>               '+str(new)+':(tsl9_state_leaf_entry_'+leaf+')\n')*2
     need(r.returncode==1 and r.stdout=='' and r.stderr==expected,'missing witness diagnostic '+name+': '+r.stderr)
    flags=['--relax','--relax-gp']
    r,baseline=link('baseline',False,flags,{k:v for k,v in W.items() if k!='tsl9_witness_10408'}); need(r.returncode==0,'baseline link: '+r.stderr)
    r,dest=link('final',True,flags,W); need(r.returncode==0,'final link: '+r.stderr)
    snapshot=ab['snapshot']; compare=ab['compare']; digest=ab['digest']
    b=snapshot(ELF,baseline,selected); s=snapshot(ELF,dest,selected)
    sites=[('.text.tsl9_state_leaf_entry_b082',4,0xa968),('.text.tsl9_callback_flow_block_13414',20,0xa968),('.text.tsl9_runtime_service_links_block_e0f0',0,0xa968),('.text.tsl9_events_13a48',4,0xb3e4),('.text.tsl9_events_139ea',0,0xb3ee),('.text.tsl9_events_139fe',4,0xb3f8),('.text.tsl9_events_139a6',4,0x10408),('.text.tsl9_events_139d6',6,0xd754),('.text.tsl9_events_1391a',2,0xd190),('.text.tsl9_events_138ce',2,0xf992),('.text.tsl9_callback_flow_block_134f0',12,0xf992),('.text.tsl9_record_dispatch_block_1609a',0,0xf992)]
    def check_jals(x):
     for name,off,target in sites:
      _,start,_,data=x[name]; ins=int.from_bytes(data[off:off+4],'little')
      need(ins & 127==0x6f,'JAL opcode '+name)
      need((ins>>7)&31==1,'JAL rd '+name)
      imm=((ins>>31)<<20)|(((ins>>12)&255)<<12)|(((ins>>20)&1)<<11)|(((ins>>21)&1023)<<1)
      if imm & (1<<20): imm-=1<<21
      need(start+off+imm==target,'JAL target '+name)
    def verify(path):
     e=ELF(path); need(ab['gp_status'](e.symbols)=='verified','gp symbol')
     x=snapshot(ELF,path,selected)
     need(len(x)==6266 and all(n in x and x[n][1:3]==(start,end-start) for start,end,n in selected),'section placement')
     for address in replacement:
      name=next(n for start,_,n in selected if start==address)
      need(x[name][3]==ref[address-0x8000:address-0x8000+6], 'GP leaf bytes '+hex(address))
     for address,size in ((0xa968,14),(0xb3e4,10),(0xb3ee,10),(0xb3f8,10),(0x10408,6)):
      name=next(n for start,_,n in selected if start==address)
      need(x[name][3]==ref[address-0x8000:address-0x8000+size], ('GP leaf bytes ' if address==0x10408 else 'prior leaf bytes ')+hex(address))
     check_10408_original_sections(x,ref)
     check_jals(x)
     changes=compare(b,x); need(not changes,'baseline section mismatch: '+json.dumps(changes[:1]))
     need(mapping['selected_linked_sha256']=='ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54' and digest(x,selected)==mapping['selected_linked_sha256'],'digest mismatch')
     return x
    verify(dest)
    # Exercise the narrow original-byte guard on actual linked ELF copies.
    for target in ('.text.tsl9_events_139a6','.text.tsl9_state_leaf_entry_10408'):
     e=ELF(dest); section=next(q for q in e.sections if q['name']==s[target][0])
     raw=bytearray(e.raw); raw[section['offset']]^=1
     bad=tmp/(mode+'original-'+target+'.elf'); bad.write_bytes(raw)
     try: check_10408_original_sections(snapshot(ELF,bad,selected),ref)
     except ValueError as ex: need(str(ex)=='original section bytes '+target,'original mutation guard: '+str(ex))
     else: raise ValueError('original section mutation accepted: '+target)
    entry['original_10408_caller_leaf']='pinned BIN bytes; separate linked ELF byte mutations rejected'
    # Independently compare the selected relocated bytes to the pinned BIN.
    # Differences are reported, not silently treated as a successful match.
    entry['original_bin_comparison']=compare_original(s,ref)
    name,off,_=sites[0]; e=ELF(dest)
    sec=next(q for q in e.sections if q['name']==s[name][0]); raw=bytearray(e.raw)
    pos=sec['offset']+off; need((int.from_bytes(raw[pos:pos+4],'little')>>7)&31==1,'mutation source rd')
    raw[pos]^=0x80  # x1 -> x0: change only rd bit 0
    bad=tmp/(mode+'jal-rd-mutation.elf'); bad.write_bytes(raw)
    for check in (lambda: check_jals(snapshot(ELF,bad,selected)), lambda: verify(bad)):
     try: check()
     except ValueError as ex: need(str(ex)=='JAL rd '+name,'JAL rd mutation guard: '+str(ex))
     else: raise ValueError('JAL rd mutation accepted')
    for name in ('address_witness','load_witness','d754_witness','tsl9_witness_10408'):
     r,bad=link('wrong'+name,True,flags,dict(W,**{name:W[name]+1}))
     need(r.returncode==0,'wrong witness link failed: '+name+': '+r.stderr)
     try: verify(bad)
     except ValueError as ex: need(str(ex)=='GP leaf bytes '+hex({'address_witness':0xd190,'load_witness':0xf992,'d754_witness':0xd754,'tsl9_witness_10408':0x10408}[name]),'wrong witness guard: '+str(ex))
     else: raise ValueError('wrong witness accepted: '+name)
    r,bad=link('wronggp',True,flags,W,gp=0x20004001)
    need(r.returncode==0,'wrong gp link failed: '+r.stderr)
    try: verify(bad)
    except ValueError as ex: need(str(ex)=='gp symbol','wrong gp guard: '+str(ex))
    else: raise ValueError('wrong gp accepted')
    e=ELF(dest); sec=next(q for q in e.sections if q['name']=='.output_0'); raw=bytearray(e.raw); raw[sec['offset']]^=1
    bad=tmp/(mode+'mutation.elf'); bad.write_bytes(raw)
    try: verify(bad)
    except ValueError as ex: need(str(ex).startswith('baseline section mismatch:'),'mutation guard: '+str(ex))
    else: raise ValueError('nonleaf mutation accepted')
    need(all(sha(Path(path).read_bytes())==digest for path,digest in input_hashes.items()), 'object changed during audit or link')
    need(sha(audit_path.read_bytes())==audit_sha,'audit changed during execution')
    entry.update(sections=len(s),bytes=73672,digest=digest(s,selected),baseline_comparison='identical',jal_sites=12,jal_rd_mutation='JAL rd .text.tsl9_state_leaf_entry_b082',missing_witnesses='exact LLD diagnostic; no-check-sections, negative layout not verified',wrong_witnesses='GP leaf bytes at affected address',wrong_gp='first guard reason: gp symbol; subsequent checks not evaluated',nonleaf_mutation='baseline section mismatch',zero_pt_load=True,et_rel_audit='bounded unplaced and candidate-aliases passed; input hashes stable')
  result['linked_object_checks_passed']=True
  result['error']='FAIL-CLOSED: eight-leaf exploratory aggregate provenance, flags and audit remain incomplete; no full C or full image claim'
 except Exception as ex: result['error']='FAIL: '+str(ex)
 print(json.dumps(result,indent=2)); return 0 if result['passed'] else 1
if __name__=='__main__': sys.exit(main())
