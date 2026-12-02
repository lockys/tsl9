from pathlib import Path
import hashlib, os, re, runpy, subprocess, tempfile

here = Path(__file__).resolve().parent
root = here.parents[1]
fw = root / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
data = fw.read_bytes()
def need(ok, msg):
    if not ok: raise RuntimeError(msg)
need(len(data) == 76800 and hashlib.sha256(data).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN identity')
expected = bytes.fromhex('938741059c4303c74700218b01cb03c747005d9b2382e700efe05fd00145ef303fdd')
start, end, base = 0x1441c, 0x1443e, 0x8000
def span_ok(b):
    lo, hi = start-base, end-base
    return len(expected) == end-start == 34 and len(b) >= hi and b[lo:hi] == expected
need(span_ok(data), 'reference span/bounds')
need(not span_ok(data[:end-base-1]), 'truncation guard')
for i in range(34):
    for bit in range(8):
        changed = bytearray(data); changed[start-base+i] ^= 1 << bit
        need(not span_ok(changed), 'bit flip guard')
source_raw = (root / 'experiments/tsl9-v4160-startup/src/gatt_ingress_native.c').read_bytes()
def pinned_source(raw):
    need(hashlib.sha256(raw).hexdigest() == 'b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08', 'source raw SHA-256')
    return raw.decode('utf-8').replace('\r\n', '\n')
source = pinned_source(source_raw)
rows = [(0x1441c,4),(0x14420,2),(0x14422,4),(0x14426,2),(0x14428,2),(0x1442a,4),(0x1442e,2),(0x14430,4),(0x14434,4),(0x14438,2),(0x1443a,4)]
pos = start
source_pos = 0
for address, size in rows:
    need(address == pos, 'instruction coverage')
    pattern = r'"\.' + str(size) + r'byte 0x([0-9a-f]+) # original PC 0x' + format(address,'x') + r'\\n"'
    matches = list(re.finditer(pattern, source))
    need(len(matches) == 1 and matches[0].start() >= source_pos and int(matches[0].group(1),16).to_bytes(size,'little') == data[address-base:address-base+size], 'original instruction/order ' + hex(address))
    source_pos = matches[0].end()
    pos += size
need(pos == end, 'half-open end')
relocations = ((0x14428, 2, 'cb01', 'R_RISCV_RVC_BRANCH', '.Lgatt_ingress_00014438'),
               (0x14434, 4, 'd05fe0ef', 'R_RISCV_JAL', '__tsl9v4160_call_13138'),
               (0x1443a, 4, 'dd3f30ef', 'R_RISCV_JAL', '__tsl9v4160_call_820c'))
def relocation_parts(row):
    pc, size, value, kind, target = row
    label = '.Lgatt_ingress_%08x' % pc
    return ('"%s:\\n"' % label, '".%dbyte 0x%s # original PC 0x%x\\n"' % (size, value, pc),
            '".reloc %s,%s,%s\\n"' % (label, kind, target))
def check_relocations(text):
    # Strip C comments, not comment-looking text inside string or character literals.
    tokens = r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*[\s\S]*?\*/|//[^\n]*'
    text = re.sub(tokens, lambda m: re.sub(r'[^\n]', ' ', m.group())
                  if m.group().startswith(('/',)) else m.group(), text)
    for row in relocations:
        parts = relocation_parts(row)
        pattern = r'(?m)^[ \t]*' + r'[ \t]*\n[ \t]*'.join(map(re.escape, parts)) + r'[ \t]*$'
        need(len(re.findall(pattern, text)) == 1, 'relocation anchor ' + hex(row[0]))
check_relocations(source)
# These edits must fail at the raw identity boundary, before any textual parsing.
for row in relocations:
    parts = relocation_parts(row)
    block = '\n'.join(parts)
    # Preserve the original indentation when locating the contiguous three lines.
    pattern = r'(?m)^([ \t]*)' + r'[ \t]*\n[ \t]*'.join(map(re.escape, parts)) + r'[ \t]*$'
    matches = list(re.finditer(pattern, source))
    need(len(matches) == 1, 'raw negative setup')
    match = matches[0]; block = match.group()
    instruction = parts[1]
    variants = (source[:match.start()] + '#if 0\n' + block + '\n#endif' + source[match.end():],
                source[:match.start()] + source[match.end():] + '\n#if 0\n' + block + '\n#endif\n',
                source[:match.start()] + block.replace(instruction, '/* '+instruction+' */') + source[match.end():])
    for changed in variants:
        try: pinned_source(changed.replace('\n', '\r\n').encode('utf-8') if b'\r\n' in source_raw else changed.encode('utf-8'))
        except RuntimeError as exc: need(str(exc) == 'source raw SHA-256', 'raw negative reason')
        else: raise RuntimeError('source raw negative accepted')
for row in relocations:
    label, instruction, reloc = relocation_parts(row)
    need(source.count(reloc) == 1, 'relocation mutation setup ' + hex(row[0]))
    for name, replacement in (('delete', ''), ('move', ''), ('comment', '/* '+reloc+' */'),
                              ('label', reloc.replace('000%x' % row[0], '0001441c')),
                              ('type', reloc.replace(row[3], 'R_RISCV_NONE')),
                              ('target', reloc.replace(row[4], '__wrong_target'))):
        changed = source.replace(reloc, replacement, 1)
        if name == 'move': changed += '\n' + reloc + '\n'
        try:
            check_relocations(changed)
        except RuntimeError as exc:
            need(str(exc) == 'relocation anchor ' + hex(row[0]), 'relocation negative reason ' + name)
        else:
            raise RuntimeError('relocation negative accepted ' + name + ' ' + hex(row[0]))
print('relocation anchors: deletion, movement and replacement negatives rejected')
# Decode signed RVC branch and RISC-V J immediates independently of relocation labels.
def signed(v, bits): return v-(1<<bits) if v & (1<<(bits-1)) else v
h = int.from_bytes(data[0x14428-base:0x1442a-base],'little')
imm = ((h>>12&1)<<8)|((h>>10&3)<<3)|((h>>5&3)<<6)|((h>>3&3)<<1)|((h>>2&1)<<5)
need(0x14428 + signed(imm,9) == 0x14438, 'branch target')
for pc,target in ((0x14434,0x13138),(0x1443a,0x820c)):
    w=int.from_bytes(data[pc-base:pc-base+4],'little')
    imm=((w>>31&1)<<20)|((w>>21&1023)<<1)|((w>>20&1)<<11)|((w>>12&255)<<12)
    need(w&127 == 0x6f and pc+signed(imm,21)==target, 'jal target')

guard=runpy.run_path(str(root/'experiments/tsl9-v4160-flash-register-prefix/verify_host.py'))
model=(here/'model.c').read_text()
mutations=[('first & 8u','first & 4u', 'failure x=4 y=0 log=RRWAB value=0 reads=2\n'),('second & 0xf7u','first & 0xf7u', 'failure x=8 y=1 log=RRWA!B value=0 reads=2\n'),('second & 0xf7u','second | 8u', 'failure x=8 y=0 log=RRWA!B value=8 reads=2\n'),('cb->call13138(cb->context);','(void)cb;', 'failure x=8 y=0 log=RRWB value=0 reads=2\n'),('cb->read4(cb->context);\n        cb->write4','first;\n        cb->write4', 'failure x=8 y=0 log=RWAB value=0 reads=1\n')]
with tempfile.TemporaryDirectory(prefix='semantic-1441c-') as tmp:
    td=Path(tmp)
    for mode in ('c','cpp'):
        cc,env,msvc=guard['host_tools'](root).compiler_for(mode)
        for i in range(len(mutations)+1):
            code=model
            if i:
                old,new,_=mutations[i-1]; need(code.count(old)==1,'mutation anchor'); code=code.replace(old,new)
            src=td/('variant.cpp' if mode=='cpp' else 'variant.c'); src.write_text(code)
            exe=td/'host-test.exe'
            if msvc:
                cmd=[str(cc),'/nologo','/W4','/TP' if mode=='cpp' else '/TC','/std:c++17' if mode=='cpp' else '/std:c11','/I'+str(here),str(src),str(here/'test.c'),'/Fe:'+str(exe)]
            else:
                cmd=[str(cc),'-x','c++' if mode=='cpp' else 'c','-std=c++17' if mode=='cpp' else '-std=c11','-Wall','-Wextra','-I',str(here),str(src),str(here/'test.c'),'-o',str(exe)]
            subprocess.run(cmd,cwd=td,env=env,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            guard['host_executable'](exe)
            result=subprocess.run([str(exe)],cwd=td,env=env,capture_output=True,text=True)
            need((result.returncode==0 and result.stdout == '65536 synthetic input pairs passed\n' and not result.stderr) if not i else (result.returncode==1 and not result.stdout and result.stderr == mutations[i-1][2]), mode+' variant '+str(i)+': '+result.stderr)
        print(mode, '65536 pairs passed; five compiled mutants rejected')
    # Compile each translation unit separately, then link across languages in both directions.
    def compile_obj(mode, src, obj, include):
        cc, env, msvc = guard['host_tools'](root).compiler_for(mode)
        if msvc:
            cmd = [str(cc), '/nologo', '/W4', '/TP' if mode == 'cpp' else '/TC',
                   '/std:c++17' if mode == 'cpp' else '/std:c11', '/I'+str(include),
                   '/c', str(src), '/Fo'+str(obj)]
        else:
            cmd = [str(cc), '-x', 'c++' if mode == 'cpp' else 'c',
                   '-std=c++17' if mode == 'cpp' else '-std=c11', '-Wall', '-Wextra',
                   '-I', str(include), '-c', str(src), '-o', str(obj)]
        subprocess.run(cmd, cwd=td, env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return cc, env, msvc
    def link(cc, env, msvc, objects, exe):
        cmd = ([str(cc), '/nologo'] + list(map(str, objects)) + ['/Fe:'+str(exe)] if msvc else
               [str(cc)] + list(map(str, objects)) + ['-o', str(exe)])
        return subprocess.run(cmd, cwd=td, env=env, capture_output=True, text=True)
    objs = {}
    for mode in ('c', 'cpp'):
        for name in ('model', 'test'):
            obj = td/(name+'-'+mode+'.obj')
            compile_obj(mode, here/(name+'.c'), obj, here)
            objs[mode, name] = obj
    cc, env, msvc = guard['host_tools'](root).compiler_for('cpp')
    for model_mode, caller_mode in (('c','cpp'), ('cpp','c')):
        exe = td/('mixed-'+model_mode+'.exe')
        result = link(cc, env, msvc, [objs[model_mode, 'model'], objs[caller_mode, 'test']], exe)
        need(result.returncode == 0, 'mixed link '+model_mode+': '+result.stdout+result.stderr)
        guard['host_executable'](exe)
        result = subprocess.run([str(exe)], cwd=td, env=env, capture_output=True, text=True)
        need(result.returncode == 0 and '65536' in result.stdout, 'mixed execution '+model_mode)
    # A caller built against a header without C linkage must fail specifically on continuation.
    bad = td/'bad'; bad.mkdir()
    header = (here/'model.h').read_text().replace('#ifdef __cplusplus\nextern "C" {\n#endif\n', '').replace('#ifdef __cplusplus\n}\n#endif\n', '')
    need(header != (here/'model.h').read_text(), 'bad header mutation')
    (bad/'model.h').write_text(header)
    (bad/'test.c').write_text((here/'test.c').read_text())
    badobj = td/'bad-caller.obj'
    compile_obj('cpp', bad/'test.c', badobj, bad)
    result = link(cc, env, msvc, [objs['c', 'model'], badobj], td/'bad.exe')
    output = result.stdout + result.stderr
    def continuation_diagnostic(text):
        # Match a complete diagnostic line, never independent symbol/error substrings.
        patterns = (r'.*\berror LNK2019: [^\r\n]*"unsigned int __cdecl continuation\(struct callbacks const \*\)" \(\?continuation@@YAIPEBUcallbacks@@@Z\)[^\r\n]+',
                    r'.*\b(?:ld(?:\.lld)?(?:\.exe)?|lld-link(?:\.exe)?): error: undefined symbol: (?:continuation\(callbacks const\*\)|_Z12continuationPK9callbacks)',
                    r'.*: undefined reference to [`\u2018\'](?:continuation\(callbacks const\*\)|_Z12continuationPK9callbacks)[\'\u2019]')
        return any(re.fullmatch(p, line.strip()) for line in text.splitlines() for p in patterns)
    for valid in ('ld.lld: error: undefined symbol: continuation(callbacks const*)',
                  "test.o: undefined reference to `continuation(callbacks const*)'",
                  'bad.obj : error LNK2019: unresolved external symbol "unsigned int __cdecl continuation(struct callbacks const *)" (?continuation@@YAIPEBUcallbacks@@@Z) referenced in function main'):
        need(continuation_diagnostic(valid), 'synthetic expected diagnostic rejected')
    for fake in ('undefined symbol: other\ncontinuation(callbacks const*)',
                 'ld.lld: error: undefined symbol: other\nreferenced by continuation(callbacks const*)',
                 'bad.obj : error LNK2019: unresolved external symbol other referenced in function continuation',
                 'warning: undefined symbol: continuation(callbacks const*)',
                 'ld.lld: error: undefined symbol: continuation(callbacks const*)_other'):
        need(not continuation_diagnostic(fake), 'synthetic wrong diagnostic accepted')
    need(result.returncode != 0 and continuation_diagnostic(output),
         'missing extern C must fail on undefined C++ continuation: '+output)
    print('mixed C/C++ links passed both directions; missing extern C rejected by linker')
print('pinned BIN, 34-byte bounds, instruction bytes, targets, truncation and 272 bit flips passed')
