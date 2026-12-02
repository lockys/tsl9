"""Bounded read-only R24 contract audit. Decodes bytes; never executes target code."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ANALYSIS = ROOT / 'apk-analysis/tsl9-function-hardware'
BIN = ROOT / 'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON = ROOT / 'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2 = Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
PIN = '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
SOURCES = [
    ANALYSIS / 'twentieth-round/native-core/evidence-core.json',
    ANALYSIS / 'twentieth-round/native-core/evidence-helpers.json',
    ANALYSIS / 'twenty-first-round/producers/native-evidence.json',
    ANALYSIS / 'twenty-first-round/consumers/evidence-observer_helpers.json',
]
RANGES = [(0xA128,0xA20E),(0xA212,0xA2A0),(0xB574,0xB57E),
          (0xB57E,0xB5BA),(0x1049A,0x104AE),(0x81DE,0x81EE),
          (0x8214,0x823E),(0x8294,0x829E),(0x9E8E,0x9E94),
          (0xAB12,0xAB1C),(0xCEBA,0xCEDA),(0x10692,0x106B8),
          (0x9E94,0x9ECC),(0x9EE2,0x9F26),(0x16F4A,0x17024),(0x908E,0x9102),
          (0x9102,0x922E)]

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def walk(value):
    if isinstance(value, dict):
        if 'bytes' in value and 'opcode' in value and ('addr' in value or 'va' in value):
            addr = value.get('addr', value.get('va'))
            yield (int(addr,0) if isinstance(addr,str) else addr, value)
        for child in value.values(): yield from walk(child)
    elif isinstance(value,list):
        for child in value: yield from walk(child)

def main():
    watched = [BIN,CANON,R2,*SOURCES]
    before = {str(p):sha(p) for p in watched}
    assert before[str(BIN)] == PIN
    assert before[str(CANON)] == '82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
    assert before[str(R2)] == 'cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58'
    raw = BIN.read_bytes()
    canonical = dict(walk(load(CANON)))
    frozen = {}
    for p in SOURCES:
        for addr,row in walk(load(p)):
            if addr in frozen:
                assert all(row[k] == frozen[addr][k] for k in ('bytes','size','opcode'))
            frozen[addr] = row
    report=[]
    for lo,hi in RANGES:
        command=[str(R2),'-N','-q','-n','-a','riscv','-b','32','-m','0x8000',
                 '-c',f'pDj {hi-lo} @ {hex(lo)};q',str(BIN)]
        result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',
                              errors='strict',timeout=30)
        assert result.returncode == 0, (hex(lo),result.stderr)
        fresh=json.loads(result.stdout)
        end=lo
        for row in fresh:
            assert row['addr'] == end and row['size'] in (2,4)
            end += row['size']
            assert end <= hi
            assert raw[row['addr']-0x8000:end-0x8000].hex() == row['bytes']
            for ref in (canonical[row['addr']],frozen[row['addr']]):
                assert all(row[k] == ref[k] for k in ('bytes','size','opcode'))
            if row.get('type') == 'cjmp':
                assert lo <= row['jump'] < hi and row['jump'] in canonical
        assert end == hi
        edges=[{'site':hex(r['addr']),'target':hex(r['jump']),'type':r['type']}
               for r in fresh if r.get('type') in ('call','jmp') and 'jump' in r
               and not lo <= r['jump'] < hi]
        report.append({'lo':hex(lo),'hi_exclusive':hex(hi),'instructions':len(fresh),
                       'span_sha256':hashlib.sha256(raw[lo-0x8000:hi-0x8000]).hexdigest(),
                       'external_interval_edges':edges,'stderr':result.stderr})
    assert before == {str(p):sha(p) for p in watched}
    print(json.dumps({'schema':'tsl9-r24-independent-contract-audit-v1','result':'PASS',
      'original_executed':False,'emulated':False,'network':False,'hardware':False,
      'runtime_sha256':PIN,'source_identities':before,'ranges':report,
      'total_instructions':sum(q['instructions'] for q in report)},indent=2))

if __name__ == '__main__': main()
