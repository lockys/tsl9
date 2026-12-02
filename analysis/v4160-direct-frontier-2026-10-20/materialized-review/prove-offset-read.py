"""Prove only the seven read bytes after1AB58; do not create a base-address provider."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BUILD=W/'experiments/tsl9-v4160-startup/build/table-extension-fbd62902b4e24698974e11070d800cfb'
DEC=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
VERIFIER=W/'experiments/tsl9-v4160-startup/verify-table-extension.py'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
def main():
    image=FW.read_bytes();receipt=json.loads((BUILD/'verification.json').read_text());assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert SHA((BUILD/'verification.json').read_bytes())=='6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25'
    b=lambda pc,n:image[pc-0x8000:pc-0x8000+n]
    expected={0xF9EC:'93874105',0xF9F0:'9c43',0xF9F2:'03c70700',0xF9F6:'1d8b',0xF9F8:'0dc7',0xF9FA:'97b60000',0xF9FE:'9386e615',0xFA02:'3697',0xFA04:'83470700'}
    def rawproof(im):
        for pc,hx in expected.items():assert im[pc-0x8000:pc-0x8000+len(hx)//2].hex()==hx
        x=int.from_bytes(im[0xF9F2-0x8000:0xF9F2-0x8000+4],'little');assert x&0x707f==0x4003 and x>>7&31==14
        x=int.from_bytes(im[0xF9F6-0x8000:0xF9F6-0x8000+2],'little');assert x&3==1 and x>>13==4 and x>>10&3==2 and 8+(x>>7&7)==14 and SX((x>>12&1)<<5|(x>>2&31),6)==7
        hi,lo=struct.unpack('<II',im[0xF9FA-0x8000:0xFA02-0x8000]);assert hi&127==0x17 and hi>>7&31==13 and lo&0x707f==0x13 and lo>>7&31==lo>>15&31==13
        assert(0xF9FA+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff==0x1AB58
    rawproof(image)
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(DEC.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(DEC),'exec'),ns);flow=ns['flow']
    assert flow(0xF9F8)[:3]==(2,'conditional_branch',[0xFA22,0xF9FA])
    nodes={};pending=[0xF9EC]
    while pending:
        pc=pending.pop()
        if pc in nodes or not 0xF9EC<=pc<0xFA24:continue
        n,kind,edges,call=flow(pc);nodes[pc]=dict(va=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=kind,successors=edges,call=call);pending.extend(edges)
    pred={p:set()for p in nodes}
    for pc,r in nodes.items():
        for q in r['successors']:
            if q in pred:pred[q].add(pc)
    dom={p:({0xF9EC}if p==0xF9EC else set(nodes))for p in nodes};changed=True
    while changed:
        changed=False
        for p in nodes:
            if p==0xF9EC:continue
            d={p}|set.intersection(*(dom[q]for q in pred[p]))
            if d!=dom[p]:dom[p]=d;changed=True
    assert {0xF9F2,0xF9F6,0xF9F8}<=dom[0xFA04]
    ingress=[]
    for name,a in receipt['allocations'].items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n,kind,edges,call=flow(pc);targets=[]
            if kind in('direct_jump','conditional_branch'):targets.extend(edges if kind=='direct_jump'else edges[:1])
            if call and 'target'in call:targets.append(call['target'])
            for target in targets:
                if 0xF9F2<target<=0xFA04 and not 0xF9EC<=pc<0xFA24:ingress.append(dict(sourcePC=pc,target=target,raw_hex=b(pc,n).hex()))
            pc+=n
        assert pc==end
    assert not ingress
    accepted=[x&7 for x in range(256)if x&7];assert set(accepted)==set(range(1,8))
    def index(x):
        assert type(x)is int and 0<=x<=255 and x&7
        return x&7
    negative=[]
    for x in(-1,0,8,256):
        try:index(x)
        except AssertionError:negative.append(dict(case='source outsideu8 or zero-index guard exit',value=x,rejected=True))
        else:raise AssertionError('invalid sourceaccepted')
    for pc in(0xF9F6,0xF9F8):
        im=bytearray(image);im[pc-0x8000]^=4
        try:rawproof(im)
        except AssertionError:negative.append(dict(case='mask/guardraw mutation',PC=pc,rejected=True))
        else:raise AssertionError('raw mutationaccepted')
    start,end=0x1AB59,0x1AB60
    overlap=[dict(section=name,**a)for name,a in receipt['allocations'].items()if start<a['originalVA']+a['bytes']and a['originalVA']<end];assert not overlap
    base_in_storage=[dict(section=name,**a)for name,a in receipt['allocations'].items()if a['originalVA']<=0x1AB58<a['originalVA']+a['bytes']];assert not base_in_storage
    one_past=[dict(section=name,**a)for name,a in receipt['allocations'].items()if a['originalVA']+a['bytes']==0x1AB58]
    assert len(one_past)==1 and one_past[0]['originalVA']==0x1AB50 and one_past[0]['bytes']==8
    # Read-only verifier evidence of the current model, no change or weakening of gates.
    verifiertext=VERIFIER.read_text();assert "plan.get('existing_code_views',[])"in verifiertext and "storage['kind']=='code'"in verifiertext and "0<=v['offset']<storage['bytes']"in verifiertext
    cmd=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; pDj 28 @ 0xf9ec; q',str(FW)]
    run=subprocess.run(cmd,capture_output=True,check=True);rows=json.loads(run.stdout.decode());pc=0xF9EC
    for row in rows:
        n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and 'invalid'not in row['disasm'];pc+=n
    assert pc==0xFA08
    out=dict(schema='ID2966-1AB58-baseUND-plus-seven-observed-read-bytes-v1',passed=True,source=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(BUILD/'verification.json'),sha256=SHA((BUILD/'verification.json').read_bytes())),address_base=0x1AB58,address_symbol='__tsl9v4160_address_1ab58',keep_base_UND=True,byte0_read_proved=False,index_domain=[1,2,3,4,5,6,7],read_width=1,observed_fragment=dict(originalVA=start,end_exclusive=end,bytes=end-start,raw_hex=b(start,end-start).hex(),sha256=SHA(b(start,end-start))),normalizers_and_guard_dominate_read=True,CFG=[nodes[p]for p in sorted(nodes)],known_actual453_direct_guard_bypass=ingress,scope='actual453 known direct instructions only, no arbitrary indirect entry or whole-image aliasabsence claim',overlap_actual453=overlap,base_address_in_current_storage=base_in_storage,arithmetic_one_past_prior_storage=one_past,one_past_is_not_same_original_object_proof=True,anchor_model_gap=dict(observed_fragment_anchor=start,desired_original_address_expression='observed_fragment_anchor-1',existing_canonical_base_symbol_must_remain_UND=True,current_verifier=dict(path=str(VERIFIER),sha256=SHA(VERIFIER.read_bytes()),existing_view_contract='existing_code_views only; kindcode and0<=offset<bytes',negative_offset_required_for_base_relative_to_new_fragment=-1),generic_data_fragment_address_anchor_model_implemented=False,do_not_create_ABS_or_negative_value_canonical_provider=True),negative=negative,raw_r2_context=rows,r2=dict(path=str(R2),sha256=SHA(R2.read_bytes()),command=cmd),decoder=dict(path=str(DEC),sha256=SHA(DEC.read_bytes())),script_sha256=SHA(Path(__file__).read_bytes()),target_execution=False,emulation=False,network=False,native_provider_generated=False)
    (OUT/'offset-read-proof.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,observed_read_bytes=7,byte0_read_proved=False,base_symbol_still_UND=True)))
if __name__=='__main__':main()
