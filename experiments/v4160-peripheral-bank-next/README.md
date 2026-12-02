# 0x18ca4 bank-selection investigation (offline, bounded)

`bank.c` is an independent callback-based model; `test.py` decodes actual BIN instruction bits, interprets the bounded paths, and compares the compiled C11 and C++17 models. This is not a reconstruction of the later selected-bank operation.

The v4.1.60 decoded BIN referenced by `experiments/tsl9-peripheral-write/spec.json` has the recorded SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. The BIN is mapped at 0x8000, so address 0x18ca4 corresponds to file offset 0x10ca4.

Read-only disassembly with `C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "e scr.color=0; pd 20 @ 0x18ca4; pd 8 @ 0x18d5a" <BIN>` shows:

- 0x18ca4 `lw a5,8(a0)`; 0x18ca6 `slli a4,a5,5`; 0x18caa `bltz a4,0x18d5e`.
- 0x18cae `lw a5,8(a0)`; 0x18cb0 `slli a4,a5,4`; 0x18cb4 `bltz a4,0x18d62`.
- 0x18cb8 `lw a5,8(a0)`; 0x18cba `li a3,4`; 0x18cbc `slli a4,a5,3`; 0x18cc0 `bgez a4,0x18d5a`; 0x18cc4 `li a3,2`.
- 0x18d5e `li a3,0`; 0x18d60 `j 0x18cc6`; 0x18d62 `li a3,1`; 0x18d64 `j 0x18cc6`.
- 0x18d5a `mv a0,a3`; 0x18d5c `ret`.

A suitable success boundary is immediately before 0x18cc6, after the appropriate `li` and any jump; the no-bank boundary is after the `ret` at 0x18d5c, with a synthetic return address. In RV32 the tested bits are 26, 27 and 28 respectively, with up to three distinct reads and short-circuiting. No stack access occurs in this region; the only memory reads are the three potentially aliased `a0+8` reads. This is a static instruction observation, not a claim about actual MMIO or a device.

## Reproduction and scope

From the repository root on this host:

```powershell
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' experiments/v4160-peripheral-bank-next/test.py
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -O experiments/v4160-peripheral-bank-next/test.py
```

The script uses the local Visual Studio 2022 BuildTools `vcvars64.bat` and `cl`, builds host DLLs in this directory's `build/`, and loads only those DLLs. It never executes firmware. Both runs passed: 1,296 status/address cases per C11 and C++17 build, plus three witnesses rejecting a separately compiled C cached-read mutant. The local vcvars script printed a `vswhere.exe` not found warning but compiler and linker succeeded. The test uses explicit exceptions, not Python assertions.

The decoder validates all 17 instruction encodings, operands, branch destinations and instruction boundaries against the listed evidence, after hashing the entire BIN. One tested bit mutation at 0x18ca6 is rejected; this is not a test of every bit mutation. The interpreter executes decoded instructions and logs each read address and supplied value; its selected result, boundary and trace are compared to the C callback results. This comparison does not cover the complete register state, including a4 and a5. Inputs include distinct per-read values, bank 0/1/2/no-bank, competing bits and short circuits. Bases include wrap to 0 and 4, and aliases with synthetic stack, return and code addresses. Aliases are numerical only: the callback supplies read values, and no stack, instruction or actual MMIO memory is read or written. The interpreter rejects control flow outside the bounded regions, and this evidence does not establish device behavior, alignment exceptions, or anything after 0x18cc6.
