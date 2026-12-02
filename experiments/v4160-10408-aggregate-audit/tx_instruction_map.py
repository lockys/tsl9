#!/usr/bin/env python3
"""Map the 93 recorded TX byte differences to each version's own instructions.

Input is a local diagnostic receipt, not an authenticated build transcript.
Standard RISC-V disassembly is not a proof of semantic equivalence or target
extension decoding. The script never writes to the original image.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
CANDIDATE_SHA = '8b129d84cbd65062315ec8197f7cbabb0eae7a4dfec4dca5bf39861851a525b9'
START, END = 0x8a56, 0x8b6e


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def construct(image, receipt):
    need(digest(image) == BIN_SHA, 'original image hash')
    modes = receipt['modes']
    for mode in ('c', 'cpp'):
        comparison = modes[mode]['original_bin_comparison']
        need(comparison['different_bytes'] == 93 and comparison['different_sections'] == 1, 'comparison counts')
        need(comparison['sections'][0]['section'] == '.text.tsl9_tx_composite', 'comparison section')
    rows = modes['c']['original_bin_comparison']['sections'][0]['bytes']
    need(rows == modes['cpp']['original_bin_comparison']['sections'][0]['bytes'], 'C/C++ differences')
    need(len(rows) == 93 and len({r['address'] for r in rows}) == 93, 'duplicate or missing differences')
    original = image[START-0x8000:END-0x8000]
    need(len(original) == END-START, 'image range')
    candidate = bytearray(original)
    for row in rows:
        pos = row['address'] - START
        need(0 <= pos < len(original), 'difference range')
        need(original[pos] == row['original'] and row['candidate'] != row['original'] and
             0 <= row['candidate'] <= 255, 'difference bytes')
        candidate[pos] = row['candidate']
    need(digest(candidate) == CANDIDATE_SHA, 'candidate TX hash')
    return original, bytes(candidate), {r['address'] for r in rows}


def decode(r2, blob, changed, directory, label):
    path = directory / (label + '.bin')
    path.write_bytes(blob)
    result = subprocess.run([str(r2), '-q', '-a', 'riscv', '-b', '32', '-m', hex(START),
                             '-c', f'pDj {len(blob)} @ {START}', str(path)],
                            capture_output=True, text=True, check=True)
    ops = json.loads(result.stdout)
    cursor = START
    records = []
    covered = set()
    for op in ops:
        size = op['size']
        need(op['addr'] == cursor and size in (2, 4) and cursor + size <= END, 'instruction boundary')
        need(bytes.fromhex(op['bytes']) == blob[cursor-START:cursor-START+size], 'instruction bytes')
        need(op.get('opcode') and not op['opcode'].startswith('invalid'), 'invalid opcode')
        hits = sorted(set(range(cursor, cursor+size)) & changed)
        covered.update(hits)
        record = {'address': cursor, 'size': size, 'bytes': op['bytes'], 'opcode': op['opcode'],
                  'changed_byte_addresses': hits}
        if 'jump' in op:
            record['jump'] = op['jump']
        if 'fail' in op:
            record['fail'] = op['fail']
        records.append(record)
        cursor += size
    need(cursor == END and covered == changed, 'incomplete instruction coverage')
    return records


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt', required=True, type=Path)
    p.add_argument('--r2', required=True, type=Path)
    args = p.parse_args()
    raw = args.receipt.read_bytes()
    receipt = json.loads(raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'))
    original, candidate, changed = construct(BIN.read_bytes(), receipt)
    executable = args.r2.resolve()
    tool_hash = digest(executable.read_bytes())
    with tempfile.TemporaryDirectory(prefix='tsl9-tx-disasm-') as tmp:
        d = Path(tmp)
        first = decode(executable, original, changed, d, 'original')
        second = decode(executable, candidate, changed, d, 'candidate')
    need(digest(executable.read_bytes()) == tool_hash, 'r2 changed during run')
    print(json.dumps({'original_image_sha256': BIN_SHA, 'candidate_tx_sha256': CANDIDATE_SHA,
                      'receipt_sha256': digest(raw), 'r2_sha256': tool_hash, 'difference_bytes': len(changed),
                      'original_instructions': first, 'candidate_instructions': second,
                      'limits': 'local receipt, standard static disassembly, not a semantic or runtime proof'}, indent=2))


if __name__ == '__main__':
    main()
