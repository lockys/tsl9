#!/usr/bin/env python3
"""Independent, bounded receipt checks; no target code is executed."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'experiments/v4160-105c4-boundary-closure-audit-next'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
BASE = 0x8000  # Assumption, not independently established.
PINS = {
 'manifest': ('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
 'owner': ('src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
 'callback': ('src/native/receive/feature_callback.c', '6de8a0bd3b39b9f9d5fd420fd924ed742b30658c015b1d2644260bca14a695f5'),
 'leaf': ('experiments/v4160-new-leaf-turn/leaf.c', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
 'splitter': ('experiments/v4160-105c4-source-split-replay/verify.py', 'f00f3d5fd4719b802315b9e3002caca9f76dc6ffdc4981ec8a78c219311f81f6'),
 'parser': ('analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py', '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'),
 'bin': (str(BIN.relative_to(ROOT)), '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
}
TOOLS = {'clang.exe':'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe':'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', 'stdint.h':'7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34'}
# Receipt labels, PC, size, corresponding input section/symbol suffix.
SPECS = [
 ('target',0x105c4,12,'tsl9_feature_state_records_provider_105c4'),
 ('boundary',0x105d0,6,'tsl9_feature_state_records_provider_105d0'),
 ('fallthrough',0x105d6,6,'tsl9_feature_state_records_block_105d6'),
 ('fallthrough_next',0x105dc,8,'tsl9_feature_state_records_block_105dc'),
 ('return',0x105e4,4,'tsl9_feature_state_records_block_105e4'),
 ('taken',0x105e8,4,'tsl9_feature_state_records_block_105e8'),
 ('trampoline_b',0x107c6,18,'tsl9_feature_state_records_provider_107c6'),
 ('trampoline_a',0x1083c,12,'tsl9_feature_external_1083c'),
 ('caller_a',0x10944,22,'tsl9_feature_external_10944'),
 ('tail',0x10bbe,4,'tsl9_feature_state_records_block_10bbe'),
 ('caller_b',0x10bde,26,'tsl9_feature_state_records_block_10bde'),
]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def decode(pc, data):
    """Decode only C.JR, C.BNEZ and C.J using RISC-V compressed bit fields."""
    require(len(data) == 2, 'instruction length')
    h = int.from_bytes(data, 'little')
    if h & 0xf07f == 0x8002 and (h >> 7) & 31:
        return ('c.jr', (h >> 7) & 31, None)
    if h & 0xe003 == 0xe001:  # C.BNEZ: imm[8|4:3|7:6|2:1|5]
        imm = ((h >> 12 & 1) << 8 | (h >> 10 & 3) << 3 | (h >> 5 & 3) << 6 | (h >> 3 & 3) << 1 | (h >> 2 & 1) << 5)
        imm -= (imm & 0x100) * 2
        return ('c.bnez', 8 + (h >> 7 & 7), pc + imm)
    if h & 0xe003 == 0xa001:  # C.J: imm[11|4|9:8|10|6|7|3:1|5]
        imm = ((h >> 12 & 1) << 11 | (h >> 11 & 1) << 4 | (h >> 9 & 3) << 8 | (h >> 8 & 1) << 10 | (h >> 7 & 1) << 6 | (h >> 6 & 1) << 7 | (h >> 3 & 7) << 1 | (h >> 2 & 1) << 5)
        imm -= (imm & 0x800) * 2
        return ('c.j', None, pc + imm)
    raise ValueError('unsupported encoding')

TOOL_DIR = r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
WORK_PARENT = r'C:\Users\locky\Documents\projects\tsl9-reversed\experiments\v4160-105c4-boundary-closure-audit-next'
WORK_DIRS = {WORK_PARENT + r'\work-tl6epdip', WORK_PARENT + r'\work-7bw_0x73'}
RELOCS = [
 ('tsl9_feature_state_records_provider_105d0',4,44,'tsl9_feature_state_records_block_105e8'),
 ('tsl9_feature_state_records_block_105d6',4,44,'tsl9_feature_state_records_block_105e4'),
 ('tsl9_feature_state_records_block_105e8',2,45,'tsl9_feature_state_records_block_105e4'),
 ('tsl9_feature_external_10944',8,23,'tsl9_feature_state_records_provider_105c4'),
 ('tsl9_feature_external_10944',12,24,'.Lfeature_state_records_literal_1094c'),
 ('tsl9_feature_external_10944',18,17,'tsl9_feature_external_1083c'),
 ('tsl9_feature_state_records_block_10bbe',0,17,'tsl9_feature_state_records_provider_107c6'),
 ('tsl9_feature_state_records_block_10bde',6,23,'tsl9_feature_state_records_provider_105c4'),
 ('tsl9_feature_state_records_block_10bde',10,24,'.Lfeature_state_records_literal_10be4'),
 ('tsl9_feature_state_records_block_10bde',24,45,'tsl9_feature_state_records_block_10bbe'),
]

def expected_commands(mode):
    common = ['--no-default-config','--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-Oz','-mllvm','-enable-machine-outliner=never','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-relax','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-x']
    common += ['c','-std=c11'] if mode == 'c' else ['c++','-std=c++17','-fno-exceptions']
    common += [f'-ffixed-x{i}' for i in list(range(1,10)) + list(range(16,32))] + ['-nostdinc']
    clang = (TOOL_DIR + r'\clang.exe').replace('\\', '/')
    linker = (TOOL_DIR + r'\ld.lld.exe').replace('\\', '/')
    def compile(source, output, extra):
        return [clang] + common + extra + ['-c',f'<WORK>/{source}.c','-o',f'<WORK>/{mode}/{output}.o']
    def link(layout, inputs, output):
        return [linker,'--no-undefined','--no-relax','--gc-sections','--fatal-warnings','-T',f'<WORK>/{mode}/{layout}-layout.ld','-e','tsl9_feature_external_10944'] + [f'<WORK>/{mode}/{x}.o' for x in inputs] + ['-o',f'<WORK>/{mode}/{output}.elf']
    include = ['-isystem','<WORK>/include','-H']
    leaf = ['-Dleaf=tsl9_feature_state_records_provider_105c4']
    return [compile(x,x,include) for x in ('owner','split','callback')] + [compile('leaf','leaf',leaf), link('original',['owner','callback'],'original'), link('split',['split','callback','leaf'],'split'), link('negative',['split','callback'],'missing'), compile('leaf','negative',leaf + ['-DNEGATIVE']), link('negative',['split','callback','negative'],'negative')]

def validate(receipt, image):
    try:
        return _validate(receipt, image)
    except (KeyError, TypeError, IndexError, AttributeError, OverflowError) as exc:
        raise ValueError('invalid receipt schema') from exc

def _validate(receipt, image):
    require(len(image) == 76800 and digest(image) == PINS['bin'][1], 'image pin')
    require(receipt['status'] == 'INCOMPLETE_FAIL_CLOSED' and receipt['passed'] is False and receipt['selected_checks_passed'] is True, 'status')
    require(receipt['input_sha256'] == {k:v[1] for k,v in PINS.items()}, 'input hashes')
    require(receipt['checked_tool_sha256'] == TOOLS, 'tool hashes')
    progress = receipt['progress']
    require(len(progress) == 4, 'progress count')
    rows = {}
    for row in progress:
        key = (row['mode'], row['case'])
        require(key in {(m,c) for m in ('c','cpp') for c in ('original','split')} and key not in rows, 'row identity')
        sections = row['sections']
        require(len(sections) == len(SPECS), 'section count')
        byname = {s['name']: s for s in sections}
        require(len(byname) == len(SPECS), 'duplicate section')
        for index, (label, addr, size, symbol) in enumerate(SPECS, 1):
            require(label in byname, 'missing section ' + label)
            s = byname[label]
            require(int(s['address'],16) == addr, 'address ' + label)
            data = bytes.fromhex(s['bytes'])
            require(len(data) == size and data == image[addr-BASE:addr-BASE+size], 'bytes ' + label)
            require(s['symbol']['name'] == symbol and int(s['symbol']['value'],16) == addr and type(s['symbol']['section_index']) is int and s['symbol']['section_index'] == index, 'symbol ' + label)
        rows[key] = sections
    require(all([(s['name'], s['address'], s['bytes']) for s in rows[k]] == [(s['name'], s['address'], s['bytes']) for s in rows[('c','original')]] for k in rows), 'row comparison')
    require(len(receipt['cases']) == 6, 'cases schema')
    case_rows = [x for x in receipt['cases'] if 'case' in x]
    require(len(case_rows) == 4, 'case count')
    for case in case_rows:
        key = (case['mode'], case['case'])
        require(key in rows and case['sections'] == rows[key] and case['bytes_matched'] == 122, 'case/progress')
        require(case['elf_negatives'] == ['missing-symtab','dynamic-symtab','null-only-symtab'], 'elf negatives')
        require(case['symbol_negatives'] == [label + ':' + kind for label,_,_,_ in SPECS for kind in ('missing','duplicate','wrong-address','wrong-section')], 'symbol negatives')
    require(len({(x['mode'], x['case']) for x in case_rows}) == 4, 'case identities')
    negative_rows = [x for x in receipt['cases'] if 'case' not in x]
    require(len(negative_rows) == 2 and {x['mode'] for x in negative_rows} == {'c','cpp'}, 'negative row identities')
    relocations = [['.text.' + section, offset, kind, symbol, 0] for section,offset,kind,symbol in RELOCS]
    object_hashes = {'owner':'4d89216f9833471fe75b3112da416d399d5d802e7ad8e66a432374ae85a5bd79','split':'811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5','callback':'1e3967639967c04992458ca0c8dcd2463b658d234c1a994bffaa5f514e9040fd','leaf':'4be6126f10b851cc7729d4579fccb9c66330b5fa604b861881e48e863a8e440c'}
    for row in negative_rows:
        for entries in row['selected_original_and_split_relocations'].values():
            require(all(type(entry[i]) is int for entry in entries for i in (1, 2, 4)), 'relocation numeric types')
        require(row == {'mode':row['mode'], 'negative_checks':['missing-leaf undefined','wrong-target-address','wrong-leaf-constant'], 'object_sha256':object_hashes, 'selected_original_and_split_relocations':{'owner':relocations,'split':relocations}}, 'negative record')
    commands = receipt['commands']
    require(len(commands) == 18, 'command count')
    work = commands[0]['cwd']
    require(work in WORK_DIRS, 'work path')
    for i, cmd in enumerate(commands):
        mode = ('c','cpp')[i // 9]
        require(cmd['cwd'] == work and cmd['temp'] == work, 'command cwd/temp')
        normalize = lambda text: text.replace(work, '<WORK>').replace('\\', '/')
        require(all('<WORK>' not in x for x in cmd['argv']), 'reserved argv placeholder')
        argv = [normalize(x) for x in cmd['argv']]
        require(argv == expected_commands(mode)[i % 9], 'command argv')
        missing = i % 9 == 6
        require(type(cmd['returncode']) is int and cmd['returncode'] == (1 if missing else 0) and cmd['stdout'] == '', 'command status/stdout')
        stderr = cmd['stderr'].replace('\\\\', '\\').replace(work, '<WORK>').replace('\\', '/').replace('\r\n','\n')
        if i % 9 in (0,1,2):
            expected_stderr = '. <WORK>/include/stdint.h\n'
        elif missing:
            expected_stderr = 'ld.lld: error: undefined symbol: tsl9_feature_state_records_provider_105c4\n' + ''.join(f'>>> referenced by split.c\n>>>               <WORK>/{mode}/split.o:({name})\n' for name in ('tsl9_feature_external_10944','tsl9_feature_state_records_block_10bde'))
        else:
            expected_stderr = ''
        require(stderr == expected_stderr, 'command stderr')
    expected = {0x105ce:('c.jr',1,None),0x105d4:('c.bnez',15,0x105e8),0x105da:('c.bnez',14,0x105e4),0x105ea:('c.j',None,0x105e4)}
    for pc, result in expected.items():
        require(decode(pc, image[pc-BASE:pc-BASE+2]) == result, 'decode ' + hex(pc))
    return expected

def main():
    for name,(path,pin) in PINS.items():
        require(digest((ROOT/path).read_bytes()) == pin, 'actual input hash ' + name)
    image = BIN.read_bytes()
    receipts = []
    for filename in ('run-inventory.json','run-optimized.json'):
        receipt = json.loads((OLD/filename).read_text(encoding='utf8'))
        print(filename, 'record checks PASS', validate(receipt,image))
        receipts.append(receipt)
    # Current files are distinct evidence, not authentication of historical execution.
    paths = set()
    for receipt in receipts:
        for cmd in receipt['commands']:
            tool = Path(cmd['argv'][0])
            paths.add((tool.name, tool))
            if tool.name == 'clang.exe':
                paths.add(('stdint.h', tool.parent.parent / 'lib/clang/18/include/stdint.h'))
    failed = False
    for name, path in sorted(paths, key=lambda item: str(item[1])):
        try:
            actual = digest(path.read_bytes())
        except OSError:
            print('current tool UNAVAILABLE', name, path)
            continue
        status = 'PASS' if actual == TOOLS[name] else 'FAIL'
        print('current tool', status, name, path)
        failed |= status == 'FAIL'
    require(not failed, 'current tool hash mismatch')
    print('Current inputs verified; historical command and negative records checked, not replayed or authenticated.')

if __name__ == '__main__':
    main()
