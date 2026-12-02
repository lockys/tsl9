#!/usr/bin/env python3
import sys
if not sys.flags.isolated:
    print('run with -I'); sys.exit(1)
import json
import subprocess
import tempfile
from pathlib import Path
P=Path(__file__).with_name('proof.py')
IMAGE=Path(__file__).resolve().parents[2]/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
def check(condition, message):
    if not condition: raise AssertionError(message)
def run(mode,*args):
    p=subprocess.run([sys.executable,'-I',mode,str(P),*map(str,args)],capture_output=True,text=True)
    check(p.returncode==1, (p.returncode,p.stderr))
    return json.loads(p.stdout)
for mode in ('-B','-OB'):
    result=run(mode)
    check(not result['passed'] and result['local_checks'] and result['pre']==result['actual']==result['post'], result)
    check(result['evidence']['store_values']==[0,None,2,3], result)
    for args in (['--bogus'], ['--image',str(IMAGE)+'.missing']):
        result=run(mode,*args)
        check(not result['passed'] and not result['local_checks'] and all(x in result for x in ('pre','actual','post')), result)
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'mutant.bin'; original=IMAGE.read_bytes()
        # Each selected raw instruction's bits are challenged independently of SHA.
        for pc, width in [(pc, 4) for pc in (0x81ee,0x81f2,0xa870,0xa874,0xa8b8,0xa8bc,0xa8dc,0xa8e0,0xa90c,0xa910,0x186ee)] + [(0xa8d4,2),(0xa906,2)]:
            for bit in range(width * 8):
                b=bytearray(original); b[pc-0x8000+bit//8]^=1<<(bit%8); path.write_bytes(b)
                result=run(mode,'--image',path,'--skip-hash')
                check(not result['passed'] and not result['local_checks'], (mode,hex(pc),bit,result))
                check(result['pre']==result['actual']==result['post'], result)
print('CLI tests passed in both isolated modes')
