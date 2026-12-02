"""Read-only reference-source, receipt, dependency and host-PE inspection."""
import argparse,hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MODEL=ROOT/'experiments/tsl9-resident-copy-reference'
SOURCE=HERE.parent/'source'
NAMES=['src/reference_copy.c','src/reference_copy.h','tests/test_reference_copy.c','tests/run-tests.ps1','verify.ps1','source-map.json','README.md']
PARENT={'c':'d839b76abb1941a3904d015596134b0e-c','cpp':'24e69d1cbb294713b9d3fd7c9dfb4b7d-cpp'}
OWN={'c':'0cbbe377b8954ef4b62a216ec77391d7-c','cpp':'db47fa31966f445d965d48c4dd1eeb3a-cpp'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise AssertionError(m)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())}
def pe(p,digest):
    b=p.read_bytes();need(sha(b)==digest and b[:2]==b'MZ','actual executable hash/header')
    at=struct.unpack_from('<I',b,60)[0];need(b[at:at+4]==b'PE\0\0' and struct.unpack_from('<H',b,at+4)[0]==0x8664,'x64 host PE')
    return dict(**pin(p),bytes=len(b),PE_machine=0x8664)
def receipt(p,mode,parent):
    r=load(p);need(r['passed'] and r['mode']==mode,'receipt mode/pass')
    need(r['tests']['passed'] and r['tests']['groups']==(5 if parent else 9) and r['tests']['checks']==(772 if parent else 583),'final test counts')
    for name,h in r['source_sha256'].items():
        f=MODEL/name if parent else Path(name);need(sha(f.read_bytes())==h,'actual source '+name)
    if parent:
        need(set(r['source_sha256'])==set(NAMES),'seven current model files');need(len(r['input_sha256'])==12,'twelve source/bridge/reference inputs')
        for name,h in r['input_sha256'].items():need(sha(Path(name).read_bytes())==h,'actual input '+name)
        need(r['reference_candidate_only'] is True,'reference scope')
        for key in ['ISA_emulation','real_UID_used','native_BIN','OTA_ready','original_ABI_proved']:need(r[key] is False,'evidence boundary')
    for key in ['original_executed','network','hardware']:need(r[key] is False,'no external execution')
    need(sha(Path(r['compiler']).read_bytes())==r['compiler_sha256'],'actual compiler')
    v=dict(**pin(p),tests=r['tests'],source_sha256=r['source_sha256'],executable=pe(Path(r['executable']),r['executable_sha256']))
    if parent:v['input_sha256']=r['input_sha256']
    return v
def inspect():
    parent={mode:receipt(MODEL/'build'/name/'verification.json',mode,True) for mode,name in PARENT.items()}
    own={mode:receipt(HERE/'build'/name/'verification.json',mode,False) for mode,name in OWN.items()}
    need(parent['c']['source_sha256']==parent['cpp']['source_sha256'],'same final sources')
    seal=load(SOURCE/'final-audit.json');need(seal['passed'] and seal['sealed'],'source sealed')
    need(sha((SOURCE/'final-audit.json').read_bytes())=='ccae5a249566dbaf96987ae87f860f929c0501eb25d50bf771eae7eaf141c020','source seal identity')
    for row in seal['members']:
        b=(SOURCE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'source member')
    s=load(SOURCE/'source-map.json');carrier=ROOT/s['source_carrier']['relative_path'];raw=carrier.read_bytes()
    need(len(raw)==191078 and sha(raw)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22','retained reference carrier')
    pc=0x405a2;body=b'';need(len(s['helper_instructions'])==18,'18 selected instructions')
    for row in s['helper_instructions']:
        b=bytes.fromhex(row['raw_hex']);need(row['source_pc']==pc and row['conditional_RAM_pc']==pc-0x405a2+0x20000332,'source/conditional RAM coordinates')
        need(len(b)==row['width'] and b==raw[pc-0x40000:pc-0x40000+len(b)],'own raw carrier slices');body+=b;pc+=len(b)
    need(pc==0x405dc and len(body)==58 and sha(body)=='558a82658cb54901945d4c2884f2e87e763f64d57c0cafa831307beb44ae0c36','complete raw helper')
    r=subprocess.run([sys.executable,'-X','utf8','-B',str(SOURCE/'inspect-source.py'),'--check','--carrier',str(carrier),'--source-root',str(SOURCE)],capture_output=True,text=True,encoding='utf8')
    need(r.returncode==0,'readonly source replay '+r.stderr);replay=json.loads(r.stdout)
    need(replay['passed'] and replay['helper_bytes']==58 and replay['helper_instructions']==18 and replay['raw_operand_mutation_rejections']==23,'raw source counts')
    return parent,own,replay
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();parent,own,replay=inspect()
    if a.write:
        v={'schema':'REFERENCE-COPY-INDEPENDENT-REVIEW-v1','passed':True,'blocking_findings':[],
          'parent_receipts':{k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'parent_artifact_review':parent,'independent_receipts':own,
          'reviewed_source_hashes':{n:sha((MODEL/n).read_bytes()) for n in NAMES},
          'reviewed_document_hashes':{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in [MODEL/'README.md',SOURCE/'README.md']},
          'source_proof':pin(SOURCE/'final-audit.json'),'source_replay':replay,
          'raw_review':{'reference_carrier_sha256':'133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22','source_span':[0x405a2,0x405dc],'conditional_RAM_span':[0x20000332,0x2000036c],'bytes':58,'instructions':18,'sha256':'558a82658cb54901945d4c2884f2e87e763f64d57c0cafa831307beb44ae0c36'},
          'semantic_review':[
            {'subject':'pre-guard effects','confirmed':'MMIO4002420C read/save, zero write and FENCE.I precede dst/src/count tests, including null/zero paths. No second fence is introduced on restore.'},
            {'subject':'live loop','confirmed':'Forward source READ8, compute destination with old index, increment u32 index before store, compare full32-bit n. Overlap propagates earlier stores; no snapshot/memmove or uint16 narrowing.'},
            {'subject':'knowledge','confirmed':'Partial saved MMIO and byte masks preserved; LBU highbits knownzero; known nonzero can pass guards, ambiguous branch stops after prefix; explicit provider handles partial addresses.'},
            {'subject':'nonreturn','confirmed':'HALT/TRANSFER/budget stop without finally restore. Failing store can already have applied memory effect while stores_returned remains0; index already advanced. No silent resume after terminal flow.'},
            {'subject':'return','confirmed':'Scalar remains destination, rawRA and normalized target retained; explicit RET provider remains conditional, not actual control/ABI proof.'},
            {'subject':'bridges','confirmed':'Explicit reference profile/target/callsite checks. Actual UB builder composition shares synthetic frame memory; reference leaf preserves modeled callee-saved registers while writes can alter words UB later restores. BOOT continuation2260 remains explicit.'}],
          'independent_groups':['MMIO ordering before all zero guards','forward overlap above/below source','post-effect failing store and budget prefix','unknown guards/count/data masks','full32 count and source/destination wrap','rawRA normalization and restore/RET stops','actual UB-to-RP savedRA alias composition','actual UB-to-RP partial copy nonreturn','profile/callsite/target/continuation bindings'],
          'historical_own_builds':'Initial own harness /WX signed-unsigned assertion warning was corrected only in this review test; failed compiler logs retained. Fresh final own receipts are9groups/583checks.',
          'limits':['Retained Dec2023 reference, not actual installed resident identity','Conditional initializer prefix mapping does not close its missing second-copy source word','Memory/MMIO/FENCE/RET providers are synthetic conditional contracts','No physical RAM/IRQ/ROM ABI or source-stability guarantee','No actual UID, native firmware image, Flash or OTA acceptance result'],
          'reference_candidate_only':True,'original_executed':False,'ISA_emulation':False,'network':False,'real_UID_used':False,'hardware':False,'native_BIN':False,'OTA_ready':False}
        (HERE/'review.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        v=load(HERE/'review.json');need(v['passed'] and not v['blocking_findings'],'review pass')
        need(v['reviewed_source_hashes']=={n:sha((MODEL/n).read_bytes()) for n in NAMES},'current reviewed source pins')
        need(v['parent_receipts']=={k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'final reviewed receipts')
    if a.check:
        s=load(HERE/'final-audit.json');need(s['passed'] and s['sealed'],'review seal')
        for row in s['members']:
            b=(HERE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'review member '+row['path'])
        need(s['review_sha256']==sha((HERE/'review.json').read_bytes()),'review hash')
    print(json.dumps({'passed':True,'parent_groups_per_mode':5,'parent_checks_per_mode':772,'own_groups_per_mode':9,'own_checks_per_mode':583,'source_bytes':58,'source_instructions':18,'raw_mutation_rejections':23,'reference_candidate_only':True,'original_executed':False,'hardware':False}))
if __name__=='__main__':main()
