#!/usr/bin/env python3
"""Offline temporary relink probe; takes output of build-compact-source-layout.py."""
import argparse, importlib.util, pathlib, subprocess, tempfile, re, hashlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('combined', ROOT/'experiments/callback-scheduler-original-link/check.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
p = argparse.ArgumentParser(); p.add_argument('--base', type=pathlib.Path, required=True); p.add_argument('--ndk-bin', type=pathlib.Path, default=m.sched.DEFAULT_TOOLS); a = p.parse_args()
def run(cmd):
    q = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
    return q.returncode, (q.stdout+q.stderr)
ld=a.ndk_bin/'ld.lld.exe'; clang=a.ndk_bin/'clang.exe'; objcopy=a.ndk_bin/'llvm-objcopy.exe'
for t in ('clang.exe','ld.lld.exe'): m.sched.checked(a.ndk_bin/t,t)
witness={'tsl9_boot_resident_40000':0x40000,'tsl9_incoming_external_14056':0x14056,'tsl9_input_state_decoders_static_data_1ab48':0x1ab48,'tsl9_record_field_transitions_static_data_1a078':0x1a078,'tsl9_registered_callbacks_static_data_1a638':0x1a638,'tsl9_settings_default_data_1a69c':0x1a69c,'__tsl9v4160_data_2000b18c':0x2000b18c}
with tempfile.TemporaryDirectory(prefix='candidate-566-') as tmp:
    d=pathlib.Path(tmp)
    for mode in ('c','cpp'):
        layout=a.base/('diagnostic-'+mode+'.ld'); text=layout.read_text()
        lines=[x for x in text.splitlines() if re.search(r'0x[0-9a-f]+ : SUBALIGN',x) and 0x901a <= int(re.search(r'0x([0-9a-f]+)',x)[1],16) < 0x9250]
        assert len(lines)==48 and all('.text.'+n in '\n'.join(lines) for n in m.NAMES)
        print(mode, 'window sections',len(lines))
        aggregate=a.base/'source'/('NOT-FLASHABLE-candidate-aliases-'+mode+'.o')
        lang=['-x','c','-std=c11'] if mode=='c' else ['-x','c++','-std=c++17','-fno-exceptions','-fno-rtti']
        objs=[]
        for name,src in [('callback',m.first.SOURCE),('scheduler',m.sched.SOURCE)]:
            obj=d/(name+'.o'); rc,msg=run([clang,*m.sched.FLAGS,'-nostdinc','-isystem',a.ndk_bin.parent/'lib/clang/18/include',*lang,'-c',src,'-o',obj]); assert rc==0,msg; objs.append(obj)
        common=[ld,'--no-undefined','--no-relax','-T',layout,*['--defsym='+k+'='+hex(v) for k,v in witness.items()]]
        rc,msg=run([*common,aggregate,*objs,'-o',d/'duplicate.elf']); assert rc != 0 and 'duplicate symbol' in msg,msg
        print(mode,'direct addition rejected:',msg.splitlines()[0])
        excluded=text
        for line in lines:
            excluded=excluded.replace(line, line.replace('KEEP(*(', 'KEEP(*(EXCLUDE_FILE (*candidate-aliases-'+mode+'.o) '))
        exlayout=d/'excluded.ld'; exlayout.write_text(excluded)
        excmd=[ld,'--no-undefined','--no-relax','-T',exlayout,*['--defsym='+k+'='+hex(v) for k,v in witness.items()]]
        rc,msg=run([*excmd,aggregate,*objs,'-o',d/'excluded.elf'])
        assert rc != 0 and 'duplicate symbol' in msg, msg
        print(mode,'EXCLUDE_FILE relink exit',rc,msg[:600].replace('\n',' | '))
        rc,msg=run([objcopy,*['--remove-section=.text.'+n for n in m.NAMES],aggregate,d/'stripped.o'])
        assert rc != 0 and 'cannot be removed' in msg and 'relocation' in msg, msg
        print(mode,'objcopy removal exit',rc, msg[:1200].replace('\n',' | '))
