import hashlib, io, json, os, shutil, struct, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ns = {'__file__':str(HERE/'replay.py'), '__name__':'replay_test'}
exec(compile((HERE/'replay.py').read_bytes(), ns['__file__'], 'exec'), ns)
N = 'tsl9_feature_state_records_provider_105c4'
REFERENCE = bytes.fromhex('034535007115133515008280')
ELF_PINS = {1:'4be6126f10b851cc7729d4579fccb9c66330b5fa604b861881e48e863a8e440c', 2:'fe4b3f31080ee42012ff0ce963d7f5a8a75804ada7232c3b8718bf1d00976988'}
# Independent literals: do not derive expected paths or digests from the probe.
EXPECTED_PINS = {
    'manifest': ('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
    'candidate': ('experiments/v4160-new-leaf-turn/leaf.c', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
    'owner': ('src/native/receive/feature_state_records.c', '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'),
    'bin': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
}
EXPECTED_TOOLS = {
    'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
    'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f',
}
COMMON = ['--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-Oz','-mllvm','-enable-machine-outliner=never','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-relax','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-x']
FIXED = ['-ffixed-x'+str(i) for i in list(range(1,10))+list(range(16,32))]
PROFILES = {'c':COMMON+['c','-std=c11']+FIXED, 'cpp':COMMON+['c++','-std=c++17','-fno-exceptions']+FIXED}
# Controlled wrong-source model: never read an unpublished experimental candidate.
WRONG_SOURCE = b'unsigned leaf(const volatile unsigned char *p) { return p[3] == 5; }\n'
# Preserve the real file reader even when a test injects read failures into the probe.
READ_BYTES = Path.read_bytes
CLI_NO_TOOLS = ("import runpy, subprocess, sys; "
                "subprocess.run = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('unexpected tool subprocess')); "
                "sys.argv = [sys.argv[1], '--unknown']; runpy.run_path(sys.argv[0], run_name='__main__')")


def locate(blob, section):
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',blob)
    rows=[struct.unpack_from('<10I',blob,h[6]+40*i) for i in range(h[12])]
    names=rows[h[13]]; table=blob[names[4]:names[4]+names[5]]
    matches=[(i,r) for i,r in enumerate(rows) if table[r[0]:].split(b'\0',1)[0].decode()==section]
    if len(matches)!=1: raise ValueError('section count')
    i,r=matches[0]
    sym=next(row for row in rows if row[1]==2)
    st=rows[sym[6]]; strings=blob[st[4]:st[4]+st[5]]
    found=[]
    for j in range(sym[5]//16):
        record=struct.unpack_from('<IIIBBH',blob,sym[4]+16*j)
        if strings[record[0]:].split(b'\0',1)[0]==N.encode(): found.append((j,record))
    if len(found)!=1: raise ValueError('symbol count')
    return h,i,r,sym,found[0]


class Tests(unittest.TestCase):
    def setUp(self):
        self.assert_pin_tables()
        self.real_run = subprocess.run
        patcher = mock.patch('subprocess.run', side_effect=self.guarded_run)
        patcher.start()
        self.addCleanup(patcher.stop)

    def guarded_run(self, argv, *args, **kwargs):
        self.assert_pin_tables()
        cmd = list(map(str, argv))
        # The CLI child replaces subprocess.run before loading the probe.
        if cmd[0] == sys.executable:
            self.assertEqual(cmd[1:], ['-B'] + (['-O'] if '-O' in cmd else []) + ['-c', CLI_NO_TOOLS, str(HERE/'replay.py')])
            self.assertIs(kwargs.get('stdin'), subprocess.DEVNULL)
        else:
            env = kwargs.get('env')
            self.assertIsNotNone(env)
            value = env.get('TSL9_NDK_BIN')
            self.assertTrue(value, 'TSL9_NDK_BIN must be provided')
            current = os.environ.get('TSL9_NDK_BIN')
            self.assertTrue(current, 'TSL9_NDK_BIN must be provided')
            self.assertEqual(Path(value), Path(current))
            tools = Path(value)
            self.assertTrue(tools.is_absolute() and tools.is_dir(), 'TSL9_NDK_BIN must be an absolute existing directory')
            self.assertIn(cmd[0], [str(tools/name) for name in EXPECTED_TOOLS])
            self.assertIs(kwargs.get('stdin'), subprocess.DEVNULL)
            for name, (rel, digest) in EXPECTED_PINS.items():
                try:
                    raw = READ_BYTES(ROOT/rel)
                except OSError as exc:
                    self.fail('input unreadable: '+name+': '+str(exc))
                self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, name+' pin mismatch')
            mismatches = [name for name, digest in EXPECTED_TOOLS.items()
                          if hashlib.sha256(READ_BYTES(tools/name)).hexdigest() != digest]
            self.assertFalse(mismatches, 'tool pin mismatch: '+', '.join(mismatches))
        return self.real_run(argv, *args, **kwargs)

    def assert_pin_tables(self):
        self.assertEqual(ns['PINS'], EXPECTED_PINS)
        self.assertEqual(ns['TOOL_PINS'], EXPECTED_TOOLS)
        self.assertEqual((ns['NAME'], ns['ADDR'], ns['REFERENCE']), (N, 0x105c4, REFERENCE))
        self.assertEqual((ns['OBJECT_SHA'], ns['IMAGE_SHA']), (ELF_PINS[1], ELF_PINS[2]))

    def tool_dir(self):
        value = os.environ.get('TSL9_NDK_BIN')
        self.assertTrue(value, 'tests require TSL9_NDK_BIN')
        directory = Path(value)
        self.assertTrue(directory.is_absolute() and directory.is_dir(), 'TSL9_NDK_BIN must be an absolute existing directory')
        return directory

    def test_pin_tables(self):
        self.assert_pin_tables()
        for table, expected in (('PINS', EXPECTED_PINS), ('TOOL_PINS', EXPECTED_TOOLS)):
            for key, value in expected.items():
                changed = dict(expected)
                changed[key] = (value[0], '0'*64) if table == 'PINS' else '0'*64
                with self.subTest(table=table, key=key), mock.patch.dict(ns, {table:changed}):
                    with self.assertRaises(AssertionError): self.assert_pin_tables()
            for change in ('missing', 'extra', 'path'):
                changed = dict(expected)
                key = next(iter(changed)); value = changed.pop(key)
                if change == 'extra': changed[key] = value; changed['unexpected'] = value
                if change == 'path':
                    if table == 'PINS': changed[key] = ('wrong/path', value[1])
                    else: changed['wrong-tool'] = value
                with self.subTest(table=table, change=change), mock.patch.dict(ns, {table:changed}):
                    with self.assertRaises(AssertionError): self.assert_pin_tables()

    def test_live_build_and_raw_guard(self):
        self.assert_pin_tables()
        tools=self.tool_dir()
        for name,digest in EXPECTED_TOOLS.items():
            self.assertEqual(hashlib.sha256((tools/name).read_bytes()).hexdigest(),digest)
        actual={}; real=subprocess.run
        def capture(argv,*args,**kwargs):
            cmd=list(map(str,argv)); out=Path(cmd[cmd.index('-o')+1])
            self.assertIs(kwargs['stdin'],subprocess.DEVNULL)
            self.assertEqual(kwargs['env']['TSL9_NDK_BIN'],str(tools))
            if '-c' in cmd:
                src=Path(cmd[cmd.index('-c')+1])
                key='owner' if src.name=='owner.c' else 'candidate'
                self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),EXPECTED_PINS[key][1])
            else:
                self.assertEqual(Path(cmd[cmd.index('-T')+1]).read_text(encoding='ascii'),'PHDRS { none PT_NULL; }\nSECTIONS { .leaf 0x105c4 : { KEEP(*(.leaf)) } :none }\n')
            p=real(argv,*args,**kwargs)
            self.assertEqual((p.returncode,p.stdout,p.stderr),(0,b'',b''))
            self.assertNotIn(out.name,actual)
            actual[out.name]=(cmd,out.read_bytes())
            return p
        with mock.patch('subprocess.run',side_effect=capture): report=ns['run']()
        self.assertEqual((report['status'],report['passed'],report['checks_passed']),('INCOMPLETE_FAIL_CLOSED',False,True))
        self.assertEqual(set(actual),{m+s for m in ('c','cpp') for s in ('.o','.elf','-negative.o','-negative.elf')} | {'owner-c.o','owner-cpp.o'})
        manifest=json.loads((ns['ROOT']/EXPECTED_PINS['manifest'][0]).read_bytes())
        self.assertEqual(manifest['code_profiles']['queue-consumer-a0-a5'],PROFILES)
        for mode in ('c','cpp'):
            for suffix in ('', '-negative'):
                cc,blob=actual[mode+suffix+'.o']; link,image=actual[mode+suffix+'.elf']
                self.assertEqual(cc[0],str(tools/'clang.exe'))
                self.assertEqual(cc[1:-4],PROFILES[mode]+['-Dleaf='+N,'-nostdinc']+(['-DNEGATIVE'] if suffix else []))
                self.assertEqual(cc[-4],'-c'); self.assertEqual(Path(cc[-3]).name,'leaf.c'); self.assertEqual(cc[-2],'-o')
                self.assertEqual(Path(cc[-1]).name,mode+suffix+'.o')
                self.assertEqual(link[:5],[str(tools/'ld.lld.exe'),'--no-relax','--fatal-warnings','--no-undefined','-T'])
                self.assertEqual(link[6:9],['-e',N,'-o']); self.assertEqual(Path(link[9]).name,mode+suffix+'.elf')
                self.assertEqual(Path(link[10]).name,mode+suffix+'.o')
                for typ,b in ((1,blob),(2,image)):
                    h,i,r,st,(index,s)=locate(b,'.leaf')
                    self.assertEqual((h[1],h[2],h[7]),(typ,243,1))
                    self.assertEqual((r[1],r[2],r[3],r[5]),(1,6,0 if typ==1 else 0x105c4,12))
                    self.assertEqual(s[1:],(0 if typ==1 else 0x105c4,12,0x12,0,i))
                    self.assertEqual(b[r[4]:r[4]+12].hex(),'034535006d15133515008280' if suffix else REFERENCE.hex())
                    if not suffix:
                        self.assertEqual(hashlib.sha256(b).hexdigest(),ELF_PINS[typ])
                        self.assertEqual(report['cases'][mode]['object' if typ==1 else 'linked']['sha256'],ELF_PINS[typ])
                        self.mutations(b,typ,False)
            cmd,owner=actual['owner-'+mode+'.o']
            self.assertEqual(cmd[0],str(tools/'clang.exe'))
            self.assertEqual(cmd[1:-4],PROFILES[mode])
            self.assertEqual((cmd[-4],Path(cmd[-3]).name,cmd[-2],Path(cmd[-1]).name),('-c','owner.c','-o','owner-'+mode+'.o'))
            h,i,r,st,(index,s)=locate(owner,'.text.'+N)
            self.assertEqual((r[1],r[2],r[3],r[5],s[1:]),(1,6,0,12,(0,12,0x12,0,i)))
            self.assertEqual(owner[r[4]:r[4]+12],REFERENCE)
            self.mutations(owner,1,True)
        self.assertEqual(ns['sha'](WRONG_SOURCE) == EXPECTED_PINS['candidate'][1],False)

    def mutations(self, blob, typ, owner):
        section='.text.'+N if owner else '.leaf'
        h,i,r,st,(index,s)=locate(blob,section)
        for pos,value,width,reason in ((r[4],blob[r[4]]^1,1,'target bytes differ'),
                (h[6]+40*i+8,3,4,'target section metadata'),
                (st[4]+16*index+12,0x11,1,'target symbol metadata')):
            bad=bytearray(blob)
            if width==4: struct.pack_into('<I',bad,pos,value)
            else: bad[pos]=value
            with self.subTest(typ=typ,owner=owner,reason=reason), self.assertRaisesRegex(ValueError,'^'+reason+'$'):
                ns['inspect'](bad,typ,owner)
        # Raw ELF symbol-table structural guard, including boundary and partition.
        symindex=next(j for j in range(h[12]) if struct.unpack_from('<I',blob,h[6]+40*j+4)[0]==2)
        count=st[5]//16
        for value in (0,count+1,0xffffffff):
            bad=bytearray(blob); struct.pack_into('<I',bad,h[6]+40*symindex+28,value)
            with self.assertRaisesRegex(ValueError,'symbol sh_info'): ns['inspect'](bad,typ,owner)
        for field in (0,4,8,12,13,14,15):
            bad=bytearray(blob); bad[st[4]+field]=1
            with self.assertRaisesRegex(ValueError,'symbol zero'): ns['inspect'](bad,typ,owner)
        for entry,binding in ((st[7]-1,1),(st[7],0)):
            bad=bytearray(blob); pos=st[4]+16*entry+12
            bad[pos]=(binding<<4)|(bad[pos]&15)
            with self.assertRaisesRegex(ValueError,'symbol partition'): ns['inspect'](bad,typ,owner)
        # Truncation and corrupt table offsets are rejected by the bounded struct guard,
        # before struct.unpack_from can raise an uncontrolled struct.error.
        for bad in (blob[:40],blob[:-1]):
            with self.assertRaises(ValueError): ns['inspect'](bad,typ,owner)
        bad=bytearray(blob); struct.pack_into('<I',bad,32,0xffffffff)
        with self.assertRaisesRegex(ValueError,'section table bounds'): ns['inspect'](bad,typ,owner)
        if typ==2:
            bad=bytearray(blob); struct.pack_into('<I',bad,h[5],1)
            with self.assertRaisesRegex(ValueError,'PT_LOAD forbidden'): ns['inspect'](bad,typ,owner)
        if not owner:
            pos=blob.find(b'Android (')
            self.assertGreater(pos,0)
            bad=bytearray(blob); bad[pos]^=1
            with self.assertRaisesRegex(ValueError,'whole ELF bytes differ'): ns['inspect'](bad,typ)

    def test_input_mutation_and_diagnostics(self):
        self.assert_pin_tables()
        real=Path.read_bytes
        for name,(rel,_) in EXPECTED_PINS.items():
            path=ns['ROOT']/rel
            for changed in (False,True):
                def read(p):
                    if p==path:
                        if not changed: raise FileNotFoundError('controlled missing '+name)
                        return WRONG_SOURCE if name=='candidate' else real(p)+b'changed'
                    return real(p)
                with self.subTest(name=name,changed=changed), mock.patch.object(Path,'read_bytes',read), mock.patch('sys.stdout',new_callable=io.StringIO) as out:
                    self.assertEqual(ns['main']([]),1)
                    r=json.loads(out.getvalue()); self.assertFalse(r['checks_passed']); self.assertFalse(r['passed'])
                    self.assertIn(name+' pin mismatch' if changed else 'FileNotFoundError',r['error'])
        for path in [self.tool_dir()/name for name in EXPECTED_TOOLS]+[ns['ROOT']/v[0] for v in EXPECTED_PINS.values()]:
            count=[0]
            def read(p):
                b=real(p)
                if p==path:
                    count[0]+=1
                    if count[0]==2: return b+b'changed'
                return b
            with self.subTest(post=str(path)), mock.patch.object(Path,'read_bytes',read):
                with self.assertRaisesRegex(ValueError,'pin mismatch'): ns['run']()
                self.assertEqual(count[0],2)
        with mock.patch.dict(ns,{'run':mock.Mock(side_effect=ValueError('controlled failure'))}), mock.patch('sys.stdout',new_callable=io.StringIO) as out:
            self.assertEqual(ns['main']([]),1); self.assertIn('controlled failure',json.loads(out.getvalue())['error'])

    def test_real_link_failure_and_injected_object(self):
        # This controlled model references an absent function; lld must really reject it.
        model = b'extern unsigned absent(void); __attribute__((used,section(".leaf"))) unsigned leaf(void) { return absent(); }\n'
        with tempfile.TemporaryDirectory(prefix='model-',dir=HERE) as tmp:
            d=Path(tmp); src=d/'model.c'; obj=d/'model.o'; image=d/'model.elf'; layout=d/'layout.ld'
            src.write_bytes(model)
            layout.write_text('PHDRS { none PT_NULL; } SECTIONS { .leaf 0x105c4 : { KEEP(*(.leaf)) } :none }',encoding='ascii')
            tools=self.tool_dir()
            env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}; env.update(TEMP=tmp,TMP=tmp,TMPDIR=tmp,TSL9_NDK_BIN=str(tools))
            ns['command']([tools/'clang.exe',*PROFILES['c'],'-c',src,'-o',obj],d,env)
            link=[tools/'ld.lld.exe','--no-relax','--fatal-warnings','--no-undefined','-T',layout,'-e','leaf','-o',image,obj]
            real=subprocess.run
            def verify_failure(runner):
                observed=[]
                def capture(*args,**kwargs):
                    p=runner(*args,**kwargs); observed.append(p); return p
                with mock.patch('subprocess.run',side_effect=capture):
                    with self.assertRaisesRegex(ValueError,'undefined symbol: absent'):
                        ns['command'](link,d,env)
                self.assertEqual(len(observed),1)
                p=observed[0]
                self.assertNotEqual(p.returncode,0,'linker must actually fail')
                self.assertIn(b'undefined symbol: absent',p.stderr)
                self.assertFalse(image.exists(),'failed link must not leave an output')
                return p
            result=verify_failure(real)
            print('missing-symbol linker: '+json.dumps({'returncode':result.returncode, 'stderr':result.stderr.decode('utf-8',errors='replace'), 'output_exists':image.exists()}),file=sys.stderr)
            # stderr alone is not proof of linker failure, even though command rejects it.
            def false_success(*args,**kwargs):
                return subprocess.CompletedProcess(link,0,b'',b'undefined symbol: absent')
            with self.assertRaisesRegex(AssertionError,'linker must actually fail'):
                verify_failure(false_success)
            # Nor is a diagnostic with a fabricated output an acceptable failure witness.
            def fake_output(*args,**kwargs):
                image.write_bytes(b'fake output')
                return result
            with self.assertRaisesRegex(AssertionError,'failed link must not leave an output'):
                verify_failure(fake_output)
            image.unlink()
        real=subprocess.run
        for mode in ('c','cpp'):
            for suffix,owner in (('.o',False),('.elf',False),('-owner',True)):
                filename=('owner-'+mode+'.o') if owner else mode+suffix
                def corrupt(argv,*args,**kwargs):
                    p=real(argv,*args,**kwargs)
                    if p.returncode==0 and '-o' in argv and Path(argv[argv.index('-o')+1]).name==filename:
                        path=Path(argv[argv.index('-o')+1]); data=bytearray(path.read_bytes())
                        _,_,sec,_,_=locate(data,'.text.'+N if owner else '.leaf')
                        data[sec[4]]^=1; path.write_bytes(data)
                    return p
                with self.subTest(file=filename), mock.patch('subprocess.run',side_effect=corrupt), mock.patch('sys.stdout',new_callable=io.StringIO) as out:
                    self.assertEqual(ns['main']([]),1)
                    result=json.loads(out.getvalue())
                    self.assertFalse(result['checks_passed']); self.assertIn('target bytes differ',result['error'])
            # A successful tool invocation without its output, or with fake output,
            # must not produce checks_passed even when the subprocess exits zero.
            for filename in (mode+'.o',mode+'.elf','owner-'+mode+'.o'):
                for action in ('delete','fake'):
                    def damage(argv,*args,**kwargs):
                        p=real(argv,*args,**kwargs)
                        if p.returncode==0 and '-o' in argv and Path(argv[argv.index('-o')+1]).name==filename:
                            path=Path(argv[argv.index('-o')+1])
                            if action=='delete': path.unlink()
                            else: path.write_bytes(b'fake output')
                        return p
                    with self.subTest(file=filename,action=action), mock.patch('subprocess.run',side_effect=damage), mock.patch('sys.stdout',new_callable=io.StringIO) as out:
                        self.assertEqual(ns['main']([]),1)
                        result=json.loads(out.getvalue())
                        self.assertFalse(result['checks_passed'])
                        self.assertIn('FileNotFoundError' if action=='delete' else 'ELF bounds',result['error'])

    def test_tool_environment_fail_closed(self):
        tools = self.tool_dir()
        with tempfile.TemporaryDirectory(prefix='tools-',dir=HERE) as tmp:
            d=Path(tmp); empty=d/'empty'; empty.mkdir()
            wrong=d/'wrong'; wrong.mkdir(); (wrong/'clang.exe').write_bytes(b'wrong tool')
            not_dir=d/'file'; not_dir.write_bytes(b'file')
            cases=[(None,'must be provided'), ('','must be provided'), ('relative/tool/bin','absolute existing directory'),
                   (str(d/'absent'),'absolute existing directory'), (str(not_dir),'absolute existing directory'),
                   (str(empty),'FileNotFoundError'), (str(wrong),'clang.exe pin mismatch')]
            for value,reason in cases:
                env=dict(os.environ); env.pop('TSL9_NDK_BIN',None)
                if value is not None: env['TSL9_NDK_BIN']=value
                with self.subTest(value=value), mock.patch.dict(os.environ,env,clear=True), mock.patch('subprocess.run') as command, mock.patch('sys.stdout',new_callable=io.StringIO) as out:
                    self.assertEqual(ns['main']([]),1)
                    self.assertIn(reason,json.loads(out.getvalue())['error'])
                    command.assert_not_called()
            # Exercise the second tool independently without copying or executing tools.
            real=Path.read_bytes
            for action,reason in (('missing','FileNotFoundError'),('wrong','ld.lld.exe pin mismatch')):
                if action=='wrong': (empty/'ld.lld.exe').write_bytes(b'wrong linker')
                def read(path):
                    if path==empty/'clang.exe': return real(tools/'clang.exe')
                    return real(path)
                with self.subTest(tool='ld.lld.exe',action=action), mock.patch.dict(os.environ,{'TSL9_NDK_BIN':str(empty)}), mock.patch.object(Path,'read_bytes',read), mock.patch('subprocess.run') as command, mock.patch('sys.stdout',new_callable=io.StringIO) as out:
                    self.assertEqual(ns['main']([]),1)
                    self.assertIn(reason,json.loads(out.getvalue())['error'])
                    command.assert_not_called()

    def test_subprocess_guard(self):
        with tempfile.TemporaryDirectory(prefix='fake-tools-',dir=HERE) as tmp:
            tools = Path(tmp)
            for name in EXPECTED_TOOLS:
                (tools/name).write_bytes(('different fake '+name).encode())
            env = {'TSL9_NDK_BIN':str(tools)}
            real_tools = self.tool_dir()
            self.real_run = mock.Mock()
            with mock.patch.dict(os.environ, env):
                for name in EXPECTED_TOOLS:
                    with self.subTest(tool=name), self.assertRaises(AssertionError) as error:
                        subprocess.run([str(tools/name)], env=env, stdin=subprocess.DEVNULL)
                    for bad in EXPECTED_TOOLS: self.assertIn(bad, str(error.exception))
                self.real_run.assert_not_called()
                # Check each bad tool separately, with the other one genuinely pinned.
                for bad in EXPECTED_TOOLS:
                    good = next(name for name in EXPECTED_TOOLS if name != bad)
                    (tools/good).unlink()
                    try: os.link(real_tools/good, tools/good)
                    except OSError: shutil.copyfile(real_tools/good, tools/good)
                    for invoked in EXPECTED_TOOLS:
                        with self.subTest(bad=bad,invoked=invoked), self.assertRaises(AssertionError) as error:
                            subprocess.run([str(tools/invoked)], env=env, stdin=subprocess.DEVNULL)
                        self.assertIn(bad, str(error.exception))
                        self.real_run.assert_not_called()
                    (tools/good).unlink()
                    (tools/good).write_bytes(('different fake '+good).encode())
            real_env = {'TSL9_NDK_BIN':str(real_tools)}
            # Read the original repository bytes, not the probe's snapshot or pin table.
            original = {ROOT/rel: READ_BYTES(ROOT/rel) for rel, _ in EXPECTED_PINS.values()}
            for rel, digest in EXPECTED_PINS.values():
                self.assertEqual(hashlib.sha256(original[ROOT/rel]).hexdigest(), digest)
            reader = mock.Mock(wraps=READ_BYTES)
            with mock.patch.dict(globals(), {'READ_BYTES':reader}):
                for invoked in EXPECTED_TOOLS:
                    subprocess.run([str(real_tools/invoked)], env=real_env, stdin=subprocess.DEVNULL)
            self.assertEqual(self.real_run.call_count, 2)
            for path in original:
                self.assertEqual(reader.call_args_list.count(mock.call(path)), 2)
            self.real_run.reset_mock()
            real_read = READ_BYTES
            for name, (rel, _) in EXPECTED_PINS.items():
                path = ROOT/rel
                for action in ('missing', 'altered'):
                    def read(p):
                        if p == path:
                            if action == 'missing': raise FileNotFoundError('controlled missing '+name)
                            return original[p]+b'changed'
                        return real_read(p)
                    for invoked in EXPECTED_TOOLS:
                        with self.subTest(input=name, action=action, invoked=invoked), mock.patch.dict(globals(), {'READ_BYTES':read}):
                            with self.assertRaisesRegex(AssertionError, name):
                                subprocess.run([str(real_tools/invoked)], env=real_env, stdin=subprocess.DEVNULL)
                            self.real_run.assert_not_called()
            for table in ('PINS', 'TOOL_PINS'):
                for key, value in ns[table].items():
                    changed = dict(ns[table])
                    changed[key] = (value[0], '0'*64) if table == 'PINS' else '0'*64
                    with self.subTest(table=table,key=key), mock.patch.dict(ns, {table:changed}), self.assertRaises(AssertionError):
                        subprocess.run([str(real_tools/'clang.exe')], env=real_env, stdin=subprocess.DEVNULL)
                    self.real_run.assert_not_called()
            with self.assertRaises(AssertionError):
                subprocess.run([str(real_tools/'clang.exe')], env=real_env, stdin=subprocess.PIPE)
            self.real_run.assert_not_called()

    def test_failure_paths_and_cli(self):
        for opt in ([],['-O']):
            p=subprocess.run([sys.executable,'-B',*opt,'-c',CLI_NO_TOOLS,str(HERE/'replay.py')],env={**os.environ,'TSL9_NDK_BIN':str(self.tool_dir())},stdin=subprocess.DEVNULL,capture_output=True,timeout=180)
            self.assertEqual(p.returncode,1); self.assertEqual(p.stderr,b'')
            r=json.loads(p.stdout); self.assertEqual(r['status'],'INCOMPLETE_FAIL_CLOSED'); self.assertFalse(r['passed'])
            self.assertIn('no arguments',r['error']); self.assertFalse(r['checks_passed'])
        for rc,out,err in ((1,b'',b'link failure'),(0,b'warning',b''),(0,b'',b'warning')):
            with mock.patch('subprocess.run',return_value=subprocess.CompletedProcess([],rc,out,err)):
                with self.assertRaisesRegex(ValueError,'command failed or output'): ns['command'](['x'],HERE,{})
        with mock.patch('subprocess.run',side_effect=subprocess.TimeoutExpired('x',60)):
            with self.assertRaises(subprocess.TimeoutExpired): ns['command'](['x'],HERE,{})


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    expected=['test_failure_paths_and_cli','test_input_mutation_and_diagnostics','test_live_build_and_raw_guard','test_pin_tables','test_real_link_failure_and_injected_object','test_subprocess_guard','test_tool_environment_fail_closed']
    if [x._testMethodName for x in suite]!=expected: sys.exit('unexpected test inventory')
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() and result.testsRun==len(expected) and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses) else 1)
