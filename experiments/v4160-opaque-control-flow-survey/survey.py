#!/usr/bin/env python3
"""Read-only RV32C survey; candidate transfers are not evidence of execution."""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin'
R2 = Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
SHA = '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'
BASE, END, LO, HI = 0x8000, 0x1ac00, 0x14056, 0x14c8a

def require(ok, message):
    if not ok: raise ValueError(message)

def main():
    image = BIN.read_bytes()
    require(len(image) == 76800 and hashlib.sha256(image).hexdigest() == SHA, 'input pin mismatch')
    require(R2.is_file(), 'decoder missing')
    # Decode each aligned halfword independently: includes possible data and overlapping instructions.
    with tempfile.TemporaryDirectory() as tmp:
        commands = Path(tmp) / 'commands.r2'
        commands.write_text('e asm.cpu=rv32\n' + ''.join('pdj 1 @ 0x%x\n' % p for p in range(BASE, END, 2)), encoding='ascii')
        proc = subprocess.run([str(R2), '-q', '-a', 'riscv', '-b', '32', '-m', hex(BASE), '-i', str(commands), str(BIN)], capture_output=True, text=True, timeout=180)
    require(proc.returncode == 0 and not proc.stderr.strip(), 'decoder error: ' + proc.stderr[:500])
    lines = proc.stdout.splitlines()
    require(len(lines) == (END-BASE)//2, 'incomplete decoder output')
    rows = {}
    for p, line in zip(range(BASE, END, 2), lines):
        obj = json.loads(line)
        require(len(obj) == 1 and obj[0].get('addr') == p, 'decoder address mismatch')
        row = obj[0]
        size = row.get('size')
        if size in (2, 4) and p + size <= END and row.get('bytes') == image[p-BASE:p-BASE+size].hex() and row.get('type') not in ('invalid', 'ill'):
            rows[p] = row
    local, pc = [], LO
    while pc < HI:
        require(pc in rows, 'undecodable local bytes at %x' % pc)
        r = rows[pc]
        require(pc+r['size'] <= HI, 'instruction crosses local bound')
        local.append(r); pc += r['size']
    require(pc == HI, 'bad local boundary')
    starts = {r['addr'] for r in local}
    transfers = []
    for p, r in rows.items():
        if r.get('type') not in ('jmp', 'cjmp', 'call') or not isinstance(r.get('jump'), int): continue
        target = r['jump']
        if LO <= p < HI and p in starts or not LO <= p < HI and LO <= target < HI:
            transfers.append({'pc':p, 'bytes':r['bytes'], 'instruction':r['opcode'], 'type':r['type'], 'target':target, 'local_source': LO <= p < HI, 'target_is_local_linear_boundary': target in starts, 'source_may_be_data_or_overlap': not LO <= p < HI})
    report = {'scope': {'base':BASE,'end_exclusive':END,'local_start':LO,'local_end_exclusive':HI}, 'input_sha256':SHA, 'decoder':{'path':str(R2),'sha256':hashlib.sha256(R2.read_bytes()).hexdigest(),'version':subprocess.check_output([str(R2),'-v'], text=True).strip(), 'trust':'local executable only; dependent libraries and decoder correctness not pinned'}, 'local_linear_decode':local, 'direct_transfers':transfers, 'limitations':['Linear sweep is a hypothesis, not proven code or reachability.', 'External scan at every two bytes includes data and overlapping instruction encodings, not proven callers.', 'Indirect transfers, AUIPC/JALR pairs and dynamic reachability are not covered.', 'Decoder validity depends on radare2 and ISA configuration.', 'Some invalid, inconsistent, or unsupported external rows are silently omitted; survey_completed does not mean every external row was valid or every transfer found.'], 'target_executed':False}
    report['passed'] = False
    report['survey_completed'] = True
    report['status'] = 'partial-not-approved'
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1

if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as e:
        print('FAIL: ' + str(e), file=sys.stderr)
        sys.exit(1)
