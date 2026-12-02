"""Bounded raw-byte ELF32 addrsig inspector; no external ELF parser."""
import argparse
import json
import re
import struct
import subprocess
import sys
import threading
from pathlib import Path

R2 = r'C:\Users\locky\Tools\radare2\bin\r2.exe'
MAX_FILE = 16 * 1024 * 1024
MAX_SECTIONS = 4096
MAX_SYMBOLS = 200000
MAX_ENTRIES = 200000
MAX_NAME_BYTES = 2 * 1024 * 1024
R2_TIMEOUT = 30
MAX_STDERR = 4096

class OracleError(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise OracleError(message)

def decode(data):
    require(52 <= len(data) <= MAX_FILE, 'file size outside bounds')
    header = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    ident, typ, machine, version, entry, phoff, shoff, flags, ehsize, phentsize, phnum, shentsize, shnum, shstrndx = header
    require(ident[:7] == b'\x7fELF\x01\x01\x01' and typ == 1 and machine == 243 and version == 1, 'not ELF32 little-endian RISC-V ET_REL')
    require(ehsize == 52 and shentsize == 40 and 0 < shnum <= MAX_SECTIONS and 0 < shstrndx < shnum, 'unsupported section table')
    require(shoff >= 52 and shoff + shnum * 40 <= len(data), 'section table out of bounds')
    sections = [struct.unpack_from('<10I', data, shoff + i * 40) for i in range(shnum)]
    require(sections[0] == (0,) * 10, 'nonzero null section or extended numbering')
    for s in sections[1:]:
        if s[1] != 8:  # NOBITS occupies no file bytes
            require(s[4] <= len(data) and s[5] <= len(data) - s[4], 'section out of bounds')
    def content(s):
        return data[s[4]:s[4]+s[5]]
    def string(table, off):
        require(off < len(table), 'string offset out of bounds')
        end = table.find(b'\0', off)
        require(end >= 0, 'unterminated string')
        return bytes(table[off:end])
    shstr = sections[shstrndx]
    require(shstr[1] == 3, 'section names not a string table')
    shnames = content(shstr)
    require(len(shnames) > 0 and shnames[0] == 0 and shnames[-1] == 0, 'invalid section string table')
    name_budget = 0
    names = []
    for s in sections:
        name = string(shnames, s[0])
        name_budget += len(name)
        require(name_budget <= MAX_NAME_BYTES, 'aggregate names exceed limit')
        names.append(name)
    syms = [i for i,s in enumerate(sections) if s[1] == 2]
    adds = [i for i,s in enumerate(sections) if s[1] == 0x6fff4c03 or names[i] == b'.llvm_addrsig']
    require(len(syms) == 1 and len(adds) == 1, 'expected exactly one symtab and addrsig')
    si, ai = syms[0], adds[0]
    sym, add = sections[si], sections[ai]
    require(add[1] == 0x6fff4c03 and names[ai] == b'.llvm_addrsig', 'invalid addrsig section')
    require(add[6] == si and si != 0, 'addrsig sh_link must reference symtab')
    require(sym[9] == 16 and sym[5] % 16 == 0 and 0 < sym[5] // 16 <= MAX_SYMBOLS, 'invalid symtab size')
    require(0 < sym[6] < shnum and sections[sym[6]][1] == 3, 'invalid symtab strtab link')
    table = content(sections[sym[6]])
    require(len(table) > 0 and table[0] == 0 and table[-1] == 0, 'invalid symbol string table')
    count = sym[5] // 16
    require(1 <= sym[7] <= count, 'invalid symtab sh_info')
    symbols = []
    seen = set()
    for i in range(count):
        name, value, size, info, other, index = struct.unpack_from('<IIIBBH', data, sym[4] + 16*i)
        raw_name = string(table, name)
        name_budget += len(raw_name)
        require(name_budget <= MAX_NAME_BYTES, 'aggregate names exceed limit')
        require((info >> 4 == 0) == (i < sym[7]), 'invalid symbol binding partition')
        require(index < shnum or index in (0xfff1, 0xfff2), 'unsupported or invalid symbol section index')
        metadata = (raw_name, value, size, info, other, index)
        require(metadata not in seen, 'duplicate full symbol metadata')
        seen.add(metadata)
        symbols.append({'name_hex': raw_name.hex(), 'value': value, 'size': size, 'info': info, 'other': other, 'shndx': index})
    require(struct.unpack_from('<IIIBBH', data, sym[4]) == (0,0,0,0,0,0), 'invalid null symbol')
    payload = content(add)
    entries = []
    pos = 0
    while pos < len(payload):
        value = 0
        for n in range(5):
            require(pos < len(payload), 'truncated ULEB32')
            b = payload[pos]; pos += 1
            require(n != 4 or b <= 15, 'ULEB32 overflow')
            value |= (b & 127) << (7*n)
            if not b & 128:
                break
        else:
            raise OracleError('ULEB32 overflow')
        require(value < count, 'addrsig symbol index out of bounds')
        require(len(entries) < MAX_ENTRIES, 'too many addrsig entries')
        entries.append({'index': value})
    fields = ('name', 'type', 'flags', 'addr', 'offset', 'size', 'link', 'info', 'addralign', 'entsize')
    headers = [dict(zip(fields, section), name_hex=names[i].hex()) for i, section in enumerate(sections)]
    return {'section_count': shnum, 'sections': headers, 'symtab_index': si, 'strtab_index': sym[6], 'addrsig_index': ai, 'symbol_count': count, 'symbols': symbols, 'entries': entries}

def read_r2(path, size):
    command = [R2, '-N', '-n', '-q', '-e', 'io.va=false', '-c', 'p8 %d @ 0' % size, str(path)]
    try:
        proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as exc:
        raise OracleError('r2 failed: ' + str(exc)) from exc
    outputs = [bytearray(), bytearray()]
    overflow = [threading.Event(), threading.Event()]
    failed = threading.Event()
    close_failed = threading.Event()

    def drain(stream, output, limit, overflowed):
        try:
            while True:
                chunk = stream.read(min(8192, limit + 1 - len(output)))
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > limit:
                    overflowed.set()
                    proc.kill()
                    break
        except (OSError, ValueError):
            failed.set()
            try:
                proc.kill()
            except OSError:
                pass  # The child may already have exited.
        finally:
            try:
                stream.close()
            except Exception:
                close_failed.set()

    threads = []
    started = []
    error = None
    try:
        for stream, output, limit, overflowed in zip((proc.stdout, proc.stderr), outputs, (2 * size + 2, MAX_STDERR), overflow):
            thread = threading.Thread(target=drain, args=(stream, output, limit, overflowed), daemon=True)
            threads.append(thread)
            thread.start()
            started.append(thread)
        proc.wait(timeout=R2_TIMEOUT)
    except subprocess.TimeoutExpired:
        error = 'r2 timed out'
    except Exception as exc:
        error = 'r2 startup or wait failed: ' + str(exc)
    finally:
        if error:
            try:
                proc.kill()
            except OSError:
                pass
            try:
                proc.wait(timeout=R2_TIMEOUT)
            except (OSError, subprocess.TimeoutExpired):
                error += '; child cleanup failed'
        for thread in started:
            thread.join(timeout=1)
        # Unstarted readers have no owner; do not close a stream while its reader runs.
        for stream in (proc.stdout, proc.stderr)[len(started):]:
            try:
                stream.close()
            except Exception:
                close_failed.set()
    if close_failed.is_set():
        raise OracleError((error + '; ' if error else '') + 'r2 output close failed')
    if error:
        raise OracleError(error)
    require(not overflow[0].is_set(), 'r2 stdout exceeded bounds')
    require(not overflow[1].is_set(), 'r2 stderr exceeded bounds')
    require(not failed.is_set(), 'r2 output read failed')
    require(not any(thread.is_alive() for thread in threads), 'r2 output reader thread did not finish')
    return proc.returncode, bytes(outputs[0]), bytes(outputs[1])

def inspect_file(path):
    path = Path(path).resolve(strict=True)
    require(path.is_file(), 'not a regular file')
    size = path.stat().st_size
    require(52 <= size <= MAX_FILE, 'file size outside bounds')
    returncode, stdout, stderr = read_r2(path, size)
    text = stdout[:-2] if stdout.endswith(b'\r\n') else stdout[:-1] if stdout.endswith(b'\n') else stdout
    require(returncode == 0 and not stderr and re.fullmatch(rb'[0-9a-fA-F]+', text) is not None and len(text) == 2*size, 'r2 byte read failed')
    require(path.stat().st_size == size, 'file size changed during read')
    return decode(bytes.fromhex(text.decode('ascii')))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('object', help='ELF32 RISC-V relocatable object')
    args = parser.parse_args()
    try:
        result = inspect_file(args.object)
    except (OracleError, OSError) as exc:
        print('error: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0

if __name__ == '__main__':
    sys.exit(main())
