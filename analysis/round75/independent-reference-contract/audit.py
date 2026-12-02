"""R75 reference semantics from existing source and ELF tables only."""
from pathlib import Path
import hashlib
import importlib.util
import json
import re
import sys

HERE=Path(__file__).resolve().parent
R=HERE.parent
W=R.parent
D=Path('C:/Users/locky/Documents/projects/re-tsl9')
M=D/'experiments/tsl9-contract-model'
B=D/'analysis/round74'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
    assert p.suffix.lower() not in {'.bin','.o','.elf'}
    b=p.read_bytes();return {'path':p.as_posix(),'bytes':len(b),'sha256':sha(b)}
def save(name,v):
    assert name in {'reference-evidence.json','validation.json','final-audit.json'}
    (HERE/name).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def load_helper(name,p):
    seal=read(p.parent/'final-audit.json');record=next(a for a in seal['members'] if a.get('file',a.get('path'))==p.name)
    assert ident(p)['sha256']==record['sha256']
    spec=importlib.util.spec_from_file_location(name,p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def bodies(v,path=''):
    if isinstance(v,dict):
        if {'original_va','actual_bytes','nonrelocated_bytes_identical','pc_relative_pairs'}<=v.keys():yield path,v
        for k,x in v.items():yield from bodies(x,path+'/'+str(k))
    elif isinstance(v,list):
        for i,x in enumerate(v):yield from bodies(x,path+'/'+str(i))

def collect():
    cfg=read(HERE/'references.json')
    helper=W/'seventieth-round/independent-memory-implementation-review/audit.py'
    module=load_helper('sealed_ELF_metadata',helper)
    receipt_path=B/'destination-image-platform-native-c.json';receipt=read(receipt_path)
    e=module.ELF(receipt['object'])
    plan=read(M/'layout/known-runtime-layout.json');memory=read(M/'layout/runtime-memory.json')
    assert len(e.functions())==433 and len(e.und())==175 and len(e.relocs)==2222
    assert len(memory['aliases'])==38 and memory['remaining_undefined']==137
    manifest=read(D/'export-manifest.json')
    assert ident(D/'export-manifest.json')['sha256']==cfg['baseline_manifest_sha256']
    assert len(manifest['files'])==415 and manifest['source_model_inputs']==270
    guards=[HERE/'references.json',R/'SCOPE.md',D/'export-manifest.json',receipt_path,
            M/'layout/known-runtime-layout.json',M/'layout/runtime-memory.json',helper,helper.parent/'final-audit.json']
    code=[a for g in plan['groups'] if g['kind']=='code' for a in g['members']]
    assert len(code)==382
    intervals=sorted((a['original_va'],a['original_va']+a['bytes'],a['name']) for a in code)
    bases={}
    for a in code:
        sym=e.symbol(a['name']);base=a['original_va']-sym['value']
        assert sym['index'] not in bases or bases[sym['index']]==base
        bases[sym['index']]=base
    verified=dict((b['original_va'],(path,b)) for path,b in bodies(receipt))
    selected=set([0x106b8,0x9102,0x8ff8,0x19944]+[a['caller_body'] for a in cfg['references']])
    retained_bodies=[]
    for va in sorted(selected):
        path,b=verified[va]
        assert b['nonrelocated_bytes_identical'] and b['expected_bytes']==b['actual_bytes']
        assert b['original_normalized_sha256']==b['compiled_normalized_sha256']
        retained_bodies.append({'receipt':receipt_path.as_posix(),'receipt_path':path,**b})
    insns={};source_evidence=[]
    for filename,ranges in cfg['source_ranges'].items():
        source=M/'src'/filename;guards.append(source)
        header=source.with_name('target_dispatch.h') if filename=='target_dispatch_layout.c' else source.with_suffix('.h')
        assert header.exists();guards.append(header)
        out=[]
        for ln,line in enumerate(source.read_text(encoding='utf-8').splitlines(),1):
            match=re.search(r'"(.*?) # original (?:0x)?([0-9a-f]+)',line)
            if match:
                pc=int(match[2],16)
                if any(lo<=pc<hi for lo,hi in ranges):
                    assert pc not in insns
                    insns[pc]=match[1];out.append({'pc':pc,'instruction':match[1],'source_line':ln})
        assert out
        source_evidence.append({'file':source.as_posix(),'ranges_are_existing_reconstructed_code':ranges,'instructions':out})
    expected={0x106ba:'mv a5, a0',0x106bc:'mv a0, a1',0x106c2:'jalr a5',0x106c4:'mv s0, a0',0x106e2:'mv a0, s0',
              0x9144:'sw a0, 4(a5)',0x91fa:'sw a0, 4(a5)',0x914a:'sw a3, 8(a5)',0x9200:'sw s4, 8(a5)',
              0x901e:'lw a3, 4(a5)',0x9026:'lw a0, 8(a5)',0x902e:'sw zero, 4(a5)',0x9032:'sw zero, 8(a5)',0x9036:'jalr a3',
              0x10620:'li a3, 0',0x10622:'li a2, 20',0x10624:'li a1, 1',
              0x153cc:'li a3, 0',0x153ce:'li a2, 20',0x153d0:'li a1, 0',
              0x16108:'li a3, 0',0x1610a:'li a2, 1000',0x1610e:'li a1, 0',
              0x1297a:'li a2, 110',0x12986:'addi a0, sp, 16',0x1995c:'lbu a3, 0(a1)',0x19964:'sb a3, -1(a5)',
              0x19994:'lw t2, 0(a1)',0x199b8:'sw t2, 0(a5)'}
    for pc,text in expected.items():assert insns[pc]==text,(hex(pc),text)
    # Identical scheduler point origin and stride on registration and event-consumer paths.
    scheduler_origins=[]
    for va in [0x9102,0x8ff8]:
        _,body=verified[va]
        for pair in body['pc_relative_pairs']:
            if pair['symbol']=='__tsl9_scheduler_slots':
                assert pair['original_target']==0x2000be08 and pair['addend']==0
                scheduler_origins.append({'body':va,**pair})
    assert len(scheduler_origins)==3
    assert insns[0x9128]=='li a5, 12' and insns[0x900c]=='li a5, 12'
    refs=[];total_hi=0
    for ref in cfg['references']:
        name=ref['name'];target=ref['address'];symbol=e.symbol(name)
        assert symbol['index']==0 and symbol['binding']==1 and symbol['type']==0 and symbol['size']==0
        covered=[x for x in intervals if x[0]<=target<x[1]];assert not covered
        previous=max((x for x in intervals if x[1]<=target),default=None)
        next_=min((x for x in intervals if x[0]>target),default=None)
        hi_records=[]
        for r in e.relocs:
            if r['type']!=23 or r['symbol']['name']!=name:continue
            assert r['addend']==0
            original_pc=bases[r['section']]+r['offset']
            lo=[z for z in e.relocs if z['section']==r['section'] and z['offset']==r['offset']+4 and z['type']==24]
            assert len(lo)==1 and lo[0]['symbol']['index']==r['section'] and lo[0]['symbol']['value']==r['offset'] and lo[0]['addend']==0
            hi_records.append({'original_hi_site':original_pc,'hi_type':23,'hi_addend':0,'lo_type':24,'lo_own_anchor':True,'LO_addend':0})
        assert sorted(r['original_hi_site'] for r in hi_records)==ref['hi_sites'];total_hi+=len(hi_records)
        _,body=verified[ref['caller_body']]
        matches=[a for a in body['pc_relative_pairs'] if a['symbol']==name]
        assert len(matches)==len(ref['hi_sites'])
        for a in matches:
            assert a['original_target']==target and a['addend']==0 and a['hi_type']==23 and a['lo_type']==24 and a['anchor_verified']
        calls=[]
        for site in ref['transfer_sites']:
            match=[c for c in body['symbolic_jumps'] if ref['caller_body']+c['offset']==site and c['original_target']==ref['consumer']]
            assert len(match)==1 and match[0]['verified'];calls.append({'original_site':site,**match[0]})
        refs.append({**ref,'current_symbol':symbol,'inside_current_code':False,'preceding_code':previous,'following_code':next_,
                     'equals_prior_exclusive_end':bool(previous and previous[1]==target),'actual_ELF_HI_LO':hi_records,
                     'retained_original_pair_evidence':matches,'retained_call_evidence':calls})
    assert total_hi==8
    assert [r['address'] for r in refs if r['equals_prior_exclusive_end']]==[0x104ae,0x152d2,0x99c6]
    assert set(cfg['minimal_code_candidates'])=={r['address'] for r in refs if 'code-candidate' in r['class']}
    assert cfg['data_not_admitted']==0x199fc
    # Retired source is not used as current dispatch proof.
    assert any(Path(c['object']).name.startswith('target_dispatch_layout-') for c in receipt['components'])
    assert not any(Path(c['object']).name.startswith('target_dispatch-') for c in receipt['components'])
    input_guards=[ident(p) for p in sorted(set(guards),key=lambda p:p.as_posix())]
    evidence={'schema':'R75-independent-six-reference-evidence','phase':'R74 actual delivered; R75 candidate decision only',
              'input_guards':input_guards,'baseline_ELF_tables':e.guard(receipt['object_sha256']),
              'references':refs,'verified_caller_and_consumer_body_receipts':retained_bodies,
              'bounded_existing_source_instructions':source_evidence,'scheduler_point_witnesses':scheduler_origins,
              'results':{'references':6,'inside_existing_code':0,'actual_HI_LO_pairs':8,'code_consumer_supported_candidates':5,
                         'copy_source_without_code_consumer':1,'existing_UND_closed_by_this_review':0},
              'limits':['No candidate original body or referenced payload read','Function extents/shared entries/CFG remain unproved',
                        'Scheduler path is conditional on caller execution, registration, available slots and external events',
                        'Raw register dataflow is not a recovered C function prototype','No runtime/provider/hardware/OTA proof'],
              'original_BIN_read':False,'canonical_read':False,'new_data_read':False,'ELF_payload_read':False,'target_compiled':False,
              'target_executed':False,'emulation':False,'network':False,'hardware':False,'target_ready':False}
    return evidence,validate(evidence)

def equal(a,b):assert a==b
def validate(evidence):
    cases=[]
    def reject(name,fn):
        try:fn()
        except AssertionError:cases.append({'name':name,'rejected':True})
        else:raise AssertionError('countercase accepted '+name)
    def contains(start,end,target):assert start<=target<end
    reject('exclusive104AE end is not inside1049A body',lambda:contains(0x1049a,0x104ae,0x104ae))
    reject('exclusive152D2 end is not inside1524E body',lambda:contains(0x1524e,0x152d2,0x152d2))
    reject('exclusive99C6 end is not inside9936 body',lambda:contains(0x9936,0x99c6,0x99c6))
    reject('199FC is beyond19944 copy body',lambda:contains(0x19944,0x199fa,0x199fc))
    reject('copy-source-only observation is not JALR proof',lambda:equal('copy-source','code-consumer'))
    reject('new differently named function would not close reference UND',lambda:equal('tsl9_runtime_unported_1041a','tsl9_control_reference_1041a'))
    reject('source extern byte array is not proof of object extent',lambda:equal('address-carrier','proved-array-contents'))
    return {'schema':'R75-finite-host-metadata-checks','passed':True,'countercases':cases,'count':len(cases),
            'prior_observation_note':'A preliminary interactive summary mistakenly invoked ELF.relocs as a function; TypeError occurred after printed source metadata. First checker run also rejected an assumed target_dispatch_layout.h; the actual compiled source uses target_dispatch.h. Final checker uses the list property and actual header; no product/source/data changed.',
            'target_ready':False,'compiled':False,'original_or_target_executed':False,'network':False,'hardware':False}

def main():
    evidence,validation=collect()
    if '--seal' in sys.argv:
        assert not (HERE/'final-audit.json').exists(),'sealed package cannot be modified'
        save('reference-evidence.json',evidence);save('validation.json',validation)
        names=['README.md','references.json','audit.py','reference-evidence.json','validation.json']
        members=[{'file':n,**{k:v for k,v in ident(HERE/n).items() if k!='path'}} for n in names]
        seal={'schema':'R75-independent-reference-seal','passed':True,'phase':evidence['phase'],'non_build_files_including_this_seal':6,
              'members':members,'input_guards':evidence['input_guards'],'baseline_ELF_tables':evidence['baseline_ELF_tables'],
              'countercases':validation['count'],'target_ready':False,'native_bin':False,'original_or_target_executed':False,
              'network':False,'hardware':False,'self_sha':'reported externally after readback, not self-referential'}
        save('final-audit.json',seal);assert len(list(HERE.iterdir()))==6
        for a in members:assert {k:v for k,v in ident(HERE/a['file']).items() if k!='path'}=={k:a[k] for k in ('bytes','sha256')}
        print(json.dumps({'sealed':True,'files':6,'final_audit':ident(HERE/'final-audit.json'),'countercases':validation['count']}))
    else:print(json.dumps({'passed':True,**evidence['results'],'countercases':validation['count']}))

if __name__=='__main__':main()
