"""Compile pinned candidate declarations; never execute target instructions."""
from pathlib import Path
import hashlib,json,subprocess,sys,re

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
CLANG=Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
HEADER=W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def inspect():
    assert sha(HEADER)=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e'
    assert sha(CLANG)=='047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
    probe=HERE/'probe.c'
    command=[str(CLANG),'--target=riscv32-unknown-elf','-ffreestanding','-std=c11','-Werror','-fsyntax-only','-H',str(probe)]
    run=subprocess.run(command,cwd=W,capture_output=True,timeout=30,check=False)
    assert run.returncode==0,run.stderr.decode('utf-8','replace')
    dependencies={}
    for line in run.stderr.decode('utf-8','replace').splitlines():
        match=re.match(r'^\.+ (.+)$',line)
        if match:
            p=Path(match[1]).resolve();assert p.is_file();dependencies[str(p)]=sha(p)
    assert dependencies and str(HEADER.resolve()) in dependencies
    return dict(schema='ID2966-candidate-ble-config-layout-v1',passed=True,
        probe_sha256=sha(probe),checker_sha256=sha(Path(__file__)),compiler_sha256=sha(CLANG),
        command=command,exit_code=run.returncode,dependency_sha256=dependencies,
        candidate_header_version='V1.40',candidate_pointer_bytes=4,candidate_record_bytes=64,
        candidate_offsets=dict(MEMAddr=0,MEMLen=4,SNVAddr=8,SNVBlock=12,TxNumEvent=18,tsCB=44,rcCB=48,readFlashCB=56,writeFlashCB=60),
        compile_time_assertions=11,original_target_ABI_proved=False,physical_identity_proved=False,
        target_executed=False,emulation=False,network=False,hardware=False,OTA_ready=False)

if __name__=='__main__':
    result=inspect();data=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if '--check' in sys.argv:
        assert (HERE/'layout.json').read_bytes()==data.encode('utf-8')
        print(json.dumps(dict(passed=True,readonly_byte_exact=True,target_executed=False)))
    else:
        print('*** Begin Patch\n*** Add File: '+(HERE/'layout.json').relative_to(W).as_posix())
        print('\n'.join('+'+line for line in data.splitlines()))
        print('*** End Patch')
