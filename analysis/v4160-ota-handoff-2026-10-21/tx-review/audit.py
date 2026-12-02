"""Read-only receipt/PE/source binding review; --write only writes this review."""
import argparse,hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MODEL=ROOT/'experiments/tsl9-apk-tx-contract'
PARENT={'c':'2e0040d80787467aa20dfc6d19f1a309-c','cpp':'0d291795ffa547aba416632f1d045a41-cpp'}
OWN={'c':'8d4cc35d812e4341ad822d72f55bb89e-c','cpp':'685918b7a1734ae784eb7e3c0dfe8f07-cpp'}
NAMES=['src/apk_tx.c','src/apk_tx.h','tests/test_apk_tx.c','verify.ps1','verify-source.py','source-map.json','README.md']
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise AssertionError(m)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())}
def pe(p,digest):
    b=p.read_bytes();need(sha(b)==digest,'PE hash '+str(p));need(b[:2]==b'MZ','DOS header')
    at=struct.unpack_from('<I',b,60)[0];need(b[at:at+4]==b'PE\0\0' and struct.unpack_from('<H',b,at+4)[0]==0x8664,'host x64 PE')
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':digest,'PE_machine':0x8664}
def receipt(p,mode,groups,checks,parent):
    r=load(p);need(r['passed'] and r['mode']==mode,'receipt mode/pass')
    need(r['tests']['passed'] and r['tests']['groups']==groups and r['tests']['checks']==checks,'test counters')
    for name,h in r['source_sha256'].items():
        f=MODEL/name if parent else Path(name);need(sha(f.read_bytes())==h,'actual receipt source '+name)
    if parent:
        need(set(r['source_sha256'])==set(NAMES),'exact seven model sources')
        for name,h in r['input_sha256'].items():need(sha(Path(name).read_bytes())==h,'actual input '+name)
        need(len(r['input_sha256'])==26,'26 actual inputs')
        need(not r['target_execution'] and not r['native_BIN'] and not r['OTA_ready'],'parent evidence bounds')
    for key in ['original_executed','network','BLE','hardware']:need(r[key] is False,'evidence boundary '+key)
    need(sha(Path(r['compiler']).read_bytes())==r['compiler_sha256'],'actual compiler identity')
    return dict(**pin(p),tests=r['tests'],executable=pe(Path(r['executable']),r['executable_sha256']),source_sha256=r['source_sha256'])
def inspect():
    parent={mode:receipt(MODEL/'build'/name/'verification.json',mode,15,131,True) for mode,name in PARENT.items()}
    own={mode:receipt(HERE/'build'/name/'verification.json',mode,8,268063,False) for mode,name in OWN.items()}
    need(parent['c']['source_sha256']==parent['cpp']['source_sha256'],'same current parent sources')
    source=HERE.parent/'tx-source';seal=load(source/'final-audit.json')
    need(seal['passed'] and seal['sealed'],'original-source proof sealed')
    for row in seal['members']:
        b=(source/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'source proof member')
    need(sha((source/'exact-source.json').read_bytes())=='298fed4636dcd8d2a34e1dec67793e14a1ec4eb4f2fa2d5616de51e2df585576','21-segment original-source identity')
    r=subprocess.run([sys.executable,'-X','utf8','-B',str(source/'check-source.py'),'--check'],capture_output=True,text=True,encoding='utf8')
    need(r.returncode==0,'own original APK source-chain readonly replay '+r.stderr)
    replay=json.loads(r.stdout);need(replay['passed'] and replay['sections']==21 and len(replay['negative_fixtures'])==8,'original source replay')
    return parent,own,replay
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
    parent,own,replay=inspect()
    if a.write:
        report={'schema':'APK127-TX-INDEPENDENT-REVIEW-v1','passed':True,'blocking_findings':[],
          'parent_receipts':{k:{x:v[x] for x in ['path','sha256']} for k,v in parent.items()},
          'parent_artifact_review':parent,'independent_receipts':own,
          'reviewed_source_hashes':{n:sha((MODEL/n).read_bytes()) for n in NAMES},
          'reviewed_document_hashes':{'experiments/tsl9-apk-tx-contract/README.md':sha((MODEL/'README.md').read_bytes())},
          'source_proof':pin(HERE.parent/'tx-source/final-audit.json'),'source_replay':replay,
          'semantic_review':[
           {'subject':'framing','confirmed':'Tx original55/127, command, low16 BE length, payload, sum8 excluding prefix; byte inputs and integer lengths within own domain.'},
           {'subject':'shared state and stale callbacks','confirmed':'Function object shared buf/index/retry; new begin replaces queue; callbacks use current state without generation gate. Undefined value allowed in failed-write branch beyond chunks.'},
           {'subject':'ordering','confirmed':'Success increments index before connectivity test, then resets retry only when connected. Failure checks connectivity before preincrement and resend iff count<10. Final true callback resets retry but produces no further write.'},
           {'subject':'MTU','confirmed':'One snapshot,cap244,no source positive guard; host stalled terminates admitted event trace after prefix reset, blocks begin/success/failure and does not assert original recovery.'},
           {'subject':'UID','confirmed':'Existing short byte array produces14zeros; length>=18 copies[4,18); absent object marked DOMAIN, not invented zero UID.'},
           {'subject':'memory','confirmed':'Borrowed host views must be copied at submission; nonalias/capacity/allocation-success restrictions are explicit. No target address dereference or BLE backend.'},
           {'subject':'validation wording','confirmed':'Host EXEs/roundtrip and adversarial callback transition probes do not prove SDK callback reachability, APK runtime, firmware or physical OTA.'}],
          'independent_groups':['256commands x5 lengths byte formula','chunk/source/MTU snapshot','nine failures plus disconnect event ordering','replacement and undefined stale callback','stalled trace blocks all three sender events','own preflight no output mutation','UID all lengths0..32','transport reset preserves pending shared queue'],
          'own_interface_boundaries':['Valid nonNULL initializer object','Byte command/payload and integer MTU only','Nonoverlap and allocation success','Copy borrowed submissions immediately','SDK scheduling/callback origins and exceptions unknown','Host exact-counter/capacity/DOMAIN errors are not original APK guards'],
          'original_executed':False,'target_execution':False,'network':False,'BLE':False,'hardware':False,'firmware_BIN':False,'OTA_ready':False}
        (HERE/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        v=load(HERE/'review.json');need(v['passed'] and not v['blocking_findings'],'review pass')
        need(v['parent_receipts']=={k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'current final receipts')
        need(v['reviewed_source_hashes']=={n:sha((MODEL/n).read_bytes()) for n in NAMES},'current seven source pins')
    if a.check:
        s=load(HERE/'final-audit.json');need(s['passed'] and s['sealed'],'sealed review')
        for row in s['members']:
            b=(HERE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'review member '+row['path'])
        need(s['review_sha256']==sha((HERE/'review.json').read_bytes()),'review hash')
    print(json.dumps({'passed':True,'parent_groups_per_mode':15,'parent_checks_per_mode':131,'own_groups_per_mode':8,'own_checks_per_mode':268063,'source_sections':21,'original_executed':False,'BLE':False,'hardware':False}))
if __name__=='__main__':main()
