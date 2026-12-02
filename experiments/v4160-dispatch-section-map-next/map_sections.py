#!/usr/bin/env python3
"""Fresh, offline section-backed relocation observations; not a linker."""
import collections
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
KINDS = {16: (4, -4096, 4094), 17: (4, -1048576, 1048574),
         44: (2, -256, 254), 45: (2, -2048, 2046)}
LO, HI = 0x8a56, 0x8b6e


def require(ok, message):
    if not ok:
        raise ValueError(message)


def project(row, fragment, witnesses):
    result = {'S': None, 'A': row['addend'], 'P': None, 'target': None,
              'displacement': None, 'tx_membership': 'unknown', 'reason': None}
    def fail(reason):
        result['reason'] = reason
        return result
    typ, off, add, sym = row['type'], row['offset'], row['addend'], row['symbol']
    if typ not in KINDS:
        return fail('unsupported type')
    width, low, high = KINDS[typ]
    if row['source_section_index'] != fragment['section_index'] or off + width > fragment['size']:
        return fail('relocation outside original owner section')
    p = fragment['start'] + off
    result['P'] = p
    if p > 0xffffffff or p % 2 or not -(1 << 31) <= add < (1 << 31):
        return fail('invalid P or addend')
    index = sym['st_shndx']
    if sym['info'] >> 4 == 0:
        if index is None or index != fragment['section_index'] or sym['section_name'] != fragment['section']:
            return fail('local symbol section not original owner')
        if sym['value'] >= fragment['size']:
            return fail('local symbol outside section')
        s = fragment['start'] + sym['value']
        result['basis'] = 'actual same-owner section and bounded local offset'
    elif sym['info'] == 16 and sym['raw_st_shndx'] == 0 and sym['value'] == 0 and sym['name'] in witnesses:
        s = witnesses[sym['name']]
        result['basis'] = 'independent-link numeric witness, not provider binding'
    else:
        return fail('unknown symbol section or binding')
    if not 0 <= s <= 0xffffffff:
        return fail('invalid S')
    result['S'] = s
    target = s + add
    if not 0 <= target <= 0xffffffff:
        return fail('target overflow')
    disp = target - p
    if target % 2 or disp % 2 or not low <= disp <= high:
        return fail('unaligned or out-of-range target')
    result.update(target=target, displacement=disp,
                  tx_membership='inside' if LO <= target < HI else 'outside',
                  reason='conditional original-coordinate projection, not provider binding')
    return result


def observe_object(fragment, ELF, witnesses):
    path = fragment['obj']
    elf = ELF(path)
    raw = path.read_bytes()
    require(raw == elf.raw and elf.kind == 1, 'not a stable ET_REL file')
    sections = elf.sections
    owners = [s for s in sections if s['name'] == fragment['section']]
    require(len(owners) == 1, 'ambiguous owner section')
    owner = owners[0]
    require(owner['size'] == fragment['size'] and owner['flags'] & 6 == 6, 'owner section mismatch')
    meta = {'start': fragment['start'], 'size': fragment['size'], 'section': owner['name'],
            'section_index': owner['index'], 'sha256': hashlib.sha256(raw).hexdigest()}
    require(0 <= meta['start'] <= 0xffffffff and 0 < meta['size'] and meta['start'] + meta['size'] <= 0x100000000, 'original bounds')
    rows = []
    for relsec in sections:
        if relsec['type'] not in (4, 9):
            continue
        require(relsec['type'] == 4 and relsec['entry_size'] == 12 and relsec['size'] % 12 == 0, 'unsupported reloc section')
        require(relsec['info'] < len(sections) and relsec['link'] in elf.symbol_tables, 'invalid relocation links')
        source = sections[relsec['info']]
        symtab = sections[relsec['link']]
        syms = elf.symbol_tables[relsec['link']]
        for pos in range(relsec['offset'], relsec['offset'] + relsec['size'], 12):
            off, info, add = struct.unpack_from('<IIi', raw, pos)
            n, typ = info >> 8, info & 255
            require(n < len(syms) and off < source['size'], 'relocation offset or symbol index out of section')
            sym = syms[n]
            # Check the raw symbol entry, not a guessed section number.
            _, value, size, sinfo, other, shndx = struct.unpack_from('<IIIBBH', raw, symtab['offset'] + n * 16)
            require((value, size, sinfo, other, shndx) == (sym['value'], sym['size'], sym['info'], sym['other'], sym['index']), 'raw symbol mismatch')
            actual = shndx if 0 < shndx < min(len(sections), 0xff00) else None
            section_name = sections[actual]['name'] if actual not in (None, 0) else None
            record = {'relocation_section': relsec['name'], 'relocation_section_index': relsec['index'],
                      'source_section': source['name'], 'source_section_index': source['index'],
                      'offset': off, 'type': typ, 'addend': add, 'symbol_index': n,
                      'symbol': {'name': sym['name'], 'info': sinfo, 'value': value, 'size': size,
                                 'other': other, 'raw_st_shndx': shndx, 'st_shndx': actual, 'section_name': section_name}}
            record['projection'] = project(record, meta, witnesses)
            rows.append(record)
    require(len(rows) == len(elf.relocations), 'relocation count mismatch')
    for a, b in zip(rows, elf.relocations):
        require((a['source_section'], a['offset'], a['type'], a['addend'], a['symbol']['name']) ==
                (b['owner'], b['offset'], b['type'], b['addend'], b['symbol']['name']), 'raw relocation mismatch')
    return {**meta, 'relocations': rows}


def run():
    sys.path.insert(0, str(ROOT / 'experiments/v4160-105c4-real-object-contract-next'))
    import dispatcher_full_direct as direct
    profiles = {}
    def observer(mode, fragments, internal, external, directory, ELF):
        witnesses = {**internal, **external}
        data = [observe_object(f, ELF, witnesses) for f in fragments]
        require(len(data) == 85, 'fragment count')
        counts = collections.Counter(r['projection']['tx_membership'] for f in data for r in f['relocations'])
        profiles[mode] = {'counts': dict(counts), 'fragments': data}
        return {'observed_fragments': len(data), 'counts': dict(counts)}
    controls = direct.experiment(observer)
    require(set(profiles) == {'c', 'cpp'}, 'missing profiles')
    return {'status': 'CONDITIONAL_PROJECTION_NOT_PROVIDER_BINDING', 'passed': False,
            'tx_window': [LO, HI], 'profiles': profiles, 'controls': controls,
            'limitations': ['No provider binding, integration, runtime or ABI proof.',
                            'Original coordinates depend on the existing direct experiment and independent links; toolchain dependency closure is not pinned.',
                            'Relocation arithmetic does not decode instruction bytes or establish complete control flow.']}


def main():
    try:
        result = run()
        # Never accept a caller-provided path or persist input JSON.
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', prefix='v4160-dispatch-section-map-', suffix='.json', delete=False) as f:
            json.dump(result, f, indent=2)
            f.write('\n')
            name = f.name
        print(json.dumps({'report': name, 'counts': {k: v['counts'] for k, v in result['profiles'].items()}}))
        return 0
    except Exception as exc:
        print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'error': str(exc)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
