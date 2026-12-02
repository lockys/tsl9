import json, subprocess, tempfile, unittest
from pathlib import Path
import probe


def fixture(d, reloc=None, prefix=False):
    """Real assembler ET_REL fixture; never used as candidate C evidence."""
    source=d/'fixture.s'; obj=d/'fixture.o'
    lines=['.section .text.fixture,"ax",@progbits']
    if prefix: lines.append('.byte 0,0')
    lines += ['.globl candidate', '.type candidate,@function', 'candidate:',
              '.byte '+','.join(str(b) for b in probe.REF), '.size candidate, .-candidate',
              '.byte 0,0,0,0']
    if reloc is not None: lines.append('.reloc candidate%+d, R_RISCV_32, external' % reloc)
    source.write_text('\n'.join(lines)+'\n',encoding='ascii')
    flags=json.loads(probe.MANIFEST.read_text(encoding='utf-8'))['code_profiles']['standard']['c']
    flags=[f for f in flags if f.startswith(('--target=', '-march=', '-mabi=')) or f=='-mno-relax']
    subprocess.run([str(probe.CLANG),*flags,'-x','assembler','-c',str(source),'-o',str(obj)],check=True,capture_output=True,timeout=120)
    return obj

class ProbeTests(unittest.TestCase):
    def test_identity_and_instruction_negatives(self):
        raw=probe.BIN.read_bytes(); self.assertEqual(len(probe.original(raw)),68)
        b=bytearray(raw); b[0]^=1
        with self.assertRaises(ValueError): probe.original(b)
        for ins in (('0000',)+probe.INS[1:], probe.INS[:-1], ('0300',)+probe.INS[1:]):
            with self.assertRaises(ValueError): probe.original(raw,ins)

    def test_real_compilation(self):
        ref=probe.original(probe.BIN.read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            with self.assertRaises(ValueError): probe.inspect(d/'missing.o',ref)
            for lang in ('c','cpp'):
                obj=d/(lang+'.o'); probe.compile_one(lang,obj)
                result=probe.inspect(obj,ref)
                self.assertEqual(result['length'],len(bytes.fromhex(result['machine_bytes'])))
                self.assertFalse(result['raw_byte_equal'])
                self.assertFalse(result['relocation_free_byte_identical'])
                with self.assertRaises(ValueError): probe.inspect(obj,ref[:-1])

    def test_real_elf_positive_and_mutations(self):
        ref=probe.original(probe.BIN.read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp); obj=fixture(d); elf=probe.elf_class()(obj)
            result=probe.inspect(obj,ref)
            self.assertTrue(result['raw_byte_equal'])
            self.assertTrue(result['relocation_free_byte_identical'])
            sym=result['symbol']; sec=elf.sections[sym['section']]
            table=next(s for s in elf.sections if s['type']==2)
            size_at=table['offset']+16*sym['index']+8
            original=obj.read_bytes(); changed=d/'changed.o'
            for i in range(68):
                b=bytearray(original); b[sec['offset']+sym['value']+i]^=1
                changed.write_bytes(b); r=probe.inspect(changed,ref)
                self.assertFalse(r['raw_byte_equal'],i)
                self.assertFalse(r['relocation_free_byte_identical'],i)
                self.assertEqual(r['first_difference'],i)
            for size in (0,1,67,69,73,0xffffffff):
                b=bytearray(original); b[size_at:size_at+4]=size.to_bytes(4,'little'); changed.write_bytes(b)
                if size>72:
                    with self.assertRaises(ValueError): probe.inspect(changed,ref)
                else:
                    self.assertFalse(probe.inspect(changed,ref)['relocation_free_byte_identical'])
            for etype in (2,3):
                b=bytearray(original); b[16:18]=etype.to_bytes(2,'little'); changed.write_bytes(b)
                with self.assertRaisesRegex(ValueError,'ET_REL'): probe.inspect(changed,ref)

    def test_real_relocation_even_when_raw_equal(self):
        ref=probe.original(probe.BIN.read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for offset,prefix in ((0,False),(64,False),(66,False),(-2,True)):
                obj=fixture(d,offset,prefix); r=probe.inspect(obj,ref)
                self.assertTrue(r['raw_byte_equal'])
                self.assertFalse(r['relocation_free_byte_identical'])
                self.assertEqual(r['overlapping_or_unknown_relocations'][0]['symbol_relative_offset'],offset)
                self.assertEqual(r['overlapping_or_unknown_relocations'][0]['width'],4)
            obj=fixture(d,68); r=probe.inspect(obj,ref)
            self.assertTrue(r['relocation_free_byte_identical'])
            # Unknown relocation types in the same section are conservatively blocking.
            elf=probe.elf_class()(obj); rs=next(s for s in elf.sections if s['type']==4)
            b=bytearray(obj.read_bytes()); b[rs['offset']+4]=255
            bad=d/'bad.o'; bad.write_bytes(b)
            self.assertFalse(probe.inspect(bad,ref)['relocation_free_byte_identical'])
            # Corrupt a real relocation's section-relative offset beyond section extent.
            b=bytearray(obj.read_bytes()); b[rs['offset']:rs['offset']+4]=(0xffffffff).to_bytes(4,'little')
            bad=d/'bad.o'; bad.write_bytes(b)
            with self.assertRaisesRegex(ValueError,'relocation offset'): probe.inspect(bad,ref)

if __name__=='__main__': unittest.main()
