"""Read-only R21 consumer capture and auditor. Only external process is bounded r2.

No target execution, simulation, network, debugger, writes or self-written files.
Emit to stdout; persistent files are applied separately with native apply_patch.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
APKROOT = HERE.parents[2]
BIN = APKROOT / 'tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON = APKROOT / 'tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
HELPER = HERE.parents[1] / 'twentieth-round/native-core/audit.py'
R15 = HERE.parents[1] / 'fifteenth-round/spi-can/contracts.json'
R2 = Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
PIN = '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
CPIN = '82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
BASE = 0x8000
SPECS = {
 'observer': [('B5BA_mixed_original_frame_observer',0xB5BA,0xBB72,'full_body_envelope')],
 'mutator': [('BC1A_mixed_mux_mutator',0xBC1A,0xC1F6,'full_body_envelope')],
 'observer_helpers': [
  ('priority_refresh',0x9E94,0x9ECC,'full_function'),
  ('suppress_clear_and_post',0x9ECC,0x9EDC,'full_function'),
  ('priority_clear_and_schedule',0x9EE2,0x9F26,'full_function'),
  ('suppress_set_and_schedule',0x9F48,0x9F64,'full_function'),
  ('suppress_refresh',0x9F64,0x9F6E,'full_function'),
  ('BC00_shared_report_setter',0xBC00,0xBC1A,'full_function'),
 ],
 'modes': [
  ('mode2_ID21C',0x10754,0x107B2,'full_function'),
  ('mode6_RX498_liveness_only',0x107B2,0x107C0,'full_function'),
  ('mode3_ID21C',0x107C0,0x10840,'full_function'),
  ('mode4_ID189',0x10840,0x1087C,'full_function'),
  ('mode4_ID68C',0x1087C,0x10892,'full_function'),
  ('mode5_ID3A1',0x10892,0x10942,'full_function'),
  ('mode5_ID37A_observer',0x10942,0x10986,'full_function'),
  ('mode5_ID3EA_latch_observer',0x10986,0x109DC,'full_function'),
 ],
 'queue': [
  ('queue_prefilter',0x82C8,0x8386,'full_function'),
  ('CAN_TX_route',0x12864,0x128BA,'full_function'),
  ('filter_channel_route',0x1290A,0x1291C,'full_function'),
  ('mode_filter_setup',0x1291C,0x129D8,'full_body_envelope'),
  ('queue_insert',0x129D8,0x12A34,'full_function'),
  ('native_CAN_FIFO0_IRQ',0x12A34,0x12A68,'full_function'),
  ('queue_main_drain',0x12A68,0x12B9C,'full_body_envelope'),
 ],
 'transport_closure': [
  ('GPIO_struct_wrapper',0x9A02,0x9A20,'full_function'),
  ('native_filter_builder',0x12780,0x12820,'full_function'),
  ('native_filter_clear',0x12820,0x12864,'full_function'),
  ('mode_reset_filter_wrapper',0x128BA,0x128EC,'full_function'),
  ('mode_clear_filter_wrapper',0x128EC,0x1290A,'full_function'),
  ('native_filter_MMIO',0x188F6,0x189F8,'full_function'),
  ('local_memcpy',0x19944,0x199FA,'full_function'),
 ],
}
R15_ENTRIES = {0x81B0,0x8214,0x165CC,0x1660A,0x16652,0x166B2,0x16708,
 0x16750,0x167A4,0x167F0,0x1687E,0x168C4,0x168F0,0x169E6,0x16A38,
 0x16B20,0x16B48,0x16B78,0x16BF4,0x16C6C,0x16D22,0x16D6E,0x16DAC,
 0x189F8,0x18ACC,0x9ACE,0x18B70,0x18CDC,0x18D9E,0x19418,0x19472,0x8518}
TABLES = [
 ('BC1A_pending1to18',0x19AA0,18,'relative32',0xBFEA),
 ('BC1A_class7or8_pending6to16',0x19AE8,11,'relative32',0xC04E),
 ('BC1A_other_class_pending6to16',0x19B14,11,'relative32',0xC140),
 ('mode2_counter',0x1A17C,16,'bytes',0x10798),
 ('mode5_latch_nonzero',0x1A1B0,16,'bytes',0x108E0),
 ('mode5_word_zero',0x1A1C0,16,'bytes',0x1090C),
 ('mode5_word_nonzero',0x1A1D0,16,'bytes',0x1092A),
 ('mode_filter_branch_table',0x1A318,7,'relative32',0x1294E),
]

def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def hx(n): return f'0x{n:x}'
def norm(r):
    q={k:r[k] for k in ('addr','size','bytes','opcode','type')}
    for k in ('jump','fail'):
        if k in r: q[k]=r[k]
    return q
def groups():
    out=dict(SPECS)
    out['transport']=[('R15_'+q['entry'],int(q['entry'],16),int(q['hi_exclusive'],16),
       'parameter_bound_path' if q['entry']=='0x8518' else 'full_body_or_parameter_bound_helper')
       for q in load(R15)['bodies'] if int(q['entry'],16) in R15_ENTRIES]
    return out
def decoder():
    s=importlib.util.spec_from_file_location('r20_readonly_decoder',HELPER)
    m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m
def identities():
    r={str(p):{'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
       for p in (BIN,CANON,R2,Path(sys.executable),HELPER,R15)}
    assert r[str(BIN)]['sha256']==PIN
    assert r[str(CANON)]['sha256']==CPIN
    assert r[str(R2)]['sha256']=='cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58'
    return r
def capture(spec):
    name,lo,hi,kind=spec
    blob=BIN.read_bytes(); prior={r['addr']:r for r in load(CANON)}
    cmd=[str(R2),'-N','-q','-n','-a','riscv','-b','32','-m','0x8000',
         '-c',f'pDj {hi-lo} @ {lo};q',str(BIN)]
    p=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',timeout=35)
    assert p.returncode==0,(p.returncode,p.stderr[:300])
    rows=[norm(r) for r in json.loads(p.stdout)]
    assert rows and rows[0]['addr']==lo
    assert rows[-1]['addr']+rows[-1]['size']==hi
    pos=lo; branch=[]; exceptions=[]; dec=decoder()
    for q in rows:
        assert q['addr']==pos
        raw=bytes.fromhex(q['bytes']); assert len(raw)==q['size']
        assert raw==blob[pos-BASE:pos-BASE+q['size']]
        if pos==0x8518:
            assert q['bytes']=='3d43' and q['opcode']=='li t1, 15'
            exceptions.append({'va':hx(pos),'reason':'canonical linear row8516 illegal spans this legitimate entry; fresh target-aligned decode and R15 fresh-extra independently supply8518'})
        else:
            c=prior[pos]
            for k in ('size','bytes','opcode'): assert q[k]==c[k],(hx(pos),k)
        target=dec.direct_target(raw,pos)
        if target is not None:
            assert target==q.get('jump'),(hx(pos),target,q.get('jump'))
            branch.append({'va':hx(pos),'target':hx(target),'type':q['type'],
               'within_envelope':lo<=target<hi})
        pos+=q['size']
    return {'name':name,'lo':lo,'hi_exclusive':hi,'coverage':kind,
      'raw_sha256':sha(blob[lo-BASE:hi-BASE]),'command':cmd,
      'rows':rows,'immediate_control_edges':branch,'canonical_exceptions':exceptions,
      'stderr':p.stderr.strip()[:300]}
def table_capture():
    blob=BIN.read_bytes(); out=[]
    for name,va,n,kind,dispatch in TABLES:
        raw=blob[va-BASE:va-BASE+n*(4 if kind=='relative32' else 1)]
        q={'name':name,'va':va,'count':n,'kind':kind,'dispatch_va':dispatch,
           'raw':raw.hex(),'sha256':sha(raw)}
        if kind=='relative32':
            q['entries']=[{'index':i,'word_va':va+4*i,'signed_relative':struct.unpack_from('<i',raw,4*i)[0],
                'target':va+struct.unpack_from('<i',raw,4*i)[0]} for i in range(n)]
        out.append(q)
    return out
def retained():
    return [(g,q) for g in groups() for q in load(HERE/f'evidence-{g}.json')['regions']]
def coverage_index():
    return {'runtime_sha256':PIN,'row_schema':'regions[].rows[] uses addr,size,bytes,opcode,type,jump/fail',
      'functions':[{'name':q['name'],'start':q['lo'],'end_exclusive':q['hi_exclusive'],
          'coverage':('parameter_bound_path' if q['lo']==0x8518 else 'full_function'),
          'semantic_coverage':q['coverage'],'evidence_file':f'evidence-{g}.json',
          'row_count':len(q['rows']),'canonical_exceptions':q['canonical_exceptions']}
          for g,q in retained()]}
def call_ledger():
    regs=retained(); direct=[]; ind=[]
    slots={0x834C:76,0x1289A:76,0x12A1C:76,0x12AB4:76,0x12B72:76,
        0x81BA:124,0x165FA:556,0x16608:92,0x1696C:76,0x16A6C:72,
        0x16A84:76,0x16D1E:88,0x16DC4:72,0x16DD6:128,0x16F18:80,
        0x127A0:72,0x127BC:76}
    tables={t['dispatch_va']:t for t in table_capture() if t['kind']=='relative32'}
    for group,q in regs:
        for row in q['rows']:
            va=row['addr']; typ=row['type']
            if typ in ('call','jmp') and 'jump' in row:
                dst=row['jump']
                if typ=='jmp' and q['lo']<=dst<q['hi_exclusive']: continue
                owners=[{'name':s['name'],'evidence_file':f'evidence-{g}.json'}
                    for g,s in regs if s['lo']==dst]
                direct.append({'source_function':q['lo'],'va':va,'target':dst,'kind':typ,
                    'target_coverage':owners,'status':'covered_in_scope' if owners else 'shared_or_open_frontier'})
            if typ in ('ucall','rjmp'):
                item={'source_function':q['lo'],'va':va,'opcode':row['opcode']}
                if va in slots: item.update(kind='external_ROM_slot',slot=slots[va],
                    status='callsite_only_resident_ROM_not_in_BIN')
                elif va in tables: item.update(kind='relative_table',table_va=tables[va]['va'],
                    targets=[x['target'] for x in tables[va]['entries']],status='all_in_BIN_targets_resolved')
                elif va==0x854E: item.update(kind='parameter_bound_computed_jump',target=0x8562,
                    premise='a2=11 from16932, a1=0; t1=15',status='selected_parameter_path_only')
                else: item.update(kind='unresolved_indirect',status='open')
                ind.append(item)
    return {'runtime_sha256':PIN,'direct_edges':direct,'indirect_edges':ind,
       'frontier':sorted({q['target'] for q in direct if not q['target_coverage']}),
       'warning':'Mixed bodies reach other subsystems; whole-body opcode coverage does not prove semantic closure of those callees.'}
def semantic_validate():
    rs={r['addr']:r for _,q in retained() for r in q['rows']}
    expected={
      0xB5CC:'beqz a5, 0xb5e0',0xB5D0:'beq a5, a4, 0xb858',
      0xB858:'lbu s1, 200(gp)',0xB85C:'bnez s1, 0xb92e',
      0xB888:'jal ra, 0x9f64',0xB88E:'jal ra, 0x9e94',
      0xB990:'jal ra, 0x9ee2',0xBA20:'jal ra, 0x9ecc',
      0xBA66:'jal ra, 0x9f48',0xBB10:'jal ra, 0x9f48',
      0xBC1E:'lbu s1, 3(a0)',0xBC30:'andi s1, s1, 3',
      0xBC38:'beq s1, a5, 0xbe78',0xBC44:'jal ra, 0x12864',
      0xBFB2:'lbu a5, 16(s2)',0xBFBA:'beqz a5, 0xc154',
      0xBFD0:'li a2, 17',0xBFD6:'bltu a2, a5, 0xc026',
      0xC154:'li a0, 0',0xC156:'jal ra, 0xa128',
      0xC1A8:'sb zero, -664(a5)',0xC1B2:'j 0xc154',
      0x10766:'jal ra, 0x106b8',0x10778:'sb a5, 3(s0)',
      0x10794:'srli a5, a5, 0x4',0x107A6:'j 0x12864',
      0x107BC:'j 0x106b8',0x107F6:'addi a4, a4, 200',
      0x1080C:'addi a5, a5, 200',0x1082A:'addi a5, a5, 25',
      0x10864:'sb a5, 3(s0)',0x10888:'sb a4, 6(a0)',
      0x108A4:'jal ra, 0x106b8',0x108AA:'auipc a5, 0x1fffb',
      0x108AE:'lbu a5, 1802(a5)',0x108B8:'li a4, 15',
      0x108BC:'rem a5, a5, a4',0x108D0:'sb a5, 4(s0)',
      0x1091C:'j 0x12864',0x1098C:'sb a5, 1592(a4)',
      0x12924:'jal ra, 0x10586',0x12928:'jal ra, 0x12820',
      0x1292E:'jal ra, 0x128ec',0x12934:'jal ra, 0x128ec',
      0x12AB6:'sh zero, 0(s0)',0x12AC0:'jal ra, 0x82c8',
      0x12B96:'jal ra, 0x14af8',0x1286E:'jal ra, 0x8214',
      0x128A6:'jal ra, 0x189f8',0x128B4:'jal ra, 0x168f0',
      0x16942:'jal ra, 0x8518',0x1696C:'jalr a5',
      0x1699C:'andi a1, a1, 255',0x169A0:'jal ra, 0x16652',
      0x16D06:'jal ra, 0x1291c',0x16DD6:'jalr a5',
    }
    for va,op in expected.items(): assert rs[va]['opcode']==op,(hx(va),op)
    equations=[(0xBE80,0x20000000,124,0x2000BEFC),
      (0xC1A4,0x20000000,-664,0x2000BF0C),
      (0x108AA,0x1FFFB000,1802,0x2000BFB4),
      (0x108C8,0x1FFFB000,1784,0x2000BFC0),
      (0x10988,0x1FFFB000,1592,0x2000BFC0),
      (0xBFDA,0xE000,-1338,0x19AA0),
      (0xC03E,0xE000,-1366,0x19AE8),
      (0xC130,0xE000,-1564,0x19B14),
      (0x1293E,0x8000,-1574,0x1A318)]
    for va,upper,imm,wanted in equations:
        assert (va+upper+imm)&0xFFFFFFFF==wanted
        w=int.from_bytes(bytes.fromhex(rs[va]['bytes']),'little')
        assert w&127==0x17 and w&0xFFFFF000==upper
    for _,q in retained():
        for e in q['immediate_control_edges']:
            if e['type']=='cjmp' and q['lo']!=0x8518:
                assert e['within_envelope'],(q['name'],e)
        assert all(r['opcode']!='illegal' for r in q['rows'])
    starts=set(rs)
    for t in table_capture():
        if t['kind']=='relative32': assert all(e['target'] in starts for e in t['entries'])
    assert not any(q['kind']=='unresolved_indirect' for q in call_ledger()['indirect_edges'])
    return {'opcode_anchors':len(expected),'address_equations':len(equations),
       'all_relative_table_targets_freshly_decoded':True,
       'conditional_targets_within_full_envelopes':True,
       'unresolved_indirect_calls':0,
       'remaining_direct_frontier':call_ledger()['frontier'],
       'whole_feature_semantic_closure':False}
def main():
    a=argparse.ArgumentParser(); a.add_argument('--emit'); a.add_argument('--verify',action='store_true')
    a.add_argument('--assembly',action='store_true'); a.add_argument('--index',action='store_true')
    a.add_argument('--ledger',action='store_true'); ns=a.parse_args()
    before=identities()
    if ns.index or ns.ledger:
        print(json.dumps(coverage_index() if ns.index else call_ledger(),separators=(',',':'))); return
    if ns.emit:
        if ns.emit=='tables': result={'runtime_sha256':PIN,'tables':table_capture()}
        else: result={'runtime_sha256':PIN,'canonical_sha256':CPIN,
          'original_executed':False,'emulated':False,'network':False,'hardware':False,
          'regions':[capture(s) for s in groups()[ns.emit]]}
        assert before==identities()
        print(json.dumps(result,separators=(',',':'))); return
    if ns.assembly:
        print('; R21 static consumer envelopes. No original target execution.\n; Parameter-bound8518 is only selected length11/fill0 path.\n')
        for group in groups():
            d=load(HERE/f'evidence-{group}.json')
            for q in d['regions']:
                print(f"\n; {q['name']} {hx(q['lo'])}..{hx(q['hi_exclusive'])} exclusive: {q['coverage']}")
                for r in q['rows']: print(f"{r['addr']:08x}  {r['bytes']:<8}  {r['opcode']}")
        return
    assert ns.verify
    count=0; scopes=0; exceptions=[]
    for group, specs in groups().items():
        saved=load(HERE/f'evidence-{group}.json')
        assert len(specs)==len(saved['regions'])
        for spec,old in zip(specs,saved['regions']):
            new=capture(spec)
            assert new==old,('capture mismatch',group,spec[0])
            count+=len(new['rows']); scopes+=1; exceptions.extend(new['canonical_exceptions'])
    assert load(HERE/'evidence-tables.json')['tables']==table_capture()
    assert load(HERE/'coverage-index.json')==coverage_index()
    assert load(HERE/'call-ledger.json')==call_ledger()
    semantics=semantic_validate()
    assert before==identities()
    print(json.dumps({'status':'PASS','regions':scopes,'instruction_records':count,
      'identities_unchanged':True,'canonical_exceptions':exceptions,
      'tables':len(TABLES),'original_executed':False,'emulated':False,'network':False,
      'hardware':False,'identities':before,'semantic_validation':semantics},separators=(',',':')))
if __name__=='__main__': main()
