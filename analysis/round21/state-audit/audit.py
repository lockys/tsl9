"""Read-only R21 DND state/report/feedback disassembly auditor.

--emit prints evidence JSON; --verify compares it with saved evidence.json.
No original code is run or emulated. Only bounded r2 pDj decoding is used.
Persistent outputs must be saved by the caller with the native edit tool.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BIN = ROOT / 'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON = ROOT / 'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R14 = ROOT / 'apk-analysis/tsl9-function-hardware/fourteenth-round/general-deep/fresh-r2.json'
R20 = ROOT / 'apk-analysis/tsl9-function-hardware/twentieth-round/caller-evidence.json'
R2 = Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
EXPECTED = '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def build():
    identities = {str(p): sha(p.read_bytes()) for p in (BIN, CANON, R14, R20, R2)}
    data = BIN.read_bytes()
    assert sha(data) == EXPECTED and len(data) == 76800
    canonical = json.loads(CANON.read_text())
    byva = {r['addr']: r for r in canonical}
    older = json.loads(R14.read_text())['ranges']
    prior = {int(r['lo'], 16): r for r in older if r['name'] not in ('a0-caller', 'b0-caller')}
    manual = [
        ('report-throttle', 0x13b5c, 0x13be8, 'full_function'),
        ('report-pending-query', 0x133fa, 0x13474, 'full_function'),
        ('report-pause-clear', 0x13156, 0x13160, 'full_function'),
        ('clock-conversion', 0x81b0, 0x81ca, 'full_function'),
        ('ble-report-enqueue', 0x8cfa, 0x8e12, 'full_function'),
        ('feedback-start', 0x9388, 0x93cc, 'full_function'),
        ('feedback-stop', 0x93cc, 0x93ee, 'full_function'),
        ('feedback-allocate', 0x93ee, 0x9432, 'full_function'),
        ('feedback-register', 0x94cc, 0x94e6, 'full_function'),
        ('feedback-irq', 0x977c, 0x9936, 'full_function'),
        ('reset-state-d0cc', 0xd0cc, 0xd0e2, 'full_function'),
        ('reset-state-af18', 0xaf18, 0xaf66, 'full_function'),
        ('gate-age-task', 0xaeec, 0xaf18, 'full_function'),
        ('reset-state-fee4', 0xfee4, 0xfef6, 'full_function'),
        ('reset-gate-slot', 0x8202, 0x8214, 'full_function'),
        ('reset-mmio-toggle', 0x9b14, 0x9b2c, 'full_function'),
        ('auto-enable-callback', 0xa94c, 0xa97c, 'full_function'),
        ('auto-enable-trigger', 0xa97c, 0xa9bc, 'full_function'),
        ('auto-disable-trigger', 0xa9bc, 0xa9f4, 'full_function'),
        ('startup-data-bss', 0x183fe, 0x1844c, 'initializer_window'),
        ('completion-callback-callsite', 0xe978, 0xe990, 'caller_window'),
        ('completion-callback-reset', 0x99c6, 0x9a02, 'full_function'),
        ('completion-reset-clock-gate', 0x18ed2, 0x18ef0, 'full_function'),
        ('completion-reset-spi', 0x16b78, 0x16bf4, 'full_function'),
        ('completion-reset-spi-read', 0x16708, 0x16750, 'full_function'),
        ('completion-reset-spi-byte', 0x1660a, 0x16652, 'full_function'),
        ('config-save-request', 0x12f58, 0x12f8a, 'full_function'),
        ('config-default-request', 0x12f8a, 0x12fdc, 'full_function'),
        ('config-copy-window', 0x14106, 0x1415c, 'caller_window'),
        ('report-ble-task', 0x87c4, 0x8a3c, 'full_function'),
        ('report-registration-base', 0x8e82, 0x8e8a, 'initializer_window'),
        ('report-registration-slot-bases', 0x8eb0, 0x8ebe, 'initializer_window'),
        ('report-registration-callbacks', 0x8f56, 0x8f7e, 'initializer_window'),
        ('config-flash-commit', 0x9b6c, 0x9bac, 'full_function'),
        ('flash-status-clear', 0x18be4, 0x18bec, 'full_function'),
        ('flash-key-unlock', 0x18bec, 0x18c0a, 'full_function'),
        ('flash-lock', 0x18c0a, 0x18c18, 'full_function'),
        ('flash-page-erase', 0x18c18, 0x18c46, 'full_function'),
        ('flash-block-write', 0x18c46, 0x18caa, 'full_function'),
    ]
    # Follow the A0 builder's direct calls through the previously captured getter
    # ranges. Prior data supplies candidate boundaries only; fresh bytes follow.
    selected = {}
    todo = [0x13160]
    while todo:
        entry = todo.pop()
        if entry in selected:
            continue
        if entry not in prior:
            continue
        old = prior[entry]
        lo, hi = int(old['lo'],16), int(old['hi_exclusive'],16)
        selected[entry] = ('a0-' + old['name'], lo, hi, 'full_function')
        for r in canonical:
            if lo <= r['addr'] < hi and r.get('type') in ('call','jmp'):
                dst = r.get('jump')
                if dst in prior and not lo <= dst < hi:
                    todo.append(dst)
    for item in manual:
        selected[item[1]] = item
    # Add the report pause callback because it is materialized via AUIPC/ADDI.
    scopes = []
    total = 0
    for name, lo, hi, kind in sorted(selected.values(), key=lambda x:x[1]):
        expected = [r for r in canonical if lo <= r['addr'] < hi]
        assert expected and expected[0]['addr']==lo
        assert expected[-1]['addr']+expected[-1]['size']==hi
        assert sum(r['size'] for r in expected)==hi-lo
        argv = ['-N','-q','-n','-a','riscv','-b','32','-m','0x8000',
                '-c',f'pDj {hi-lo} @ {lo};q',str(BIN)]
        p = subprocess.run([str(R2),*argv], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, (name,p.stderr[:200])
        got = json.loads(p.stdout)
        assert len(got) == len(expected), (name,len(got),len(expected))
        records = []
        for a,b in zip(got,expected):
            assert (a['addr'],a['size'],a['bytes'],a['opcode']) == (b['addr'],b['size'],b['bytes'],b['opcode'])
            assert bytes.fromhex(a['bytes']) == data[a['addr']-0x8000:a['addr']-0x8000+a['size']]
            records.append({k:a[k] for k in ('addr','size','bytes','opcode','type') if k in a} |
                           ({'jump':a['jump']} if 'jump' in a else {}))
        if kind=='full_function':
            starts={r['addr'] for r in records}
            assert all(r.get('jump') in starts for r in records if r.get('type')=='cjmp'), name
        scopes.append({'name':name,'lo':lo,'hi_exclusive':hi,'kind':kind,
                       'boundary':('entry and terminating return/tail/IRQ return or explicit nonreturn loop; conditional destinations retained' if kind=='full_function' else 'Explicit bounded window, not a complete function'),
                       'span_sha256':sha(data[lo-0x8000:hi-0x8000]),'argv':argv,'records':records})
        total += len(records)
    # These are syntax-bounded censuses, not a whole-program alias proof.
    exactgp=[]
    pat=re.compile(r'\b(?:18[0-8]|364|365)\(gp\)')
    for r in canonical:
        if pat.search(r.get('opcode','')):
            exactgp.append({k:r[k] for k in ('addr','size','bytes','opcode','type') if k in r})
    references={}
    for dst in (0x17048,0x94cc,0x13160,0x13b5c):
        references[hex(dst)]=[{k:r[k] for k in ('addr','size','bytes','opcode','type','jump') if k in r}
                            for r in canonical if r.get('jump')==dst and r.get('type') in ('call','jmp')]
    # Refresh all exact-gp census rows individually, independent of the selected
    # full bodies, and keep only the selected instruction (not speculative CFG).
    for r in exactgp:
        p=subprocess.run([str(R2),'-N','-q','-n','-a','riscv','-b','32','-m','0x8000',
                          '-c',f"pDj {r['size']} @ {r['addr']};q",str(BIN)],capture_output=True,text=True,timeout=30)
        assert p.returncode==0
        a=json.loads(p.stdout)
        assert len(a)==1
        assert all(a[0][k]==r[k] for k in ('addr','size','bytes','opcode'))
    ranges=[(s['lo'],s['hi_exclusive']) for s in scopes]
    edges=[]
    for s in scopes:
        for r in s['records']:
            if r.get('type') in ('call','jmp') and 'jump' in r and not s['lo'] <= r['jump'] < s['hi_exclusive']:
                closed=any(lo<=r['jump']<hi for lo,hi in ranges)
                edges.append({'site':r['addr'],'from':s['lo'],'to':r['jump'],'captured_here':closed})
    cfgword={'va':0x1a834,'file_offset':0x12834,'bytes':data[0x12834:0x12838].hex(),
             'u32':int.from_bytes(data[0x12834:0x12838],'little')}
    assert cfgword['u32']==0x2000c298
    # Conservative local straight-line constant-address locator. It deliberately
    # resets on every control transfer, and it never claims exhaustive aliases.
    regs={'zero':0,'gp':0x20004000}
    static_stores=[]
    for r in canonical:
        op=r.get('opcode','')
        parts=op.replace(',', '').split()
        if not parts:
            continue
        mnemonic=parts[0]
        if mnemonic in ('sb','sh','sw') and len(parts)==3:
            m=re.fullmatch(r'(-?(?:0x[0-9a-f]+|\d+))\((\w+)\)',parts[2])
            if m and m.group(2) in regs:
                addr=(regs[m.group(2)]+int(m.group(1),0))&0xffffffff
                if 0x200040b4<=addr<=0x2000416d or 0x2000be08<=addr<=0x2000bfb4 or 0x2000c298<=addr<0x2000c308:
                    static_stores.append({'site':r['addr'],'address':addr,'size':{'sb':1,'sh':2,'sw':4}[mnemonic],
                                          'opcode':op,'bytes':r['bytes'],
                                          'value':regs.get(parts[1])})
        if mnemonic in ('auipc','lui') and len(parts)==3:
            regs[parts[1]]=((r['addr'] if mnemonic=='auipc' else 0)+(int(parts[2],0)<<12))&0xffffffff
        elif mnemonic=='li' and len(parts)==3:
            regs[parts[1]]=int(parts[2],0)&0xffffffff
        elif mnemonic=='mv' and len(parts)==3:
            if parts[2] in regs:regs[parts[1]]=regs[parts[2]]
            else:regs.pop(parts[1],None)
        elif mnemonic=='addi' and len(parts)==4:
            if parts[2] in regs:regs[parts[1]]=(regs[parts[2]]+int(parts[3],0))&0xffffffff
            else:regs.pop(parts[1],None)
        elif mnemonic not in ('sb','sh','sw') and len(parts)>1:
            regs.pop(parts[1],None)
        if r.get('type') in ('call','jmp','cjmp','ucall','ujmp','ret','cret','trap'):
            regs={'zero':0,'gp':0x20004000}
    assert identities=={str(p):sha(p.read_bytes()) for p in (BIN,CANON,R14,R20,R2)}
    return {'schema':'tsl9-r21-state-audit-v1','inputs':identities,'base':0x8000,
            'method':'fresh local bounded r2 pDj, exact canonical and original-byte comparison; no execution/emulation',
            'scopes':scopes,'scope_count':len(scopes),'record_count':total,'cfg_initial_pointer_word':cfgword,
            'exact_gp_census':{'canonical_rows_searched':len(canonical),'syntax':pat.pattern,'records':exactgp,
              'limits':'Only exact decoded operand syntax. Register aliases, bulk zeroing/copy, unknown pointers, indirect writes, ROM/DMA/hardware are not exhausted by this census.'},
            'direct_target_census':references,'direct_edges':edges,
            'bounded_static_stores':{'records':static_stores,
              'method':'Local straight-line constants AUIPC/LUI/LI/MV/ADDI only; reset at every control transfer; selected address intervals only.',
              'limits':'Locator only. Does not follow cfg-pointer loads, cross-block aliases, arbitrary pointer writes, bulk memory operations, ROM, DMA or hardware.'},
            'limits':['Disassembled full bodies are static coverage, not feasible-path or physical behavior proof.',
                      'ROM calls and MMIO register values require external evidence.',
                      'No reconstructed C/C++ vehicle control is added.']}

def main():
    out=build()
    if '--emit' in sys.argv:
        print(json.dumps(out,indent=2)+'\n',end='')
        return
    saved=json.loads((HERE/'evidence.json').read_text())
    assert out==saved, 'saved evidence differs from fresh derived result'
    index=json.loads((HERE/'coverage-index.json').read_text())
    for key, full in (('functions',True),('windows',False)):
        expected=[{'name':s['name'],'start':s['lo'],'end_exclusive':s['hi_exclusive'],
                   'coverage':s['kind'],'evidence_file':'evidence.json',
                   'span_sha256':s['span_sha256'],'rows':len(s['records'])}
                  for s in out['scopes'] if (s['kind']=='full_function')==full]
        assert index[key]==expected, 'coverage index differs'
    asm=('R21 DND shared state/report/feedback: static bounded disassembly only\n'
         'Source SHA256 '+EXPECTED+'\n'
         'No original execution/emulation, hardware, BLE/CAN or network operation.\n\n')
    for s in out['scopes']:
        asm+=f"{s['kind']} {s['name']} [0x{s['lo']:x},0x{s['hi_exclusive']:x})\n"
        for r in s['records']:
            asm+=f"0x{r['addr']:08x}  {r['bytes']:<8}  {r['opcode']}\n"
        asm+='\n'
    assert (HERE/'DISASSEMBLY.asm.txt').read_text(encoding='utf-8').rstrip()==asm.rstrip(), 'ASM differs'
    # Independent native anchors for callback binding and initializer formulas.
    rows={r['addr']:r for s in out['scopes'] for r in s['records']}
    assert rows[0x8f5e]['opcode']=='addi a0, a0, -1942'
    assert rows[0x8f70]['opcode']=='addi a0, a0, -1960'
    assert 0x8f5a-1942==0x87c4 and 0x8f6c-1960==0x87c4
    assert rows[0x8f64]['opcode']=='sb a0, 0(s1)' and rows[0x8f7a]['opcode']=='sb a0, 4(s1)'
    assert rows[0x8eb8]['opcode']=='addi s1, gp, 156'
    assert rows[0x992a]['opcode']=='jalr a5' and rows[0x9924]['opcode']=='sw zero, 1448(a4)'
    assert 0xe97c-(5<<12)+74==0x99c6
    assert rows[0x18412]['opcode']=='addi a0, a0, 978' and 0x1840e+(2<<12)+978==0x1a7e0
    assert rows[0x1843a]['opcode']=='addi a1, a1, 1306' and (0x18436+(0x1fff4<<12)+1306)&0xffffffff==0x2000c950
    bindings=json.loads((HERE/'bindings.json').read_text(encoding='utf-8'))
    assert all(va in rows or va==0x1a834 for finding in bindings['findings'] for va in finding['evidence']), 'unbound fact VA'
    for finding in bindings['findings']:
        for binding in finding.get('bindings',[]):
            if 'materialization' in binding:
                assert (binding['materialization']+binding['addend'])&0xffffffff==binding['target']
            else:
                addend={0x8f5a:-1942,0x8f6c:-1960}[binding['registration_source']]
                assert binding['registration_source']+addend==binding['materialized_callback']
    print(json.dumps({'status':'PASS','scopes':out['scope_count'],'rows':out['record_count'],
       'fresh_exact_gp_rows':len(out['exact_gp_census']['records']),
       'full_functions':len(index['functions']),'windows':len(index['windows']),
       'coverage_index_and_asm_match':True,'callback_and_startup_anchors':True,
       'direct_edges':len(out['direct_edges']),'original_executed':False,'network':False}))

if __name__=='__main__':
    main()
