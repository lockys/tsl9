"""Actual-file counterexamples for the pinned adapter partition and old gate."""
import ast,collections,copy,json,struct
from pathlib import Path
def run(a,helper,receipt,plan,alloc,addresses,delta,baseline,write):
    need,sha=helper.need,helper.sha
    here=Path(__file__).resolve().parent;root=a.project;path=root/'verify-gatt-ingress-extension.py';frozen=root/'verify-data-anchor-extension.py'
    adapter=a.read(path);engine=a.read(frozen)
    need(sha(adapter)==receipt['verification_adapter']['sha256']=='c71b050ba84a8932be3292ea63b09e6234997818b5cce2c64748e5fa36b7301f','Pinned-explicit-adapter-source')
    need(sha(engine)=='53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe','Original-engine-unchanged')
    underlying=Path(receipt['underlying_report']);need(sha(a.read(underlying))==receipt['underlying_report_sha256'],'Actual-underlying-report-pin');sub=a.json(underlying)
    need(all(sub[k]==v for k,v in receipt.items()if k in sub and k not in('schema','source_files')),'Adapter-retains-all-underlying-results')
    need(set(receipt['source_files'])-set(sub['source_files'])=={'verify-gatt-ingress-extension.py'} and all(receipt['source_files'][n]==h for n,h in sub['source_files'].items()),'Only-adapter-source-pin-added-to-underlying-manifest')
    at=ast.parse(adapter);main=next(x for x in at.body if isinstance(x,ast.FunctionDef)and x.name=='main');pt=next(x for x in main.body if isinstance(x,ast.FunctionDef)and x.name=='partition');view=next(x for x in main.body if isinstance(x,ast.ClassDef)and x.name=='InheritedView');old=next(x for x in ast.parse(engine).body if isinstance(x,ast.FunctionDef)and x.name=='anchor_check_inherited_relative')
    mutations=[x for x in ast.walk(main)if isinstance(x,ast.Assign)and any(isinstance(t,ast.Subscript)and isinstance(t.value,ast.Name)and t.value.id=='scope'for t in x.targets)]
    need(len(mutations)==2 and all(isinstance(x.targets[0].slice,ast.Constant)and x.targets[0].slice.value=='anchor_check_inherited_relative'for x in mutations),'Only-inherited-gate-is-temporarily-replaced-and-restored')
    sections={x['section']for x in plan['relative32_expressions']};expected=collections.Counter((x['section'],x['offset'],x['type_number'],x['target'],x['addend'])for x in plan['relocations']if x['type_number']in(35,39));need(len(sections)==1 and sum(expected.values())==10,'Independent-exact-five-expression-record-Counter')
    ns=dict(need=need,collections=collections,sections=sections,expected=expected,partition_checks=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[old],type_ignores=[])),str(frozen)+':original-gate','exec'),ns);ns['original']=ns['anchor_check_inherited_relative']
    exec(compile(ast.fix_missing_locations(ast.Module(body=[view,pt],type_ignores=[])),str(path)+':partition-only','exec'),ns)
    class Shape:
        def __init__(self,e):
            self.elf=e;self.sections=e.sections;self.symbols=e.symbols;self.relocations=[dict(r,target=r['symbol']['name'])for r in e.relocations]
        def __getattr__(self,name):return getattr(self.elf,name)
    normalized=lambda obj,r:a.normalize(obj.elf,r,alloc,addresses)
    def partition(e):ns['partition'](Shape(e),alloc,normalized,534)
    def composed(e,before):
        partition(e);old=a.canonical(before,alloc,addresses);now=a.canonical(e,alloc,addresses);need(now==old+delta,'Independent-full-old7308-plus-new775-Counter')
        a.preserve_prior(before,e)
    positives={}
    for mode in ('c','cpp'):
        e=a.elf(receipt['modes'][mode]['integrated_object']);before=a.elf(baseline['modes'][mode]['integrated_object']);composed(e,before);positives[mode]=dict(passed=True,actual_object_sha256=sha(e.raw),total_relative_records=sum(r['type']in(35,39)for r in e.relocations),new_records=10,passed_to_original_inherited_gate=1068)
    e=a.elf(receipt['modes']['c']['integrated_object']);before=a.elf(baseline['modes']['c']['integrated_object']);new=[r for r in e.relocations if r['section']in sections and r['type']in(35,39)];oldrows=[r for r in e.relocations if r['section']not in sections and r['type']in(35,39)]
    def record_offset(row):
        found=[]
        for sec in e.sections:
            if sec['type']!=4 or e.sections[sec['info']]['name']!=row['section']:continue
            for off in range(sec['offset'],sec['offset']+sec['size'],12):
                at,info,addend=struct.unpack_from('<IIi',e.raw,off)
                if(at,info&255,info>>8,addend)==(row['offset'],row['type'],row['symbol_index'],row['addend']):found.append(off)
        need(len(found)==1,'Unique-actual-file-relocation-record');return found[0]
    def changed(row,typ=None,add=None):
        data=bytearray(e.raw);off=record_offset(row)
        if typ is not None:struct.pack_into('<I',data,off+4,(row['symbol_index']<<8)|typ)
        if add is not None:struct.pack_into('<i',data,off+8,add)
        return bytes(data)
    newsub=next(r for r in new if r['type']==39);newadd=next(r for r in new if r['type']==35);oldadd=next(r for r in oldrows if r['type']==35)
    relasec=next(s for s in e.sections if s['type']==4 and e.sections[s['info']]['name']==newadd['section']);data=bytearray(e.raw)
    while len(data)%4:data.append(0)
    at=len(data);extra=struct.pack('<IIi',newadd['offset'],(newadd['symbol_index']<<8)|35,newadd['addend'])+struct.pack('<IIi',newadd['offset'],(newadd['symbol_index']<<8)|39,newadd['addend']);data+=relasec['data']+extra
    while len(data)%4:data.append(0)
    shoff=struct.unpack_from('<I',e.raw,32)[0];shnum=struct.unpack_from('<H',e.raw,48)[0];headers=bytearray(e.raw[shoff:shoff+40*shnum]);struct.pack_into('<I',headers,40*relasec['index']+16,at);struct.pack_into('<I',headers,40*relasec['index']+20,relasec['size']+24);struct.pack_into('<I',data,32,len(data));data+=headers
    foreign=next(r for r in e.relocations if r['section']not in sections and r['type']==17)
    fixtures=[('missing_new_SUB',changed(newsub,typ=0)),('new_target_addend',changed(newadd,add=newadd['addend']+2)),('extra_value_cancelling_ADD_SUB',bytes(data)),('missing_old_ADD',changed(oldadd,typ=0)),('old_ADD_changed_to_SUB',changed(oldadd,typ=39)),('extra_relative_in_foreign_code_section',changed(foreign,typ=35)),('old_valid_provider_wrong_addend',changed(oldadd,add=oldadd['addend']+2))]
    results=[]
    for name,raw in fixtures:
        file=here/'countercases'/(name+'.o')
        if file.exists():need(file.read_bytes()==raw,'Stable-actual-negative-bytes')
        else:
            need(write,'Readonly-check-missing-actual-countercase');file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(raw)
        bad=a.elf(file);need(sha(bad.raw)==sha(raw),'Actual-negative-file-readback');partreason=None
        try:partition(bad)
        except(ValueError,AssertionError)as error:partreason=str(error)
        reason=None
        try:composed(bad,before)
        except(ValueError,AssertionError)as error:reason=str(error)
        need(reason is not None,'Full-same-partition-plus-preservation-gate-rejects-actual-negative')
        if name!='old_valid_provider_wrong_addend':need(partreason is not None,'Same-extracted-partition-and-original-gate-rejects-negative')
        if name=='extra_value_cancelling_ADD_SUB':
            need(all(bad.bysection[n]['data']==e.bysection[n]['data']for n in alloc),'Counterexample-adds-records-with-identical-allocation-bytes');need(newadd['symbol_index']==(struct.unpack_from('<I',extra,4)[0]>>8)==(struct.unpack_from('<I',extra,16)[0]>>8),'Added-two-operands-are-identical-and-cancel-algebraically')
        results.append(dict(case=name,path=str(file),sha256=sha(raw),partition_original_gate_rejected=partreason is not None,partition_reason=partreason,complete_gate_rejected=True,complete_reason=reason,allocated_bytes_unchanged=all(bad.bysection[n]['data']==e.bysection[n]['data']for n in alloc),algebraic_value_preserving_pair=name=='extra_value_cancelling_ADD_SUB',counterexample_linked_or_executed=False))
    attemptpath=here.parent/'integration-repair/original-cli-attempt.json';attempt=a.json(attemptpath);stdout=a.read(attemptpath.parent/'original-cli.stdout');stderr=a.read(attemptpath.parent/'original-cli.stderr')
    need(attempt['observed']and attempt['exit_code']==1 and attempt['frozen_verifier_sha256']==sha(engine) and sha(stdout)==attempt['stdout_sha256']and sha(stderr)==attempt['stderr_sha256']and b'All inherited relative32 records retained'in stderr,'Original-unadapted-CLI-failure-not-mislabeled-PASS')
    return dict(passed=True,adapter_path=str(path),adapter_sha256=sha(adapter),frozen_engine_sha256=sha(engine),underlying_report=str(underlying),underlying_report_sha256=sha(a.read(underlying)),original_CLI_failed_as_recorded=True,original_CLI_attempt_sha256=sha(a.read(attemptpath)),partition_positive_checks=positives,actual_negative_cases=results,partition_does_not_replace_complete_semantic_preservation=True,limit='The original inherited gate checks provider/ownership shape; the separate full semantic Counter additionally rejects a structurally valid old-provider addend change. No record is ignored by the partition.')
