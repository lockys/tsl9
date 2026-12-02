#!/usr/bin/env python3
"""Synthetic ELF32 RISC-V addrsig consumer experiment; all artifacts are temporary."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
BIN = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CLANG = Path(os.environ.get('ADDRSIG_CLANG', str(BIN / 'clang.exe')))
LLD = Path(os.environ.get('ADDRSIG_LLD', str(BIN / 'ld.lld.exe')))
SOURCE = '''.section .text.a,"ax",@progbits
.globl a
.type a,@function
a: ret
.size a,.-a
.section .text.b,"ax",@progbits
.globl b
.type b,@function
b: ret
.size b,.-b
.addrsig
.addrsig_sym a
'''


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(args):
    p = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    return {'command': [str(x) for x in args], 'returncode': p.returncode,
            'stdout': p.stdout, 'stderr': p.stderr}


class Elf:
    def __init__(self, path):
        self.data = path.read_bytes()
        d = self.data
        require(d[:6] == b'\x7fELF\x01\x01', 'expected little-endian ELF32')
        self.type, machine = struct.unpack_from('<HH', d, 16)
        require(machine == 243, 'expected RISC-V')
        off = struct.unpack_from('<I', d, 32)[0]
        entsize, count, names = struct.unpack_from('<HHH', d, 46)
        require(entsize == 40 and count and names < count, 'bad section table')
        self.shoff = off
        self.sections = [struct.unpack_from('<10I', d, off + i * 40) for i in range(count)]
        strings = self.content(self.sections[names])
        self.names = [self.string(strings, s[0]) for s in self.sections]
        self.symbols = {}
        require(sum(s[1] == 2 for s in self.sections) <= 1, 'multiple symtabs unsupported')
        for s in self.sections:
            if s[1] != 2:
                continue
            require(s[9] == 16 and s[6] < count, 'invalid symtab')
            names_data = self.content(self.sections[s[6]])
            for i in range(s[5] // 16):
                name, value, size, info, other, index = struct.unpack_from('<IIIBBH', d, s[4] + i * 16)
                self.symbols[i] = {'name': self.string(names_data, name), 'value': value,
                                   'size': size, 'info': info, 'other': other, 'section': index}

    @staticmethod
    def string(data, offset):
        require(offset < len(data), 'bad string offset')
        end = data.find(b'\0', offset)
        require(end >= 0, 'unterminated string')
        return data[offset:end].decode('ascii')

    def content(self, section):
        start, size = section[4:6]
        require(start + size <= len(self.data), 'section outside file')
        return self.data[start:start + size]

    def addrsig(self):
        require(self.names.count('.llvm_addrsig') == 1, 'expected one addrsig')
        i = self.names.index('.llvm_addrsig')
        s = self.sections[i]
        require(s[1] == 0x6fff4c03, 'wrong addrsig section type')
        data = self.content(s)
        entries, value, shift = [], 0, 0
        for byte in data:
            value |= (byte & 127) << shift
            shift += 7
            require(shift <= 35, 'oversized ULEB')
            if not byte & 128:
                entries.append(value)
                value, shift = 0, 0
        require(shift == 0, 'truncated ULEB')
        linked = s[6] != 0
        if linked:
            require(s[6] < len(self.sections) and self.sections[s[6]][1] == 2, 'bad addrsig link')
            require(all(n in self.symbols for n in entries), 'bad addrsig ordinal')
        return {'section_index': i, 'offset': s[4], 'size': s[5], 'link': s[6],
                'hex': data.hex(), 'ordinals': entries,
                'names': [self.symbols[n]['name'] for n in entries] if linked else None}

    def named(self, name):
        found = [v for v in self.symbols.values() if v['name'] == name]
        require(len(found) == 1, 'missing or duplicate symbol ' + name)
        return found[0]


def execute(report):
    temp_root = Path(tempfile.gettempdir()).resolve()
    require(temp_root != ROOT and ROOT not in temp_root.parents, 'temporary directory inside repository')
    tools = report['tools'] = {}
    for name, path in [('clang', CLANG), ('lld', LLD)]:
        require(path.is_file(), 'missing configured tool: ' + str(path))
        version = run([path, '--version'])
        require(version['returncode'] == 0, 'tool version failed: ' + name)
        tools[name] = {'path': str(path), 'sha256': sha(path.read_bytes()), 'version': version['stdout'].strip()}
    with tempfile.TemporaryDirectory(prefix='addrsig-consumer-') as tmp:
        d = Path(tmp)
        src, obj = d / 'fixture.s', d / 'fixture.o'
        src.write_bytes(SOURCE.encode('ascii'))
        compile_result = run([CLANG, '--target=riscv32-unknown-elf', '-c', src, '-o', obj])
        require(compile_result['returncode'] == 0, 'compile failed: ' + compile_result['stderr'])
        elf = Elf(obj)
        require(elf.type == 1, 'fixture is not ET_REL')
        sig = elf.addrsig()
        require(sig['names'] == ['a'] and sig['size'] == 1, 'unexpected fixture addrsig')
        a, b = elf.named('a'), elf.named('b')
        require(a['section'] != b['section'] and elf.content(elf.sections[a['section']]) == elf.content(elf.sections[b['section']]), 'functions not identical separate sections')
        indices = {v['name']: k for k, v in elf.symbols.items() if v['name'] in ('a', 'b')}
        require(indices['a'] < 128 and indices['b'] < 128 and indices['a'] != indices['b'], 'unexpected ordinals')
        report.update({'source_sha256': sha(SOURCE.encode('ascii')), 'compile': compile_result,
                       'fixture_sha256': sha(elf.data), 'fixture_addrsig': sig,
                       'input_symbols': {'a': a, 'b': b}})
        variants = report['variants'] = {}
        raws = {}
        header = elf.shoff + sig['section_index'] * 40
        for label, entries, unlink in [(prefix + name, entries, unlink)
                for prefix, unlink in [('linked_', False), ('unlinked_', True)]
                for name, entries in [('a', [indices['a']]), ('b', [indices['b']]),
                                      ('zero', []), ('two', [indices['a'], indices['b']])]]:
            raw = bytearray(elf.data)
            if len(entries) == 1:
                raw[sig['offset']] = entries[0]
            elif not entries:
                struct.pack_into('<I', raw, header + 20, 0)
            else:
                struct.pack_into('<II', raw, header + 16, len(raw), len(entries))
                raw.extend(bytes(entries))
            if unlink:
                struct.pack_into('<I', raw, header + 24, 0)
            path = d / (label + '.o')
            path.write_bytes(raw)
            parsed = Elf(path)
            observation = parsed.addrsig()
            require(observation['ordinals'] == entries and bool(observation['link']) != unlink, 'mutation did not take')
            differences = [i for i in range(max(len(elf.data), len(raw)))
                           if (elf.data[i] if i < len(elf.data) else None) != (raw[i] if i < len(raw) else None)]
            allowed = set()
            if len(entries) == 1:
                allowed.add(sig['offset'])
            elif not entries:
                allowed.update(range(header + 20, header + 24))
            else:
                allowed.update(range(header + 16, header + 24))
                allowed.update(range(len(elf.data), len(raw)))
            if unlink:
                allowed.update(range(header + 24, header + 28))
            require(set(differences) <= allowed, 'unexpected byte differences')
            require(len(raw) == len(elf.data) + (2 if len(entries) == 2 else 0), 'unexpected file length')
            raws[label] = bytes(raw)
            links = {}
            variants[label] = {'sha256': sha(raw), 'addrsig': observation,
                               'changed_offsets_from_fixture': differences, 'links': links}
            for mode in ('safe', 'all', 'none'):
                out = d / (label + '-' + mode + '.elf')
                result = run([LLD, '-m', 'elf32lriscv', '--icf=' + mode, '-e', 'a', '-o', out, path])
                if result['returncode'] == 0:
                    linked = Elf(out)
                    require(linked.type == 2, 'output is not ET_EXEC')
                    va, vb = linked.named('a')['value'], linked.named('b')['value']
                    result.update({'sha256': sha(out.read_bytes()), 'a': va, 'b': vb, 'folded': va == vb})
                links[mode] = result
        isolation = report['isolation_controls'] = {}
        for name in ('a', 'b', 'zero', 'two'):
            x, y = raws['linked_' + name], raws['unlinked_' + name]
            changed = [i for i in range(max(len(x), len(y)))
                       if (x[i] if i < len(x) else None) != (y[i] if i < len(y) else None)]
            require(changed and set(changed) <= set(range(header + 24, header + 28)), 'link isolation failed')
            isolation[name] = {'changed_offsets': changed, 'only_sh_link': True}
        # Experimental controls: no ICF must preserve distinct addresses; all must fold.
        for name, case in variants.items():
            require(case['links']['safe']['returncode'] == 0, name + ' safe-ICF link failed: ' + case['links']['safe']['stderr'])
            require(case['links']['none']['returncode'] == 0 and case['links']['none']['folded'] is False, name + ' no-ICF control failed')
            require(case['links']['all']['returncode'] == 0 and case['links']['all']['folded'] is True, name + ' all-ICF control failed')
        report['status'] = 'COMPLETE'
        return report


def main():
    report = {'status': 'INCOMPLETE'}
    try:
        execute(report)
        code = 0
    except (OSError, ValueError, struct.error, subprocess.SubprocessError) as exc:
        report['error'], code = str(exc), 1
    print(json.dumps(report, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
