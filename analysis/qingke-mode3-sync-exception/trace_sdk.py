#!/usr/bin/env python3
"""Pin and check source relationships, not hardware dispatch."""
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
HASHES = {
    'wch-startup-D8W.S': '99b297528dde15c6e368b6014400d0419ee6d6bfffcfbaa920c0f8037d8ce56b',
    'wch-ch32v20x.h': 'f7afdff0cca29cea10ea104915a5a21675e49c980f07af789daf37ea80fd142b',
    'wch-core_riscv.h': '45c8d9ad9a1574199a3d145f6396434619ecff7282f61872625cc5504d76c35b',
    'wch-ble-interrupt.c': '48bf9a345ae0fc9dbf6202803e90e51ffef828f0714ce964da96e9b9d3472133',
    'qingke-v4-V1.00.pdf': '5828bfdb58b608d5a31c94e53b95d8a6a27eda5a23d7ce299cbaecfca57a44e6',
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify_hash(name, data):
    require(sha256(data).hexdigest() == HASHES[name], name + ': hash mismatch')

def trace(startup, header, core, example):
    vector = startup.split('_vector_base:', 1)[1].split('.option rvc;', 1)[0]
    words = re.findall(r'^\s*\.word\s+(\w+)', vector, re.M)
    require(len(words) > 9 and words[3] == 'HardFault_Handler' and words[5] == 'Ecall_M_Mode_Handler', 'vector slots')
    for name in ('HardFault_Handler', 'Ecall_M_Mode_Handler'):
        require(re.search(r'^\s*\.weak\s+' + name + r'\b', startup, re.M), name + ' weak')
    aliases = startup.split('NMI_Handler:', 1)[1].split('1:', 1)[0]
    require(re.search(r'\bHardFault_Handler:\s*Ecall_M_Mode_Handler:', aliases), 'default aliases')
    require(re.search(r'1:\s*j\s+1b', startup), 'default loop')
    require(re.search(r'la\s+t0,\s*_vector_base\s+ori\s+t0,\s*t0,\s*3\s+csrw\s+mtvec,\s*t0', startup), 'mtvec setup')
    for pattern in (r'EXC_IRQn\s*=\s*3\b', r'Ecall_M_Mode_IRQn\s*=\s*5\b', r'#define\s+HardFault_IRQn\s+EXC_IRQn'):
        require(re.search(pattern, header), 'IRQ name mapping')
    require(re.search(r'void\s+HardFault_Handler\s*\(void\)\s*\{\s*NVIC_SystemReset\(\);\s*while\s*\(1\)', example), 'example hardfault body')
    require(re.search(r'void\s+NVIC_SystemReset\s*\(void\)\s*\{\s*NVIC->CFGR\s*=\s*NVIC_KEY3\s*\|\s*\(1\s*<<\s*7\)\s*;', core), 'reset request body')
    print('SDK slot 3 HardFault/EXC; slot 5 Ecall_M; weak defaults share loop; BLE example overrides HardFault with reset.')
    print('No source-checked load-fault to slot mapping; no runtime or hardware inference.')

def main():
    data = {name: (ROOT / name).read_bytes() for name in HASHES}
    for name, content in data.items():
        verify_hash(name, content)
    trace(*(data[name].decode('utf-8') for name in ('wch-startup-D8W.S', 'wch-ch32v20x.h', 'wch-core_riscv.h', 'wch-ble-interrupt.c')))
    print('All five SHA-256 identities verified.')

if __name__ == '__main__':
    main()
