import hashlib
import json
import pathlib
import struct
import sys

def inspect(path):
    data = pathlib.Path(path).read_bytes()
    assert data[:7] == b"\x7fELF\x01\x01\x01"
    h = struct.unpack_from("<16sHHIIIIIHHHHHH", data, 0)
    assert h[1:3] == (1, 243) and h[4] == 0
    shoff, entsize, number, strindex = h[6], h[11], h[12], h[13]
    assert entsize == 40 and shoff + entsize * number <= len(data)
    sections = [struct.unpack_from("<IIIIIIIIII", data, shoff + i * 40) for i in range(number)]
    def strings(section, index):
        begin = section[4] + index
        assert section[4] <= begin < section[4] + section[5]
        end = data.index(0, begin, section[4] + section[5])
        return data[begin:end].decode("ascii")
    names = [strings(sections[strindex], s[0]) for s in sections]
    undefined, writable, exports, symbols, relocs = [], [], [], {}, []
    for i, s in enumerate(sections):
        if s[1] != 8:
            assert s[4] + s[5] <= len(data)
        if s[2] & 3 == 3 and s[5]:
            writable.append(names[i])
        if s[1] == 2:
            assert s[9] == 16 and s[5] % 16 == 0 and s[6] < number
            rows = []
            for at in range(s[4], s[4] + s[5], 16):
                name, value, size, info, other, section = struct.unpack_from("<IIIBBH", data, at)
                name = strings(sections[s[6]], name)
                rows.append((name, section))
                if name and section == 0:
                    undefined.append(name)
                if name and info >> 4 == 1:
                    exports.append(name)
            symbols[i] = rows
    for i, s in enumerate(sections):
        if s[1] in (4, 9):
            size = 12 if s[1] == 4 else 8
            assert s[9] == size and s[5] % size == 0
            for at in range(s[4], s[4] + s[5], size):
                offset, info = struct.unpack_from("<II", data, at)
                name, section = symbols[s[6]][info >> 8]
                assert section != 0
                relocs.append(dict(section=names[i], offset=offset, type=info & 255,
                                   symbol=name, symbol_defined=True))
    assert not undefined and not writable
    assert set(exports) == {"da_init", "da_recognizes", "da_run", "da_run_pair"}
    assert all(r["type"] == 19 and r["symbol"] == "da_run_pair" for r in relocs)
    return dict(object=str(path), bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                elf_class=32, endian="little", machine="RISC-V", type="ET_REL", entry=0,
                flags=h[7], undefined_symbols=undefined, writable_allocated_sections=writable,
                c_abi_exports=exports, relocations=relocs, passed=True, linked_image=False,
                native_bin=False, original_executed=False, hardware=False)

print(json.dumps(dict(schema="R26-independent-feedback-ELF-readonly",
                      parser_sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
                      results=[inspect(p) for p in sys.argv[1:]], network=False), ensure_ascii=False))

