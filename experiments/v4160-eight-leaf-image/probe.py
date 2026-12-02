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
EIGHT_RUN = EXP / 'v4160-eight-leaf-aggregate/run-work-01'
FOUR = EXP / 'v4160-four-leaf-pic-aggregate/run-01'
PINS = {
 'tsl9-tx-whole-inline/verify.py':'26c702a15e0be3d94cf1d375dd003303ba8fe217afb75a51e6923c80691d2f56',
 'v4160-six-leaf-aggregate/audit.py':'da810a6e5b61a1c77d28bda22936323b236199d72ac3b59b1b8af4e9b3c04df9',
 'v4160-four-leaf-pic-aggregate/audit.py':'26a0835f0168798914919a609740e1bb33ca513745646f96a339ea4406d8897f',
 'v4160-four-leaf-pic-link/probe.py':'c681b0eb6c9098b31b5d918c9aaa3174ecf6b650a4f2bf7524ad0ef17e4d9d14',
 'v4160-four-leaf-relax-ab/probe.py':'cc7894026feb65cffabb2d69a021e8585785d553b6f8cc93c8a8519c00294a2a',
 'v4160-six-leaf-aggregate/run-01/tree/src/native/tx_candidate/postpass/elf32.py':'00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
 'v4160-seven-leaf-aggregate/run-normal/tree/src/native/tx_candidate/postpass/elf32.py':'00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
 'v4160-four-leaf-pic-aggregate/run-01/tree/src/native/tx_candidate/postpass/elf32.py':'00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141',
 'v4160-four-leaf-pic-aggregate/run-01/tree/src/compact-layout.json':'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
 'v4160-four-leaf-pic-aggregate/run-01/reference.bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
 'v4160-six-leaf-aggregate/run-01/reference.bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
# Local observation, not an externally approved identity (relative to EXP).
PINS['../scripts/verify-tx-branch-images.py'] = '6b0954f381c8cfa2b81f8c7f9c25d04ffaafd7327d24cf2e2de9b2bc77f268a8'
PAYLOAD_PINS = ('7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983', '03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4')
OBJECTS = {'six': {'candidate-aliases-c':'9a5368213d2e66aa87b9d79de0915808d4c372925b5ed3691f341b36d888a19e','candidate-aliases-cpp':'206ff24c6a2a6f85cb701391f7b6860cad70d3896cb3417f701864b8d0f50000','unplaced-c':'23487ceb83acf8b34a9748d6731e55c332dc0de347e03849e2023d49b14f961e','unplaced-cpp':'f082f6664f0bf544cb139f6a2aff2fdf741a305c5d542b1923e5005e680b705f'},
 'four': {'candidate-aliases-c':'3120c2b0d8fd51939cb478e1f229bbf51e929153bb192c935ce8119d61ad6dc2','candidate-aliases-cpp':'48c18b1137f37078c288fbd76d12ef6cd56c7ed9e4b0aa240d7884b61bd73d17','unplaced-c':'9257daa74aa374e6389b10c8d1027733f71e2b08bd69e7d47504564e3a99ce24','unplaced-cpp':'3be9b3029457a92797186b4a3f3f568c96ff3f4abc30bbfff3639b88c48a3ba0'}}
PINS.update({'v4160-seven-leaf-aggregate/audit.py':'aa29a26f39aeb6d19f932ecf1816d044932b72502318615ba45e00a06173cc20', 'v4160-seven-leaf-aggregate/probe.py':'663aea179d535e9e39c7527608cadf85a221f64f4bc46df452576c6290828d45', 'v4160-d754-pure-c/leaf.c':'006c12006fe3e77e5f57789c7a8eb7e2d378e6a61265ad9163924f091b9fba53'})
OBJECTS['seven']={'candidate-aliases-c':'13510b3a3f28de73aaacdaa7d8d23eb962b1a9d7dd2dc20aabcc0e1b1de87058','candidate-aliases-cpp':'8b498700ff23f42d10383a87b4cef562b08b5c6db8c81c31077f395672be507f','unplaced-c':'e74f1a46c80c3454b88105c1a127b3b1795144d1b0d8ae029a8523abec166eb6','unplaced-cpp':'b376e8f29d5872ae4590c24e661b5a093be4dcb140470c093ef197120df91502'}
OBJECTS['eight']={'candidate-aliases-c':'b141de29dccd8af198d4cbe38af122130926e6cf5c2d1539af34177c9e79fee8','candidate-aliases-cpp':'ac8428cb0fec3108a8953bb383ac4de58d9025b184a6de782a0a6d56d9ed505f','unplaced-c':'4b030344c9d14a8f1ebc0854740f1741054446e5c90b06b83180b5a7ee5f60c5','unplaced-cpp':'60805a406e263e18be992acd21e04b6c3a953f3b1ae5c2e87c897265b28f794c'}
def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok, msg):
 if not ok: raise ValueError(msg)
def obj(root, name): return root / 'aggregate' / ('NOT-FLASHABLE-'+name+'.o')

SUGGESTIONS = {
 'tsl9_record_field_transitions_static_data_1a078': 'tsl9_record_field_transitions_static_data_1a018',
 'tsl9_registered_callbacks_static_data_1a638': 'tsl9_registered_callbacks_static_data_1a608',
}

# Fixed local identities transcribed from result-p3-receipt-normal.json, not external proof.
REFERENCES = {
 'tsl9_boot_resident_40000': ('tsl9_boot_18724', 1),
 'tsl9_incoming_external_14056': ('tsl9_incoming_block_8a36', 1),
 'tsl9_input_state_decoders_static_data_1ab48': ('tsl9_input_state_decoders_block_a146', 1),
 'tsl9_record_field_transitions_static_data_1a078': ('tsl9_record_field_transitions_block_cf36', 1),
 'tsl9_registered_callbacks_static_data_1a638': ('tsl9_registered_callbacks_block_1202e', 1),
 'tsl9_settings_default_data_1a69c': ('tsl9_settings_defaults_block_1318a', 1),
 '__tsl9v4160_data_2000b18c': ('tsl9_tx_valid_body', 1),
 'state_byte': ('tsl9_state_leaf_entry_a968', 1),
 'state_b3e4_byte': ('tsl9_state_leaf_entry_b3e4', 1),
 'witness_b3ee': ('tsl9_state_leaf_entry_b3ee', 1),
 'witness_b3f8': ('tsl9_state_leaf_entry_b3f8', 1),
 'address_witness': ('tsl9_state_leaf_entry_d190', 2),
 'load_witness': ('tsl9_state_leaf_entry_f992', 2),
 'd754_witness': ('tsl9_state_leaf_entry_d754', 2),
 'tsl9_witness_10408': ('tsl9_state_leaf_entry_10408', 2),
}
HIDDEN = frozenset(('state_byte', 'state_b3e4_byte', 'witness_b3ee', 'witness_b3f8', 'address_witness', 'load_witness', 'd754_witness', 'tsl9_witness_10408'))

def check_missing_diagnostic(r, mode, name, object_path):
 need(mode in ('c', 'cpp') and name in REFERENCES, 'missing diagnostic: unknown mode or symbol')
 hidden = name in HIDDEN
 caller, expected_count = REFERENCES[name]
 if mode == 'cpp' and name == '__tsl9v4160_data_2000b18c':
  caller += '(unsigned int, unsigned int, unsigned int, unsigned int)'
 need(r.returncode == 1, 'missing diagnostic: exit code')
 need(r.stdout == '', 'missing diagnostic: stdout')
 lines = r.stderr.splitlines()
 need(r.stderr.endswith('\n') and bool(lines), 'missing diagnostic: incomplete stderr')
 header = 'ld.lld: error: undefined ' + ('hidden ' if hidden else '') + 'symbol: ' + name
 need(lines[0] == header, 'missing diagnostic: wrong error or symbol')
 notes = lines[1:]
 need(bool(notes), 'missing diagnostic: no references')
 i = 0
 count = 0
 while i < len(notes) and notes[i] == '>>> referenced by return_leaf.c':
  need(notes[i] == '>>> referenced by return_leaf.c', 'missing diagnostic: unexpected note: '+notes[i])
  i += 1
  need(i < len(notes), 'missing diagnostic: incomplete reference')
  prefix = '>>>               ' + str(object_path) + ':('
  line = notes[i]
  need(line == prefix + caller + ')', 'missing diagnostic: wrong object note: '+line)
  i += 1
  count += 1
 need(count > 0, 'missing diagnostic: no references')
 need(count == expected_count, 'missing diagnostic: reference count')
 if i < len(notes) and name in SUGGESTIONS and notes[i] == '>>> did you mean: ' + SUGGESTIONS[name]:
  need(notes[i:] == ['>>> did you mean: ' + SUGGESTIONS[name], '>>> defined in: ' + str(object_path)], 'missing diagnostic: invalid suggestion')
  i = len(notes)
 need(i == len(notes), 'missing diagnostic: unexpected note: '+(notes[i] if i < len(notes) else ''))
 return count

NO_ENTRY_WARNING = 'ld.lld: warning: cannot find entry symbol _start; not setting start address\n'

def run_success(cmd, checks, label, expected_stderr=''):
 r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
 checks.append({'label': label, 'command': [str(x) for x in cmd], 'returncode': r.returncode, 'stderr': r.stderr, 'expected_stderr': expected_stderr})
 need(r.returncode == 0, label + ': exit code ' + str(r.returncode) + ': ' + r.stderr)
 need(r.stderr == expected_stderr, label + ': unexpected stderr: ' + r.stderr)
 return r

def main():
 p=argparse.ArgumentParser(); p.add_argument('--tool-dir',required=True,type=Path); a=p.parse_args()
 result={'passed':False,'modes':{},'subprocess_checks':[], 'limitations':['eight ET_REL witness relocation and bounds coverage not audited', 'eight ET_REL aggregate not freshly compiled or audited', 'opaque payload and inline asm remain']}
 try:
  # Do not run historical audits or read their work trees: their transitive
  # inputs and writes have not been safely snapshotted and verified.  Likewise
  # linker inputs and local Python scripts must not be reopened after hashing.
  raise ValueError('FAIL-CLOSED: dependency snapshot and execution boundary not implemented; no historical audit or link executed')
  for path,pin in PINS.items(): need(sha((EXP/path).read_bytes())==pin,'pin: '+path)
  for label,root in [('six',RUN),('four',FOUR),('seven',SEVEN_RUN),('eight',EIGHT_RUN)]:
   for name,pin in OBJECTS[label].items(): need(sha(obj(root,name).read_bytes())==pin,'pin: '+label+'/'+name)
  tools=a.tool_dir.resolve()
  def tool(name):
   exe=tools/(name+'.exe')
   return exe if exe.is_file() else tools/name
  ld=tool('ld.lld'); result['linker']=str(ld); result['linker_sha256']=sha(ld.read_bytes())
  result['linker_version']=run_success([ld,'--version'],result['subprocess_checks'],'LLD version').stdout.strip()
  # The inline wrapper is part of this probe's trust boundary. The child script
  # and interpreter remain trusted; this side channel is not an attestation.
  wrapper = '''import pathlib, runpy, sys
side, script = sys.argv[1:3]
sys.argv = sys.argv[2:]
sys.path[0] = str(pathlib.Path(script).resolve().parent)
with open(side, 'x', encoding='ascii') as out:
    out.write(str(sys.flags.optimize))
runpy.run_path(script, run_name='__main__')
'''
  result['python_children'] = []
  result['python_descendant_optimization_mode'] = 'not verified: wrapper checks direct children only'
  def python_child(script, *args):
   with tempfile.TemporaryDirectory(prefix='python-child-mode-') as td:
    side = Path(td) / 'mode'
    cmd = [sys.executable, '-B', *(['-O'] * sys.flags.optimize), '-c', wrapper, str(side), str(script), *map(str,args)]
    child = run_success(cmd, result['subprocess_checks'], 'Python child '+str(script))
    observed = side.read_text(encoding='ascii')
    need(observed == str(sys.flags.optimize), 'Python child optimization mismatch: '+str(script))
    result['python_children'].append({'script':str(script), 'optimize':int(observed), 'stderr':child.stderr})
    return child
  audit=python_child(SIX/'audit.py','--work',RUN)
  need(audit.returncode==0,'aggregate audit: '+audit.stderr); result['six_audit']=json.loads(audit.stdout)
  audit=python_child(SEVEN/'audit.py','--work',SEVEN_RUN)
  need(audit.returncode==0,'partial seven audit: '+audit.stderr); result['seven_partial_audit']=json.loads(audit.stdout)
  base=runpy.run_path(str(EXP/'v4160-four-leaf-pic-link/probe.py'))
  ab=runpy.run_path(str(EXP/'v4160-four-leaf-relax-ab/probe.py'))
  ELF=runpy.run_path(str(FOUR/'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
  W=dict(base['W'],address_witness=0x200040e8,load_witness=0x20004115,d754_witness=0x200040fc,tsl9_witness_10408=0x20004052)
  result['expected_witnesses']=W
  mapping=json.loads((FOUR/'tree/src/compact-layout.json').read_text()); ref=(FOUR/'reference.bin').read_bytes()
  def check_payload(payload):
      need(payload['schema'] == 'tsl9-v4160-opaque-payload-v1', 'payload schema')
      ranges = payload['ranges']
      need([(x['start'], x['end']) for x in ranges] == [(0x14056, 0x14c8a), (0x1a69c, 0x1a6a0)], 'payload ranges')
      raw = [bytes.fromhex(x['hex']) for x in ranges]
      need(all(len(b) == x['end']-x['start'] and sha(b) == x['sha256'] for x,b in zip(ranges,raw)), 'payload length or digest mismatch')
      need(tuple(map(sha, raw)) == PAYLOAD_PINS, 'payload independent pin')
      return ranges, raw
  payload = json.loads((ROOT / 'src/native/tx_candidate/full-image-payload.json').read_text(encoding='utf-8'))
  ranges, raw_payload = check_payload(payload)
  import copy
  for i in range(2):
      altered = copy.deepcopy(payload)
      b = bytearray(raw_payload[i]); b[0] ^= 1
      altered['ranges'][i]['hex'] = b.hex(); altered['ranges'][i]['sha256'] = sha(b)
      try: check_payload(altered)
      except ValueError as ex: need(str(ex) == 'payload independent pin', 'payload mutation guard: ' + str(ex))
      else: raise ValueError('payload mutation accepted')
  result['payload_synchronized_mutations_rejected'] = {'payload_0': 'payload independent pin', 'payload_1': 'payload independent pin'}
  proof = python_child(EXP / 'tsl9-tx-whole-inline/verify.py', '--tool-dir', tools, '--reference', FOUR / 'reference.bin')
  need(proof.returncode == 0, 'TX proof failed: ' + proof.stderr)
  result.update({'tx_proof': proof.stdout, 'full_source': False, 'opaque_original_inputs_required': True, 'hardware_validated': False, 'flashable_proved': False})
  with tempfile.TemporaryDirectory(prefix='six-link-') as td:
   tmp=Path(td)
   for mode in ('c','cpp'):
    old=obj(SEVEN_RUN,'candidate-aliases-'+mode); new=obj(EIGHT_RUN,'candidate-aliases-'+mode)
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
    def link(tag, six, flags, witnesses, gp=0x20004000, negative=False):
     dest=tmp/(mode+tag+'.elf'); cmd=[str(ld),'--no-undefined',*flags,'--error-limit=0','-T',str(scripts[six]),str(new if six else old),'--defsym=__global_pointer$='+hex(gp),*['--defsym='+k+'='+hex(v) for k,v in witnesses.items()],'-o',str(dest)]
     r = subprocess.run(cmd,capture_output=True,text=True) if negative else run_success(cmd,result['subprocess_checks'],mode+' link '+tag, NO_ENTRY_WARNING)
     return r,dest
    def missing(r): return set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)',r.stderr))
    strict,_=link('strict',True,['--no-relax'],{},negative=True)
    entry={'strict_undefined':sorted(missing(strict))}; result['modes'][mode]=entry
    need(strict.returncode!=0 and missing(strict)==set(W),'strict undefined inventory: '+strict.stderr)
    witness_leaves={'state_byte':0xa968,'state_b3e4_byte':0xb3e4,'witness_b3ee':0xb3ee,'witness_b3f8':0xb3f8,'address_witness':0xd190,'load_witness':0xf992,'d754_witness':0xd754,'tsl9_witness_10408':0x10408}
    entry['missing_witness_scope']='undefined diagnostic only; section overlap unchecked; not flashability evidence'
    entry['missing_witness_undefined']={}
    for name in W:
     r,_=link('missing'+name,True,['--no-relax','--no-check-sections'],{k:v for k,v in W.items() if k!=name},negative=True)
     try:
      count=check_missing_diagnostic(r,mode,name,new)
      entry['missing_witness_undefined'][name]={'symbol':name,'references':count,'returncode':r.returncode,'stderr':r.stderr}
     except ValueError as ex:
      entry['missing_witness_undefined'][name]={'error':str(ex),'stderr':r.stderr}
    need(all('error' not in x for x in entry['missing_witness_undefined'].values()), 'missing-witness LLD diagnostics rejected; see modes/'+mode+'/missing_witness_undefined')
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
     check_jals(x)
     changes=compare(b,x); need(not changes,'baseline section mismatch: '+json.dumps(changes[:1]))
     need(mapping['selected_linked_sha256']=='ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54' and digest(x,selected)==mapping['selected_linked_sha256'],'digest mismatch')
     return x
    verify(dest)
    name,off,_=sites[0]; e=ELF(dest)
    sec=next(q for q in e.sections if q['name']==s[name][0]); raw=bytearray(e.raw)
    pos=sec['offset']+off; need((int.from_bytes(raw[pos:pos+4],'little')>>7)&31==1,'mutation source rd')
    raw[pos]^=0x80  # x1 -> x0: change only rd bit 0
    bad=tmp/(mode+'jal-rd-mutation.elf'); bad.write_bytes(raw)
    for check in (lambda: check_jals(snapshot(ELF,bad,selected)), lambda: verify(bad)):
     try: check()
     except ValueError as ex: need(str(ex)=='JAL rd '+name,'JAL rd mutation guard: '+str(ex))
     else: raise ValueError('JAL rd mutation accepted')
    entry['wrong_witness_guards']={}
    for name,address in witness_leaves.items():
     r,bad=link('wrong'+name,True,flags,dict(W,**{name:W[name]+1}))
     need(r.returncode==0,'wrong witness link failed: '+name+': '+r.stderr)
     expected=('GP leaf bytes ' if address in replacement or address==0x10408 else 'prior leaf bytes ')+hex(address)
     try: verify(bad)
     except ValueError as ex:
      need(str(ex)==expected,'wrong witness guard: '+str(ex))
      entry['wrong_witness_guards'][name]=str(ex)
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
    # Materialize only verified linked ELF bytes and the two opaque ranges.
    image = bytearray(76800); coverage = bytearray(76800)
    def insert(start, data, image=image, coverage=coverage):
        off = start - 0x8000
        need(0 <= off and off + len(data) <= len(image), 'image bounds')
        for i, byte in enumerate(data, off):
            need(coverage[i] == 0, 'initial overlap')
            image[i] = byte; coverage[i] += 1
    def initial_check(c): need(all(x == 1 for x in c), 'initial coverage')
    def rejected_reason(fn, reason):
        try: fn()
        except ValueError as ex: need(str(ex) == reason, 'wrong negative guard: ' + str(ex))
        else: raise ValueError(reason + ' mutation accepted')
    e = ELF(dest)
    for s in sorted((s for s in e.sections if s['flags'] & 2 and s['size']), key=lambda s:s['address']):
        insert(s['address'], e.data(s))
    for item, data in zip(ranges, raw_payload): insert(item['start'], data)
    initial_check(coverage)
    # Rebuild from the actual inputs, omitting one nonempty linked section.
    def missing_section():
        candidate, counts = bytearray(76800), bytearray(76800)
        sections = sorted((s for s in e.sections if s['flags'] & 2 and s['size']), key=lambda s:s['address'])
        need(bool(sections), 'no section for gap negative')
        for section in sections[1:]: insert(section['address'], e.data(section), candidate, counts)
        for item, data in zip(ranges, raw_payload): insert(item['start'], data, candidate, counts)
        initial_check(counts)
    rejected_reason(missing_section, 'initial coverage')
    rejected_reason(lambda: insert(0x8000, b'X', image.copy(), coverage.copy()), 'initial overlap')
    rejected_reason(lambda: insert(0x8000 + len(image), b'X', image.copy(), coverage.copy()), 'image bounds')
    txld = tmp / (mode+'tx.ld'); txld.write_text('OUTPUT_ARCH(riscv)\nSECTIONS { .text 0x8a56 : { *(.text.tx) } }\n')
    objtx, elftx, bintx = (tmp / (mode + '-tx' + ext) for ext in ('.o', '.elf', '.bin'))
    def run(*cmd):
        return run_success(cmd, result['subprocess_checks'], mode+' TX '+Path(cmd[0]).name, NO_ENTRY_WARNING if cmd[0] == ld else '').stdout
    run(tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', '-x', 'c' if mode == 'c' else 'c++', '-std=' + ('c11' if mode == 'c' else 'c++17'), '-c', ROOT / 'experiments/tsl9-tx-whole-inline/tx.c', '-o', objtx)
    need('There are no relocations in this file.' in run(tool('llvm-readelf'), '-r', objtx), 'unexpected TX relocation')
    run(ld, '--no-relax', '-T', txld, objtx, '-o', elftx)
    run(tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', elftx, bintx)
    tx = bintx.read_bytes(); start, end = 0x8a56-0x8000, 0x8b6e-0x8000
    need(len(tx) == end-start, 'TX section length')
    old_tx = bytes(image[start:end])
    initial_image, initial_coverage = image.copy(), coverage.copy()
    def overwrite_tx(candidate, counts, offset, data):
        for i, byte in enumerate(data, offset):
            need(counts[i] == 1, 'TX overwrite coverage'); candidate[i] = byte; counts[i] += 1
    overwrite_tx(image, coverage, start, tx)
    def final_check(c): need(all(x == (2 if start <= i < end else 1) for i,x in enumerate(c)), 'final coverage')
    final_check(coverage)
    for offset, data in ((start + 1, tx), (start, tx[:-1])):
        candidate, counts = initial_image.copy(), initial_coverage.copy()
        overwrite_tx(candidate, counts, offset, data)
        rejected_reason(lambda: final_check(counts), 'final coverage')
    def check_image(candidate):
        need(len(candidate) == 76800 and candidate == ref, 'full image mismatch')
    check_image(image)
    # Rebuild from mutated source bytes, rather than editing a finished image.
    def source_variant(kind):
        candidate = bytearray(76800); counts = bytearray(76800)
        sections = sorted((s for s in e.sections if s['flags'] & 2 and s['size']), key=lambda s:s['address'])
        for index, section in enumerate(sections):
            data = bytearray(e.data(section))
            if kind == 'linked_section' and index == 0: data[0] ^= 1
            insert(section['address'], data, candidate, counts)
        for index, (item, original) in enumerate(zip(ranges, raw_payload)):
            data = bytearray(original)
            if kind == 'payload_' + str(index): data[0] ^= 1
            insert(item['start'], data, candidate, counts)
        initial_check(counts)
        data = bytearray(tx)
        if kind == 'tx_extracted': data[0] ^= 1
        for i, byte in enumerate(data, start):
            need(counts[i] == 1, 'TX overwrite coverage')
            candidate[i] = byte; counts[i] += 1
        final_check(counts)
        check_image(candidate)
    source_negatives = ['linked_section', 'payload_0', 'payload_1', 'tx_extracted']
    for kind in source_negatives:
        rejected_reason(lambda: source_variant(kind), 'full image mismatch')
    branch = runpy.run_path(str(ROOT / 'scripts/verify-tx-branch-images.py'))
    old_branch = old_tx[0x8b10-0x8a56:0x8b14-0x8a56]
    branch['check_branches'](image[0xb10:0xb14], old_branch)
    bad_branch = bytearray(old_branch); bad_branch[0] ^= 1
    rejected_reason(lambda: branch['check_branches'](image[0xb10:0xb14], bad_branch), 'not BLTU/BGEU')
    rejected = {}
    for label, offset in [('non_tx_selected', 0), ('tx', start), ('payload', 0x14056-0x8000)]:
        altered = bytearray(image); altered[offset] ^= 1
        try: check_image(altered)
        except ValueError as ex:
            need(str(ex) == 'full image mismatch', 'wrong image guard'); rejected[label] = str(ex)
        else: raise ValueError(label + ' corruption accepted')
    entry.update(image_sha256=sha(image), image_bytes=len(image), initial_coverage='exactly once', tx_overwrite_bytes=len(tx), source_byte_variants_rejected=source_negatives, coverage_negatives_rejected=True, early_collision='initial overlap rejected')
    s=snapshot(ELF,dest,selected)
    entry.update(sections=len(s),bytes=73672,digest=digest(s,selected),baseline_comparison='identical',jal_sites=12,jal_rd_mutation='rejected',missing_witnesses='rejected',wrong_witnesses='rejected',wrong_gp='rejected',nonleaf_mutation='rejected',zero_pt_load=True)
  result['linked_image_checks_passed']=True
  result['error']='FAIL-CLOSED: aggregate objects were not freshly compiled in this experiment; eight ET_REL audit, provenance and flags remain unresolved; opaque payload and inline asm remain'
 except Exception as ex:
  import traceback
  traceback.print_exc(file=sys.stderr)
  result['error']='FAIL: '+str(ex)
 print(json.dumps(result,indent=2)); return 0 if result['passed'] else 1
if __name__=='__main__': sys.exit(main())
