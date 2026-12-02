"""Offline R22 event/action source auditor. No target execution or file writes."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
BIN = ROOT / 'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
LISTING = ROOT / 'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
BASE = 0x8000
IDENTITIES = {BIN: '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc',
              LISTING: '82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'}
FUNCTIONS = [
    ('input_event_phase_dispatch', 0xE0AA, 0xEA36),
    ('configured_action_dispatch', 0x15378, 0x1651A),
    ('event_configuration_router', 0x1651A, 0x165CC),
    ('configured_record_execute', 0x1775E, 0x177D0),
    ('configured_record_queue', 0x17650, 0x176CC),
    ('configured_queue_event_post', 0x1743A, 0x17474),
    ('shared_request_mask_store', 0x17DFA, 0x17E26),
    ('shared_request_mask_worker', 0x17D52, 0x17DFA),
    ('mode_gate_first', 0xB4EE, 0xB504),
    ('mode_gate_second', 0xB532, 0xB546),
    ('ap_observation_getter', 0xAB12, 0xAB1C),
]
# The table's first instruction computes base = PC + signext(imm20)<<12 + imm12.
# All relative words use that table base, not the individual word address.
TABLES = [
    ('phase_0_to_4', 0x19DD4, 5, 0xE0B0, 0xE0AA, 0xEA36),
    ('phase0_event43_to72', 0x19DE8, 30, 0xE0F8, 0xE0AA, 0xEA36),
    ('phase2_event5_to87', 0x19E60, 83, 0xE6A0, 0xE0AA, 0xEA36),
    ('phase3_count1_to10', 0x19FAC, 10, 0xE7EE, 0xE0AA, 0xEA36),
    ('phase3_event14_to74', 0x19FD4, 61, 0xE8E6, 0xE0AA, 0xEA36),
    ('configured_action1_to253', 0x1A378, 253, 0x153EA, 0x15378, 0x1651A),
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pointer_from_pair(rows: dict, address: int) -> int:
    x = rows[address]
    m = re.fullmatch(r'auipc ([a-z0-9]+), (0x[0-9a-f]+)', x['opcode'])
    assert m, (hex(address), x)
    reg, upper = m.group(1), int(m.group(2),16)
    if upper >= 0x80000:
        upper -= 0x100000
    following = rows[address+x['size']]
    m = re.fullmatch(r'addi '+reg+', '+reg+r', (-?[0-9]+)', following['opcode'])
    assert m, (hex(address), following)
    return (address+(upper<<12)+int(m.group(1))) & 0xFFFFFFFF


def capture() -> dict:
    before = {str(p): sha(p.read_bytes()) for p in (*IDENTITIES, R2)}
    for p, expected in IDENTITIES.items():
        assert before[str(p)] == expected, p
    raw = BIN.read_bytes()
    source = json.loads(LISTING.read_text(encoding='utf-8-sig'))
    canonical = {x['addr']: x for x in source}
    scopes = []
    for name, lo, hi in FUNCTIONS:
        command = [str(R2), '-N', '-q', '-n', '-a', 'riscv', '-b', '32', '-m', hex(BASE),
                   '-c', f'pDj {hi-lo} @ {hex(lo)};q', str(BIN)]
        r = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=30)
        assert r.returncode == 0, (name, r.returncode, r.stderr)
        decoded = json.loads(r.stdout)
        end = lo
        rows = []
        for x in decoded:
            assert x['addr'] == end and x['size'] in (2,4)
            end += x['size']
            assert end <= hi
            c = canonical[x['addr']]
            assert all(x[k] == c[k] for k in ('bytes','size','opcode')), (name,x)
            assert raw[x['addr']-BASE:end-BASE].hex() == x['bytes']
            if x.get('type') == 'cjmp' and 'jump' in x:
                assert lo <= x['jump'] < hi and x['jump'] in canonical, (name,x)
            rows.append({k:x[k] for k in ('addr','size','bytes','opcode','type','jump') if k in x})
        assert end == hi
        scopes.append({'name':name,'coverage_kind':'full_function','start_va':hex(lo),
                       'end_va_exclusive':hex(hi),'file_offset':hex(lo-BASE),
                       'instruction_count':len(rows),'span_sha256':sha(raw[lo-BASE:hi-BASE]),
                       'r2_command':command,'stderr':r.stderr,'instructions':rows})
    rows = {x['addr']:x for s in scopes for x in s['instructions']}
    tables = []
    for name, va, count, origin, lo, hi in TABLES:
        assert pointer_from_pair(rows,origin) == va
        data = raw[va-BASE:va-BASE+count*4]
        targets = []
        for i, displacement in enumerate(struct.unpack('<'+str(count)+'i',data)):
            target = va+displacement
            assert lo <= target < hi and target in rows, (name,i,hex(target))
            targets.append({'index':i,'table_word_va':hex(va+i*4),
                            'raw_le32':data[i*4:i*4+4].hex(),'signed_displacement':displacement,
                            'target_va':hex(target)})
        tables.append({'name':name,'va':hex(va),'size':len(data),'file_offset':hex(va-BASE),
                       'origin_instruction_va':hex(origin),'sha256':sha(data),'raw_hex':data.hex(),
                       'targets':targets})
    # Compare locally against the known credential-bearing instruction pair.
    # Never serialize its bytes, value, opcode or digest into derived artifacts.
    sensitive_pair=raw[0x13EFC-BASE:0x13F04-BASE]
    assert all(raw[lo-BASE:hi-BASE].find(sensitive_pair)<0 for _,lo,hi in FUNCTIONS), 'sensitive instruction pair in new scope: redact before emission'
    edges = []
    indirect = []
    for s in scopes:
        lo,hi = int(s['start_va'],16),int(s['end_va_exclusive'],16)
        for x in s['instructions']:
            if x.get('type') in ('call','jmp') and 'jump' in x and not lo <= x['jump'] < hi:
                edges.append({'function_va':hex(lo),'instruction_va':hex(x['addr']),
                              'kind':x['type'],'target_va':hex(x['jump']),'opcode':x['opcode']})
            if re.match(r'^(jalr|jr) ',x['opcode']):
                indirect.append({'function_va':hex(lo),'instruction_va':hex(x['addr']),
                                 'kind':x['type'],'opcode':x['opcode']})
    after = {str(p): sha(p.read_bytes()) for p in (*IDENTITIES,R2)}
    assert before == after
    return {'schema':'tsl9-r22-event-native-v1','evidence_type':'offline_static',
            'base_va':hex(BASE),'runtime_sha256':before[str(BIN)],
            'listing_sha256':before[str(LISTING)],'r2_sha256':before[str(R2)],
            'scopes':scopes,'tables':tables,'direct_external_interval_edges':edges,
            'indirect_sites':indirect,'limits':[
                'No original execution, emulation, network, BLE, CAN or hardware.',
                'Full shared function bytes do not prove every nested action semantic.',
                'Live configuration table contents and actual runtime state are not supplied.']}


def assembly(e: dict) -> str:
    out=['; R22 event routing and configured action dispatch: offline RV32+C',
         '; Runtime SHA256 '+e['runtime_sha256'], '; VA base 0x8000; file offset = VA - 0x8000','']
    for s in e['scopes']:
        out.append(f"; {s['name']} [{s['start_va']}, {s['end_va_exclusive']})")
        for x in s['instructions']:
            out.append(f"{x['addr']:08x} file+{x['addr']-BASE:06x}  {x['bytes']:<8}  {x['opcode']}")
        out.append('')
    return '\n'.join(out)+'\n'


def action_ledger(e: dict) -> dict:
    """Conservative CFG reachability only: follows both branch edges, never runs code."""
    scope=next(s for s in e['scopes'] if s['name']=='configured_action_dispatch')
    rows={x['addr']:x for x in scope['instructions']}
    lo,hi=int(scope['start_va'],16),int(scope['end_va_exclusive'],16)
    table=next(t for t in e['tables'] if t['name']=='configured_action1_to253')
    entries=[]
    for table_entry in table['targets']:
        start=int(table_entry['target_va'],16)
        queue=[start]
        visited=set()
        calls=[]
        terminals=[]
        while queue:
            va=queue.pop()
            if va in visited:
                continue
            assert lo <= va < hi and va in rows
            visited.add(va)
            x=rows[va]
            nxt=va+x['size']
            kind=x.get('type')
            if kind=='ret':
                terminals.append({'va':hex(va),'kind':'return'})
                continue
            if kind=='call' and 'jump' in x:
                calls.append({'va':hex(va),'kind':'call','target_va':hex(x['jump'])})
                queue.append(nxt)
                continue
            if kind=='cjmp' and 'jump' in x:
                queue.extend((nxt,x['jump']))
                continue
            if kind=='jmp' and 'jump' in x:
                if lo <= x['jump'] < hi:
                    queue.append(x['jump'])
                else:
                    calls.append({'va':hex(va),'kind':'tail','target_va':hex(x['jump'])})
                    terminals.append({'va':hex(va),'kind':'tail','target_va':hex(x['jump'])})
                continue
            if re.match(r'^(jalr|jr) ',x['opcode']):
                terminals.append({'va':hex(va),'kind':'unresolved_indirect','opcode':x['opcode']})
                continue
            assert nxt < hi
            queue.append(nxt)
        ranges=[]
        for va in sorted(visited):
            end=va+rows[va]['size']
            if ranges and ranges[-1]['end_exclusive']==va:
                ranges[-1]['end_exclusive']=end
            else:
                ranges.append({'start':va,'end_exclusive':end})
        entries.append({'action':table_entry['index']+1,'entry_va':hex(start),
                        'reachable_instruction_count':len(visited),'reachable_ranges':ranges,
                        'calls':sorted(calls,key=lambda x:int(x['va'],16)),
                        'terminals':sorted(terminals,key=lambda x:int(x['va'],16))})
    return {'schema':'tsl9-r22-configured-action-leaf-ledger-v1',
            'evidence_file':'native-evidence.json','runtime_sha256':e['runtime_sha256'],
            'method':'conservative static CFG walk from each relative table target; both conditional edges; no register execution',
            'admission_not_in_leaf_walk':[
                '15378 config4.bit3 permits only low8(action+6)<=2 before other admission.',
                '1539E pending gp357 takes clear plus17DFA(0,3,1) before leaf selection.',
                '153BC..153FC dispatches low8(action-1)<=252; callers may differ in original full-word value.'],
            'entries':entries,'limits':[
                'Calls are recorded, not treated as proved semantic no-ops.',
                'Both branches are conservative; this is not per-runtime path feasibility.',
                'The actual configured table bytes and runtime branch state are not supplied.']}


def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument('--emit',action='store_true')
    parser.add_argument('--emit-ledger',action='store_true')
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    e=capture()
    if args.emit:
        print(json.dumps(e,ensure_ascii=True,indent=2))
        return
    if args.emit_ledger:
        print(json.dumps(action_ledger(e),ensure_ascii=True,indent=2))
        return
    assert json.loads((HERE/'native-evidence.json').read_text(encoding='utf-8-sig')) == e
    assert (HERE/'DISASSEMBLY.asm.txt').read_text(encoding='utf-8-sig') == assembly(e)
    ledger=action_ledger(e)
    assert json.loads((HERE/'action-leaf-ledger.json').read_text(encoding='utf-8-sig')) == ledger
    index=json.loads((HERE/'coverage-index.json').read_text(encoding='utf-8-sig'))
    assert [(f['start'],f['end_exclusive']) for f in index['functions']] == [
        (int(s['start_va'],16),int(s['end_va_exclusive'],16)) for s in e['scopes']]
    rows={x['addr']:x for s in e['scopes'] for x in s['instructions']}
    for r in index['callback_references']:
        assert pointer_from_pair(rows,r['va']) == r['callback'],r
    claims=json.loads((HERE/'relevance-contracts.json').read_text(encoding='utf-8-sig'))
    for claim in claims['claims']:
        for address,opcode in claim['anchors']:
            assert rows[int(address,16)]['opcode'] == opcode,(claim['id'],address)
    phases=next(t for t in e['tables'] if t['name']=='phase_0_to_4')
    assert [int(t['target_va'],16) for t in phases['targets']] == [0xE0D0,0xE9C4,0xE508,0xE7D6,0xE9D6]
    table=next(t for t in e['tables'] if t['name']=='phase2_event5_to87')
    assert [int(table['targets'][v-5]['target_va'],16) for v in range(82,88)] == [0xE5B8]*5+[0xE74A]
    print(json.dumps({'status':'pass','functions':len(e['scopes']),
                      'rows':sum(s['instruction_count'] for s in e['scopes']),
                      'raw_tables':len(e['tables']),'relative_table_entries':sum(len(t['targets']) for t in e['tables']),
                      'direct_edges_outside_interval':len(e['direct_external_interval_edges']),
                      'indirect_sites':len(e['indirect_sites']),
                      'callback_references':len(index['callback_references']),
                      'claim_anchor_groups':len(claims['claims']),
                      'configured_action_leaves':len(ledger['entries']),
                      'known_sensitive_pair_absent_from_new_scopes':True,
                      'input_unchanged':True,'original_execution':False}))


if __name__=='__main__':
    main()
