"""Read-only current-product audit. No compiler, target execution or network.

Success means identities and the stated incomplete state agree. It never means
the firmware can boot, that resident ROM is compatible, or that OTA is safe.
"""
from pathlib import Path
import argparse, hashlib, json, re, struct

HERE = Path(__file__).resolve().parent
DEST = Path('C:/Users/locky/Documents/projects/re-tsl9')
MANIFEST_SHA = '76466902d3d7092657f3edc2a9207f20890770d9cc2c788cd04b74a21efe39e7'
VERIFY_SHA = 'b45c1d454a0ccd76efae1a863275e94ed4a71fcee773bc211dab90d543d21a79'
UND = ['__tsl9_opaque_address_19d10', '__tsl9_rom_entry']

def require(ok, reason):
    if not ok:
        raise AssertionError(reason)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def guarded(path, digest):
    require(sha(path) == digest, 'Input drift: ' + str(path))
    return read(path)

def relative(root, name):
    path = (root / name).resolve()
    require(path.is_relative_to(root.resolve()), 'Member escapes root')
    return path

def elf_facts(path):
    b = Path(path).read_bytes()
    require(b[:7] == b'\x7fELF\x01\x01\x01', 'ELF32 little-endian version1')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', b)
    _, etype, machine, version, entry, phoff, shoff, flags, ehsize, phsize, phnum, shsize, shnum, shstr = h
    require(etype == 1 and machine == 243 and version == 1, 'RISC-V ET_REL expected')
    require(ehsize == 52 and shsize == 40 and shnum > 0 and shstr < shnum, 'ELF header bounds')
    require(shoff + shsize * shnum <= len(b), 'Section table bounds')
    headers = [struct.unpack_from('<IIIIIIIIII', b, shoff+i*shsize) for i in range(shnum)]
    def payload(s):
        start, size = s[4], s[5]
        require(start + size <= len(b), 'Section file bounds')
        return b[start:start+size]
    names = payload(headers[shstr])
    def text_at(pool, start):
        require(start < len(pool), 'String offset')
        end = pool.find(b'\0', start)
        require(end >= 0, 'Terminated ELF string')
        return pool[start:end].decode('utf-8')
    symbols = []
    for s in headers:
        if s[1] != 2:
            continue
        require(s[9] == 16 and s[5] % 16 == 0 and s[6] < shnum, 'Symbol table shape')
        strings = payload(headers[s[6]])
        table = payload(s)
        for off in range(0, len(table), 16):
            name, value, size, info, other, ndx = struct.unpack_from('<IIIBBH', table, off)
            symbols.append(dict(name=text_at(strings, name), value=value, bytes=size,
                                binding=info >> 4, type=info & 15, visibility=other & 3, index=ndx))
    undefined = sorted({s['name'] for s in symbols if s['index'] == 0 and s['binding'] in (1, 2) and s['name']})
    stack = [s for s in symbols if s['name'] == '__tsl9_stack_top']
    require(undefined == UND, 'Exact unresolved providers remain')
    require(len(stack) == 1 and stack[0] == dict(name='__tsl9_stack_top', value=0x20010000,
            bytes=0, binding=1, type=0, visibility=0, index=0xfff1), 'Address-only stack symbol')
    allocated = [s for s in headers if s[2] & 2 and s[5]]
    return dict(path=str(path), bytes=len(b), sha256=sha(path), elf_type='ET_REL', machine='RISC-V',
                entry=entry, program_headers=phnum, allocated_sections=len(allocated),
                allocated_sections_with_nonzero_vma=sum(s[3] != 0 for s in allocated),
                undefined=undefined, stack_symbol=stack[0],
                executable_or_flash_image=False, physical_layout_proved=False)

def capture():
    manifest = guarded(DEST/'export-manifest.json', MANIFEST_SHA)
    require(manifest['round'] == 81 and len(manifest['files']) == 480 and
            manifest['source_model_inputs'] == 292, 'Unchanged R81 product profile')
    for row in manifest['files']:
        path = relative(DEST, row['file'])
        require(path.stat().st_size == row['bytes'] and sha(path) == row['sha256'], 'Product member identity')
    v = guarded(DEST/'verification-r81.json', VERIFY_SHA)
    require(len(v['actual_destination_languages']) == 2, 'Both destination language receipts')
    jobs = []
    for row in v['actual_destination_languages']:
        producer = guarded(row['producer'], row['producer_sha256'])
        audit = guarded(row['audit'], row['audit_sha256'])
        logpath = Path(producer['strict_log'])
        require(sha(logpath) == producer['strict_log_sha256'], 'Original strict-link log identity')
        log = logpath.read_text(encoding='utf-8-sig')
        errors = sorted(re.findall(r'error: undefined symbol: (\S+)', log))
        require(producer['strict_exit'] != 0 and errors == UND, 'Strict link actually failed for both providers')
        require(audit['passed'] and audit['strict_undefined_fatal'] and audit['remaining_UND_count'] == 2,
                'Native receipt classifies expected failure correctly')
        memory = producer['objects']['memory']
        require(sha(memory['path']) == memory['sha256'] == row['memory_sha256'], 'Memory ELF identity')
        facts = elf_facts(Path(memory['path']))
        require(facts['allocated_sections'] == 668 and facts['program_headers'] == 0 and
                facts['allocated_sections_with_nonzero_vma'] == 0, 'Relocatable layout, not a final image')
        jobs.append(dict(mode=row['mode'], producer_sha256=row['producer_sha256'],
                         audit_sha256=row['audit_sha256'], strict_exit=producer['strict_exit'],
                         strict_errors=errors, strict_log_sha256=producer['strict_log_sha256'], memory=facts))
    require(sorted(j['mode'] for j in jobs) == ['c', 'cpp'] and
            jobs[0]['memory']['sha256'] == jobs[1]['memory']['sha256'], 'Two-language identical object')
    return dict(schema='R82-current-product-evidence-v1', integrity_passed=True,
                interpretation='identity and incomplete-state audit only; not firmware readiness',
                destination=str(DEST), product_round=81, product_files=480, model_inputs=292,
                product_manifest_sha256=MANIFEST_SHA, verification_sha256=VERIFY_SHA, jobs=jobs,
                core_sources_changed_this_round=False, compiler_rerun_this_round=False,
                final_executable_produced=False, native_bin=False, target_ready=False, goal_complete=False,
                network=False, target_executed=False, emulation=False, hardware=False)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--patch', action='store_true')
    a = p.parse_args()
    data = capture()
    if a.patch:
        path = HERE/'current-product-evidence.json'
        require(not path.exists(), 'Preserve existing captured evidence')
        body = json.dumps(data, indent=2)+'\n'
        patch = '*** Begin Patch\n*** Add File: '+path.as_posix()+'\n'+''.join('+'+s+'\n' for s in body.splitlines())+'*** End Patch\n'
        print(json.dumps({'patch':patch,'integrity_passed':True,'target_ready':False}))
    else:
        saved = read(HERE/'current-product-evidence.json')
        require(saved == data, 'Current product evidence replay')
        print(json.dumps(dict(integrity_passed=True, product_files=480, model_inputs=292,
                              languages=['c','cpp'], remaining_UND=UND, elf_type='ET_REL',
                              native_bin=False, target_ready=False, goal_complete=False)))
