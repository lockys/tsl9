"""Read-only reference entry/source/receipt/host-PE checks; no guest execution."""
import argparse,hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MODEL=ROOT/'experiments/tsl9-resident-entry-reference'
SOURCE=HERE.parent/'source'
NAMES=['src/resident_entry.c','src/resident_entry.h','src/reset_entry_bridge.c','src/reset_entry_bridge.h','tests/test_resident_entry.c','tests/run-tests.ps1','verify.ps1','source-map.json','README.md']
OWN={'c':'4a4359bbf8ef47b8a0b41f226f7b9f22-c','cpp':'bb1c5abe392e43a191e86e7c34d1884b-cpp'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise AssertionError(m)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())}
def pe(p,digest):
    b=p.read_bytes();need(sha(b)==digest and b[:2]==b'MZ','actual host executable')
    off=struct.unpack_from('<I',b,60)[0];need(b[off:off+4]==b'PE\0\0' and struct.unpack_from('<H',b,off+4)[0]==0x8664,'host x64 PE, not RV32')
    return dict(**pin(p),bytes=len(b),PE_machine=0x8664)
def receipt(p,mode,parent):
    r=load(p);need(r['passed'] and r['mode']==mode,'receipt mode/pass')
    need(r['tests']['passed'] and r['tests']['groups']==(5 if parent else 8) and r['tests']['checks']==(121496 if parent else 149883),'current final test counts')
    for name,h in r['source_sha256'].items():
        path=MODEL/name if parent else Path(name);need(sha(path.read_bytes())==h,'actual source '+name)
    if parent:
        need(set(r['source_sha256'])==set(NAMES),'nine model files')
        need(len(r['input_sha256'])==11,'eleven actual reference/source/reset inputs')
        for name,h in r['input_sha256'].items():need(sha(Path(name).read_bytes())==h,'actual input '+name)
        need(r['reference_candidate_only'] is True,'reference scope')
        for key in ['ISA_emulation','holes_filled','native_BIN','OTA_ready','original_ABI_proved']:need(r[key] is False,'evidence boundary')
    for key in ['original_executed','network','hardware']:need(r[key] is False,'no original/hardware/network execution')
    need(sha(Path(r['compiler']).read_bytes())==r['compiler_sha256'],'actual compiler')
    v=dict(**pin(p),tests=r['tests'],source_sha256=r['source_sha256'],executable=pe(Path(r['executable']),r['executable_sha256']))
    if parent:v['input_sha256']=r['input_sha256']
    return v
def inspect():
    config=load(HERE/'review-inputs.json');parent={}
    for mode,row in config['parent_receipts'].items():
        p=ROOT/row['path'];need(sha(p.read_bytes())==row['sha256'],'final receipt identity');parent[mode]=receipt(p,mode,True)
    need(set(parent)=={'c','cpp'} and parent['c']['source_sha256']==parent['cpp']['source_sha256'],'two identical current sources')
    own={mode:receipt(HERE/'build'/name/'verification.json',mode,False) for mode,name in OWN.items()}
    seal=load(SOURCE/'final-audit.json');need(seal['passed'] and seal['sealed'],'source sealed')
    need(sha((SOURCE/'final-audit.json').read_bytes())=='7fec6af377afd6669105b142d1c0f852025d6c82ad85e2743f77f4865b1295f7','source seal pin')
    for row in seal['members']:
        b=(SOURCE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'source member')
    source=load(SOURCE/'source-map.json');carrier=ROOT/source['carrier']['relative_path'];raw=carrier.read_bytes()
    need(len(raw)==191078 and sha(raw)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22','actual main carrier')
    tail=carrier.parent/'REFERENCE-CANDIDATE-ONLY-0006EAA4-0006EB2C.bin';b=tail.read_bytes()
    need(len(b)==136 and sha(b)=='7416a8d7c1d595a759e14b05918b732a9168c6003af658359d8c3f452840b450','actual separate captured tail bytes')
    rows=source['instructions'];need(len(rows)==67,'66 body instructions plus header')
    for row in rows:
        b=bytes.fromhex(row['raw_hex']);pc=row['pc'];need(len(b)==row['width'] and b==raw[pc-0x40000:pc-0x40000+len(b)],'own raw instruction slice')
    for span in source['source_spans']:
        b=raw[span['start']-0x40000:span['end_exclusive']-0x40000]
        need(len(b)==span['bytes'] and sha(b)==span['sha256'],'raw source span')
    need(sum(r['width'] for r in rows)==234,'230 body plus4 header bytes')
    r=subprocess.run([sys.executable,'-X','utf8','-B',str(SOURCE/'inspect-source.py'),'--check','--carrier',str(carrier),'--source-root',str(SOURCE)],capture_output=True,text=True,encoding='utf8')
    need(r.returncode==0,'readonly raw source replay '+r.stderr);replay=json.loads(r.stdout)
    need(replay['passed'] and replay['body_bytes']==230 and replay['body_instructions']==66 and replay['header_bytes']==4 and replay['raw_operand_mutation_rejections']==35,'source replay counts')
    return parent,own,replay,carrier,tail
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();parent,own,replay,carrier,tail=inspect()
    if a.write:
        v={'schema':'RESIDENT-ENTRY-REFERENCE-INDEPENDENT-REVIEW-v1','passed':True,'blocking_findings':[],
          'parent_receipts':{k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'parent_artifact_review':parent,'independent_receipts':own,
          'reviewed_source_hashes':{n:sha((MODEL/n).read_bytes()) for n in NAMES},
          'reviewed_document_hashes':{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in [MODEL/'README.md',SOURCE/'README.md']},
          'source_proof':pin(SOURCE/'final-audit.json'),'source_replay':replay,'actual_captured_data_inputs':[pin(carrier),pin(tail)],
          'semantic_review':[
            {'subject':'fixed entry','confirmed':'40000 jump and fixed GP/SP/12word seed setup; seed READ/SW precede register increments. Header/entry/init/seed raw bytes checked directly.'},
            {'subject':'copy helper','confirmed':'Host installed-code binding is separate from original READs. Inclusive word loop increments a1/a0 before SW; failed stores retain increments. Copy1=2957 words; copy2=35 requested, with one boundary destination shared.'},
            {'subject':'strict source frontier','confirmed':'Actual main-only provider stops at6EAA4. Actual main+136Btail stops at6EB2C missing35th READ before increments/pendingstore/RAreload/zero/MRET. Strict tests load actual files, not only ledger metadata.'},
            {'subject':'epilogue/zero','confirmed':'Fresh savedRA load, SP+16 before tailzero binding, fixed inclusive zero end3614/456stores, zero RET before expected6DEBE route check. Wrong/partial RA is not forced to MRET.'},
            {'subject':'MRET','confirmed':'Fresh external target result, no invented CSR_READ. RETURNED acknowledgement and TRANSFER both terminate transfer; unknown target mask preserved; HALT/LIMIT does not fall through.'},
            {'subject':'reset bridge','confirmed':'Only RC_HANDOFF18730/40000 admitted; RI_LIMIT maps to RC_OBSERVATION_LIMIT at seam; outer reset behavior is separately documented. GP/SP entry constants are not reset diagnostic snapshots.'}],
          'independent_groups':['actual main+tail strict source stop/main-only earlier stop','seed versus copy failed-store register prefix','installed-code binding rejection/missing/profile guards','explicit synthetic lastword and late fresh MRET bank','savedRA wrong/lowbitpartial/otherbitunknown routes','MRET normal/TRANSFER/HALT and lastzero stop','budget/no resume and host new activation','reset bridge unknown target/limit/wrongPC/strict source halt'],
          'synthetic_suffix_scope':'Some explicit test fixtures supply synthetic lastword55AA55AA to inspect suffix/control behavior; this does not modify captured files, supply the missing original word, or establish real startup.',
          'limits':['Retained V1.31 reference does not identify installed resident','RAM code binding/executable-memory/provider/no-interference are explicit premises','Missing4B original data remains unprovided; physical fault/unmapped status not proved','Fresh CSR target is provider-declared, actual privilege/IRQ/MSTATUS semantics unknown','No original ISA execution, native symbol closure, BIN or physical OTA result'],
          'reference_candidate_only':True,'original_executed':False,'ISA_emulation':False,'network':False,'hardware':False,'holes_filled':False,'native_BIN':False,'OTA_ready':False}
        (HERE/'review.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        v=load(HERE/'review.json');need(v['passed'] and not v['blocking_findings'],'review passed')
        need(v['reviewed_source_hashes']=={n:sha((MODEL/n).read_bytes()) for n in NAMES},'current reviewed model bytes')
        need(v['parent_receipts']=={k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'final reviewed receipts')
    if a.check:
        s=load(HERE/'final-audit.json');need(s['passed'] and s['sealed'],'review sealed')
        for row in s['members']:
            b=(HERE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'review member '+row['path'])
        need(s['review_sha256']==sha((HERE/'review.json').read_bytes()),'review digest')
    print(json.dumps({'passed':True,'parent_groups_per_mode':5,'parent_checks_per_mode':121496,'own_groups_per_mode':8,'own_checks_per_mode':149883,'body_bytes':230,'body_instructions':66,'header_bytes':4,'raw_operand_mutation_rejections':35,'reference_candidate_only':True,'target_execution':False,'hardware':False}))
if __name__=='__main__':main()
