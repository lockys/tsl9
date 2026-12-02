"""Static ELF/raw materialization and finite table-use checks; no CPU stepper."""
from pathlib import Path
import hashlib
import json
import struct

FW_SHA = "0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"


def need(cond, msg):
    if not cond:
        raise ValueError(msg)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sx(v, n):
    return v - (1 << n) if v & (1 << (n - 1)) else v


def elf(path):
    b = Path(path).read_bytes()
    need(b[:7] == b'\x7fELF\x01\x01\x01', 'ELF32 little-endian required')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', b)
    need(h[1] == 1 and h[2] == 243, 'RV32 ET_REL required')
    ss = []
    for i in range(h[12]):
        v = struct.unpack_from('<10I', b, h[6] + i * h[11])
        ss.append(dict(zip(('nameoff', 'type', 'flags', 'addr', 'offset', 'size',
                            'link', 'info', 'align', 'entsize'), v)))
    ns = ss[h[13]]
    st = b[ns['offset']:ns['offset'] + ns['size']]

    def cs(t, off):
        return t[off:t.index(0, off)].decode()

    for s in ss:
        s['name'] = cs(st, s['nameoff'])
        s['data'] = b[s['offset']:s['offset']+s['size']] if s['type'] != 8 else b''
    sy = []
    for s in ss:
        if s['type'] != 2:
            continue
        t = ss[s['link']]['data']
        for off in range(0, s['size'], s['entsize']):
            n, v, z, i, o, x = struct.unpack_from('<IIIBBH', s['data'], off)
            sy.append(dict(name=cs(t, n), value=v, size=z, info=i, other=o, shndx=x))
    rr = []
    for s in ss:
        if s['type'] != 4:
            continue
        for off in range(0, s['size'], s['entsize']):
            p, i, a = struct.unpack_from('<IIi', s['data'], off)
            rr.append(dict(section=ss[s['info']]['name'], offset=p, type=i & 255,
                           symbol_index=i >> 8, target=sy[i >> 8]['name'], addend=a))
    return dict(sha256=sha(b), sections=ss, symbols=sy, relocations=rr)


def checked_table_target(image, base, index, limit, interior_addresses=()):
    need(type(index) is int and 0 <= index <= limit,
         'index outside unsigned guard fallthrough domain')
    word = struct.unpack_from('<I', image, base + 4 * index - 0x8000)[0]
    address = (base + word) & 0xFFFFFFFF
    need(address & 1 == 0, 'original target must already be instruction-aligned')
    need(0x8000 <= address < 0x8000 + len(image), 'target outside supplied image')
    need(address not in interior_addresses, 'target lies inside a verified instruction')
    return word, address


def tables(image, interior_addresses=()):
    def u16(pc):
        return struct.unpack_from('<H', image, pc - 0x8000)[0]

    def u32(pc):
        return struct.unpack_from('<I', image, pc - 0x8000)[0]

    proofs = []
    for table, li, branch, hi, idx, shift, add, load, addbase, jr in (
        (0x1A680, 0x12B40, 0x12B42, 0x12B46, 8, 0x12B4E, 0x12B50, 0x12B52, 0x12B54, 0x12B56),
        (0x1A6B8, 0x14D3A, 0x14D3C, 0x14D40, 10, 0x14D48, 0x14D4A, 0x14D4C, 0x14D4E, 0x14D50),
    ):
        h = u16(li)
        need(h & 3 == 1 and h >> 13 == 2 and h >> 7 & 31 == 15, 'guard constant must be C.LI a5')
        limit = sx((h >> 12 & 1) << 5 | (h >> 2 & 31), 6)
        b = u32(branch)
        need(b & 127 == 0x63 and b >> 12 & 7 == 6 and b >> 15 & 31 == 15 and b >> 20 & 31 == idx,
             'guard must be unsigned BLTU limit,index (fallthrough bounds index)')
        displacement = ((b >> 31) << 12 | (b >> 7 & 1) << 11 |
                        (b >> 25 & 63) << 5 | (b >> 8 & 15) << 1)
        guard_target = branch + sx(displacement, 13)
        a, lo = u32(hi), u32(hi + 4)
        need(a & 127 == 0x17 and a >> 7 & 31 == 14, 'table AUIPC destination must be a4')
        need(lo & 0x707F == 0x13 and lo >> 7 & 31 == 14 and lo >> 15 & 31 == 14,
             'table ADDI must retain a4')
        value = (hi + (a & 0xFFFFF000) + sx(lo >> 20, 12)) & 0xFFFFFFFF
        need(value == table, 'wrong materialized table base')
        h = u16(shift)
        need(h & 3 == 2 and h >> 13 == 0 and h >> 7 & 31 == idx and
             ((h >> 12 & 1) << 5 | (h >> 2 & 31)) == 2, 'index scale must be exactly4')
        h = u16(add)
        need(h & 0xF003 == 0x9002 and h >> 7 & 31 == idx and h >> 2 & 31 == 14,
             'indexed pointer must add table base a4')
        h = u16(load)
        delta = ((h >> 10 & 7) << 3) | ((h >> 6 & 1) << 2) | ((h >> 5 & 1) << 6)
        need(h & 3 == 0 and h >> 13 == 2 and 8 + (h >> 7 & 7) == idx and
             8 + (h >> 2 & 7) == 15 and delta == 0, 'must LW a5,0(indexed pointer)')
        need(u16(addbase) == 0x97BA, 'target must add a4 to loaded a5')
        need(u16(jr) == 0x8782, 'must JR a5 with no link')
        need(0 <= limit <= 31, 'bounded guard domain required')
        rows = []
        for i in range(limit + 1):
            word, target = checked_table_target(image, table, i, limit, interior_addresses)
            width = 4 if u16(target) & 3 == 3 else 2
            need(target + width <= 0x8000 + len(image), 'target instruction truncated')
            rows.append(dict(index=i, load_address=table + 4 * i, raw_u32=word,
                             signed_printing=sx(word, 32), target=target,
                             first_instruction_width=width,
                             first_instruction_bytes=image[target-0x8000:target-0x8000+width].hex()))
        need(limit == 6 and len(rows) == 7, 'certificate concerns the observed seven-entry read view')
        proofs.append(dict(table=table, guard_PC=branch, guard_limit=limit,
                           guard_taken_target=guard_target, index_register=idx,
                           materialization_PC=hi, read_PC=load, indirect_JR_PC=jr,
                           minimum_observed_read_bytes=4 * len(rows), entries=rows,
                           raw_hex=image[table-0x8000:table-0x8000+28].hex(),
                           sha256=sha(image[table-0x8000:table-0x8000+28]),
                           target_formula='(base + u32[base+4*index]) mod2^32; JR clears bit0',
                           relocation_obligation='Each stored displacement is target-minus-table-base; no arbitrary-move/no-relocation claim.'))
    return proofs


def audit(firmware, receipt_dir, spec):
    image = Path(firmware).read_bytes()
    need(sha(image) == FW_SHA, 'wrong original BIN')
    root = Path(receipt_dir)
    receipt = json.loads((root / 'verification.json').read_text())
    specification = json.loads(Path(spec).read_text())
    obj = elf(root / 'c/native-extension.o')
    cpp = elf(root / 'cpp/native-extension.o')
    need(obj['sha256'] == cpp['sha256'] == receipt['modes']['c']['integrated_sha256'], 'actual C/C++ object identity failed')
    targets = {k: v for k, v in specification['expected_undefined_symbols'].items()
               if k.startswith('__tsl9v4160_address_')}
    und = {s['name']: s for s in obj['symbols'] if s['shndx'] == 0 and s['name']}
    need(len(targets) == 24 and set(targets) <= set(und), 'actual24 materialized UND set mismatch')
    need(set(und) == set(specification['expected_undefined_symbols']), 'actual UND set mismatch')
    allocations = receipt['allocations']
    sections = {s['name']: s for s in obj['sections']}
    actual_allocated = {s['name'] for s in obj['sections'] if s['flags'] & 2 and s['size']}
    need(actual_allocated == set(allocations), 'actual allocated section set differs from receipt')
    for name, a in allocations.items():
        s = sections[name]
        need(s['size'] == a['bytes'] and s['flags'] == a['flags'],
             'actual section extent/flags differ from original-VA allocation contract')
        need(s['type'] == (8 if a['kind'] == 'RAM' else 1), 'allocation storage type mismatch')
    need(len(obj['relocations']) == 1191 and len(allocations) == 183,
         'fixed eb46b artifact footprint differs')
    for name in targets:
        need(und[name]['info'] & 15 == 0 and und[name]['size'] == 0 and und[name]['value'] == 0,
             'materialized UND metadata must remain zero-sized NOTYPE')
    references = []
    interiors = set()
    boundaries = set()
    for name, a in allocations.items():
        if a['kind'] != 'code':
            continue
        pc, end = a['originalVA'], a['originalVA'] + a['bytes']
        while pc < end:
            boundaries.add(pc)
            n = 4 if int.from_bytes(image[pc-0x8000:pc-0x8000+2], 'little') & 3 == 3 else 2
            interiors.update(range(pc + 1, pc + n))
            pc += n
        need(pc == end, 'captured section raw partition failed')
    for r in obj['relocations']:
        if r['target'] not in targets:
            continue
        need(r['type'] == 23 and r['addend'] == 0, 'baseline materialized-only symbol has another relocation role')
        a = allocations[r['section']]
        pc = a['originalVA'] + r['offset']
        hi, lo = struct.unpack_from('<II', image, pc - 0x8000)
        rd = hi >> 7 & 31
        need(hi & 127 == 0x17 and lo & 0x707F == 0x13 and
             lo >> 7 & 31 == rd == lo >> 15 & 31, 'raw AUIPC/ADDI shape failed')
        value = (pc + (hi & 0xFFFFF000) + sx(lo >> 20, 12)) & 0xFFFFFFFF
        need(value == targets[r['target']], 'raw numeric target does not match spec')
        need(sections[r['section']]['data'][r['offset']:r['offset']+8] == image[pc-0x8000:pc-0x8000+8], 'actual ELF materialization bytes differ')
        references.append(dict(symbol=r['target'], address=value, PC=pc,
                               register=rd, bytes=image[pc-0x8000:pc-0x8000+8].hex(),
                               section=r['section'], relocation_type=23))
    need(len(references) == 26 and {r['symbol'] for r in references} == set(targets), 'materialization reference count/set failed')
    table_proofs = tables(image, interiors)
    # Original computed targets also certify their first actual instruction width.
    # Use those fixed verified interiors to reject a mutated jump into its middle.
    for p in table_proofs:
        for row in p['entries']:
            interiors.update(range(row['target'] + 1, row['target'] + row['first_instruction_width']))
    table_proofs = tables(image, interiors)
    rejected = []
    cases = [('guard_signed_instead_of_unsigned', 0x12B42, 0x2000, 4),
             ('table_target_inside_first_32bit_instruction', 0x1A680, 0x2, 4),
             ('guard_constant6_to7', 0x14D3A, 0x4, 2)]
    for name, pc, bits, size in cases:
        b = bytearray(image)
        v = int.from_bytes(b[pc-0x8000:pc-0x8000+size], 'little') ^ bits
        b[pc-0x8000:pc-0x8000+size] = v.to_bytes(size, 'little')
        try:
            tables(b, interiors)  # no source-SHA rejection here
        except ValueError as e:
            rejected.append(dict(name=name, reason=str(e)))
        else:
            raise ValueError('raw mutation was accepted')
    bad_indexes = []
    for p in table_proofs:
        for i in (-1, 7, 0xFFFFFFFF):
            try:
                checked_table_target(image, p['table'], i, p['guard_limit'], interiors)
            except ValueError as e:
                bad_indexes.append(dict(table=p['table'], index=i, reason=str(e)))
            else:
                raise ValueError('out-of-domain index accepted')
    return dict(source_sha256=FW_SHA, receipt_sha256=sha((root/'verification.json').read_bytes()),
                spec_sha256=sha(Path(spec).read_bytes()), actual_object_sha256=obj['sha256'],
                actual_UND_count=len(und), materialized_UND_count=len(targets),
                actual_allocation_membership_checked=True,
                materialization_references=references, table_proofs=table_proofs,
                raw_mutation_rejections=rejected, outside_index_rejections=bad_indexes,
                target_execution=False, CPU_stepper_or_emulation=False)


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('firmware', type=Path)
    p.add_argument('receipt_dir', type=Path)
    p.add_argument('spec', type=Path)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    result = audit(a.firmware, a.receipt_dir, a.spec)
    if a.output:
        a.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(passed=True, materialized_UND=24, references=26,
                          bounded_RO_views=[x['minimum_observed_read_bytes'] for x in result['table_proofs']],
                          raw_mutations_rejected=len(result['raw_mutation_rejections']))))
