"""Read-only source/receipt/host-PE review. --write writes only review.json."""
import argparse,hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MODEL=ROOT/'experiments/tsl9-boot2580-command-adapter'
SOURCE=HERE.parent/'source'
NAMES=['src/boot_command.c','src/boot_command.h','src/boot_fp_bridge.c','src/boot_fp_bridge.h','tests/test_boot_command.c','verify.ps1','source-map.json','README.md']
PARENT={'c':'0c94098982ee4551b33e94a5220242e0-c','cpp':'46dc685185f54cb98bf13ce72c9ded3b-cpp'}
OWN={'c':'bd7f784ef3da45749f1ba7bef65c047c-c','cpp':'464d88a7a3854de5952dc0e87a18f158-cpp'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
    if not v:raise AssertionError(m)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())}
def executable(p,digest):
    b=p.read_bytes();need(sha(b)==digest and b[:2]==b'MZ','host executable bytes')
    at=struct.unpack_from('<I',b,60)[0];need(b[at:at+4]==b'PE\0\0' and struct.unpack_from('<H',b,at+4)[0]==0x8664,'x64 PE, not RV32')
    return dict(**pin(p),bytes=len(b),PE_machine=0x8664)
def receipt(p,mode,parent):
    r=load(p);need(r['passed'] and r['mode']==mode,'mode/pass')
    need(r['tests']['passed'] and r['tests']['groups']==(11 if parent else 9) and r['tests']['checks']==(5515 if parent else 656),'current test counters')
    for name,h in r['source_sha256'].items():
        f=MODEL/name if parent else Path(name);need(sha(f.read_bytes())==h,'actual source '+name)
    if parent:
        need(set(r['source_sha256'])==set(NAMES),'eight current files')
        need(len(r['input_sha256'])==10,'exact ten proof/firmware/legacy inputs')
        for name,h in r['input_sha256'].items():need(sha(Path(name).read_bytes())==h,'actual input '+name)
        for key in ['ISA_emulation','OTA_ready','native_BIN','original_ABI_proved']:need(r[key] is False,'no readiness claim')
    for key in ['original_executed','network','hardware']:need(r[key] is False,'evidence boundary')
    need(sha(Path(r['compiler']).read_bytes())==r['compiler_sha256'],'actual compiler')
    return dict(**pin(p),tests=r['tests'],source_sha256=r['source_sha256'],executable=executable(Path(r['executable']),r['executable_sha256']))
def inspect():
    parent={mode:receipt(MODEL/'build'/name/'verification.json',mode,True) for mode,name in PARENT.items()}
    own={mode:receipt(HERE/'build'/name/'verification.json',mode,False) for mode,name in OWN.items()}
    need(parent['c']['source_sha256']==parent['cpp']['source_sha256'],'same final sources')
    seal=load(SOURCE/'final-audit.json');need(seal['passed'] and seal['sealed'],'raw source sealed')
    need(sha((SOURCE/'final-audit.json').read_bytes())=='e906c1a4bd695e613a0f6a3601b7be23812295e1d9fc8cf0d6c0ed41473d4d60','raw seal pin')
    for row in seal['members']:
        b=(SOURCE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'source member')
    source=load(SOURCE/'source-map.json');firmware=ROOT/source['selected_boot_relative_path'];b=firmware.read_bytes()
    need(len(b)==12288 and sha(b)=='650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb','actual original BOOT')
    rows=source['instructions'];need(len(rows)==144,'144 source instructions')
    expected=0x21be;body=b''
    for row in rows:
        need(row['pc']==expected,'contiguous original rows');r=bytes.fromhex(row['raw_hex'])
        need(len(r)==row['width'] and r==b[expected-4096:expected-4096+len(r)],'own raw slice validation')
        body+=r;expected+=len(r)
    need(expected==0x235c and len(body)==414 and sha(body)=='44702abb50c4489f378bb1036d8cf949817301e2e07d8af8434f7d6e119438d5','own complete original body identity')
    r=subprocess.run([sys.executable,'-X','utf8','-B',str(SOURCE/'inspect-source.py'),'--check','--firmware',str(firmware),'--source-root',str(SOURCE)],capture_output=True,text=True,encoding='utf8')
    need(r.returncode==0,'readonly original source recheck '+r.stderr);replay=json.loads(r.stdout)
    need(replay['passed'] and replay['instructions']==144 and replay['raw_mutation_rejections']==18,'source replay counts')
    return parent,own,replay
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();parent,own,replay=inspect()
    if a.write:
        v={'schema':'BOOT2580-COMMAND-INDEPENDENT-REVIEW-v1','passed':True,'blocking_findings':[],
           'parent_receipts':{k:{x:v[x] for x in ['path','sha256']} for k,v in parent.items()},'parent_artifact_review':parent,'independent_receipts':own,
           'reviewed_source_hashes':{n:sha((MODEL/n).read_bytes()) for n in NAMES},
           'reviewed_document_hashes':{p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in [MODEL/'README.md',SOURCE/'README.md']},
           'source_proof':pin(SOURCE/'final-audit.json'),'source_replay':replay,
           'original_raw_review':{'firmware_sha256':'650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb','start':0x21be,'end_exclusive':0x235c,'instructions':144,'bytes':414,'body_sha256':'44702abb50c4489f378bb1036d8cf949817301e2e07d8af8434f7d6e119438d5'},
           'semantic_review':[
            {'subject':'W','confirmed':'Active and1026 guard; low2210 precedes high2214; u16 page0..95; nominal4004C read2256 precedes loaded-target JALR225E with bit0 cleared; four20E6 calls precede256 Flash-first/live-source compares; mismatch silent; empty2AA0 W on equality.'},
            {'subject':'S','confirmed':'n22D6 and pointer22D8 saved using live bodySP; identity followed by both reloads22DC/DE before return-value branch; mode live then active/cancel/metadata; metadata scalar ignored on RETURNED, HALT/TRANSFER retained; second live reload22F6/F8.'},
            {'subject':'U/E','confirmed':'U clears active before UID, passes uint8(n-1), no mode guard. E active guard only, clears active then two schedules then empty reply; no invented payload/length/UID/whole-image-completion check.'},
            {'subject':'known masks','confirmed':'Known nonzero can select active/fail branches; ambiguous equality/range stops; explicit providers see partial addresses and bit0-normalized targets. No numeric-address to host-pointer cast.'},
            {'subject':'flow and budget','confirmed':'Providers are whole-callee assumptions, not original ABI. Nonreturns and budget preserve admitted prefix, expose current planned request, and do not silently resume dispatch. Explicit new activation is a host scenario boundary.'},
            {'subject':'bridge','confirmed':'Known BOOT20E6/argc2/full-address seam forwards FP_ADDRESS without source snapshot; RETURNED/HALT/TRANSFER mapping and rejection of unknown/wrong roles tested with a synthetic fp_program_page replacement. This own bridge test does not exercise actual Flash engine.'}],
           'independent_groups':['low-byte read changes later high-byte','32-bit payload wrap and partial loaded slot TRANSFER','four program requests before live mismatch/readback','both S reload pairs after changed SP','UID failure and unknown mode guards','U/E distinct argument and guard schema','partial page/active plus observation budget','metadata TRANSFER prefix/no resume','synthetic bridge argument forwarding and guard/flow countercases'],
           'limits':['Selected ID2580 image identity does not establish installed BOOT','Postprologue bodySP and original register save/restore validity remain caller assumptions','Provider callee-save/GP/SP/RAM/ROM/Flash behavior remains conditional','Own bridge stub is not a second Flash model or target execution','Synthetic equality/replies/schedules do not prove Flash persistence, BLE delivery or callback execution','No original ABI or physical OTA readiness claim'],
           'original_executed':False,'ISA_emulation':False,'network':False,'hardware':False,'native_BIN':False,'OTA_ready':False}
        (HERE/'review.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        v=load(HERE/'review.json');need(v['passed'] and not v['blocking_findings'],'review pass')
        need(v['reviewed_source_hashes']=={n:sha((MODEL/n).read_bytes()) for n in NAMES},'review current source pins')
        need(v['parent_receipts']=={k:{x:r[x] for x in ['path','sha256']} for k,r in parent.items()},'final receipt pins')
    if a.check:
        s=load(HERE/'final-audit.json');need(s['passed'] and s['sealed'],'review sealed')
        for row in s['members']:
            b=(HERE/row['path']).read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'review member '+row['path'])
        need(s['review_sha256']==sha((HERE/'review.json').read_bytes()),'review digest')
    print(json.dumps({'passed':True,'parent_groups_per_mode':11,'parent_checks_per_mode':5515,'independent_groups_per_mode':9,'independent_checks_per_mode':656,'raw_body_bytes':414,'source_mutations_rejected':18,'target_execution':False,'hardware':False}))
if __name__=='__main__':main()
