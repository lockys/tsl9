"""Independent retained clock-stage audit. No build or parent-verifier execution."""
import ast,hashlib,json,re,struct
from pathlib import Path
W=Path(__file__).resolve().parents[3];P=W/'experiments/tsl9-v4160-startup'
B=P/'build/platform-659f2fc111f649cea61b2fbf73c51216';OUT=Path(__file__).parent
# Reuse only this reviewer's earlier ELF parser function definitions; no top-level code.
parser=W/'apk-analysis/tsl9-domain-provenance-2026-10-20/startup-review/inspect.py'
tree=ast.parse(parser.read_text(encoding='utf-8'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),str(parser),'exec'))
receipt=json.loads((B/'verification.json').read_text())
fw=W/'apk-analysis/tsl9-version-download-2026-10-20/all-returned-options/ID-2966-V4.1.60/ID-2966-V4.1.60-decoded.bin'
raw=fw.read_bytes();assert hashed(fw)==receipt['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
reset=raw[0x106aa:0x10734];clock=raw[0x1074a:0x10834];init=raw[0x12b60:0x12be0]
oldreview=json.loads((W/'apk-analysis/tsl9-v4160-platform-2026-10-20/clock-review/review.json').read_text())
assert clock.hex()==oldreview['function_hex']
source=(P/'src/clock.c').read_text();words=re.findall(r'\.(2|4)byte 0x([0-9a-fA-F]+)',source)
assert b''.join(int(h,16).to_bytes(int(n),'little') for n,h in words)==clock and len(words)==93
source_current={n:hashed(P/n.replace('\\','/')) for n in receipt['source_files']}
assert all(source_current[n]==h for n,h in receipt['source_files'].items())
assert all(hashed(Path(n))==h for n,h in receipt['tools'].items())
expected={102:(44,110),106:(16,88),120:(16,230),132:(16,226),194:(16,188),222:(16,218),232:(45,128)}
expected_und=sorted('__tsl9v4160_'+n for n in ('vector_base','main','rom_entry'))
old_reset=json.loads((W/'apk-analysis/tsl9-domain-provenance-2026-10-20/startup-review/review.json').read_text())['modes']['c']['relocations']
def und(e):return sorted(s['name'] for s in e['symbols'] if s['name'] and s['shndx']==0)
def clockfunc(e,sectionname,address):
    s=symbol(e,'__tsl9v4160_clock_init');sec=section(e,sectionname)
    assert (s['info']&15,s['value'],s['size'])==(2,address,234)
    assert s['shndx'] not in (0,0xfff1) and e['sections'][s['shndx']]['name']==sectionname and sec['data']==clock
def clockrelas(e):
    rs=[r for r in e['relocations'] if r['section']=='.text.tsl9v4160.clock'];assert len(rs)==7
    for r in rs:
        typ,offset=expected[r['offset']];assert r['type']==typ
        s=e['symbols'][r['symbol_index']]
        assert e['sections'][s['shndx']]['name']==r['section'] and s['value']+r['addend']==offset
    return rs
results={}
for mode in ('c','cpp'):
    d=B/mode;rr=receipt['modes'][mode]
    unit=elf(d/'clock.o');merged=elf(d/'startup-clock.o');wit=elf(d/'ADDRESS-WITNESS-ONLY.elf')
    assert unit['kind']==merged['kind']==1 and wit['kind']==2 and wit['entry']==0x186aa
    assert unit['sha256']==rr['clock_object_sha256'] and merged['sha256']==rr['integrated_sha256'] and wit['sha256']==rr['numeric_witness_sha256']
    assert und(unit)==[] and und(merged)==expected_und and und(wit)==[]
    clockfunc(unit,'.text.tsl9v4160.clock',0);clockfunc(merged,'.text.tsl9v4160.clock',0);clockfunc(wit,'.text.clock',0x1874a)
    relas=clockrelas(unit);clockrelas(merged);assert len(merged['relocations'])==21
    reset_relas=[r for r in merged['relocations'] if r['section']=='.text.tsl9v4160.reset']
    role=lambda rs:[(r['offset'],r['type'],r['target'],r['addend']) for r in rs]
    assert role(reset_relas)==role(old_reset)
    reset_call=next(r for r in reset_relas if r['offset']==118)
    assert reset_call['type']==17 and reset_call['target']=='__tsl9v4160_clock_init'
    assert section(merged,'.text.tsl9v4160.reset')['data']==reset and section(merged,'.rodata.tsl9v4160.initializer')['data']==init
    assert not wit['relocations']
    for name,addr,size,typ,data in [('.text.reset',0x186aa,138,1,reset),('.text.clock',0x1874a,234,1,clock),('.rodata.initializer',0x1ab60,128,1,init),('.bss.ram',0x20004000,35160,8,b'')]:
        s=section(wit,name);assert (s['addr'],s['size'],s['type'],s['data'])==(addr,size,typ,data)
    assert {s['name'] for s in wit['sections'] if s['flags']&2 and s['size']}=={'.text.reset','.text.clock','.rodata.initializer','.bss.ram'}
    for n,v in [('vector_base',0x8038),('main',0x9008),('rom_entry',0x40000)]:
        s=symbol(wit,'__tsl9v4160_'+n);assert (s['shndx'],s['value'],s['size'])==(0xfff1,v,0)
    sp=symbol(wit,'__tsl9v4160_sp_address');assert (sp['shndx'],sp['value'],sp['size'])==(0xfff1,0x20010000,0)
    log=(d/'strict-final-link.log').read_bytes();assert sorted(set(re.findall(r'undefined symbol: (\w+)',log.decode())))==expected_und
    assert not (d/'strict-incomplete.elf').exists()
    strictcmd=rr['commands'][3];assert strictcmd['exit']!=0 and strictcmd['log_sha256']==sha(log)
    results[mode]=dict(clock_object_sha256=unit['sha256'],merged_sha256=merged['sha256'],witness_sha256=wit['sha256'],clock_relocations=relas,clock_is_real_section_backed_FUNC=True,reset_clock_JAL_targets_real_FUNC=True,strict_output_absent=True,strict_log_sha256=sha(log))
assert results['c']['merged_sha256']==results['cpp']['merged_sha256'] and results['c']['witness_sha256']==results['cpp']['witness_sha256']
report=dict(schema='independent-ID2966-clock-integration-review-v1',passed=True,blocking_findings=[],scope='Retained clock-only stage; future with-vectors stage excluded',receipt=str(B/'verification.json'),receipt_sha256=hashed(B/'verification.json'),firmware_sha256=hashed(fw),source_hashes=source_current,tool_hashes=receipt['tools'],parser_sha256=hashed(parser),clock_original_sha256=sha(clock),reset_bytes=138,clock_bytes=234,total_code_bytes=372,initializer_bytes=128,RAM_NOBITS_bytes=35160,relocations=21,undefined_symbols=expected_und,modes=results,source_guard_match=True,notes=['Clock is actual 234B section-backed FUNC in object, merged ET_REL and witness; no ABS clock substitute','Original 93 instructions include post-ret cold tail; all seven own-section branch targets exact','Strict stage still fails on three explicit provider obligations; no ELF emitted by strict link','Three UND are only this component stage references, not full firmware gap total','Fixed-address byte witness is not firmware candidate, executable safety, physical clock/MCU proof or OTA acceptance','Initializer raw pointers, vector/main/ROM providers and whole-image closure remain unknown'],verifier_executed=False,build_rerun=False,target_execution=False,emulation=False,network=False,D_mutation=False)
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'receipt_sha256':report['receipt_sha256'],'review_json_sha256':hashed(OUT/'review.json'),'modes':{k:{n:v[n] for n in ('merged_sha256','witness_sha256')} for k,v in results.items()}},indent=2))
