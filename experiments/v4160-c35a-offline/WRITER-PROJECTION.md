# 0xbd6e writer prefix → manually invoked 0xc35a getter

Offline diagnostic, not a complete writer execution or integration proof. The test reads the original decoded v4.1.60 BIN and pins its whole-file SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`; file offset = address − `0x8000`. It verifies the complete original source-defined region `[0xbd6e,0xbd7e)`, not just a store:

| PC | bytes | instruction / effect |
|---|---|---|
| bd6e | 4111 | c.addi sp,-16 |
| bd70 | 06c6 | c.swsp ra,12(sp): 4-byte saved RA at original sp−4 |
| bd72 | 97070020 | auipc a5,0x20000: a5=0x2000bd72 |
| bd76 | 2380a71a | sb a0,416(a5): low byte to 0x2000bf12 |
| bd7a | ef30e02d | jal ra,0xf058, return address 0xbd7e |

The prefix stops **before** the JAL at bd7a: RA is still the incoming RA, SP is decreased by 16, a0 is unchanged, a5 is 0x2000bd72, other registers unchanged, with the two stores above in order. The next source block starts at bd7e; it is outside the executed projection. The call instruction is separately decoded and target verified, but neither the JAL nor the unknown provider is executed. No conclusion about the provider, writer return, interrupts, real RAM, or device follows.

To connect the getter, the harness explicitly intervenes at this pause: it replaces RA with synthetic return sentinel `0x7fff0000` and starts execution at 0xc35a, preserving the same synthetic RAM and all other registers. This is a manually supplied hypothetical caller, **not** a simulated return from 0xf058 or a firmware edge. The original getter bytes `17050020034585bb8280` execute AUIPC, LBU and C.JR ra. Its read is at c35e, and the return is to the synthetic sentinel. Assuming both writes and the read succeed, no intervening writer, and a mapped byte-addressed RAM, the independent expected result is a0 = input a0 & 255. The test checks complete registers, RAM, exact access events (address, width, value, instruction PC), and instruction trace. It checks all 256 values with four upper-24-bit patterns, distinct stack and a word-aligned saved-RA slot overlapping the target byte. In the latter case the later SB overwrites one byte of the saved RA; the getter still sees the SB byte. This alias is deliberately artificial, not evidence of a real stack location.

Synthetic denied accesses cover the first word write, byte write, and getter read, including the earlier word fault when the aliased target is denied. Attempts are logged before failure, writes are atomic, missing bytes fault, and code is separate from RAM. The model does not model alignment traps, bus cycles, hardware trap entry, MMIO, concurrency or self-modifying code. In-memory instruction mutations exercise stack adjustment, stack store, AUIPC, SB, LBU signedness and RET; each must fail the independent complete-state oracle or decoder. Unsupported instructions fault closed. Test cases are finite: upper input bits are four representative patterns, not all 2²⁴ possible patterns.

## Actual source compilation

The test compiles the unmodified `src/native/receive/record_actions.c` as C11 and C++17 with the existing pinned `queue-consumer-a0-a5` profile and indexed, spec-hash-pinned compiler and linker. The source symbol is observed in the real object symbol table; its section is obtained from that symbol, not invented. Its actual single relocation is checked: offset 12, R_RISCV_JAL (17), `tsl9_record_actions_provider_f058`. A temporary linker script assigns that observed external symbol 0xf058, places the observed section at 0xbd6e, disables relaxation, and uses GC. The linked function symbol address and size and all 16 section bytes match the BIN for both languages. The linked prefix also runs against the same exhaustive byte/context oracle. This is an isolated section link, not a whole-image build. Compiler/tool hashes and the preprocessor header witness have the limitations described in `README.md`; source identity here is the actual current file, not a separate historical source hash pin.

Run from repository root with indexed local Python and the existing indexed NDK tools:

```text
python -B experiments/v4160-c35a-offline/test_writer_projection.py
python -B -O experiments/v4160-c35a-offline/test_writer_projection.py
```

Temporary compile/link artifacts are removed automatically. No device connection, BIN/source change or commit is performed.
