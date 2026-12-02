"""Compile only the reconstructed source; inspect resulting ET_REL, never execute it."""
import argparse
import hashlib
import json
import pathlib
import struct
import subprocess
import uuid


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def name_at(blob, offset):
    end = blob.index(b"\0", offset)
    return blob[offset:end].decode("ascii")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=pathlib.Path, required=True)
    parser.add_argument("--cpp", action="store_true")
    args = parser.parse_args()
    root = args.source_root.resolve()
    tools = pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
    compiler = tools / "clang.exe"
    readelf = tools / "llvm-readelf.exe"
    guarded = [root / "src/ble_lifecycle.c", root / "src/ble_lifecycle.h", root / "src/ble_transport.h", root / "src/dnd_actions.h", pathlib.Path(__file__).resolve(), compiler, readelf]
    before = {str(path): digest(path) for path in guarded}
    build = pathlib.Path(__file__).resolve().parent / ("native-cpp" if args.cpp else "native-c")
    build.mkdir(exist_ok=True)
    obj = build / ("independent-" + uuid.uuid4().hex + ".o")
    flags = ["--target=riscv32-unknown-elf", "-march=rv32imac", "-mabi=ilp32", "-mno-relax", "-ffreestanding", "-fno-builtin", "-fno-stack-protector", "-fno-unwind-tables", "-fno-asynchronous-unwind-tables", "-fno-pic", "-Oz", "-Wall", "-Wextra", "-Werror"]
    flags += ["-x", "c++", "-std=c++17", "-fno-exceptions", "-fno-rtti"] if args.cpp else ["-x", "c", "-std=c11"]
    compile_result = subprocess.run([str(compiler), *flags, "-c", str(root / "src/ble_lifecycle.c"), "-o", str(obj)], capture_output=True, text=True, timeout=30, check=False)
    assert compile_result.returncode == 0, compile_result.stderr[:2000]
    data = obj.read_bytes()
    header = struct.unpack_from("<16sHHIIIIIHHHHHH", data)
    assert header[0][:7] == b"\x7fELF\x01\x01\x01"
    assert header[1] == 1 and header[2] == 243 and header[4] == 0
    assert header[7] == 1
    shoff, shsize, shnum, shstr = header[6], header[11], header[12], header[13]
    assert shsize == 40 and shstr < shnum and shoff + shsize * shnum <= len(data)
    sections = [struct.unpack_from("<10I", data, shoff + i * shsize) for i in range(shnum)]
    strings = sections[shstr]
    section_names = [name_at(data, strings[4] + section[0]) for section in sections]
    symbols = {}
    undefined, exports, writable = [], [], []
    for index, section in enumerate(sections):
        assert section[1] == 8 or section[4] + section[5] <= len(data)
        if section[2] & 3 == 3 and section[5]:
            writable.append(section_names[index])
        if section[1] != 2:
            continue
        assert section[9] == 16 and section[6] < shnum
        linked = sections[section[6]]
        table = []
        for off in range(section[4], section[4] + section[5], 16):
            symbol = struct.unpack_from("<IIIBBH", data, off)
            symbol_name = name_at(data, linked[4] + symbol[0])
            table.append((symbol_name, symbol[5]))
            if symbol_name and not symbol[5]:
                undefined.append(symbol_name)
            if symbol_name and symbol[3] >> 4 == 1:
                exports.append(symbol_name)
        symbols[index] = table
    relocations = []
    for index, section in enumerate(sections):
        if section[1] not in (4, 9):
            continue
        entry_size = 12 if section[1] == 4 else 8
        assert section[9] == entry_size and section[5] % entry_size == 0
        for off in range(section[4], section[4] + section[5], entry_size):
            place, info = struct.unpack_from("<II", data, off)
            symbol_name, defined = symbols[section[6]][info >> 8]
            relocations.append({"section": section_names[index], "offset": place, "type": info & 255, "symbol": symbol_name, "defined": bool(defined)})
    assert not undefined and not writable, {"undefined": undefined, "writable_allocated": writable}
    assert set(exports) == {"bl_init", "bl_advertise", "bl_registration", "bl_state", "bl_parameters"}
    assert all(row["defined"] for row in relocations)
    elf_check = subprocess.run([str(readelf), "-h", "-r", "-s", str(obj)], capture_output=True, text=True, timeout=15, check=False)
    assert elf_check.returncode == 0 and "bl_init" in elf_check.stdout and "bl_advertise" in elf_check.stdout and "bl_registration" in elf_check.stdout and "bl_state" in elf_check.stdout and "bl_parameters" in elf_check.stdout
    after = {str(path): digest(path) for path in guarded}
    assert before == after
    print(json.dumps({"suite": "r29-independent-state-rv32-cpp" if args.cpp else "r29-independent-state-rv32-c", "pass": True, "compiler": str(compiler), "flags": flags, "source_tool_sha256": before, "guards_unchanged": True, "object": str(obj), "object_sha256": digest(obj), "object_bytes": len(data), "elf_class": 32, "elf_type": "ET_REL", "machine": "RISC-V", "entry": 0, "elf_flags": header[7], "exports": exports, "undefined": undefined, "writable_allocated": writable, "relocations": relocations, "readelf_corroborated": True, "readelf_output_sha256": hashlib.sha256(elf_check.stdout.encode()).hexdigest(), "original_executed": False, "network": False, "hardware": False, "linked_image": False, "native_bin": False, "device_abi_verified": False}, separators=(",", ":")))


if __name__ == "__main__":
    main()
