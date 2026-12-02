#!/usr/bin/env python3
"""Fresh source-link byte and same-interpreter execution regression, offline."""
import argparse
import hashlib
import pathlib
import struct
import subprocess
import tempfile

import entry9124_probe as probe

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'src/native/receive/scheduler.c'
TOOLS = pathlib.Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {'source': '95d54f0277f717f7b79dc49a1b55f7e4988e05ffdb6dd53e9195153159b94457', 'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', 'stdint.h': '7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'}
ADDR = [0x9124,0x913a,0x913c,0x913e,0x9142,0x914a,0x9150,0x9152,0x915c,0x9164,0x916e,0x9180,0x9188,0x919c,0x91a2,0x91ae,0x91b6,0x91d0,0x91ea,0x91fe,0x9206,0x920a,0x920e,0x922c,0x9230,0x9234,0x9244,0x924c,0x9250]
NAMES = ['tsl9_callback_external_9124'] + [f'tsl9_scheduler_{a:x}' for a in ADDR[1:-1]]
FLAGS = ['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-ffunction-sections','-Oz','-Wall','-Wextra','-Werror']


def check(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, key):
    data = path.read_bytes()
    check(hashlib.sha256(data).hexdigest() == PINS[key], key + ' identity')
    return data


def command(args):
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    check(p.returncode == 0, f'command failed: {args}\n{p.stdout}{p.stderr}')


def elf(path, linked):
    data = path.read_bytes()
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    check(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:3] == (2 if linked else 1, 243), 'ELF identity')
    check(h[11] == 40 and h[12] > 0 and h[6] + h[11]*h[12] <= len(data), 'section table')
    sections = [struct.unpack_from('<10I', data, h[6]+i*40) for i in range(h[12])]
    def contents(s):
        check(s[4]+s[5] <= len(data), 'section bounds')
        return data[s[4]:s[4]+s[5]]
    check(h[13] < len(sections), 'section name table')
    sn = contents(sections[h[13]])
    def string(table, off):
        check(off < len(table) and b'\0' in table[off:], 'string bounds')
        return table[off:table.index(b'\0', off)].decode('ascii')
    names = [string(sn, s[0]) for s in sections]
    syms = [s for s in sections if s[1] == 2]
    check(len(syms) == 1 and syms[0][9] == 16 and syms[0][6] < len(sections), 'symbol table')
    st = contents(sections[syms[0][6]])
    symbols = {}
    table = contents(syms[0]); check(len(table) % 16 == 0, 'symbol size')
    for off in range(0, len(table), 16):
        n, value, size, info, other, idx = struct.unpack_from('<IIIBBH', table, off)
        if n:
            name = string(st, n)
            if name in NAMES:
                check(name not in symbols, 'duplicate symbol')
                symbols[name] = (value, size, idx)
    for i, name in enumerate(NAMES):
        check(name in symbols, 'missing ' + name)
        value, size, idx = symbols[name]
        check(idx < len(sections), 'symbol section')
        s = sections[idx]
        check(value == (ADDR[i] if linked else 0) and size == ADDR[i+1]-ADDR[i], 'symbol placement ' + name)
        check(s[1] == 1 and s[2] & 4 and names[idx] == ('.text' if linked else '.text.'+name), 'source section ' + name)
        if linked:
            check(s[3] == 0x9124 and s[5] == 300, 'linked section extent')
        else:
            check(s[5] == size, 'object section extent ' + name)
    if linked:
        return contents(sections[symbols[NAMES[0]][2]])


def guard(code, ref):
    check(len(code) == len(ref) == 300 and code == ref, '300-byte guard')


def rejected(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise RuntimeError(label + ' was accepted')


def cases():
    def word(m, a, v):
        for i in range(4): m[a+i] = (v >> (8*i)) & 255
    for kind in ('match-old', 'match-zero', 'empty', 'full', 'stack-table', 'gp-table', 'gp-rom', 'rom-write'):
        slots = range(15) if kind in ('match-old', 'match-zero', 'empty') else (0,)
        for slot in slots:
            r = [0]*32; r[1], r[2], r[3], r[10:14] = 0x10866, 0x20001000, 0x20002000, [0x107c0, 0, 2000, 0]
            r[8], r[9], r[18], r[19], r[20] = 0x11, 0x22, 0x33, 0x44, 0x55
            if kind == 'stack-table': r[2] = 0x2000be18
            if kind == 'gp-table': r[3] = 0x2000be08-166
            if kind == 'gp-rom': r[3] = 0x107c0-166
            if kind == 'rom-write': r[2] = 0x10800
            m = {((r[2]-32+i) & 0xffffffff): 0xaa for i in range(32) if not 0x8000 <= ((r[2]-32+i) & 0xffffffff) < 0x8000+76800}
            for i in range(180): m.setdefault(0x2000be08+i, 0)
            if kind == 'gp-table': m[0x2000be08] = 0x77
            if kind not in ('gp-table', 'gp-rom'): m[0x200020a6] = 0x53
            word(m, 0x40058, 0x12345679); word(m, 0x40068, 0x12345679)
            if kind.startswith('match'):
                word(m, 0x2000be0c+12*slot, 0x107c0)
                if kind == 'match-old': word(m, 0x2000be10+12*slot, 0xabcdef01)
            if kind == 'empty':
                for i in range(slot): word(m, 0x2000be0c+12*i, i+1)
            if kind == 'full':
                for i in range(15): word(m, 0x2000be0c+12*i, i+1)
            yield kind, slot, r, m


def validate_case(kind, slot, r, original, follow, result):
    label = f'{kind} slot={slot} follow={follow}'
    if kind == 'rom-write':
        check(result == ('error', 'ValueError', 'ROM write'), label + ' ROM rejection')
        return
    check(result[0] == 'ok', label + ' unexpected error')
    out = result[1]; events = out['events']; regs = out['registers']
    match = kind.startswith('match')
    expected = (0x91a2, 'match') if match and not follow else (0x9206, 'not-found')
    if follow:
        expected = (0x91b4, 'provider') if kind == 'match-old' else ((0x9242, 'return') if kind == 'full' else (0x922e, 'provider'))
    check((out['pc'], out['boundary']) == expected, label + ' stop')
    reads = [e for e in events if e[0] == 0x919c]
    count = slot + 1 if match else 15
    check([e[2] for e in reads] == [0x2000be0c+12*i for i in range(count)], label + ' scan order')
    if match:
        check(regs[9] == slot and reads[-1][4] == 0x107c0, label + ' matched slot')
    if kind == 'stack-table':
        check((0x912c, 'write', 0x2000be0c, 4, 0x22) in events and reads[0][4] == 0x22, label + ' stack/table alias')
    if not follow:
        return
    if kind == 'full':
        check(out['target'] == 0x10866 and regs[10] == 1 and regs[2] == r[2], label + ' full return state')
        check([e[2] for e in events if e[0] == 0x920a] == [0x2000be0c+12*i for i in range(15)], label + ' full scan')
        return
    check(out['target'] == 0x12345678 and out['instruction'][0] == 'jalr', label + ' provider boundary')
    base = 0x2000be08 + 12*slot
    if kind == 'match-old':
        check(regs[10:14] == [0xabcdef01, 0, 0x107c0, 15] and (0x91aa, 'read', base+8, 4, 0xabcdef01) in events, label + ' old value')
        check(events[-1] == (0x91b2, 'read', 0x40068, 4, 0x12345679), label + ' old provider')
        return
    selected = 1 if kind == 'stack-table' else slot
    base = 0x2000be08 + 12*selected
    value = 0 if kind == 'gp-table' else (original[0x107c0-0x8000] if kind == 'gp-rom' else 0x53)
    check(regs[10:14] == [value, 1 << selected, 3200, 15], label + ' selected state')
    check(events[-1] == (0x922c, 'read', 0x40058, 4, 0x12345679), label + ' provider read')
    if kind == 'match-zero':
        check((0x91aa, 'read', base+8, 4, 0) in events and (0x91c8, 'write', base, 1, 0) in events and (0x91cc, 'write', base+8, 4, 0) in events, label + ' zero match events')
    else:
        check((0x921c, 'write', base+4, 4, 0x107c0) in events and (0x921e, 'write', base, 1, 0) in events and (0x9222, 'write', base+8, 4, 0) in events, label + ' empty slot writes')
        check(bytes(out['memory'][base+4+i] for i in range(4)) == (0x107c0).to_bytes(4, 'little') and out['memory'][base] == 0, label + ' slot memory')
    if kind in ('gp-table', 'gp-rom'):
        address = 0x2000be08 if kind == 'gp-table' else 0x107c0
        read = (0x9226, 'read', address, 1, value)
        check(read in events, label + ' gp alias read')
        if kind == 'gp-table':
            check(events.index((0x921e, 'write', address, 1, 0)) < events.index(read), label + ' gp alias order')
        else:
            check(address not in out['memory'], label + ' ROM remains ROM')


def compare(original, overlay):
    for kind, slot, r, m in cases():
        for follow in (False, True):
            def outcome(fn):
                try: return ('ok', fn())
                except ValueError as e: return ('error', type(e).__name__, str(e))
            a = outcome(lambda: probe.run(original, r, m, follow))
            b = outcome(lambda: probe._execute(overlay, r, m, hashlib.sha256(overlay).hexdigest(), follow))
            check(a == b, f'execution mismatch {kind} {slot} follow={follow}')
            validate_case(kind, slot, r, original, follow, a)
            validate_case(kind, slot, r, original, follow, b)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--ndk-bin', type=pathlib.Path, default=TOOLS); args = ap.parse_args()
    text = pinned(SOURCE, 'source').decode('utf-8')
    check(not any(x in text for x in ('.byte', '.2byte', '.4byte', '.word', '.insn')), 'raw instruction directive')
    original = probe.image()
    check(len(original) == 76800 and hashlib.sha256(original).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'reference identity')
    ref = original[0x9124-0x8000:0x9250-0x8000]
    check(len(ref) == 300, 'reference extent')
    for name in ('clang.exe', 'ld.lld.exe'): pinned(args.ndk_bin/name, name)
    include = args.ndk_bin.parent/'lib/clang/18/include'; pinned(include/'stdint.h', 'stdint.h')
    with tempfile.TemporaryDirectory(prefix='entry9124-source-') as tmp:
        d = pathlib.Path(tmp); layout = d/'layout.ld'
        layout.write_text('SECTIONS { .text 0x9124 : {\n' + ''.join(f'KEEP(*(.text.{n}))\n' for n in NAMES) + '} }\n')
        for mode in ('c', 'cpp'):
            obj, linked = d/(mode+'.o'), d/(mode+'.elf')
            language = ['-x','c','-std=c11'] if mode == 'c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']
            command([args.ndk_bin/'clang.exe', *FLAGS, '-nostdinc', '-isystem', include, *language, '-c', SOURCE, '-o', obj])
            elf(obj, False)
            command([args.ndk_bin/'ld.lld.exe', '--no-relax', '-T', layout, '-o', linked, obj])
            code = elf(linked, True); guard(code, ref)
            start = 0x9124-0x8000; overlay = original[:start]+code+original[start+300:]
            check(overlay[:start] == original[:start] and overlay[start+300:] == original[start+300:], 'ROM preservation')
            compare(original, overlay)
            # Mutate actual linked section bytes, then re-extract: independent guard must reject.
            mutated = bytearray(linked.read_bytes()); pos = mutated.find(code)
            check(pos >= 0 and mutated.find(code, pos+1) == -1, 'linked code location')
            mutated[pos] ^= 1; bad = d/(mode+'-mutant.elf'); bad.write_bytes(mutated)
            bad_code = elf(bad, True)
            rejected(lambda: guard(bad_code, ref), mode+' linked mutation')
            # Compile a modified temporary source; never modify the formal source.
            before = 'CBRANCH(c.bnez,a2,tsl9_scheduler_9244);'
            after = 'CBRANCH(c.beqz,a2,tsl9_scheduler_9244);'
            check(text.count(before) == 1, 'source mutant anchor')
            mutant_source = d/(mode+'-mutant.c'); mutant_source.write_text(text.replace(before, after), encoding='utf-8')
            mutant_obj, mutant_elf = d/(mode+'-mutant.o'), d/(mode+'-source-mutant.elf')
            command([args.ndk_bin/'clang.exe', *FLAGS, '-nostdinc', '-isystem', include, *language, '-c', mutant_source, '-o', mutant_obj])
            elf(mutant_obj, False)
            command([args.ndk_bin/'ld.lld.exe', '--no-relax', '-T', layout, '-o', mutant_elf, mutant_obj])
            mutant_code = elf(mutant_elf, True)
            rejected(lambda: guard(mutant_code, ref), mode+' compiled source mutation')
            print(mode, 'fresh compile/link, 300-byte guard, execution and both mutations: PASS')
    print('reference window sha256:', hashlib.sha256(ref).hexdigest())


if __name__ == '__main__': main()
