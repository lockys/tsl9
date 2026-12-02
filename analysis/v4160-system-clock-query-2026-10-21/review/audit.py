"""Offline raw/receipt/x64-PE readback; never executes original/RV32 code."""
import argparse,hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MODEL=ROOT/'experiments/tsl9-v4160-system-clock-query'
SOURCE=HERE.parent/'source'
OWN={'c':'cd1ee0af478b4ef0b94682131a9294ca-c','cpp':'13bf2fc6f7ba488289af5e001d54e445-cpp'}
MODEL_NAMES={'src/system_clock_query.c','src/system_clock_query.h','tests/test_system_clock_query.c','tests/run-tests.sh','verify.sh','source-map.json','README.md','readme.en.md','readme.zh-TW.md'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise AssertionError(m)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())}
def artifact(p,h):
    b=p.read_bytes();need(sha(b)==h,'artifact hash '+str(p))
    if b[:2]==b'MZ':
        off=struct.unpack_from('<I',b,60)[0];need(b[off:off+4]==b'PE\0\0' and struct.unpack_from('<H',b,off+4)[0]==0x8664,'x64 PE')
        return dict(**pin(p),bytes=len(b),format='x64 PE')
    need(False,'expected current Windows host PE')
def check_map(mapping,base=None):
    for n,h in mapping.items():
        p=Path(n) if Path(n).is_absolute() else base/n
        need(sha(p.read_bytes())==h,'pinned file '+str(p))
def receipt(p,mode,parent,cfg):
    r=load(p);need(r['passed'] and r['mode']==mode,'receipt mode/pass')
    n=cfg['parent_expected_tests'] if parent else {'groups':7,'checks':158}
    need(r['tests']['passed'] and all(r['tests'][k]==n[k] for k in ['groups','checks']),'final tests')
    check_map(r['source_sha256'],MODEL if parent else ROOT)
    for k in ['original_executed','network','hardware']:need(r[k] is False,'safe evidence boundary')
    if parent:
        need(r['source_sha256']==cfg['model_source_sha256'] and set(r['source_sha256'])==MODEL_NAMES,'exact frozen nine model file set')
        check_map(r['input_sha256'],ROOT)
        need(r['model']=='system-clock-query' and r['source_proof_checked'] is True,'full portable verification, not tests-only')
        need(r['original_source']['passed'] and r['original_source']['target_bytes']==214 and r['original_source']['target_instructions']==69 and r['original_source']['raw_operand_mutation_rejections']==50,'actual full raw proof receipt')
        need(load(Path(r['executable']).parent/'test-output.json')==r['tests'],'actual parent test output')
        need(all(x in r['compile_flags'] for x in ['/W4','/WX','/TP' if mode=='cpp' else '/TC','/std:c++17' if mode=='cpp' else '/std:c11']),'actual Windows mode/strict flags')
        for k in ['ISA_emulation','native_BIN','OTA_ready','original_ABI_proved']:need(r[k] is False,'model claim limit')
    need(sha(Path(r['compiler']).read_bytes())==r['compiler_sha256'],'compiler hash')
    return dict(**pin(p),tests=r['tests'],source_sha256=r['source_sha256'],input_sha256=r.get('input_sha256',{}),compiler={'path':r['compiler'],'sha256':r['compiler_sha256']},executable=artifact(Path(r['executable']),r['executable_sha256']))
def inspect():
    cfg=load(HERE/'review-inputs.json');parents={}
    for mode,row in cfg['parent_receipts'].items():
        p=ROOT/row['path'];need(sha(p.read_bytes())==row['sha256'],'parent receipt digest');parents[mode]=receipt(p,mode,True,cfg)
    need(set(parents)=={'c','cpp'},'two formal modes')
    own={k:receipt(HERE/'build'/v/'verification.json',k,False,cfg) for k,v in OWN.items()}
    seal=load(SOURCE/'final-audit.json');need(seal['passed'] and seal['sealed'] and sha((SOURCE/'final-audit.json').read_bytes())==cfg['source_seal_sha256'],'source seal')
    for row in seal['members']:
        b=(SOURCE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'source member')
    sm=load(SOURCE/'source-map.json');fw=ROOT/sm['firmware']['relative_path'];raw=fw.read_bytes()
    need(len(raw)==76800 and sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','original ID2966')
    for row in sm['instructions']:
        b=bytes.fromhex(row['raw_hex']);need(len(b)==row['width'] and raw[row['pc']-0x8000:row['pc']-0x8000+len(b)]==b,'raw instruction slice')
    need(len(sm['auxiliary_reset_rows'])==14,'auxiliary reset mapping rows')
    for row in sm['auxiliary_reset_rows']:
        b=bytes.fromhex(row['bytes']);need(len(b)==row['size'] and raw[row['addr']-0x8000:row['addr']-0x8000+len(b)]==b,'auxiliary raw instruction slice')
    for row in sm['source_spans']:
        b=raw[row['start']-0x8000:row['end_exclusive']-0x8000];need(len(b)==row['bytes'] and sha(b)==row['sha256'],'source span')
    rd=load(HERE/'raw-r2.json');need(sha(Path(rd['tool']).read_bytes())==rd['tool_sha256'],'r2 executable identity')
    rr=[r for g in rd['raw_instruction_groups'] for r in g];need(len(rr)==69 and sum(r['size'] for r in rr)==214,'own exact r2 capture')
    for row in rr:
        pc=row.get('addr',row.get('offset'));b=bytes.fromhex(row['bytes']);need(raw[pc-0x8000:pc-0x8000+len(b)]==b,'own r2 raw slice')
    need({r.get('addr',r.get('offset')) for r in rr}=={r['pc'] for r in sm['instructions']},'independent source start set')
    run=subprocess.run([sys.executable,'-X','utf8','-B',str(SOURCE/'inspect-source.py'),'--check','--firmware',str(fw),'--source-root',str(SOURCE)],capture_output=True,text=True,encoding='utf8')
    need(run.returncode==0,'static raw replay '+run.stderr);replay=json.loads(run.stdout)
    need(replay['passed'] and replay['target_bytes']==214 and replay['target_instructions']==69 and replay['raw_operand_mutation_rejections']==50,'source replay counts')
    plan=load(HERE/'mutants/plan.json');neg=load(HERE/'mutants/verification.json')
    need(plan['original_source_sha256']==sha((MODEL/'src/system_clock_query.c').read_bytes()),'negative frozen source')
    need(neg['passed'] and len(neg['records'])==6 and neg['harness_sha256']==sha((HERE/'independent.c').read_bytes()),'six negative matrix')
    need(sha(Path(neg['compiler']).read_bytes())==neg['compiler_sha256'],'negative compiler')
    need({(r['mode'],r['case']) for r in neg['records']}=={(m,c['case']) for m in ['c','cpp'] for c in plan['fixtures']},'complete negative matrix')
    for c in plan['fixtures']:need(sha((HERE/c['path']).read_bytes())==c['sha256'],'negative source')
    for r in neg['records']:
        c=next(x for x in plan['fixtures'] if x['case']==r['case']);need(r['passed'] and r['rejected'] and r['exit_code']==1 and c['required_failure_text'] in r['failure'],'independent behavioral rejection')
        need(r['source_sha256']==c['sha256'],'actual mutated source');artifact(Path(r['executable']),r['executable_sha256'])
        need((Path(r['executable']).parent/'test-output.txt').read_text(encoding='utf-8-sig').strip()==r['failure'].strip(),'actual negative log')
    return cfg,parents,own,replay,neg
def main():
    a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--check',action='store_true');args=a.parse_args()
    cfg,parents,own,replay,neg=inspect()
    if args.write:
        v={'schema':'ID2966-system-clock-query-independent-review-v1','passed':True,'blocking_findings':[],
           'parent_receipts':{k:{x:r[x] for x in ['path','sha256']} for k,r in parents.items()},'parent_artifact_review':parents,'independent_receipts':own,
           'reviewed_source_hashes':cfg['model_source_sha256'],'reviewed_document_hashes':{n:sha((ROOT/n).read_bytes()) for n in cfg['reviewed_documents']},'reviewed_tool_hashes':{n:sha((ROOT/n).read_bytes()) for n in ['scripts/portable_verify.py','verify.sh']},
           'source_proof':pin(SOURCE/'final-audit.json'),'source_replay':replay,'source_factmap':pin(HERE/'source-facts.json'),'independent_raw_evidence':pin(HERE/'raw-r2.json'),
           'negative_matrix':neg,'independent_groups':['freshRCC/table/global reads and low5 shift','PLL multiplier/base branch fresh reads','liveGP/A4 synthetic environment changes','partialguard/arithmetic conservative knowledge','unsignedDIVU/mask/storewidth/live clobber','budget/HALT/TRANSFER prefixes/profile','exact typedMLinit bridge'],
           'API_review':['Effect request snapshots address/registers before provider; destination update occurs after accepted result.','Source noSP frame/noA0return assignment; explicit provider may change represented registers, while preserving enginecontrol/budget.','No cached MMIO/table/global values or initializer immutability assumption; shift low5 and unsigned divide preserved.','ML bridge exact9254/925C routes; othercallee9A42 and final return-route knowledge remain separate obligations.'],
           'limits':['Synthetic providers do not identify physical MMIO/register semantics or timing','Candidate chip-family interpretation does not establish physicalSKU, oscillator or installedresident','RAM table lifetime/alias/IRQ interference remain conditional; unknowns are not zero-filled','Windows independent MSVC runner is not cross-platform evidence; parentportable verification is separately pinned','No originalISA execution/emulation, nativeBIN, hardware orOTA proof'],
           'documentation_languages':['en','zh-Hant'],'original_executed':False,'ISA_emulation':False,'network':False,'hardware':False,'native_BIN':False,'OTA_ready':False,'original_ABI_proved':False}
        (HERE/'review.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        v=load(HERE/'review.json');need(v['passed'] and not v['blocking_findings'],'review pass');need(v['reviewed_source_hashes']==cfg['model_source_sha256'],'source review pins')
        need(v['parent_receipts']=={k:{x:r[x] for x in ['path','sha256']} for k,r in parents.items()},'current receipts')
        for n,h in v['reviewed_document_hashes'].items():need(sha((ROOT/n).read_bytes())==h,'document pin')
        for n,h in v['reviewed_tool_hashes'].items():need(sha((ROOT/n).read_bytes())==h,'portable tool pin')
    if args.check:
        s=load(HERE/'final-audit.json');need(s['passed'] and s['sealed'],'sealed review')
        for row in s['members']:
            b=(HERE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'sealed member '+row['path'])
        need(s['review_sha256']==sha((HERE/'review.json').read_bytes()),'review digest')
    print(json.dumps({'passed':True,'parent_tests_per_mode':cfg['parent_expected_tests'],'independent_groups_per_mode':7,'independent_checks_per_mode':158,'compiled_behavior_negative_rejections':6,'source_bytes':214,'source_instructions':69,'raw_operand_mutation_rejections':50,'original_executed':False,'hardware':False}))
if __name__=='__main__':main()
