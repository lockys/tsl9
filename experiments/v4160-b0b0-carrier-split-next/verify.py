#!/usr/bin/env python3
"""Bounded offline owner-split + real carrier experiment; never execute target."""
import contextlib, hashlib, io, json, os, re, struct, sys, tempfile, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
NAME = 'tsl9_record_dispatch_provider_b0b0'


def need(ok, why):
    if not ok:
        raise ValueError(why)


def load(path, sha, name):
    b = path.read_bytes()
    need(hashlib.sha256(b).hexdigest() == sha, name + ' identity')
    m = types.ModuleType(name); m.__file__ = str(path)
    exec(compile(b, str(path), 'exec'), m.__dict__)
    return m


def meta(e):
    groups = [(s['name'], e.data(s).hex(), s['link'], s['info']) for s in e.sections if s['type'] == 17]
    adds = [(s['name'], e.data(s).hex(), s['link']) for s in e.sections if s['name'] == '.llvm_addrsig']
    return {'groups': groups, 'addrsig': adds}


def no_groups(e):
    need(not [x for x in e.sections if x['type'] == 17], 'group section present')


def decode_addrsig(e):
    sections = [x for x in e.sections if x['name'] == '.llvm_addrsig']
    need(len(sections) == 1 and sections[0]['type'] == 0x6fff4c03, 'addrsig section')
    sec = sections[0]
    need(sec['link'] in e.symbol_tables, 'addrsig symbol-table linkage')
    raw = e.data(sec); indices = []; value = shift = 0
    for b in raw:
        need(shift <= 28, 'addrsig ULEB overflow')
        value |= (b & 127) << shift
        if b & 128:
            shift += 7
        else:
            need(value < len(e.symbol_tables[sec['link']]), 'addrsig index')
            indices.append(value); value = shift = 0
    need(shift == 0, 'truncated addrsig ULEB')
    return [e.symbol_tables[sec['link']][i]['name'] for i in indices]


def check_data_addrsig(e):
    names = decode_addrsig(e)
    need(names == ['tsl9_runtime_reset_initializer', 'tsl9_runtime_reset_ram', 'tsl9_runtime_reset_stack'], 'data addrsig targets')
    return names


def check_output_addrsig(e):
    sections = [x for x in e.sections if x['name'] == '.llvm_addrsig']
    need(len(sections) == 1 and sections[0]['type'] == 0x6fff4c03 and sections[0]['link'] == 0 and bool(e.data(sections[0])), 'output addrsig metadata or empty payload')


def source_candidate(leaf):
    need(leaf.count(b'uint32_t candidate(') == 1, 'candidate source')
    return leaf.replace(b'uint32_t candidate(', b'#ifdef __cplusplus\nextern "C"\n#endif\nuint32_t ' + NAME.encode() + b'(', 1)


def check_selected(e, c):
    c.elf_header(e, 1)
    sec = c.carrier(e)
    s = c.sym(e, NAME)
    need(0 < s['index'] < len(e.sections), 'selected symbol section')
    text = e.sections[s['index']]
    need((text['name'], text['type'], text['flags'], text['size'], s['value'], s['size'], s['info'], s['other']) == ('.text', 1, 6, 10, 0, 10, 0x12, 0), 'selected text')
    need({x['name'] for x in e.sections if x['flags'] & 2 and x['size']} == {'.text', sec['name']}, 'selected alloc inventory')
    need(len(e.relocations) == 2, 'selected relocation count')
    hi = c.one([r for r in e.relocations if r['type'] == 23], 'selected HI')
    lo = c.one([r for r in e.relocations if r['type'] == 25], 'selected LO')
    need((hi['owner'], hi['offset'], hi['addend'], hi['symbol']['name'], hi['symbol']['index']) == ('.text', 0, 0, 'destination', 0), 'selected HI facts')
    need((lo['owner'], lo['offset'], lo['addend'], lo['symbol']['name'], lo['symbol']['index'], lo['symbol']['value']) == ('.text', 4, 0, '.Lpcrel_hi0', text['index'], 0), 'selected LO facts')


def check_final(e, c, expected):
    c.elf_header(e, 2)
    text = c.one([s for s in e.sections if s['name'] == '.text'], 'text')
    ram = c.one([s for s in e.sections if s['name'] == '.ram'], 'ram')
    need((text['type'], text['flags'], text['address'], text['size']) == (1, 6, 0xb0b0, 10), 'final text metadata')
    need(e.data(text) == expected, 'BIN bytes mismatch')
    need((ram['type'], ram['flags'], ram['address'], ram['size']) == (8, 3, 0x20004000, 35160), 'final RAM')
    d = c.sym(e, 'destination'); carrier = c.sym(e, c.CARRIER); f = c.sym(e, NAME)
    need((carrier['index'], carrier['value'], carrier['size'], carrier['info'], carrier['other']) == (ram['index'], 0x20004000, 35160, 0x11, 0), 'final carrier')
    need((d['index'], d['value'], d['size'], d['info'], d['other']) == (ram['index'], 0x2000beeb, 0, 0x10, 0), 'section-relative destination')
    need((f['index'], f['value'], f['size'], f['info'], f['other']) == (text['index'], 0xb0b0, 10, 0x12, 0), 'final function')
    need(not [s for s in e.symbols if s['name'] and s['index'] == 0], 'undefined final')
    need({s['name'] for s in e.sections if s['flags'] & 2 and s['size']} == {'.text', '.ram'}, 'final alloc inventory')
    need(len(e.relocations) == 2, 'final reloc count')
    hi = c.one([r for r in e.relocations if r['type'] == 23], 'final HI')
    lo = c.one([r for r in e.relocations if r['type'] == 25], 'final LO')
    need((hi['owner'], hi['offset'], hi['addend'], hi['symbol']) == ('.text', 0xb0b0, 0, d), 'final HI facts')
    a = lo['symbol']
    need((lo['owner'], lo['offset'], lo['addend'], a['name'], a['index'], a['value'], a['info']) == ('.text', 0xb0b4, 0, '.Lpcrel_hi0', text['index'], 0xb0b0, 0), 'final LO facts')


def run():
    c = load(ROOT/'experiments/v4160-b0b0-formal-carrier-link/verify.py', '05380b8f68469eac84148b4238bb6ba9ba1738a6785a43d930f6b7b04747ef61', 'carrier_probe')
    s = load(ROOT/'experiments/v4160-b0b0-record-unit-split/verify.py', 'f7675ad917980ed87cc69ba3c19e486d55698d23d4b86f854078803df8a4adb2', 'split_probe')
    data, leaf, expected, data_profiles, ELF = c.inputs()
    manifests = json.loads(c.pin(ROOT/'src/source-manifest.json', '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479'))
    build = json.loads(c.pin(ROOT/'src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'))
    source = c.pin(ROOT/s.SOURCE, s.SOURCE_SHA); origin = c.pin(ROOT/s.ORIGIN, s.SOURCE_SHA)
    s.manifest_check(manifests, source, origin)
    entry = c.one([x for x in build['native_units'] if x.get('curated_unit') == s.SOURCE], 'build owner unit')
    need(entry == {'curated_unit': s.SOURCE, 'name': 'record-helpers', 'profile': 'queue-consumer-a0-a5'}, 'build owner unit identity')
    need(c.one([x for x in build['files'] if x.get('destination') == s.SOURCE], 'build owner file') == {'destination': s.SOURCE, 'sha256': s.SOURCE_SHA}, 'build owner file identity')
    callers = {}
    for path, sha, expected_count in [('src/native/receive/action_dispatch.c', '9e90217aa02b7e20fdd444a7a637d60c18a9b4da364c4337fe1004012aa06f23', 3), ('src/native/receive/record_field_transitions.c', '857edc12c65cd1090dca7ac2e0536b30d46277d7784ba771c894a31450f01c6a', 1)]:
        lines = c.pin(ROOT/path, sha).decode('utf8').splitlines()
        refs = [(i, line.strip()) for i,line in enumerate(lines, 1) if NAME in line]
        need(len(refs) == expected_count and all('R_RISCV_JAL,' + NAME in line for _,line in refs), 'caller references')
        callers[path] = refs
    split = s.split(source)
    try:
        s.split(source.replace(s.BLOCK, s.BLOCK.replace(b'REGS;', b'REGS; /* mutation */', 1), 1))
    except ValueError as ex:
        need(str(ex) == 'expected exactly one complete B0B0 function', 'split mutation reason')
    else:
        raise ValueError('source mutation accepted')
    names = {x.decode('ascii') for x in re.findall(rb'^REGION void (\w+)\(void\)$', source, re.MULTILINE)}
    clang = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
    lld = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe')
    outputs = []
    with tempfile.TemporaryDirectory(prefix='.work-', dir=HERE) as tmp:
        root = Path(tmp); inc = root/'include'; inc.mkdir()
        (inc/'stdint.h').write_bytes(c.pin(clang.parent.parent/'lib/clang/18/include/stdint.h', c.STDINT_SHA))
        env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH') if k in os.environ}; env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
        for mode in ('c', 'cpp'):
            d = root/mode; d.mkdir()
            for label, content, flags in [('owner', source, build['code_profiles']['queue-consumer-a0-a5'][mode]), ('split', split, build['code_profiles']['queue-consumer-a0-a5'][mode]), ('data', data, data_profiles[mode]), ('leaf', source_candidate(leaf), [x for x in c.LEAF_FLAGS if x != '-std=c11'] + (['-std=c11'] if mode == 'c' else ['-x', 'c++', '-std=c++17', '-fno-exceptions']))]:
                src = d/(label+'.c'); obj = d/(label+'.o'); src.write_bytes(content)
                result = c.invoke(clang, c.CLANG_SHA, [*flags, '-nostdinc', '-isystem', inc, '-H', '-c', src, '-o', obj], d, env)
                trace = result.stderr.decode('utf8', 'replace').splitlines()
                need(len(trace) == 1 and trace[0].startswith('. ') and Path(trace[0][2:]).resolve() == (inc/'stdint.h').resolve(), 'include trace: '+repr(trace))
                c.pin(inc/'stdint.h', c.STDINT_SHA)
                need(obj.is_file(), 'missing compiled object')
            original, separated, provider, dat = [ELF(d/(x+'.o')) for x in ('owner','split','leaf','data')]
            removed = s.compare(original, separated, names)
            for obj in (original, separated, provider, dat): no_groups(obj)
            sigs = {n: decode_addrsig(e) for n,e in [('owner', original), ('split', separated), ('leaf', provider)]}
            sigs['data'] = check_data_addrsig(dat)
            need(sigs['owner'].count(NAME) == 1 and [x for x in sigs['owner'] if x != NAME] == sigs['split'], 'owner addrsig semantic delta')
            need(sigs['leaf'] == ['destination'], 'leaf addrsig target')
            comment = c.one([x for x in original.sections if x['name'] == '.comment'], 'owner comment')
            raw = bytearray(original.raw); shoff = struct.unpack_from('<I', raw, 32)[0]; struct.pack_into('<I', raw, shoff + comment['index']*40 + 4, 17); (d/'bad-group.o').write_bytes(raw)
            try: no_groups(ELF(d/'bad-group.o'))
            except ValueError as ex: need(str(ex) == 'group section present', 'group mutation reason')
            else: raise ValueError('group mutation accepted')
            asig = c.one([x for x in original.sections if x['name'] == '.llvm_addrsig'], 'owner addrsig')
            raw = bytearray(original.raw); raw[asig['offset'] + asig['size'] - 1] |= 0x80; (d/'bad-sig.o').write_bytes(raw)
            try: decode_addrsig(ELF(d/'bad-sig.o'))
            except ValueError as ex: need(str(ex) == 'truncated addrsig ULEB', 'addrsig mutation reason: '+str(ex))
            else: raise ValueError('addrsig mutation accepted')
            # Replace the first actual ULEB index with another valid single-byte symbol index.
            dsig = c.one([x for x in dat.sections if x['name'] == '.llvm_addrsig'], 'data addrsig')
            table = dat.symbol_tables[dsig['link']]
            stack_index = c.one([i for i, x in enumerate(table) if x['name'] == 'tsl9_runtime_reset_stack'], 'stack index')
            need(0 < stack_index < 128 and dat.raw[dsig['offset']] < 128 and dat.raw[dsig['offset']] != stack_index, 'data mutation preconditions')
            raw = bytearray(dat.raw); raw[dsig['offset']] = stack_index; (d/'bad-data-sig.o').write_bytes(raw)
            try: check_data_addrsig(ELF(d/'bad-data-sig.o'))
            except ValueError as ex: need(str(ex) == 'data addrsig targets', 'data index mutation reason: '+str(ex))
            else: raise ValueError('data index mutation accepted')
            raw = bytearray(dat.raw); shoff = struct.unpack_from('<I', raw, 32)[0]
            struct.pack_into('<I', raw, shoff + dsig['index']*40 + 20, 0); (d/'empty-data-sig.o').write_bytes(raw)
            try: check_data_addrsig(ELF(d/'empty-data-sig.o'))
            except ValueError as ex: need(str(ex) == 'data addrsig targets', 'empty data mutation reason: '+str(ex))
            else: raise ValueError('empty data addrsig accepted')
            c.carrier(dat); c.initializer(dat)
            # Unsplit object really conflicts with the same-named candidate.
            need(c.sym(original, NAME)['info'] == 0x12, 'owner global function')
            need(c.sym(provider, NAME)['info'] == 0x12, 'candidate global function')
            dup = c.invoke(lld, c.LLD_SHA, ['-r', d/'owner.o', d/'leaf.o', '-o', d/'dup.o'], d, env, False)
            need(b'duplicate symbol' in dup.stderr and NAME.encode() in dup.stderr, 'duplicate diagnostic')
            c.invoke(lld, c.LLD_SHA, ['-r', '--no-relax', d/'split.o', d/'leaf.o', d/'data.o', '-o', d/'combined.o'], d, env)
            combined = ELF(d/'combined.o')
            c.invoke(lld, c.LLD_SHA, ['-r', '--gc-sections', '--no-relax', '-u', NAME, '-u', c.CARRIER, d/'split.o', d/'leaf.o', d/'data.o', '-o', d/'selected.o'], d, env)
            selected = ELF(d/'selected.o'); check_selected(selected, c)
            no_groups(combined); no_groups(selected)
            for label, obj in [('combined', combined), ('selected', selected)]:
                check_output_addrsig(obj)
                sig = c.one([x for x in obj.sections if x['name'] == '.llvm_addrsig'], label+' addrsig')
                shoff = struct.unpack_from('<I', obj.raw, 32)[0]
                # Truncate the actual section to empty using its ELF section header.
                raw = bytearray(obj.raw); struct.pack_into('<I', raw, shoff + sig['index']*40 + 20, 0)
                (d/'empty-sig.o').write_bytes(raw)
                try: check_output_addrsig(ELF(d/'empty-sig.o'))
                except ValueError as ex: need(str(ex) == 'output addrsig metadata or empty payload', 'empty output mutation reason: '+str(ex))
                else: raise ValueError('empty output addrsig accepted')
                raw = bytearray(obj.raw); struct.pack_into('<I', raw, shoff + sig['index']*40 + 24, 1)
                (d/'linked-sig.o').write_bytes(raw)
                try: check_output_addrsig(ELF(d/'linked-sig.o'))
                except ValueError as ex: need(str(ex) == 'output addrsig metadata or empty payload', 'output linkage mutation reason: '+str(ex))
                else: raise ValueError('output addrsig linkage mutation accepted')
            (d/'link.ld').write_text(c.script(), encoding='ascii')
            missing = c.invoke(lld, c.LLD_SHA, ['--no-relax', '-T', d/'link.ld', '-e', NAME, d/'leaf.o', '-o', d/'missing.elf'], d, env, False)
            need(c.CARRIER.encode() in missing.stderr, 'missing real carrier diagnostic')
            c.invoke(lld, c.LLD_SHA, ['--emit-relocs', '--no-relax', '-T', d/'link.ld', '-e', NAME, d/'selected.o', '-o', d/'final.elf'], d, env)
            final = ELF(d/'final.elf'); check_final(final, c, expected)
            for symbol, reason in [('destination', 'section-relative destination'), (NAME, 'final function')]:
                raw = bytearray(final.raw); pos = c.symbol_position(final, symbol) + 13
                need(raw[pos] == 0, 'symbol other mutation precondition')
                raw[pos] = 2; (d/'bad-other.elf').write_bytes(raw)
                try: check_final(ELF(d/'bad-other.elf'), c, expected)
                except ValueError as ex: need(str(ex) == reason, 'symbol other mutation reason: '+str(ex))
                else: raise ValueError('symbol other mutation accepted: '+symbol)
            # Mutate actual generated ET_REL relocation target (not a synthetic assertion).
            rel = c.one([x for x in selected.sections if x['type'] == 4], 'selected rela')
            raw = bytearray(selected.raw); val = struct.unpack_from('<I', raw, rel['offset']+4)[0]; struct.pack_into('<I', raw, rel['offset']+4, (val & ~255) | 22)
            (d/'mut.o').write_bytes(raw)
            try: check_selected(ELF(d/'mut.o'), c)
            except ValueError as ex: need(str(ex) == 'selected HI', 'unexpected mutation rejection: '+str(ex))
            else: raise ValueError('relocation mutation accepted')
            raw = bytearray(final.raw); text = c.one([x for x in final.sections if x['name'] == '.text'], 'text'); raw[text['offset']] ^= 1; (d/'mut.elf').write_bytes(raw)
            try: check_final(ELF(d/'mut.elf'), c, expected)
            except ValueError as ex: need(str(ex) == 'BIN bytes mismatch', 'unexpected byte mutation rejection: '+str(ex))
            else: raise ValueError('byte mutation accepted')
            (d/'wrong.ld').write_text(c.script(0x7eec), encoding='ascii')
            c.invoke(lld, c.LLD_SHA, ['--emit-relocs', '--no-relax', '-T', d/'wrong.ld', '-e', NAME, d/'selected.o', '-o', d/'wrong.elf'], d, env)
            try: check_final(ELF(d/'wrong.elf'), c, expected)
            except ValueError as ex: need(str(ex) == 'BIN bytes mismatch', 'unexpected wrong-offset rejection: '+str(ex))
            else: raise ValueError('wrong offset accepted')
            outputs.append({'mode': mode, 'owner_functions': len(names), 'removed_relocations': removed, 'pinned_caller_source_lines': callers, 'input_addrsig_symbols': sigs, 'undefined_combined': sorted(x['name'] for x in combined.symbols if x['index'] == 0 and x['name']), 'metadata': {n: meta(e) for n,e in [('owner',original),('split',separated),('leaf',provider),('data',dat),('combined',combined),('selected',selected)]}})
    return outputs


def main():
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): result = run()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        print('INCOMPLETE_FAIL_CLOSED: bounded static witness; formal ABI and integration unproved')
    except Exception as e:
        print('INCOMPLETE_FAIL_CLOSED: '+str(e), file=sys.stderr)
    return 1

if __name__ == '__main__': sys.exit(main())
