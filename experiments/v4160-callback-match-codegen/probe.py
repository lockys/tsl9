#!/usr/bin/env python3
"""Compile a bounded ordinary-C hypothesis; compare object bytes, not a patch."""
import hashlib, importlib.util, json, os, subprocess, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BIN = ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
MANIFEST = ROOT/'src/source-build-manifest.json'
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
READER = ROOT/'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
# Independent instruction boundaries from the existing bounded decoders, [90cc,9110).
INS = ('b147','b307f402','a697','8847','09c5','b7070400','bc57','8297',
       'b147','b307f402','8545','b3958500','2244','b240','c205','03c5610a',
       'c181','be94','b7070400','23a20400','23a40400','03a3c705','9244','4101','0283')
REF = bytes.fromhex(''.join(INS))

def require(ok, msg):
    if not ok: raise ValueError(msg)

def original(raw, instructions=INS):
    require(len(raw)==76800 and hashlib.sha256(raw).hexdigest()==SHA, 'BIN identity')
    parts = [bytes.fromhex(x) for x in instructions]
    require(all(len(x) in (2,4) and (len(x)==4) == (x[0]&3==3) for x in parts), 'instruction length')
    require(sum(map(len,parts))==68 and b''.join(parts)==REF, 'instruction identity/length')
    data=raw[0x90cc-0x8000:0x9110-0x8000]
    require(len(data)==68 and data==REF, 'original instruction bytes')
    return data

def elf_class():
    spec=importlib.util.spec_from_file_location('elf_reader', READER)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.ELF

def inspect(path, ref):
    require(len(ref)==68 and ref==REF, 'reference identity/length')
    require(Path(path).is_file(), 'missing object')
    e=elf_class()(path)
    require(e.header[0]==1, 'expected ET_REL')
    syms=[s for s in e.symbols if s['name']=='candidate' and s['info']&15==2]
    require(len(syms)==1, 'candidate symbol')
    sym=syms[0]
    require(0 < sym['section'] < len(e.sections), 'symbol section')
    sec=e.sections[sym['section']]; data=e.data(sec)
    require(sym['value']+sym['size']<=len(data), 'symbol extent')
    code=data[sym['value']:sym['value']+sym['size']]
    # ET_REL r_offset is relative to its target section, not the symbol.
    # Unknown types are conservatively blocking anywhere in the same section.
    widths={1:4, 2:8, 16:4, 17:4, 18:8, 19:8, 20:4, 21:4, 22:4,
            23:4, 24:4, 25:4, 26:4, 27:4, 28:4, 44:2, 45:2}
    relevant=[]
    for r in e.relocations:
        target=e.sections[r['section']]
        require(r['offset'] < target['size'], 'relocation offset outside section')
        width=widths.get(r['type'])
        if width is not None:
            require(r['offset']+width <= target['size'], 'relocation extent outside section')
        if r['section']==sec['index'] and (width is None or
                (r['offset'] < sym['value']+sym['size'] and r['offset']+width > sym['value'])):
            relevant.append({**r, 'width':width, 'symbol_relative_offset':r['offset']-sym['value']})
    raw_equal=len(code)==68 and code==ref
    return {'elf_type':'ET_REL', 'sections':e.sections, 'symbol':sym,
            'relocations':e.relocations, 'overlapping_or_unknown_relocations':relevant,
            'machine_bytes':code.hex(), 'length':len(code), 'reference_length':len(ref),
            'raw_byte_equal':raw_equal, 'relocation_free_byte_identical':raw_equal and not relevant,
            'first_difference':next((i for i,(a,b) in enumerate(zip(code,ref)) if a!=b), None)}

def compile_one(lang, out):
    flags=json.loads(MANIFEST.read_text(encoding='utf-8'))['code_profiles']['standard'][lang]
    env={k:v for k,v in os.environ.items() if k.upper() not in {'CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','INCLUDE','SDKROOT','GCC_EXEC_PREFIX','COMPILER_PATH','CCC_OVERRIDE_OPTIONS','CLANG_CONFIG_FILE_SYSTEM_DIR','CLANG_CONFIG_FILE_USER_DIR'}}
    env.update(TEMP=str(out.parent),TMP=str(out.parent),TMPDIR=str(out.parent))
    cmd=[str(CLANG),*flags,'-c',str(HERE/'candidate.c'),'-o',str(out)]
    subprocess.run(cmd,check=True,cwd=out.parent,env=env,capture_output=True,timeout=120)
    require(out.is_file(), 'compiler did not create object')
    return flags

def main():
    ref=original(BIN.read_bytes())
    report={'reference_address':'[0x90cc,0x9110)', 'reference':ref.hex(), 'bin_sha256':SHA,
            'manifest_sha256':hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
            'clang_sha256':hashlib.sha256(CLANG.read_bytes()).hexdigest(), 'results':{}}
    with tempfile.TemporaryDirectory() as tmp:
        for lang in ('c','cpp'):
            obj=Path(tmp)/(lang+'.o'); flags=compile_one(lang,obj)
            report['results'][lang]={'flags':flags, **inspect(obj,ref)}
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
