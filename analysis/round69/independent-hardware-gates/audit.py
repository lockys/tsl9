"""Report-only, offline R69 input/member guard. Never reads firmware or executes target code."""
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'apk-analysis').is_dir())
D = Path('C:/Users/locky/Documents/projects/re-tsl9')
W = ROOT / 'apk-analysis/tsl9-function-hardware'
BASE_SHA = '0e93499f6914548845ea72c443f6161003236d0e7ffa97170add6a0911e354ad'
SOURCES = [
    ('product_readme', D/'README.md', [[1,15]]),
    ('feature_coverage', D/'FEATURE-COVERAGE.md', [[1,15]]),
    ('current', D/'analysis/round68/native-target-status.md', [[3,13]]),
    ('historical_hal', D/'analysis/round58/native-target-status.md', [[1,10]]),
    ('init', D/'analysis/round64/independent-initialization-contract/README.md', [[18,29],[45,54],[66,74]]),
    ('irq', D/'analysis/round32/README.md', [[7,14]]),
    ('layout', D/'analysis/round66/native-target-status.md', [[3,13]]),
    ('layout_readme', D/'analysis/round66/README.md', [[1,26]]),
    ('hardware', W/'hardware/findings.md', [[7,56],[58,64],[85,96]]),
    ('image_identity', W/'README.md', [[9,14]]),
    ('public_rom', W/'fifty-ninth-round/independent-rom-inventory/README.md', [[24,44]]),
    ('boot', W/'seventh-round/boot/findings.md', [[26,46],[104,112],[135,139]]),
    ('build', W/'twenty-third-round/hardware-build/README.md', [[44,51],[76,76],[107,115]]),
    ('maps', ROOT/'apk-analysis/tsl9-reconstruction-analysis/findings.md', [[20,32],[46,57]])
]
MEMBERS = ['README.md','gates.json','audit.py','evidence.json','validation.json']

def identity(p):
    b = p.read_bytes()
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

def dump(name,obj):
    p=HERE/name
    assert p.parent == HERE
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def baseline():
    p=D/'export-manifest.json'
    ident=identity(p)
    assert ident == {'bytes':74641,'sha256':BASE_SHA}, ('baseline drift',ident)
    x=json.loads(p.read_text(encoding='utf-8-sig'))
    assert x['round']==68 and len(x['files'])==386 and x['source_model_inputs']==259
    return {'path':p.as_posix(),**ident,'round':68,'members':386,'model_inputs':259,
            'member_hashes_reaudited':False,'claim_limit':'Manifest identity/count only; no full product-member integrity rerun.'}

def catalog():
    out=[]
    for sid,p,ranges in SOURCES:
        assert p.suffix=='.md'
        lines=p.read_text(encoding='utf-8-sig').splitlines()
        assert all(1<=lo<=hi<=len(lines) for lo,hi in ranges),(sid,len(lines))
        out.append({'id':sid,'path':p.as_posix(),**identity(p),'line_count':len(lines),
                    'retained_report_citations':ranges,'original_bytes_or_payload_read':False})
    return out

def validate_refs(gates,items):
    byid={x['id']:x for x in items}
    count=0
    for g in gates['gates']:
        for c in g['citations']:
            x=byid[c['source']]; lo,hi=c['lines']
            assert any(a<=lo<=hi<=b for a,b in x['retained_report_citations']),c
            count+=1
    return count

def bounded_assertions():
    # Synthetic evidence-metadata predicates only. No firmware algorithms or MMIO are run.
    out=[]
    def check(name,observed,expected):
        assert observed==expected,(name,observed,expected)
        out.append({'case':name,'pass':True,'observed':observed})
    covered=lambda a:0x20004000<=a<0x2000C950
    check('RAM8 lies outside reset copy and zero',covered(0x20000008),False)
    check('GP384 lies inside BSS',0x20004088<=0x20004000+384<0x2000C950,True)
    check('Runtime and BOOT data/zero classifications differ at GP112',
          (0x20004000+112<0x20004088,0x20004000+112<0x20004068),(True,False))
    check('data-copy arithmetic length',0x1A868-0x1A7E0,136)
    check('BSS gap is numeric, not a proved stack budget',0x20010000-0x2000C950,14000)
    # The only accepted readiness policy here requires all independently established gates.
    ready=lambda unresolved,placed,provider,root,physical:unresolved==0 and placed and provider and root and physical
    check('all other assumptions cannot hide 219 UND',ready(219,True,True,True,True),False)
    check('ET_REL relative layout cannot prove final placement',ready(0,False,True,True,True),False)
    check('zeroed GP384 cannot prove a provider',ready(0,True,False,True,True),False)
    check('End ACK and page readback cannot replace root acceptance',ready(0,True,True,False,True),False)
    check('static matches cannot replace physical completion',ready(0,True,True,True,False),False)
    check('public retained ROM fragments are not full-ROM coverage',966==190864,False)
    check('BOOT first-byte check is narrower than an image',1<76800,True)
    return out

def capture():
    assert not (HERE/'final-audit.json').exists(),'sealed package: stop'
    gates=json.loads((HERE/'gates.json').read_text(encoding='utf-8'))
    items=catalog(); base=baseline()
    assert len(gates['gates'])==9 and not gates['hardware_ready'] and not gates['safely_flashable_bin_established']
    refs=validate_refs(gates,items)
    dump('evidence.json',{
        'schema':'r69-retained-report-evidence-v1','baseline':base,
        'phase':'R69 report audit; current product R68; before parent R69 product-copy',
        'input_scope':'Named existing reports only, plus current manifest metadata. No source/ELF/new original code/data reads.',
        'search_boundary':{
            'inventory':'Filename-only top-level reports and bounded rg --files *.md selection under apk-analysis; no directory-wide content search.',
            'excluded_duplicates':['model-root','build','baseline','prior-product','input*','red*','green*'],
            'bounded_negative':'Missing board/ROM/provider claims are limited to the cited retained reports; not a global disk or code absence proof.'},
        'sources':items,'citation_count':refs,
        'historical_status_rule':'R68 current statuses take precedence over historical progress lists. Historical producer identities are not relabeled.',
        'not_performed':['network','hardware','target execution/emulation','target compile/link','fresh disassembly','original BIN/canonical/data/ROM reads','product/oldseal/settings edits'],
        'routing':'Official REA independent evidence question; report-only route. precedent-auth blanket claims were not adopted; user AGENTS offline limits prevail.'})
    cases=bounded_assertions()
    dump('validation.json',{
        'schema':'r69-host-metadata-validation-v1','target_executed':False,'cases':cases,
        'case_count':len(cases),'failures':0,'citation_references_checked':refs,
        'initial_observation_diagnostic':{
            'command_scope':'Bounded report lines/identities and export-manifest metadata preview only.',
            'outcome':'exit1 after report summaries: TypeError from len(source_model_inputs), which is an integer.',
            'correction':'Used integer equality source_model_inputs==259, with files list len==386; no target operation or input mutation.',
            'initial_preview_not_claimed_as_complete_validation':True},
        'capture_guard_diagnostic':{
            'initial_checker_sha256':'e43dd582949fb529f809164bd6151ce959b7e44f82a41d9638c8581deb54bece',
            'outcome':'First capture exited 1 before creating evidence/validation: selected layout README range 1..30 exceeded its 26 lines.',
            'correction':'Narrowed only that report citation interval to 1..26; kept strict bounds validation.',
            'target_or_input_side_effects':False},
        'limit':'These assertions validate classification/arithmetic only. They provide no additional native or physical progress.'})
    print(json.dumps({'captured':len(items),'citations':refs,'host_metadata_cases':len(cases),'baseline_sha':base['sha256']}))

def seal():
    p=HERE/'final-audit.json'
    assert not p.exists(),'sealed package: stop'
    evidence=json.loads((HERE/'evidence.json').read_text(encoding='utf-8'))
    assert baseline()==evidence['baseline']
    assert catalog()==evidence['sources'],'input drift'
    gates=json.loads((HERE/'gates.json').read_text(encoding='utf-8'))
    refs=validate_refs(gates,evidence['sources'])
    assert len(bounded_assertions())==12
    assert set(x.name for x in HERE.iterdir())==set(MEMBERS),'unexpected member'
    hashes=[{'path':name,**identity(HERE/name)} for name in MEMBERS]
    dump('final-audit.json',{
        'schema':'r69-independent-hardware-gates-final-v1','sealed':True,
        'phase':evidence['phase'],'baseline_manifest':evidence['baseline'],
        'scope':'Read-only retained-report audit; no new target or source scope.',
        'input_guards':evidence['sources'],'members':hashes,
        'total_files_including_this_receipt':6,'authored_files':3,'generated_receipts':3,
        'non_build_files':6,'build_artifacts':0,'citation_references_checked':refs,
        'metadata_cases':12,'metadata_failures':0,
        'verdict':'Evidence ledger complete; flashable/hardware readiness remains unproved.',
        'stop_rule':'No further writes to this package after this receipt is read back.',
        'self_identity':'External readback size/SHA returned to parent; receipt does not recursively hash itself.'})
    x=json.loads(p.read_text(encoding='utf-8'))
    for member in x['members']:
        assert identity(HERE/member['path'])=={k:member[k] for k in ('bytes','sha256')}
    assert baseline()==x['baseline_manifest'] and catalog()==x['input_guards']
    assert len(list(HERE.iterdir()))==6
    print(json.dumps({'sealed':True,'receipt':p.as_posix(),**identity(p),'files':6,'non_build_files':6,'no_further_writes':True}))

if __name__=='__main__':
    assert len(sys.argv)==2 and sys.argv[1] in ('capture','seal')
    {'capture':capture,'seal':seal}[sys.argv[1]]()
