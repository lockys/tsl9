"""Read-only selected-helper/source/host-PE review; no ISA or UID access."""
import argparse,hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MODEL=ROOT/'experiments/tsl9-boot2580-uid-helper'
SOURCE=HERE.parent/'source'
NAMES=['src/uid_helper.c','src/uid_helper.h','tests/test_uid_helper.c','verify.ps1','source-map.json','README.md']
OWN={'c':'86db2a556b2b4c5cb0041c50c93739fc-c','cpp':'b2e45d77e9a640faa9d62f7377c547af-cpp'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise AssertionError(m)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())}
def pe(p,digest):
    b=p.read_bytes();need(sha(b)==digest and b[:2]==b'MZ','actual host executable bytes')
    at=struct.unpack_from('<I',b,60)[0];need(b[at:at+4]==b'PE\0\0' and struct.unpack_from('<H',b,at+4)[0]==0x8664,'x64 PE, not RV32')
    return dict(**pin(p),bytes=len(b),PE_machine=0x8664)
def receipt(p,mode,parent):
    r=load(p);need(r['passed'] and r['mode']==mode,'receipt mode/pass')
    need(r['tests']['passed'] and r['tests']['groups']==(6 if parent else 8) and r['tests']['checks']==(817 if parent else 577),'current test counts')
    for name,h in r['source_sha256'].items():
        f=MODEL/name if parent else Path(name);need(sha(f.read_bytes())==h,'actual source '+name)
    if parent:
        need(set(r['source_sha256'])==set(NAMES),'six current model sources')
        need(len(r['input_sha256'])==9,'nine actual source/BOOT/command inputs')
        for name,h in r['input_sha256'].items():need(sha(Path(name).read_bytes())==h,'actual input '+name)
        for key in ['ISA_emulation','real_UID_used','OTA_ready','native_BIN','original_ABI_proved']:need(r[key] is False,'boundary '+key)
    for key in ['original_executed','network','hardware']:need(r[key] is False,'evidence boundary')
    need(sha(Path(r['compiler']).read_bytes())==r['compiler_sha256'],'actual compiler identity')
    result=dict(**pin(p),tests=r['tests'],source_sha256=r['source_sha256'],executable=pe(Path(r['executable']),r['executable_sha256']))
    if parent:result['input_sha256']=r['input_sha256']
    return result
def inspect():
    inputs=load(HERE/'review-inputs.json');parent={}
    for mode,row in inputs['parent_receipts'].items():
        p=ROOT/row['path'];need(sha(p.read_bytes())==row['sha256'],'final receipt pin');parent[mode]=receipt(p,mode,True)
    need(set(parent)=={'c','cpp'} and parent['c']['source_sha256']==parent['cpp']['source_sha256'],'two final identical sources')
    own={mode:receipt(HERE/'build'/name/'verification.json',mode,False) for mode,name in OWN.items()}
    seal=load(SOURCE/'final-audit.json');need(seal['passed'] and seal['sealed'],'source sealed')
    need(sha((SOURCE/'final-audit.json').read_bytes())=='f289289b6dcd47b70a78d9f9b60a1af0384726b53ade99bbb5a34823b0ca715a','source seal identity')
    for row in seal['members']:
        b=(SOURCE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'source member')
    source=load(SOURCE/'source-map.json');firmware=ROOT/source['selected_BOOT']['relative_path'];raw=firmware.read_bytes()
    need(len(raw)==12288 and sha(raw)=='650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb','original BOOT identity')
    need(len(source['instructions'])==48,'48 instructions');pc=0x1c4a;body=b''
    for row in source['instructions']:
        b=bytes.fromhex(row['raw_hex']);need(row['pc']==pc and len(b)==row['width'] and b==raw[pc-4096:pc-4096+len(b)],'own raw-byte source row');body+=b;pc+=len(b)
    need(pc==0x1cc4 and len(body)==122 and sha(body)=='aeb3f1e819acd6c47f3aebd7fe001eed6df51aa6c1e8a994cf6de66a7c88d8d4','complete two-helper span')
    r=subprocess.run([sys.executable,'-X','utf8','-B',str(SOURCE/'inspect-source.py'),'--check','--firmware',str(firmware),'--source-root',str(SOURCE)],capture_output=True,text=True,encoding='utf8')
    need(r.returncode==0,'readonly source replay '+r.stderr);replay=json.loads(r.stdout)
    need(replay['passed'] and replay['instructions']==48 and replay['raw_mutation_rejections']==24,'source counts')
    return parent,own,replay
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();parent,own,replay=inspect()
    if a.write:
        v={'schema':'BOOT2580-UID-HELPER-INDEPENDENT-REVIEW-v1','passed':True,'blocking_findings':[],
          'parent_receipts':{k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'parent_artifact_review':parent,'independent_receipts':own,
          'reviewed_source_hashes':{n:sha((MODEL/n).read_bytes()) for n in NAMES},
          'reviewed_document_hashes':{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in [MODEL/'README.md',SOURCE/'README.md']},
          'source_proof':pin(SOURCE/'final-audit.json'),'source_replay':replay,
          'original_raw_review':{'start':0x1c4a,'end_exclusive':0x1cc4,'instructions':48,'bytes':122,'sha256':'aeb3f1e819acd6c47f3aebd7fe001eed6df51aa6c1e8a994cf6de66a7c88d8d4'},
          'semantic_review':[
            {'subject':'partial prologue','confirmed':'SP-16/S1save precede first slot read1C52; S0/S2/RA saves have not happened if that provider stops.'},
            {'subject':'fresh values','confirmed':'After copy1, source2 uses live S0 before restore, slot2 uses live S1 before restore, destination2 uses live S2+8 before restore. Frame loads and SP use current state; copy provider mutations remain visible.'},
            {'subject':'control','confirmed':'Tail copy carries restored normalized RA; standalone build exposes it, compare requires1C94. Bridge only permits22AC/22DA, synchronizes SP on nonreturn, and gates final return route. Changed routes TRANSFER; unknown routes HALT; lowbit-only unknown can normalize to a known route.'},
            {'subject':'comparison','confirmed':'Full length14 guard before frame/copy; input byte before expected-frame byte; first mismatch or14 equal bytes sets raw1/0; unknown branch data stops. Fresh RA/S0 reload and SP+32 precede explicit RET.'},
            {'subject':'budget and provider','confirmed':'Memory/copy/return are explicit whole-effect providers, not CPU instruction execution. Fixed source arithmetic prefix remains when request admission stops. No implicit resume after HALT/TRANSFER; new activation preserves memory/register data.'}],
          'independent_groups':['first-slot HALT sees only partial prologue','output aliases savedRA and changes tail route','copy mutates SP/S0/S1/S2 before fresh computations/restores','partial length inequality/unknown/return transfer','incoming aliases expected frame plus input-first mutation','inner tail lowbit normalization/unknown/wrong routes','outer changed RET and exact command bridge gates','budget0/1/2 prefix and SP synchronization'],
          'limits':['Provider RETURNED conditionally establishes stated continuation; actual ROM ABI remains unknown','Frame/register alias cases use synthetic memory, not physical stack/IRQ claims','Source geometry12 distinct addresses with repeated suffix needs stable correct copy semantics; no actual identifier read','Bridge supplies only source-bound helper semantics, not resident/hardware UID access','Host executable/test hashes are not firmware or OTA evidence'],
          'original_executed':False,'ISA_emulation':False,'network':False,'hardware':False,'real_UID_used':False,'native_BIN':False,'OTA_ready':False}
        (HERE/'review.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        v=load(HERE/'review.json');need(v['passed'] and not v['blocking_findings'],'review pass')
        need(v['reviewed_source_hashes']=={n:sha((MODEL/n).read_bytes()) for n in NAMES},'reviewed current sources')
        need(v['parent_receipts']=={k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'final receipts')
    if a.check:
        s=load(HERE/'final-audit.json');need(s['passed'] and s['sealed'],'review seal')
        for row in s['members']:
            b=(HERE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'member '+row['path'])
        need(s['review_sha256']==sha((HERE/'review.json').read_bytes()),'review digest')
    print(json.dumps({'passed':True,'parent_groups_per_mode':6,'parent_checks_per_mode':817,'own_groups_per_mode':8,'own_checks_per_mode':577,'source_bytes':122,'instructions':48,'raw_mutation_rejections':24,'original_executed':False,'real_UID_used':False,'hardware':False}))
if __name__=='__main__':main()
