"""Offline, bounded raw-bit evidence; no target execution or disassembler dependency."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {
    BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
    'src/source-manifest.json': '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    'src/native/startup/reset_data.c': '02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec',
    'experiments/tsl9-runtime-reset-clock/src/reset_data.c': '02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec',
    'src/native/startup/reset_memory.c': 'cd2d0975bdab14759f41f096ce89532535544f10373532b0adb5e2e5455ebaf1',
    'src/native/startup/reset_ports.c': '5419c3d669183107771f88231080e517458e757a63868f5971b2db7f14ed9ae8',
}
BASE, TARGET = 0x8000, 0x2000beeb
RAM, RAM_SIZE = 0x20004000, 8790 * 4
RESET = bytes.fromhex('97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe138501089745ff1f938565276377b500232005001105e36db5fe')
LEAF = bytes.fromhex('97170020a38da7e28280')
OTHER = bytes.fromhex('6389e70601499717002083c7d70499cb19478d07238ee10aa38ef10a97170020a38b0702')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def pin(path, data):
    need(hashlib.sha256(data).hexdigest() == PINS[path], 'pin: ' + path)
    if path == BIN:
        need(len(data) == 76800, 'BIN length')


def window(image, pc, expected):
    off = pc - BASE
    need(off >= 0 and off + len(expected) <= len(image), 'window bounds')
    need(image[off:off + len(expected)] == expected, 'window mismatch')


def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def materialize(pc, first, second):
    """Adjacent AUIPC or LUI + ADDI, restricted to same nonzero destination."""
    rd = (first >> 7) & 31
    need(rd != 0 and first & 127 in (0x17, 0x37), 'upper opcode')
    need(second & 0x707f == 0x13 and (second >> 7) & 31 == rd and (second >> 15) & 31 == rd, 'addi')
    upper = first & 0xfffff000
    return ((pc if first & 127 == 0x17 else 0) + upper + signed(second >> 20, 12)) & 0xffffffff


def store_pair(pc, raw):
    """Adjacent AUIPC/LUI and SB/SH/SW: raw candidates, no reachability."""
    if len(raw) != 8:
        return None
    first, second = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little')
    rd = (first >> 7) & 31
    funct3 = (second >> 12) & 7
    if first & 127 not in (0x17, 0x37) or rd == 0 or second & 127 != 0x23 or (second >> 15) & 31 != rd or funct3 not in (0, 1, 2):
        return None
    imm = signed(((second >> 25) << 5) | ((second >> 7) & 31), 12)
    address = ((pc if first & 127 == 0x17 else 0) + (first & 0xfffff000) + imm) & 0xffffffff
    return address, 1 << funct3, (second >> 20) & 31


def load_pair(pc, raw):
    """Adjacent AUIPC/LUI and LBU through its destination register."""
    need(len(raw) == 8, 'load length')
    first, second = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little')
    rd = (first >> 7) & 31
    need(rd != 0 and first & 127 in (0x17, 0x37), 'load upper')
    need(second & 0x707f == 0x4003 and (second >> 15) & 31 == rd, 'load opcode/base')
    return ((pc if first & 127 == 0x17 else 0) + (first & 0xfffff000) + signed(second >> 20, 12)) & 0xffffffff


def jump_pair(pc, raw):
    """Adjacent AUIPC/LUI + JALR using upper destination, raw candidate only."""
    if len(raw) != 8:
        return None
    first, second = int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little')
    base_reg = (first >> 7) & 31
    if first & 127 not in (0x17, 0x37) or base_reg == 0 or second & 0x707f != 0x67 or (second >> 15) & 31 != base_reg:
        return None
    address = ((pc if first & 127 == 0x17 else 0) + (first & 0xfffff000) + signed(second >> 20, 12)) & 0xffffffff
    return address & ~1, (second >> 7) & 31


def scan_jumps(image, base=BASE, target=0xb0b0):
    need(base % 2 == 0, 'unaligned base')
    for off in range(0, len(image) - 7, 2):
        pair = jump_pair(base + off, image[off:off + 8])
        if pair and pair[0] == target:
            yield base + off, pair[1]


def overlaps(address, width, target=TARGET):
    # Do not wrap a memory span at 2**32.
    return 0 <= address <= 0xffffffff and width > 0 and address + width <= 0x100000000 and address <= target < address + width


def scan(image, base=BASE, target=TARGET):
    need(base % 2 == 0, 'unaligned base')
    for off in range(0, len(image) - 7, 2):
        pair = store_pair(base + off, image[off:off + 8])
        if pair and overlaps(pair[0], pair[1], target):
            yield (base + off, *pair)


def in_ram(address):
    return RAM <= address < RAM + RAM_SIZE


def verify_image(image):
    pin(BIN, image)
    window(image, 0x186aa, RESET)
    window(image, 0xb0b0, LEAF)
    window(image, 0xae98, OTHER)
    def pair(at):
        raw = RESET[at - 0x186aa:at - 0x186aa + 8]
        return materialize(at, int.from_bytes(raw[:4], 'little'), int.from_bytes(raw[4:], 'little'))
    need((pair(0x186aa), pair(0x186b2), pair(0x186ba), pair(0x186e2)) == (RAM, 0x20010000, 0x1ab60, RAM + RAM_SIZE), 'reset endpoints')
    need(store_pair(0xb0b0, LEAF[:8]) == (TARGET, 1, 10), 'leaf address')
    need(load_pair(0xae9e, OTHER[6:14]) == TARGET, 'other load address')
    need(store_pair(0xaeb4, OTHER[28:36]) == (TARGET, 1, 0), 'other store address')
    need(in_ram(TARGET) and TARGET - RAM == 0x7eeb, 'carrier offset')
    need(in_ram(RAM) and in_ram(RAM + RAM_SIZE - 1) and not in_ram(RAM - 1) and not in_ram(RAM + RAM_SIZE), 'carrier boundaries')
    need(store_pair(0xb0b2, LEAF[:8])[0] != TARGET and load_pair(0xaea0, OTHER[6:14]) != TARGET, 'wrong PC accepted')
    need(overlaps(TARGET - 3, 4) and not overlaps(TARGET - 4, 4) and not overlaps(TARGET + 1, 1), 'store boundaries')
    word = TARGET & ~3
    need(0x20004080 <= word and word + 4 <= RAM + RAM_SIZE and (word - 0x20004080) % 4 == 0, 'zero word')
    return list(scan(image))


def verify_sources():
    contents = {}
    for path in PINS:
        if path == BIN:
            continue
        data = (ROOT / path).read_bytes()
        pin(path, data)
        contents[path] = data
    source = json.loads(contents['src/source-manifest.json'])
    build = json.loads(contents['src/source-build-manifest.json'])
    dest = 'src/native/startup/reset_data.c'
    origin = 'experiments/tsl9-runtime-reset-clock/src/reset_data.c'
    for manifest in (source, build):
        rows = [r for r in manifest['files'] if r['destination'] == dest]
        need(len(rows) == 1 and rows[0]['sha256'] == PINS[dest], 'manifest data identity')
        units = [r for r in manifest['native_units'] if r['curated_unit'] == dest]
        need(len(units) == 1 and units[0]['name'] == 'startup-data' and units[0]['profile'] == 'runtime-reset', 'manifest unit')
    row = next(r for r in source['files'] if r['destination'] == dest)
    need(row['origin'] == origin and row['origin_sha256'] == PINS[origin] and row['replacements'] == [], 'origin identity')
    need(contents[dest] == contents[origin], 'origin bytes')


def main():
    verify_sources()
    image = (ROOT / BIN).read_bytes()
    hits = verify_image(image)
    print('pinned source/manifests/BIN; reset, leaf and 0xae98 windows match')
    print('carrier [0x20004000,0x2000c958), target offset 0x7eeb; zero word 0x2000bee8')
    print('raw adjacent AUIPC/LUI + store candidates (pc,address,width,rs2):')
    for hit in hits:
        print('  ' + ' '.join(hex(x) for x in hit))
    jumps = list(scan_jumps(image))
    print('raw adjacent AUIPC/LUI + JALR to 0xb0b0:', jumps)


if __name__ == '__main__':
    main()
