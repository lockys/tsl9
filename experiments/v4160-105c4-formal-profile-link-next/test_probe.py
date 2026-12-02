import hashlib, json, struct, subprocess, sys, unittest
from pathlib import Path
from unittest import mock

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ns={'__file__':str(HERE/'probe.py'),'__name__':'probe_test'}
exec(compile((HERE/'probe.py').read_bytes(),ns['__file__'],'exec'),ns)

NAME='tsl9_feature_state_records_provider_105c4'
CLANG=Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
SHA={'manifest':'466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
     'candidate':'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff',
     'owner':'19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3',
     'bin':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
     'clang':'047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
     'ld':'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
LD=CLANG.parent/'ld.lld.exe'
INPUTS={'manifest':ROOT/'src/source-build-manifest.json',
        'candidate':ROOT/'experiments/v4160-new-leaf-turn/leaf.c',
        'owner':ROOT/'src/native/receive/feature_state_records.c',
        'bin':ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',
        'clang':CLANG,'ld':LD}
COMMON=['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-Oz',
        '-mllvm','-enable-machine-outliner=never','-ffreestanding','-fno-builtin',
        '-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables',
        '-mno-relax','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-x']
FIXED=['-ffixed-x'+str(i) for i in list(range(1,10))+list(range(16,32))]
PROFILES={'c':COMMON+['c','-std=c11']+FIXED,
          'cpp':COMMON+['c++','-std=c++17','-fno-exceptions']+FIXED}

def independent(blob, section='.leaf'):
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
    if h[0][:7]!=b'\x7fELF\1\1\1' or h[2]!=243 or h[11]!=40: raise ValueError('identity')
    rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
    tab=rows[h[13]]; names=blob[tab[4]:tab[4]+tab[5]]
    def name(r): return names[r[0]:].split(b'\0',1)[0].decode()
    matches=[(i,r) for i,r in enumerate(rows) if name(r)==section]
    if len(matches)!=1: raise ValueError('leaf')
    idx,leaf=matches[0]
    symbols=[]
    for r in rows:
        if r[1]!=2: continue
        strings=rows[r[6]]; st=blob[strings[4]:strings[4]+strings[5]]
        for off in range(r[4],r[4]+r[5],16):
            no,value,size,info,other,shndx=struct.unpack_from('<IIIBBH',blob,off)
            if st[no:].split(b'\0',1)[0]==NAME.encode(): symbols.append((value,size,info,other,shndx))
    ph=[struct.unpack_from('<8I',blob,h[5]+i*h[9]) for i in range(h[10])]
    return h,leaf,blob[leaf[4]:leaf[4]+leaf[5]],symbols,idx,ph

class OfflineTests(unittest.TestCase):
    def test_direct_probe_exit_both_modes(self):
        for opt in ([],['-O']):
            p=subprocess.run([sys.executable,'-B',*opt,str(HERE/'probe.py')],capture_output=True,text=True,timeout=180)
            self.assertEqual(p.returncode,1,p.stderr)
            r=json.loads(p.stdout)
            self.assertEqual((r['status'],r['passed'],r['checks_passed']),('INCOMPLETE_FAIL_CLOSED',False,True),r.get('error'))
            self.assertEqual(set(r['cases']),{'c','cpp','c_eq5','cpp_eq5'})
            self.assertTrue(r['owner_asm'])
            for lang in ('c','cpp'):
                self.assertEqual(len(r['owner_objects'][lang]['object']['relocations']),115)
                self.assertEqual(len(r['owner_objects'][lang]['object']['symbols']),255)
                self.assertEqual(r['owner_objects'][lang]['target_section_relocations'],[])
                self.assertEqual(r['cases'][lang]['object']['addrsig'][0]['names'],[ns['NAME']])
                self.assertIn(ns['NAME'],r['owner_objects'][lang]['object']['addrsig'][0]['names'])

    def test_actual_subprocess_artifacts_and_order(self):
        for key,path in INPUTS.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),SHA[key])
        manifest=INPUTS['manifest'].read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),SHA['manifest'])
        self.assertEqual(json.loads(manifest)['code_profiles']['queue-consumer-a0-a5'],PROFILES)
        binary=(ROOT/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
        self.assertEqual(hashlib.sha256(binary).hexdigest(),SHA['bin'])
        self.assertEqual(hashlib.sha256(CLANG.read_bytes()).hexdigest(),SHA['clang'])
        ref=binary[0x105c4-0x8000:0x105d0-0x8000]
        seen={}; real=subprocess.run
        def observe(cmd,*args,**kw):
            cmd=list(map(str,cmd))
            if '-c' in cmd:
                out=Path(cmd[-1]); label=out.name
                expected={}
                for lang in ('c','cpp'):
                    expected[lang+'.o']=(lang,'candidate',['-Dleaf='+NAME,'-nostdinc'])
                    expected[lang+'_eq5.o']=(lang,'candidate',['-Dleaf='+NAME,'-nostdinc','-DNEGATIVE'])
                    expected[lang+'-missing.o']=(lang,'candidate',['-Dleaf=missing_leaf','-nostdinc'])
                    expected['owner-'+lang+'.o']=(lang,'owner',[])
                self.assertIn(label,expected)
                self.assertNotIn(label,seen)
                lang,source,extra=expected[label]
                self.assertEqual(Path(cmd[0]),CLANG)
                self.assertEqual(cmd[1:-4],PROFILES[lang]+extra)
                self.assertEqual(cmd[-4],'-c')
                self.assertEqual(Path(cmd[-3]).name, 'owner.c' if source=='owner' else 'leaf.c')
                self.assertEqual(cmd[-2],'-o')
                self.assertEqual(hashlib.sha256(Path(cmd[-3]).read_bytes()).hexdigest(),SHA[source])
                p=real(cmd,*args,**kw)
                self.assertEqual(p.returncode,0,p.stderr)
                seen[label]=(cmd,out.read_bytes())
                return p
            p=real(cmd,*args,**kw)
            if p.returncode==0 and '-o' in cmd:
                out=Path(cmd[cmd.index('-o')+1]); label=out.name
                if label in ('c.elf','cpp.elf','c_eq5.elf','cpp_eq5.elf'):
                    self.assertNotIn(label,seen)
                    seen[label]=(cmd,out.read_bytes())
            return p
        with mock.patch('subprocess.run',side_effect=observe): r=ns['run']()
        self.assertTrue(r['checks_passed'])
        self.assertEqual(r['pins'],{key:SHA[key] for key in ('manifest','candidate','owner','bin')})
        self.assertEqual(r['profiles'],PROFILES)
        self.assertEqual(r['reference'],ref.hex())
        for key,path in INPUTS.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),SHA[key])
        self.assertEqual(set(seen),{'c.o','cpp.o','c_eq5.o','cpp_eq5.o','c-missing.o','cpp-missing.o','owner-c.o','owner-cpp.o','c.elf','cpp.elf','c_eq5.elf','cpp_eq5.elf'})
        for lang in ('c','cpp'):
            ownercc,owner=seen['owner-'+lang+'.o']
            self.assertEqual(r['owner_objects'][lang]['compile']['argv'],ownercc)
            self.assertEqual(r['owner_objects'][lang]['controls'],{'byte':'owner target bytes differ','section_flags':'owner target section metadata','symbol_info':'owner target symbol metadata'})
            h,sec,raw,syms,idx,_=independent(owner,'.text.'+NAME)
            self.assertEqual((h[1],h[2],h[7]),(1,243,1))
            self.assertEqual((sec[1],sec[2],sec[3],sec[5]),(1,6,0,12))
            self.assertEqual(syms,[(0,12,0x12,0,idx)])
            self.assertEqual(raw,ref)
            reported=r['owner_objects'][lang]
            self.assertEqual(reported['target_section'],'.text.'+NAME)
            s=reported['target_symbol']
            self.assertEqual((s['name'],s['value'],s['size'],s['bind'],s['type'],s['other'],s['shndx']),
                             (NAME,0,12,1,2,0,idx))
            observed=next(s for s in reported['object']['sections'] if s['index']==idx)
            self.assertEqual((observed['name'],observed['type'],observed['flags'],observed['addr'],observed['size'],observed['hex']),
                             ('.text.'+NAME,1,6,0,12,raw.hex()))
            self.assertEqual(reported['object']['sha256'],hashlib.sha256(owner).hexdigest())
            changed=bytearray(owner); changed[sec[4]]^=1
            with self.assertRaisesRegex(ValueError,'^owner target bytes differ$'):
                ns['validate_owner'](ns['inspect'](changed,1),ref)
            for field,value in ((4,8),(8,3),(20,11)):
                changed=bytearray(owner); struct.pack_into('<I',changed,h[6]+40*idx+field,value)
                with self.assertRaisesRegex(ValueError,'^owner target section metadata$'):
                    ns['validate_owner'](ns['inspect'](changed,1),ref)
            parsed=ns['inspect'](owner,1)
            symbol=next(s for s in parsed['symbols'] if s['name']==NAME)
            table=parsed['sections'][symbol['table']]
            base=table['offset']+16*symbol['index']
            for field,value in ((8,11),(12,0x02),(12,0x11)):
                changed=bytearray(owner)
                if field==8: struct.pack_into('<I',changed,base+field,value)
                else: changed[base+field]=value
                with self.assertRaisesRegex(ValueError,'^owner target symbol metadata$'):
                    ns['validate_owner'](ns['inspect'](changed,1),ref)
            for suffix in ('','_eq5'):
                label=lang+suffix
                cc,ob=seen[label+'.o']; ld,im=seen[label+'.elf']
                self.assertEqual(r['cases'][label]['compile']['argv'],cc)
                additions=['-Dleaf='+NAME,'-nostdinc']+(['-DNEGATIVE'] if suffix else [])
                self.assertEqual(cc[1:-4],PROFILES[lang]+additions)
                self.assertEqual(cc[-4],'-c'); self.assertEqual(Path(cc[-3]).name,'leaf.c')
                self.assertIn('--no-relax',ld); self.assertEqual(Path(ld[0]),LD)
                for typ,blob in ((1,ob),(2,im)):
                    h,sec,raw,syms,idx,ph=independent(blob)
                    self.assertEqual(h[1],typ); self.assertEqual(h[7],1)
                    self.assertEqual(sec[2],6); self.assertEqual(sec[3],0 if typ==1 else 0x105c4)
                    self.assertEqual(sec[5],12)
                    self.assertEqual(syms,[(0 if typ==1 else 0x105c4,12,0x12,0,idx)])
                    self.assertFalse(any(p[0]==1 for p in ph))
                    self.assertEqual(raw.hex(),'034535006d15133515008280' if suffix else ref.hex())
                    self.assertEqual(r['cases'][label]['object' if typ==1 else 'linked']['sha256'],hashlib.sha256(blob).hexdigest())
                    if typ==2 and not suffix:
                        changed=bytearray(blob); struct.pack_into('<I',changed,h[5],1)
                        with self.assertRaisesRegex(ValueError,'PT_LOAD forbidden'): ns['inspect'](changed,2)
                    if typ==1 and not suffix:
                        comment=next(s for s in r['cases'][label]['object']['sections'] if s['name']=='.comment')
                        changed=bytearray(blob); changed[comment['offset']+1]^=1
                        with self.assertRaisesRegex(ValueError,'whole ELF bytes differ'): ns['validate'](ns['inspect'](changed,1),ref,1)

    def test_corrupted_fresh_owner_cannot_report_success(self):
        real=subprocess.run
        for lang in ('c','cpp'):
            for kind,reason in (('byte','owner target bytes differ'),('flags','owner target section metadata'),('symbol','owner target symbol metadata')):
                def corrupt(cmd,*args,**kw):
                    p=real(cmd,*args,**kw)
                    if p.returncode==0 and '-c' in cmd and Path(cmd[-1]).name=='owner-'+lang+'.o':
                        path=Path(cmd[-1]); blob=bytearray(path.read_bytes())
                        h,sec,_,_,idx,_=independent(blob,'.text.'+NAME)
                        if kind=='byte': blob[sec[4]]^=1
                        elif kind=='flags': struct.pack_into('<I',blob,h[6]+40*idx+8,3)
                        else:
                            parsed=ns['inspect'](blob,1)
                            symbol=next(s for s in parsed['symbols'] if s['name']==NAME)
                            table=parsed['sections'][symbol['table']]
                            blob[table['offset']+16*symbol['index']+12]=0x02
                        path.write_bytes(blob)
                    return p
                with self.subTest(lang=lang,kind=kind), mock.patch('subprocess.run',side_effect=corrupt):
                    with self.assertRaisesRegex(ValueError,'^'+reason+'$'):
                        ns['run']()

    def test_reject_mutations_and_pins(self):
        r=ns['run'](); good=r['cases']['c']['object']
        import copy
        bad=copy.deepcopy(good); next(s for s in bad['sections'] if s['name']=='.leaf')['hex']='00'*12
        with self.assertRaisesRegex(ValueError,'leaf bytes differ'): ns['validate'](bad,bytes.fromhex(r['reference']),1)
        bad=copy.deepcopy(good); bad['sections'].append(dict(bad['sections'][0]))
        with self.assertRaisesRegex(ValueError,'section inventory'): ns['validate'](bad,bytes.fromhex(r['reference']),1)
        with self.assertRaises(ValueError): ns['inspect'](b'\x7fELF',1)
        with mock.patch.dict(ns['PINS'],{'candidate':(ns['PINS']['candidate'][0],'0'*64)}):
            with self.assertRaisesRegex(ValueError,'candidate pin mismatch'): ns['snapshot']()

if __name__=='__main__': unittest.main(verbosity=2)
