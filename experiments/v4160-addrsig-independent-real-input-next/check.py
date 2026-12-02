#!/usr/bin/env python3
"""Independent inspection of the ledger's live input objects, not a gate."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import runpy
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
CONTROLS = ROOT / 'experiments/v4160-addrsig-real-elf-controls-next/test_controls.py'
LEDGER = ROOT / 'experiments/v4160-addrsig-input-ledger-next/ledger.py'


def require(condition):
    if not condition:
        raise ValueError('independent check failed')


AGGREGATE_LIMIT = 64 * 1024 * 1024


def read_capped(path, limit):
    with path.open('rb') as source:
        raw = source.read(limit)
    require(len(raw) < limit)
    return raw


def inspect_inputs(raw, controls):
    # Reuse the independent control reader's bounded structural validation.
    # Its linked-input interface accepts one single-byte entry only, so provide
    # a temporary in-memory view with ordinal zero; never alter the object.
    require(len(raw) >= 52 and len(raw) < controls['LIMIT'])
    shoff = struct.unpack_from('<I', raw, 32)[0]
    size, count, names = struct.unpack_from('<HHH', raw, 46)
    require(size == 40 and 0 < count <= 256 and names < count and
            shoff <= len(raw) and count * 40 <= len(raw) - shoff)
    sections = [struct.unpack_from('<10I', raw, shoff + i * 40) for i in range(count)]

    def data(s):
        off, length = s[4:6]
        require(off <= len(raw) and length <= len(raw) - off)
        return raw[off:off + length]

    def text(table, index):
        require(index < len(table))
        end = table.find(b'\0', index)
        require(end >= 0)
        return table[index:end].decode('ascii')

    strings = data(sections[names])
    matches = [i for i, s in enumerate(sections) if text(strings, s[0]) == '.llvm_addrsig']
    require(len(matches) == 1)
    idx = matches[0]
    section = sections[idx]
    require(section[6] != 0 and section[5] > 0)
    start, length = section[4:6]
    require(start <= len(raw) and length <= len(raw) - start)
    end = start + length
    # The synthetic edit must not conceal corrupted ELF metadata or another
    # file-backed section from the control reader.
    protected = [(0, 52), (shoff, shoff + count * 40)]
    for i, other in enumerate(sections):
        if i != idx and other[1] not in (0, 8) and other[5]:
            off, size = other[4:6]
            require(off <= len(raw) and size <= len(raw) - off)
            protected.append((off, off + size))
    require(all(end <= lo or start >= hi for lo, hi in protected))
    modified = bytearray(raw)
    modified[section[4]] = 0
    struct.pack_into('<I', modified, shoff + idx * 40 + 20, 1)
    view = controls['inspect'](modified)
    require(view['index'] == idx and view['link'] == section[6])
    symbols = sections[section[6]]
    symdata, strdata = data(symbols), data(sections[symbols[6]])
    stream = data(section)
    entries = []
    offset = 0
    while offset < len(stream):
        start, value, shift = offset, 0, 0
        while True:
            require(offset < len(stream) and shift <= 28)
            byte = stream[offset]
            offset += 1
            require(shift != 28 or (byte & 0x7f) <= 15)
            value |= (byte & 0x7f) << shift
            if not byte & 0x80:
                require(offset - start == 1 or byte != 0)
                break
            shift += 7
        require(value * 16 + 16 <= len(symdata))
        name, val, length, info, other, owner = struct.unpack_from('<IIIBBH', symdata, value * 16)
        require(owner != 0xffff)
        if owner == 0:
            owner_name = '<UND>'
        elif owner >= 0xff00:
            owner_name = '<SPECIAL:%04x>' % owner
        else:
            require(owner < count)
            owner_name = text(strings, sections[owner][0])
        entries.append({'ordinal': len(entries), 'offset': start, 'encoding': stream[start:offset].hex(),
                        'symbol_index': value, 'section_index': owner,
                        'identity': [text(strdata, name), owner_name, val, length, info, other]})
    return idx, section, stream, entries


def compare_input(item, raw, controls):
    idx, header, stream, entries = inspect_inputs(raw, controls)
    require(item['object_sha256'] == hashlib.sha256(raw).hexdigest())
    require(item['status'] == 'linked' and item['header']['index'] == idx and
            item['header']['link'] == header[6] and item['raw_hex'] == stream.hex() and
            item['entries'] == entries)
    return entries


def compare_unlinked(item, raw, controls):
    require(52 <= len(raw) < 64 * 1024 * 1024 and raw[:7] == b'\x7fELF\x01\x01\x01')
    require(struct.unpack_from('<HH', raw, 16) == (1, 243))
    shoff = struct.unpack_from('<I', raw, 32)[0]
    size, count, names = struct.unpack_from('<HHH', raw, 46)
    require(size == 40 and count > 0 and names < count and shoff <= len(raw) and
            count * 40 <= len(raw) - shoff)
    sections = [struct.unpack_from('<10I', raw, shoff + i * 40) for i in range(count)]
    def data(section):
        off, length = section[4:6]
        require(off <= len(raw) and length <= len(raw) - off)
        return raw[off:off + length]
    strings = data(sections[names])
    def name(index):
        require(index < len(strings))
        end = strings.find(b'\0', index)
        require(end >= 0)
        return strings[index:end]
    matches = [(i, s) for i, s in enumerate(sections) if name(s[0]) == b'.llvm_addrsig']
    require(len(matches) == 1)
    idx, section = matches[0]
    require(section[1] == 0x6fff4c03 and section[6] == 0 and
            item['header']['index'] == idx and item['header']['type'] == section[1] and
            item['header']['link'] == section[6] and
            item['raw_hex'] == data(section).hex() and item['status'] == 'unlinked' and
            item['identity'] == 'UNRESOLVED')


def main():
    controls = runpy.run_path(str(CONTROLS))
    spec = importlib.util.spec_from_file_location('independent_ledger', LEDGER)
    ledger = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ledger)
    original = ledger.ledger
    captured = []
    aggregates = {}
    original_load = ledger.load_probe

    def load_probe():
        probe = original_load()
        experiment = probe.experiment
        def wrapped(baseline, placed_observer):
            def inspect_live(mode, alias_base, alias_candidate, directory, elf_class, ld, compact):
                views = {}
                for stage, first, alias in (('baseline', directory / 'baseline.o', alias_base),
                                             ('candidate', directory / 'candidate.o', alias_candidate)):
                    views[stage] = (read_capped(first, AGGREGATE_LIMIT),
                                    read_capped(alias, AGGREGATE_LIMIT))
                value = placed_observer(mode, alias_base, alias_candidate, directory, elf_class, ld, compact)
                aggregates[mode] = views
                return value
            return experiment(baseline, placed_observer=inspect_live)
        probe.experiment = wrapped
        return probe
    ledger.load_probe = load_probe

    def observe(elf, label, probe):
        item = original(elf, label, probe)
        if label in ('owner', 'split', 'leaf'):
            raw = elf.raw
            captured.append((label, compare_input(item, raw, controls)))
        return item

    ledger.ledger = observe
    result = ledger.run()
    require(result.get('status') == 'OBSERVED_NOT_A_GATE')
    require([label for label, _ in captured] == ['owner', 'split', 'leaf'] * 2)
    target = 'tsl9_feature_state_records_provider_105c4'
    first = ['tsl9_feature_state_records_provider_1056e', '.text.tsl9_feature_state_records_provider_1056e', 0, 16, 18, 0]
    last = ['tsl9_feature_state_records_block_10c34', '.text.tsl9_feature_state_records_block_10c34', 0, 2, 18, 0]
    for group in (captured[:3], captured[3:]):
        owner, split, leaf = ([e['identity'] for e in pair[1]] for pair in group)
        require(len(owner) == 112 and len(split) == 111 and len(leaf) == 1)
        require(owner[0] == split[0] == first and owner[-1] == split[-1] == last)
        require(owner[13] == [target, '.text.' + target, 0, 12, 18, 0])
        require(leaf[0] == [target, '.leaf', 0, 12, 18, 0])
        require(owner[:13] + owner[14:] == split)
        digests = [hashlib.sha256(json.dumps(x, ensure_ascii=True, separators=(',', ':')).encode('ascii')).hexdigest() for x in (owner, split, leaf)]
        require(digests == ['49cb6bd6d2da7c8d5226a927a85ceb094844fc63fd2f2f5c032fc3fd1b58554f',
                            '8c0e14f2c44d755d3f8b227a6a624afb4eca9e96c12240f6841418e28a8d1caa',
                            'e56985edcb36dc9e7b2f5857e5b055471d569a7e0cc8d10e7c79df5630f4a70f'])
    for mode in ('c', 'cpp'):
        for stage in ('baseline', 'candidate'):
            for kind in ('aggregate', 'alias'):
                aggregate = result['cases'][mode][stage][kind]
                raw = aggregates[mode][stage][('aggregate', 'alias').index(kind)]
                compare_unlinked(aggregate, raw, controls)
    return len(captured)


if __name__ == '__main__':
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            count = main()
        print('INDEPENDENT_REAL_INPUT PASS objects=%d profiles=2 aggregate_identity=UNRESOLVED' % count)
    except BaseException:
        print('INDEPENDENT_REAL_INPUT INCOMPLETE_FAIL_CLOSED')
        sys.exit(1)
