#!/usr/bin/env python3
"""Offline selected-layout link diagnostic; never produces a flashable image."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / 'v4160-four-leaf-pic-aggregate'
RUN = PREV / 'run-01'
MAP = RUN / 'tree/src/compact-layout.json'
PINS = {'c': '3120c2b0d8fd51939cb478e1f229bbf51e929153bb192c935ce8119d61ad6dc2', 'cpp': '48c18b1137f37078c288fbd76d12ef6cd56c7ed9e4b0aa240d7884b61bd73d17'}
UNPLACED = {'c': '9257daa74aa374e6389b10c8d1027733f71e2b08bd69e7d47504564e3a99ce24', 'cpp': '3be9b3029457a92797186b4a3f3f568c96ff3f4abc30bbfff3639b88c48a3ba0'}
W = {'tsl9_boot_resident_40000': 0x40000, 'tsl9_incoming_external_14056': 0x14056, 'tsl9_input_state_decoders_static_data_1ab48': 0x1ab48, 'tsl9_record_field_transitions_static_data_1a078': 0x1a078, 'tsl9_registered_callbacks_static_data_1a638': 0x1a638, 'tsl9_settings_default_data_1a69c': 0x1a69c, '__tsl9v4160_data_2000b18c': 0x2000b18c, 'state_byte': 0x2000bed1, 'state_b3e4_byte': 0x2000bef4, 'witness_b3ee': 0x2000befa, 'witness_b3f8': 0x2000bef8}
PAYLOAD_PINS = ('7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983', '03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4')
CALLS = {'.text.tsl9_state_leaf_entry_b082': 4, '.text.tsl9_callback_flow_block_13414': 20, '.text.tsl9_runtime_service_links_block_e0f0': 0}

def sha(b): return hashlib.sha256(b).hexdigest()
def require(ok, msg):
    if not ok: raise ValueError(msg)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--tool-dir', required=True, type=Path)
    a = p.parse_args()
    tools = a.tool_dir.resolve()
    def tool(name):
        exe = tools / (name + '.exe')
        return exe if exe.is_file() else tools / name
    ld = tool('ld.lld')
    root = HERE.parent.parent
    receipt = {'passed': False, 'linker': str(ld), 'witnesses': W, 'modes': {}}
    try:
        receipt['linker_sha256'] = sha(ld.read_bytes())
        v = subprocess.run([str(ld), '--version'], capture_output=True, text=True, check=True)
        receipt['linker_version'] = v.stdout.strip()
        require(sha(MAP.read_bytes()) == 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b', 'mapping pin')
        mapping = json.loads(MAP.read_text(encoding='utf-8'))
        require(mapping['schema'] == 'tsl9-selected-source-layout-compact-v1', 'mapping schema')
        ref = (RUN / 'reference.bin').read_bytes()
        require(len(ref) == 76800 and sha(ref) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'reference pin')
        for mode, pin in PINS.items():
            require(sha((RUN / 'aggregate' / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')).read_bytes()) == pin, mode + ' aggregate pin')
        for mode, pin in UNPLACED.items():
            require(sha((RUN / 'aggregate' / ('NOT-FLASHABLE-unplaced-' + mode + '.o')).read_bytes()) == pin, mode + ' audit object pin')
        audit = subprocess.run([sys.executable, '-B', str(PREV / 'audit.py')], capture_output=True, text=True)
        receipt['audit_returncode'] = audit.returncode
        require(audit.returncode == 0, 'aggregate audit failed: ' + audit.stderr)
        receipt['audit'] = json.loads(audit.stdout)
        ELF = runpy.run_path(str(RUN / 'tree/src/native/tx_candidate/postpass/elf32.py'))['ELF']
        def check_payload(payload):
            require(payload['schema'] == 'tsl9-v4160-opaque-payload-v1', 'payload schema')
            ranges = payload['ranges']
            require([(x['start'], x['end']) for x in ranges] == [(0x14056, 0x14c8a), (0x1a69c, 0x1a6a0)], 'payload ranges')
            raw = [bytes.fromhex(x['hex']) for x in ranges]
            require(all(len(b) == x['end']-x['start'] and sha(b) == x['sha256'] for x,b in zip(ranges,raw)), 'payload length or digest mismatch')
            require(tuple(map(sha, raw)) == PAYLOAD_PINS, 'payload independent pin')
            return ranges, raw
        payload = json.loads((root / 'src/native/tx_candidate/full-image-payload.json').read_text(encoding='utf-8'))
        ranges, raw_payload = check_payload(payload)
        import copy
        for i in range(2):
            altered = copy.deepcopy(payload)
            b = bytearray(raw_payload[i]); b[0] ^= 1
            altered['ranges'][i]['hex'] = b.hex(); altered['ranges'][i]['sha256'] = sha(b)
            try: check_payload(altered)
            except ValueError as ex: require(str(ex) == 'payload independent pin', 'payload mutation guard: ' + str(ex))
            else: raise ValueError('payload mutation accepted')
        receipt['payload_synchronized_mutations_rejected'] = {'payload_0': 'payload independent pin', 'payload_1': 'payload independent pin'}
        proof = subprocess.run([sys.executable, '-B', str(root / 'experiments/tsl9-tx-whole-inline/verify.py'), '--tool-dir', str(tools), '--reference', str(RUN / 'reference.bin')], capture_output=True, text=True)
        require(proof.returncode == 0, 'TX proof failed: ' + proof.stderr)
        receipt.update({'tx_proof': proof.stdout, 'full_source': False, 'opaque_original_inputs_required': True, 'hardware_validated': False, 'flashable_proved': False})
        with tempfile.TemporaryDirectory(prefix='a968-link-') as tmp:
            tmp = Path(tmp)
            for mode in PINS:
                obj = tmp / (mode + '-verified.o')
                data = (RUN / 'aggregate' / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')).read_bytes()
                require(sha(data) == PINS[mode], mode + ' aggregate pin')
                obj.write_bytes(data)
                elf = ELF(obj)
                calls = [(r['owner'], r['offset'], r['type'], r['addend']) for r in elf.relocations if r['symbol']['name'] in ('tsl9_events_external_b3e4', 'tsl9_state_leaf_entry_b3e4')]
                require(calls == [('.text.tsl9_events_13a48', 4, 17, 0)], 'B3E4 caller relocation inventory')
                alias = [s for s in elf.symbols if s['name'] == 'tsl9_events_external_b3e4']
                require(len(alias) == 1 and alias[0]['value'] == 0 and elf.sections[alias[0]['index']]['name'] == '.text.tsl9_state_leaf_entry_b3e4', 'B3E4 alias binding')
                selected = []
                for s in elf.sections:
                    if not (s['flags'] & 2 and s['size']) or s['type'] == 8 or s['name'] in mapping['exclude_sections']: continue
                    m = re.search(r'_([0-9a-f]+)$', s['name'])
                    if s['name'] in mapping['exceptions']: start = mapping['exceptions'][s['name']]
                    elif m: start = int(m[1], 16)
                    else: continue
                    end = start + s['size']
                    if not 0x8000 <= start < end <= 0x1ac00: continue
                    require(all(end <= lo or start >= hi for lo, hi in ((0x14056, 0x14c8a), (0x1a69c, 0x1a6a0))), 'excluded range')
                    require(re.fullmatch(r'[.A-Za-z0-9_]+', s['name']), 'section name')
                    selected.append((start, end, s['name']))
                selected.sort()
                require(len(selected) == mapping['expected_sections'] and sum(y-x for x,y,_ in selected) == mapping['expected_bytes'] == 73672 and len({n for _,_,n in selected}) == len(selected) and all(b <= c for (_,b,_),(c,_,_) in zip(selected, selected[1:])), 'layout coverage')
                layout = tmp / (mode + '.ld')
                lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
                lines += [f' .output_{i} 0x{start:x} : SUBALIGN(1) {{ KEEP(*({name})) }} :NONE' for i,(start,_,name) in enumerate(selected)]
                lines += [' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}']
                layout.write_text('\n'.join(lines) + '\n', encoding='utf-8')
                def link(tag, witnesses, source=obj):
                    dest = tmp / (mode + tag + '.elf')
                    cmd = [str(ld), '--no-undefined', '--no-relax', '--error-limit=0', '-T', str(layout), str(source), *['--defsym='+k+'='+hex(v) for k,v in witnesses.items()], '-o', str(dest)]
                    r = subprocess.run(cmd, capture_output=True, text=True)
                    return r, dest
                def missing(r): return set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', r.stderr))
                strict, _ = link('strict', {})
                require(strict.returncode != 0 and missing(strict) == set(W), 'strict undefined inventory: ' + strict.stderr)
                for witness in ('state_byte', 'state_b3e4_byte', 'witness_b3ee', 'witness_b3f8'):
                    absent, _ = link('missing-'+witness, {k:v for k,v in W.items() if k != witness})
                    require(absent.returncode != 0 and missing(absent) == {witness}, 'missing state guard: ' + absent.stderr)
                def verify(path):
                    e = ELF(path)
                    alloc = sorted((s for s in e.sections if s['flags'] & 2 and s['size']), key=lambda s:s['address'])
                    require(len(alloc) == len(selected), 'linked section count')
                    h = hashlib.sha256()
                    byname = {}
                    for s,(start,end,name) in zip(alloc,selected):
                        require((s['address'], s['address'] + s['size']) == (start,end), 'linked section placement')
                        data = e.data(s)
                        require(len(data) == end-start, 'linked section length')
                        h.update(data); byname[name] = (start,data)
                    require(h.hexdigest() == mapping['selected_linked_sha256'], 'linked digest mismatch')
                    require(byname['.text.tsl9_state_leaf_entry_a968'] == (0xa968, ref[0x2968:0x2968+14]), 'leaf bytes mismatch')
                    require(byname['.text.tsl9_state_leaf_entry_b3e4'] == (0xb3e4, ref[0x33e4:0x33e4+10]), 'B3E4 leaf bytes mismatch')
                    for addr in (0xb3ee, 0xb3f8):
                        require(byname[f'.text.tsl9_state_leaf_entry_{addr:x}'] == (addr, ref[addr-0x8000:addr-0x8000+10]), 'leaf bytes mismatch')
                    targets = {}
                    for name, off in CALLS.items():
                        start, data = byname[name]; ins = int.from_bytes(data[off:off+4], 'little')
                        require(ins & 127 == 0x6f, 'JAL opcode')
                        imm = ((ins >> 31) << 20) | (((ins >> 12) & 255) << 12) | (((ins >> 20) & 1) << 11) | (((ins >> 21) & 1023) << 1)
                        if imm & (1 << 20): imm -= 1 << 21
                        targets[name] = start + off + imm
                        require(targets[name] == 0xa968, 'JAL target')
                    start, data = byname['.text.tsl9_events_13a48']; off = 4
                    ins = int.from_bytes(data[off:off+4], 'little')
                    require(ins & 127 == 0x6f, 'B3E4 JAL opcode')
                    imm = ((ins >> 31) << 20) | (((ins >> 12) & 255) << 12) | (((ins >> 20) & 1) << 11) | (((ins >> 21) & 1023) << 1)
                    if imm & (1 << 20): imm -= 1 << 21
                    targets['.text.tsl9_events_13a48'] = start + off + imm
                    require(targets['.text.tsl9_events_13a48'] == 0xb3e4, 'B3E4 JAL target')
                    for name, off, target in [('.text.tsl9_events_139ea', 0, 0xb3ee), ('.text.tsl9_events_139fe', 4, 0xb3f8)]:
                        start, data = byname[name]; ins = int.from_bytes(data[off:off+4], 'little')
                        require(ins & 0xfff == 0xef, 'JAL ra opcode')
                        imm = ((ins >> 31) << 20) | (((ins >> 12) & 255) << 12) | (((ins >> 20) & 1) << 11) | (((ins >> 21) & 1023) << 1)
                        if imm & (1 << 20): imm -= 1 << 21
                        targets[name] = start + off + imm
                        require(targets[name] == target, 'JAL target')
                    phoff = struct.unpack_from('<I', e.raw, 28)[0]; phsize, phcount = struct.unpack_from('<HH', e.raw, 42)
                    require(all(struct.unpack_from('<I', e.raw, phoff+i*phsize)[0] != 1 for i in range(phcount)), 'PT_LOAD')
                    return h.hexdigest(), targets
                good, dest = link('good', W)
                require(good.returncode == 0, 'witness link: ' + good.stderr)
                digest, targets = verify(dest)
                for witness in ('state_byte', 'state_b3e4_byte', 'witness_b3ee', 'witness_b3f8'):
                    wrong, bad = link('wrong-'+witness, dict(W, **{witness: W[witness]+1}))
                    require(wrong.returncode == 0, 'wrong witness link unexpectedly failed: ' + wrong.stderr)
                    try: verify(bad)
                    except ValueError as ex: require(str(ex) == 'linked digest mismatch', 'wrong witness guard: ' + str(ex))
                    else: raise ValueError('wrong witness accepted')
                # Corrupt a selected non-leaf byte in a private linked copy and exercise the same guard.
                require(not selected[0][2].startswith('.text.tsl9_state_leaf_entry_'), 'tamper section must not be a leaf')
                e = ELF(dest); s = next(s for s in e.sections if s['name'] == '.output_0')
                raw = bytearray(e.raw); raw[s['offset']] ^= 1
                corrupt = tmp / (mode + '-corrupt.elf'); corrupt.write_bytes(raw)
                try: verify(corrupt)
                except ValueError as ex: require(str(ex) == 'linked digest mismatch', 'tamper guard: ' + str(ex))
                else: raise ValueError('tamper accepted')
                # Materialize only verified linked ELF bytes and the two opaque ranges.
                image = bytearray(76800); coverage = bytearray(76800)
                def insert(start, data, image=image, coverage=coverage):
                    off = start - 0x8000
                    require(0 <= off and off + len(data) <= len(image), 'image bounds')
                    for i, byte in enumerate(data, off):
                        require(coverage[i] == 0, 'initial overlap')
                        image[i] = byte; coverage[i] += 1
                def initial_check(c): require(all(x == 1 for x in c), 'initial coverage')
                def rejected_reason(fn, reason):
                    try: fn()
                    except ValueError as ex: require(str(ex) == reason, 'wrong negative guard: ' + str(ex))
                    else: raise ValueError(reason + ' mutation accepted')
                e = ELF(dest)
                for s in sorted((s for s in e.sections if s['flags'] & 2 and s['size']), key=lambda s:s['address']):
                    insert(s['address'], e.data(s))
                for item, data in zip(ranges, raw_payload): insert(item['start'], data)
                initial_check(coverage)
                gap = coverage.copy(); gap[0] = 0
                rejected_reason(lambda: initial_check(gap), 'initial coverage')
                rejected_reason(lambda: insert(0x8000, b'X', image.copy(), coverage.copy()), 'initial overlap')
                rejected_reason(lambda: insert(0x8000 + len(image), b'X', image.copy(), coverage.copy()), 'image bounds')
                txld = tmp / 'tx.ld'; txld.write_text('OUTPUT_ARCH(riscv)\nSECTIONS { .text 0x8a56 : { *(.text.tx) } }\n')
                objtx, elftx, bintx = (tmp / (mode + '-tx' + ext) for ext in ('.o', '.elf', '.bin'))
                def run(*cmd):
                    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
                    require(r.returncode == 0, 'TX command failed: ' + r.stderr)
                    return r.stdout
                run(tool('clang'), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-ffreestanding', '-x', 'c' if mode == 'c' else 'c++', '-std=' + ('c11' if mode == 'c' else 'c++17'), '-c', root / 'experiments/tsl9-tx-whole-inline/tx.c', '-o', objtx)
                require('There are no relocations in this file.' in run(tool('llvm-readelf'), '-r', objtx), 'unexpected TX relocation')
                run(ld, '--no-relax', '-T', txld, objtx, '-o', elftx)
                run(tool('llvm-objcopy'), '-O', 'binary', '--only-section=.text', elftx, bintx)
                tx = bintx.read_bytes(); start, end = 0x8a56-0x8000, 0x8b6e-0x8000
                require(len(tx) == end-start, 'TX section length')
                old_tx = bytes(image[start:end])
                initial_image, initial_coverage = image.copy(), coverage.copy()
                def overwrite_tx(candidate, counts, offset, data):
                    for i, byte in enumerate(data, offset):
                        require(counts[i] == 1, 'TX overwrite coverage'); candidate[i] = byte; counts[i] += 1
                overwrite_tx(image, coverage, start, tx)
                def final_check(c): require(all(x == (2 if start <= i < end else 1) for i,x in enumerate(c)), 'final coverage')
                final_check(coverage)
                for offset, data in ((start + 1, tx), (start, tx[:-1])):
                    candidate, counts = initial_image.copy(), initial_coverage.copy()
                    overwrite_tx(candidate, counts, offset, data)
                    rejected_reason(lambda: final_check(counts), 'final coverage')
                def check_image(candidate):
                    require(len(candidate) == 76800 and candidate == ref, 'full image mismatch')
                check_image(image)
                # Rebuild from mutated source bytes, rather than editing a finished image.
                def source_variant(kind):
                    candidate = bytearray(76800); counts = bytearray(76800)
                    sections = sorted((s for s in e.sections if s['flags'] & 2 and s['size']), key=lambda s:s['address'])
                    for index, section in enumerate(sections):
                        data = bytearray(e.data(section))
                        if kind == 'linked_section' and index == 0: data[0] ^= 1
                        insert(section['address'], data, candidate, counts)
                    for index, (item, original) in enumerate(zip(ranges, raw_payload)):
                        data = bytearray(original)
                        if kind == 'payload_' + str(index): data[0] ^= 1
                        insert(item['start'], data, candidate, counts)
                    initial_check(counts)
                    data = bytearray(tx)
                    if kind == 'tx_extracted': data[0] ^= 1
                    for i, byte in enumerate(data, start):
                        require(counts[i] == 1, 'TX overwrite coverage')
                        candidate[i] = byte; counts[i] += 1
                    final_check(counts)
                    check_image(candidate)
                source_negatives = ['linked_section', 'payload_0', 'payload_1', 'tx_extracted']
                for kind in source_negatives:
                    rejected_reason(lambda: source_variant(kind), 'full image mismatch')
                branch = runpy.run_path(str(root / 'scripts/verify-tx-branch-images.py'))
                old_branch = old_tx[0x8b10-0x8a56:0x8b14-0x8a56]
                branch['check_branches'](image[0xb10:0xb14], old_branch)
                bad_branch = bytearray(old_branch); bad_branch[0] ^= 1
                rejected_reason(lambda: branch['check_branches'](image[0xb10:0xb14], bad_branch), 'not BLTU/BGEU')
                rejected = {}
                for label, offset in [('non_tx_selected', 0), ('tx', start), ('payload', 0x14056-0x8000)]:
                    altered = bytearray(image); altered[offset] ^= 1
                    try: check_image(altered)
                    except ValueError as ex:
                        require(str(ex) == 'full image mismatch', 'wrong image guard'); rejected[label] = str(ex)
                    else: raise ValueError(label + ' corruption accepted')
                receipt['modes'][mode] = {'image_sha256': sha(image), 'image_bytes': len(image), 'initial_coverage': 'exactly once', 'tx_overwrite_bytes': len(tx), 'image_mutations_rejected': rejected, 'source_byte_variants_rejected': {kind: 'full image mismatch' for kind in source_negatives}, 'coverage_negatives_rejected': ['initial coverage', 'initial overlap', 'image bounds', 'final coverage'], 'old_branch_mutation_rejected': 'not BLTU/BGEU', 'sections': len(selected), 'bytes': 73672, 'linked_sha256': digest, 'strict_undefined': sorted(missing(strict)), 'each_missing_witness_rejected': {w: 'undefined symbol: ' + w for w in ('state_byte', 'state_b3e4_byte', 'witness_b3ee', 'witness_b3f8')}, 'each_wrong_witness_rejected': {w: 'linked digest mismatch' for w in ('state_byte', 'state_b3e4_byte', 'witness_b3ee', 'witness_b3f8')}, 'other_section_tamper_rejected': True, 'jal_targets': targets}
        receipt['passed'] = True
    except Exception as ex:
        receipt['error'] = str(ex)
    print(json.dumps(receipt, indent=2))
    return 0 if receipt['passed'] else 1

if __name__ == '__main__': sys.exit(main())
