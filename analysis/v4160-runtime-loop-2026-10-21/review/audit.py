"""Read-only raw/receipt/host-PE review; never executes original or RV32 code."""
import argparse, hashlib, json, struct, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MODEL=ROOT/'experiments/tsl9-v4160-runtime-loop'
SOURCE=HERE.parent/'source'
NAMES=['src/runtime_loop.c','src/runtime_loop.h','tests/test_runtime_loop.c','tests/run-tests.ps1','verify.ps1','source-map.json','README.md']
OWN={'c':'71b9a7e8b1e34453b4db57f0f79d729f-c','cpp':'ee889381c7a0423f8f60c53025af64a5-cpp'}
SOURCE_SEAL='74c6867dad4b8bc8abcdb9b6ef1876a78ae2d1865ea33bba1c6d93553eeb66f4'
FINAL_C='2a9ac6aeea404fd92850abb32b1d7905ba115bbcae8e969f5181b256f679bd62'
def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def need(v,m):
    if not v: raise AssertionError(m)
def pin(p): return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())}
def pe(p,h):
    b=p.read_bytes();need(sha(b)==h and b[:2]==b'MZ','host PE bytes')
    o=struct.unpack_from('<I',b,60)[0]
    need(b[o:o+4]==b'PE\0\0' and struct.unpack_from('<H',b,o+4)[0]==0x8664,'host x64 PE')
    return dict(**pin(p),bytes=len(b),PE_machine=0x8664)
def receipt(p,mode,parent):
    r=load(p);need(r['passed'] and r['mode']==mode,'receipt mode/pass')
    need(r['tests']['passed'] and r['tests']['groups']==(6 if parent else 7) and r['tests']['checks']==(1431 if parent else 293),'final tests')
    for name,h in r['source_sha256'].items():
        f=MODEL/name if parent else Path(name);need(sha(f.read_bytes())==h,'source pin '+name)
    need(sha(Path(r['compiler']).read_bytes())==r['compiler_sha256'],'compiler pin')
    for key in ['original_executed','network','hardware']:need(r[key] is False,'execution boundary')
    if parent:
        need(set(r['source_sha256'])==set(NAMES) and len(r['input_sha256'])==8,'7 sources/8 inputs')
        for name,h in r['input_sha256'].items():need(sha(Path(name).read_bytes())==h,'input '+name)
        for key in ['ISA_emulation','native_BIN','OTA_ready','original_ABI_proved']:need(r[key] is False,'scope boundary')
    v=dict(**pin(p),tests=r['tests'],source_sha256=r['source_sha256'],compiler=pin(Path(r['compiler'])) if Path(r['compiler']).is_relative_to(ROOT) else {'path':r['compiler'],'sha256':r['compiler_sha256']},executable=pe(Path(r['executable']),r['executable_sha256']))
    if parent:v['input_sha256']=r['input_sha256']
    return v
def inspect():
    cfg=load(HERE/'review-inputs.json');parent={}
    for mode,row in cfg['parent_receipts'].items():
        p=ROOT/row['path'];need(sha(p.read_bytes())==row['sha256'],'final receipt hash');parent[mode]=receipt(p,mode,True)
    need(set(parent)=={'c','cpp'} and parent['c']['source_sha256']==parent['cpp']['source_sha256'],'same final model files')
    need(sha((MODEL/'src/runtime_loop.c').read_bytes())==FINAL_C,'corrected final C')
    own={k:receipt(HERE/'build'/v/'verification.json',k,False) for k,v in OWN.items()}
    s=load(SOURCE/'final-audit.json');need(s['passed'] and s['sealed'] and sha((SOURCE/'final-audit.json').read_bytes())==SOURCE_SEAL,'source seal')
    for row in s['members']:
        b=(SOURCE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'source sealed member')
    sm=load(SOURCE/'source-map.json');fw=ROOT/sm['firmware']['relative_path'];raw=fw.read_bytes()
    need(len(raw)==76800 and sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','original ID2966')
    rows=sm['instructions'];need(len(rows)==80 and sum(r['width'] for r in rows)==220,'80 instructions/220 bytes')
    for r in rows:
        b=bytes.fromhex(r['raw_hex']);need(len(b)==r['width'] and b==raw[r['pc']-0x8000:r['pc']-0x8000+len(b)],'independent raw slice')
    for r in sm['source_spans']:
        b=raw[r['start']-0x8000:r['end_exclusive']-0x8000];need(len(b)==r['bytes'] and sha(b)==r['sha256'],'source span')
    run=subprocess.run([sys.executable,'-X','utf8','-B',str(SOURCE/'inspect-source.py'),'--check','--firmware',str(fw),'--source-root',str(SOURCE)],capture_output=True,text=True,encoding='utf8')
    need(run.returncode==0,'source raw replay '+run.stderr);replay=json.loads(run.stdout)
    need(replay['passed'] and replay['bytes']==220 and replay['instructions']==80 and replay['raw_operand_mutation_rejections']==45,'source replay')
    plan=load(HERE/'final-mutants/plan.json');neg=load(HERE/'final-mutants/verification.json')
    need(plan['original_source_sha256']==FINAL_C and len(plan['fixtures'])==3,'current negative source')
    need(neg['passed'] and len(neg['records'])==6 and neg['harness_sha256']==sha((HERE/'independent.c').read_bytes()),'6 current host negatives')
    need(sha(Path(neg['compiler']).read_bytes())==neg['compiler_sha256'],'negative compiler')
    expected={(mode,row['case']) for mode in ['c','cpp'] for row in plan['fixtures']}
    need({(r['mode'],r['case']) for r in neg['records']}==expected,'complete 3x2 negative matrix')
    for row in plan['fixtures']:need(sha((HERE/row['path']).read_bytes())==row['sha256'],'mutant source')
    for r in neg['records']:
        case=next(x for x in plan['fixtures'] if x['case']==r['case'])
        need(r['passed'] and r['rejected'] and r['exit_code']==1 and case['required_failure_text'] in r['failure'],'compiled mutant behavior rejection')
        need(r['source_sha256']==case['sha256'],'mutant source receipt');pe(Path(r['executable']),r['executable_sha256'])
        need((Path(r['executable']).parent/'test-output.txt').read_text(encoding='utf-8-sig').strip()==r['failure'].strip(),'actual failure log')
    return parent,own,replay,neg
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
    parent,own,replay,neg=inspect()
    if a.write:
        v={'schema':'ID2966-RUNTIME-LOOP-INDEPENDENT-REVIEW-v1','passed':True,'blocking_findings':[],
           'parent_receipts':{k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'parent_artifact_review':parent,'independent_receipts':own,
           'reviewed_source_hashes':{n:sha((MODEL/n).read_bytes()) for n in NAMES},
           'reviewed_document_hashes':{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in [MODEL/'README.md',SOURCE/'README.md']},
           'source_proof':pin(SOURCE/'final-audit.json'),'source_replay':replay,'negative_matrix':neg,
           'resolved_findings':[
             {'id':'R1','problem':'Non-tail call boundary omitted already formed link RA when target/provider/budget stopped.','resolution':'Local non-tail link RA now precedes request snapshot and admission; tail928C forms no new link.','regression':'budget1 init RA9258, missing provider, and unknown9058 target after mode0 clears retain RA905A.'},
             {'id':'R2','problem':'Compatible identical partial sets were incorrectly accepted as tail return route identity.','resolution':'Compatible incomplete routes halt UNKNOWN_CONTROL. Fully known equality continues; any definitely differing known bit gives OTHER_RETURN/TRANSFER.','regression':'fresh saved partial RA, matching partial provider echo, stops928C; no main loop suffix.'}],
           'semantic_review':[
             'Exact initialization14 direct calls, fresh liveSP/RA reload and tail17BF6; callee clobbers remain live.',
             'Loop loads current RAM slot every iteration and uses current S0/S1/S2 after providers;819C lowbit clear; permanent81A8 backedge has no epilogue.',
             'Dispatcher scans bits0..14, samples pointer then mode then argument, clears+4/+8 only sampled mode0, calls sampled pointer; callback can clobber liveS0/S1/SP.',
             'Postcallback result uses low16(liveS1 XOR (1<<(liveS0&31))), not callbackA0. Fresh RA/S0/S1 restores use liveSP.',
             'Partial masks remain conservative; unknown guards stop before unproved effects. HALT/TRANSFER/budget preserve accepted prefix and never trigger cleanup/suffix.',
             'Selected resident MRET bridge requires its explicit profile/boundary and fully known9008, transfers only represented snapshots; no inferred physical ABI.'],
           'independent_groups':['live init clobber/freshRA/partialtail','link/provider/budget/unknowntarget prefix','loop fresh slot/livecallee clobbers','dispatcher sampled reads/live callback and restore','dispatcher partial/null/index guards','main permanent-loop budget and explicit suffix','missing route and typed handoff'],
           'historical_evidence':'Earlier own builds and mutants/ matrix are retained history. Only final-mutants/ and the listed current receipts establish corrected-source results.',
           'limits':['Whole-callee providers and memory/RET preservation are explicit synthetic assumptions','Unknown external ABI, actual installed resident, aliases/interrupt interference and hardware behavior remain open','No original code execution, ISA emulation, new native BIN, OTA transfer or physical compatibility result'],
           'documentation_languages':['en','zh-Hant'],'original_executed':False,'ISA_emulation':False,'network':False,'hardware':False,'native_BIN':False,'OTA_ready':False,'original_ABI_proved':False}
        (HERE/'review.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        v=load(HERE/'review.json');need(v['passed'] and not v['blocking_findings'],'review passed')
        need(v['reviewed_source_hashes']=={n:sha((MODEL/n).read_bytes()) for n in NAMES},'review current sources')
        need(v['parent_receipts']=={k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'review final receipts')
        for n,h in v['reviewed_document_hashes'].items():need(sha((ROOT/n).read_bytes())==h,'review document')
    if a.check:
        s=load(HERE/'final-audit.json');need(s['passed'] and s['sealed'],'review sealed')
        for r in s['members']:
            b=(HERE/r['path']).read_bytes();need(len(b)==r['bytes'] and sha(b)==r['sha256'],'review member '+r['path'])
        need(s['review_sha256']==sha((HERE/'review.json').read_bytes()),'review hash')
    print(json.dumps({'passed':True,'parent_groups_per_mode':6,'parent_checks_per_mode':1431,'independent_groups_per_mode':7,'independent_checks_per_mode':293,'compiled_behavior_negative_rejections':6,'source_bytes':220,'source_instructions':80,'raw_operand_mutation_rejections':45,'original_executed':False,'hardware':False}))
if __name__=='__main__':main()
