#!/usr/bin/env python3
"""Narrow RV32/RVC interpreter vs host C projection; no firmware execution."""
import ctypes
import _ctypes
from contextlib import contextmanager
import hashlib
import itertools
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PIN = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Address, literal instruction bytes, operation. The ledger is deliberately not
# a general RISC-V decoder. Branch destinations are explicit original addresses.
ROWS = [
(0xfa7c,'83c7c111','mode'),(0xfa80,'0547','one'),(0xfa82,'6381e704','beq1'),
(0xfa86,'0947','two'),(0xfa88,'6387e704','beq2'),(0xfa8c,'0147','zero'),
(0xfa8e,'83474500','record'),(0xfa92,'83c6d111','last'),(0xfa96,'858b','bit'),
(0xfa98,'6386f600','beqlast'),(0xfa9c,'a38ef110','setlast'),(0xfaa0,'238ff110','setcurrent'),
(0xfaa4,'83c7e111','current'),(0xfaa8,'83c6d111','last'),(0xfaac,'638bf602','beqcurrent'),
(0xfab0,'13f71700','currentbit'),(0xfab4,'83474500','record'),(0xfab8,'f99b','clearbit'),
(0xfaba,'d98f','orreg'),(0xfabc,'2302f500','store'),(0xfac0,'6f209074','tail'),
(0xfac4,'83474500','record'),(0xfac8,'c59b','clearfield'),(0xfaca,'93e72700','or2'),
(0xface,'2302f500','store'),(0xfad2,'0547','one'),(0xfad4,'6dbf','jump8e'),
(0xfad6,'83474500','record'),(0xfada,'c59b','clearfield'),(0xfadc,'93e76700','or6'),
(0xfae0,'fdb7','jumpce'),(0xfae2,'79ff','bnez'),(0xfae4,'8280','ret')]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validate(data):
    pos = 0xfa7c
    for addr, encoded, _ in ROWS:
        raw = bytes.fromhex(encoded)
        check(addr == pos, 'ledger gap')
        check(data[addr-0xfa7c:addr-0xfa7c+len(raw)] == raw, 'instruction mismatch at %#x' % addr)
        pos += len(raw)
    check(pos == 0xfae6 and len(data) == pos - 0xfa7c, 'wrong span')


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def replay(mem, gp, rec, code):
    """Interpret only the RV32I/RVC encodings needed by this byte window."""
    regs = [0] * 32
    regs[3], regs[10] = gp, rec
    pc = 0xfa7c
    for _ in range(60):
        offset = pc - 0xfa7c
        check(0 <= offset < len(code) - 1, 'PC outside window: %#x' % pc)
        ins = int.from_bytes(code[offset:offset+2], 'little')
        size = 2 if ins & 3 != 3 else 4
        check(offset + size <= len(code), 'truncated instruction at %#x' % pc)
        if size == 4:
            ins = int.from_bytes(code[offset:offset+4], 'little')
        nxt = pc + size
        rd, rs1, rs2 = (ins >> 7) & 31, (ins >> 15) & 31, (ins >> 20) & 31
        if size == 4:
            opcode, funct3 = ins & 127, (ins >> 12) & 7
            if opcode == 3 and funct3 in (0, 4):  # lb, lbu
                addr = regs[rs1] + signed(ins >> 20, 12)
                check(0 <= addr < len(mem), 'load out of bounds at %#x' % pc)
                value = mem[addr]
                regs[rd] = signed(value, 8) & 0xffffffff if funct3 == 0 else value
            elif opcode == 35 and funct3 == 0:  # sb
                imm = ((ins >> 25) << 5) | ((ins >> 7) & 31)
                addr = regs[rs1] + signed(imm, 12)
                check(0 <= addr < len(mem), 'store out of bounds at %#x' % pc)
                mem[addr] = regs[rs2] & 255
            elif opcode == 19 and funct3 in (6, 7):  # ori, andi
                imm = signed(ins >> 20, 12) & 0xffffffff
                regs[rd] = (regs[rs1] | imm) if funct3 == 6 else (regs[rs1] & imm)
            elif opcode == 99 and funct3 == 0:  # beq
                imm = (((ins >> 31) & 1) << 12 | ((ins >> 7) & 1) << 11 |
                       ((ins >> 25) & 63) << 5 | ((ins >> 8) & 15) << 1)
                if regs[rs1] == regs[rs2]: nxt = pc + signed(imm, 13)
            elif opcode == 111:  # jal; stop only at the observed tail target
                imm = (((ins >> 31) & 1) << 20 | ((ins >> 12) & 255) << 12 |
                       ((ins >> 20) & 1) << 11 | ((ins >> 21) & 1023) << 1)
                target = pc + signed(imm, 21)
                if rd == 0 and target == 0x12a08: return 1
                regs[rd], nxt = nxt, target
            else: raise ValueError('unsupported instruction %#x at %#x' % (ins, pc))
        else:
            funct3 = ins >> 13
            if ins & 3 == 1 and funct3 == 2:  # c.li
                rd = (ins >> 7) & 31
                imm = ((ins >> 2) & 31) | ((ins >> 12) & 1) << 5
                check(rd != 0, 'invalid c.li at %#x' % pc)
                regs[rd] = signed(imm, 6) & 0xffffffff
            elif ins & 3 == 1 and funct3 == 4 and (ins >> 10) & 3 == 2:  # c.andi
                rd = 8 + ((ins >> 7) & 7)
                imm = ((ins >> 2) & 31) | ((ins >> 12) & 1) << 5
                regs[rd] &= signed(imm, 6) & 0xffffffff
            elif ins & 3 == 1 and funct3 == 4 and (ins >> 10) & 7 == 3 and (ins >> 5) & 3 == 2:  # c.or
                rd = 8 + ((ins >> 7) & 7)
                regs[rd] |= regs[8 + ((ins >> 2) & 7)]
            elif ins & 3 == 1 and funct3 == 5:  # c.j
                imm = (((ins >> 12) & 1) << 11 | ((ins >> 11) & 1) << 4 |
                       ((ins >> 9) & 3) << 8 | ((ins >> 8) & 1) << 10 |
                       ((ins >> 7) & 1) << 6 | ((ins >> 6) & 1) << 7 |
                       ((ins >> 3) & 7) << 1 | ((ins >> 2) & 1) << 5)
                nxt = pc + signed(imm, 12)
            elif ins & 3 == 1 and funct3 == 7:  # c.bnez
                imm = (((ins >> 12) & 1) << 8 | ((ins >> 10) & 3) << 3 |
                       ((ins >> 5) & 3) << 6 | ((ins >> 3) & 3) << 1 |
                       ((ins >> 2) & 1) << 5)
                if regs[8 + ((ins >> 7) & 7)] != 0: nxt = pc + signed(imm, 9)
            elif ins == 0x8082:  # c.jr ra, treated as return edge
                return 0
            else: raise ValueError('unsupported compressed instruction %#x at %#x' % (ins, pc))
        regs[0] = 0
        pc = nxt
    raise ValueError('instruction limit at %#x' % pc)


@contextmanager
def loaded_library(path):
    lib = ctypes.CDLL(str(path))
    try:
        yield lib
    finally:
        _ctypes.FreeLibrary(lib._handle)


def main():
    image = BIN.read_bytes()
    check(hashlib.sha256(image).hexdigest() == PIN, 'original SHA-256 mismatch')
    window = image[0xfa7c-0x8000:0xfae6-0x8000]
    validate(window)
    for i in range(len(window)):
        mutant = bytearray(window); mutant[i] ^= 1
        try: validate(mutant)
        except ValueError: continue
        raise ValueError('mutation accepted at %d' % i)
    vc = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
    check(not Path(tempfile.gettempdir()).resolve().is_relative_to(ROOT.resolve()),
          'system temporary directory must be outside the repository')
    with tempfile.TemporaryDirectory(prefix='fa7c-') as td:
        dll = Path(td) / 'projection.dll'
        batch = Path(td) / 'build.cmd'
        batch.write_text('@echo off\ncall "' + vc + '" >nul || exit /b 1\ncl /nologo /W4 /WX /TC /std:c11 /LD /Fo:"' + str(Path(td) / 'projection.obj') + '" "' + str(HERE / 'projection.c') + '" /link /OUT:"' + str(dll) + '" /IMPLIB:"' + str(Path(td) / 'projection.lib') + '"\n')
        subprocess.run(['cmd.exe','/d','/c',str(batch)], cwd=tempfile.gettempdir(), check=True)
        with loaded_library(dll) as lib:
            fn = lib.projection
            fn.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint, ctypes.c_uint]
            fn.restype = ctypes.c_int
            # Six concrete static examples, with full final memory and edge.
            examples = [
                ('changed bit no queue', 400, (0, 1, 0, 0), (0, 1, 1, 1), 0),
                ('full byte current', 400, (0, 0, 0, 2), (0, 0, 0, 2), 1),
                ('record aliases last', 285, (0, 2, 2, 1), (0, 0, 0, 0), 0),
                ('mode encoding overwritten', 285, (1, 1, 1, 0), (1, 1, 1, 1), 1),
                ('fresh current', 286, (1, 0, 0, 0), (1, 2, 0, 2), 1),
                ('mode aliases record', 284, (1, 1, 0, 0), (3, 3, 1, 1), 1),
            ]
            gp = 32
            def make_case(alias, values):
                mode, byte, last, current = values
                data = bytearray((i * 37 + 11) & 255 for i in range(512))
                data[gp+284], data[gp+285], data[gp+286] = mode, last, current
                data[gp+alias] = byte
                return data

            def run_c(function, data, rec):
                arr = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
                edge = function(arr, gp, rec)
                return edge, bytes(arr)

            for name, alias, initial, final, expected_edge in examples:
                data = make_case(alias, initial)
                expected = make_case(alias, final)
                actual = bytearray(data)
                edge = replay(actual, gp, gp + alias - 4, window)
                check((edge, bytes(actual)) == (expected_edge, bytes(expected)), 'static interpreter: ' + name)
                check(run_c(fn, data, gp + alias - 4) == (expected_edge, bytes(expected)), 'static projection: ' + name)
            count = 0
            cases = []
            seen = set()
            # Separate record byte and aliases with each of the three GP bytes.
            for alias, mode, byte, last, current in itertools.product((400,284,285,286), (0,1,2,3,255), (0,1,2,7,14,15,0x80,0xff), (0,1,2,255), (0,1,2,255)):
                gp = 32; rec = gp + alias - 4
                data = bytearray((i * 37 + 11) & 255 for i in range(512))
                data[gp+284], data[gp+285], data[gp+286] = mode, last, current
                data[rec+4] = byte  # alias cases necessarily share this initial byte
                key = (alias, bytes(data))
                if key in seen: continue
                seen.add(key)
                expected = bytearray(data)
                edge = replay(expected, gp, rec, window)
                arr = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
                got = fn(arr, gp, rec)
                check(edge == got and expected == bytes(arr), 'mismatch: ' + repr((alias,mode,byte,last,current)))
                cases.append((alias, mode, byte, last, current, data, edge, bytes(expected)))
                count += 1
            # Execute a valid but incorrect ori immediate, independently of the ledger.
            mutant = bytearray(window)
            mutant[0xfadc-0xfa7c:0xfae0-0xfa7c] = bytes.fromhex('93e72700')
            sample = bytearray(512)
            sample[32+284] = 2
            bad = bytearray(sample)
            bad_edge = replay(bad, 32, 428, mutant)
            arr = (ctypes.c_uint8 * len(sample)).from_buffer_copy(sample)
            good_edge = fn(arr, 32, 428)
            check(bad_edge != good_edge or bad != bytes(arr), 'opcode mutation not detected')

        # Compile actual projection-source variants, not interpreter or ledger mutations.
        source = (HERE / 'projection.c').read_text()
        mutants = [
            ('full-byte-last', 'bit != m[gp + 285]', 'bit != (m[gp + 285] & 1u)'),
            ('full-byte-current', 'current != m[gp + 285]', '(current & 1u) != (m[gp + 285] & 1u)'),
            ('mode-selection', 'mode == 1 || mode == 2', 'mode == 1'),
            ('fresh-current', 'unsigned current = m[gp + 286];', 'unsigned current = saved_current;'),
            ('alias-state-writes', 'm[gp + 286] = (uint8_t)bit;', 'if (record + 4 != gp + 286) m[gp + 286] = (uint8_t)bit;'),
        ]
        for name, old, new in mutants:
            check(source.count(old) == 1, 'mutant anchor: ' + name)
            variant = source.replace(old, new)
            if name == 'fresh-current':
                variant = variant.replace('    unsigned bit =', '    unsigned saved_current = m[gp + 286];\n    unsigned bit =')
            mutant_source = Path(td) / (name + '.c')
            mutant_source.write_text(variant)
            mutant_dll = Path(td) / (name + '.dll')
            batch.write_text('@echo off\ncall "' + vc + '" >nul || exit /b 1\ncl /nologo /W4 /WX /TC /std:c11 /LD /Fo:"' + str(Path(td) / (name + '.obj')) + '" "' + str(mutant_source) + '" /link /OUT:"' + str(mutant_dll) + '" /IMPLIB:"' + str(Path(td) / (name + '.lib')) + '"\n')
            subprocess.run(['cmd.exe','/d','/c',str(batch)], cwd=tempfile.gettempdir(), check=True)
            with loaded_library(mutant_dll) as lib:
                mutant_fn = lib.projection
                mutant_fn.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint, ctypes.c_uint]
                mutant_fn.restype = ctypes.c_int
                for alias, mode, byte, last, current, data, edge, expected in cases:
                    if run_c(mutant_fn, data, gp + alias - 4) != (edge, expected):
                        print('KILLED %s: alias=%d mode=%d record=%d last=%d current=%d' % (name, alias, mode, byte, last, current))
                        break
                else:
                    raise ValueError('C mutant survived: ' + name)
    print('PASS: SHA-256 pinned; %d instruction bytes and %d single-byte mutations; 6 static examples; %d unique differential cases; opcode and %d C mutants detected' % (len(window), len(window), count, len(mutants)))

if __name__ == '__main__': main()
