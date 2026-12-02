# 0xcd44: offline pure-C candidate

## Result

`candidate.c` reads `*(volatile uint8_t *)(uintptr_t)0x2000bf26` and returns `uint32_t`. It contains no assembly. Its conditional `extern "C"` only specifies C linkage for the C++17 compile. This is an independently compiled candidate, **not** an integrated replacement of the existing mixed C/assembly function.

Using the exact manifest `callback-read-leaves` unit's `queue-consumer-a0-a5` C11 and C++17 profiles, both languages produce the same 10 bytes, but **neither matches** the original:

| | bytes | decoded at 0xcd44 |
|---|---|---|
| Original BIN | `17f5ff1f0345251e8280` | `auipc a0,0x1ffff`; `lbu a0,482(a0)`; `c.jr ra` |
| Candidate C11 and C++17 | `37c50020034565f28280` | `lui a0,0x2000c`; `lbu a0,-218(a0)`; `c.jr ra` |

Original `0xcd44 + 0x1ffff000 + 482 = 0x2000bf26`; candidate `0x2000c000 - 218 = 0x2000bf26`. Both decoded linked sequences issue one unsigned byte load into a0 and return through ra. The original's AUIPC address is PC-dependent; the candidate's absolute LUI address is not. At 0xcd48 the original sequence would read 0x2000bf2a while the candidate still reads 0x2000bf26. Differences are retained, not patched away; this single experiment does not prove byte-identical pure C impossible.

## Identity and profile

Reference is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, 76,800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Under the project's assumed 0x8000 linear base, the reference window is file offset 0x4d44. Manifest SHA-256 `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`; original unit SHA-256 `75b4f0457937b2ac5701fb3ba10af8a74b25df7c9cc77c01db607f9615e2235b`; candidate SHA-256 `f9fd57238f056abad3204cc344be27611c53a8b6eada770dbb1c9fb37bc1013c`. Full flag arrays, versions, argv and all paths/identities are in each `summary.json`. The profile includes `--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -Oz -mno-relax` and its complete fixed-register list; C++ adds `-fno-exceptions`. No flags were added to either compile profile.

NDK Clang and LLD 18.0.2 are checked against executable SHA-256 pins supplied by the pinned ELF helper. In `normal/`, both C11 and C++17 objects hash to `da188e63755a40048e09242f3219130f9e1cd1d8428b11cdd9acbe5af2ff46b1` and linked ELFs to `60ae69626d7ec23b08a452e36f81a471428e787fd766d1d29b3d7fefb050b1a7`. The script validates ELF32 RISC-V function symbol, full extent, no code relocation, object/link equality, entry, virtual and physical PT_LOAD mapping at 0xcd44, then decodes actual linked bytes. Before executing the existing `experiments/v4160-18e90-formal-profile-next/probe.py` ELF helper, the probe checks its locally pinned SHA-256 and executes the exact bytes checked. A pin establishes identity, not trust or provenance: it does not independently validate the helper, its pins, the interpreter, or dependencies; this is not a general hostile-ELF verifier. Target code is never run. The diagnostic standalone ELF is not a full firmware image and is not for flashing.

## Bounded offline instruction execution

`test_execution.py` runs the existing probe in a new temporary child directory on every test run, then reads the pinned actual BIN window and the actual freshly linked C and C++ ELF function bytes. It checks the ELF identities against the fresh probe report and removes only that temporary directory. A separate small instruction interpreter executes those bytes, not the probe's decoded effect. Its independent expectations are the fixed address `0x2000bf26`, zero-extended input byte, preserved other registers, and return PC `ra & 0xfffffffe`. All 256 byte values are tested with five distinct incoming `(ra, a0)` pairs, including odd and maximal RA, for the original and each language. The model observes exactly one load attempt and completion, no modeled stores, and the same final registers and return PC. It does not fetch or execute the return destination; in particular, clearing an odd RA's low bit is modeled without claiming that the resulting destination is valid.

A separate synthetic load-fault boundary stops **before** the load completes: PC is `0xcd48`, the only prior instruction has changed a0, all other registers retain their inputs, the effective attempted address is `0x2000bf26`, and no load completion or return occurs. Original AUIPC gives `(0xcd44 + 0x1ffff000) & 0xffffffff = 0x2000bd44`, then adds `482`; candidate LUI gives `0x2000c000`, then adds `-218`. Thus a0 differs at that boundary even though the effective address agrees. This is a model of the boundary, not an actual exception, trap handler, device, or hardware fault; no claim is made about real trap state, memory permissions, or asynchronous effects.

An in-memory mutation changes the freshly linked candidate's LBU funct3 to LB and is fed through the same interpreter and success checker: `0x7f` passes, while `0x80` produces `0xffffff80` and is rejected against the independent unsigned expectation. It does not modify the ELF, candidate source, or BIN. Run both interpreter modes (Python `-O`, not compiler optimization):

```text
python -B experiments/v4160-cd44-pure-c-next/test_execution.py
python -B -O experiments/v4160-cd44-pure-c-next/test_execution.py
```

## Caller/API qualification

`src/native/receive/callback_read_leaves.c:63` declares the existing private-register-port entry as `void(void)` and explicitly writes a0. The candidate uses an ordinary `uint32_t(void)` result and its own symbol; matching register-level behavior here is not proof of source API compatibility or a drop-in integration. In the searched formal source, `src/native/receive/callback_flow.c:478` has a JAL relocation at 0x13494; the continuation `src/native/receive/callback_flow.c:482-489` shifts returned a0 by 7 and ORs it into a stack byte. `src/native/receive/action_dispatch.c:1813` has a JAL relocation at 0x15c7e; its continuation at `src/native/receive/action_dispatch.c:1817-1830` XORs a0 with 1 and masks to a byte before a tail transfer. These are static source-port observations, not an exhaustive proof of original callers or the original C prototype; raw indirect callers and ABI assumptions remain unresolved. C++ linkage in this experiment does not establish compatibility with those assembly relocations.

## Original BIN caller continuation experiment

`test_callers.py` checks the same 76,800-byte BIN and SHA-256 pinned above, then checks the exact windows below at file offset `address - 0x8000`. The JAL immediates are decoded from the words, not inferred from source relocations. Independently inspected with `C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 16 @ 0x13494; pd 16 @ 0x15c7e" <BIN>`.

| Address | BIN bytes | Instruction / modeled effect |
|---|---|---|
| 0x13494 | `ef901f8b` | JAL ra, 0xcd44; return 0x13498 |
| 0x13498 | `83476102` | lbu a5, 38(sp) |
| 0x1349c | `1e05` | c.slli a0, 7 |
| 0x1349e | `5d8d` | c.or a0, a5 |
| 0x134a0 | `2303a102` | sb a0, 38(sp) |
| 0x134a4 | `ef40dff9` | JAL ra, 0x8440: stop before call |
| 0x15c7e | `ef706f8c` | JAL ra, 0xcd44; return 0x15c82 |
| 0x15c82–0x15c88 | `2244b24092440249` | c.lwsp s0, 8(sp); ra, 12(sp); s1, 4(sp); s2, 0(sp) |
| 0x15c8a | `13451500` | xori a0, a0, 1 |
| 0x15c8e | `8145` | c.li a1, 0 |
| 0x15c90 | `1375f50f` | andi a0, a0, 255 |
| 0x15c94 | `4101` | c.addi sp, 16 |
| 0x15c96 | `6f607fff` | JAL x0, 0xcc8c: stop before tail |

A narrow finite interpreter starts at each actual JAL and follows actual getter and continuation bytes, failing closed on unknown instructions and stopping before the next call or tail. Its concrete byte-addressed memory is shared by the getter and stack; missing bytes fail rather than being invented. The model wraps register arithmetic and each memory address to 32 bits. A separate alias case places `sp+38` at `0x2000bf26` and checks that the load and store use the same byte. The main matrix uses wrapping stack addresses, four initial stack bytes (`0`, `0x55`, `0x80`, `0xff`), and input bytes `0, 1, 2, 127, 128, 255`. It compares effects with independent expressions; no reachability or validity of those synthetic states is asserted.

The original getter is LBU; an **in-memory-only** mutation changes it to LB to examine signed values. At return, the two differ for 128 and 255: respectively `0x80` versus `0xffffff80`, and `0xff` versus `0xffffffff`. At the first caller's stop, a0 is `((value << 7) mod 2^32) | old_stack_byte`, and the store truncates that result to eight bits. Thus signed and unsigned high bytes have different full a0 but the same stored byte. At the second stop, a0 is `(value ^ 1) & 255`, identical for both variants. The original unsigned values at that boundary for the six inputs are `1, 0, 3, 126, 129, 254`. These are bounded modeled observations, not claims about subsequent callees, field meanings, runtime reachability, memory validity, hardware, or device behavior.

The matrix compares the complete ordered instruction and memory-event trace against independent expectations, including access addresses, widths and values, and checks all registers, including the four restored stack words. Representative mutations at every modeled instruction are rejected with specific failure causes; separate tests cover missing memory, invalid and truncated fetches, non-JAL opcodes and the instruction budget. The supported signed-load mutation is an experiment, not a rejection test. These checks do not alter the BIN. Run under both Python modes:

```text
python -B experiments/v4160-cd44-pure-c-next/test_callers.py
python -B -O experiments/v4160-cd44-pure-c-next/test_callers.py
```

## Bounded writer-to-getter experiment

`test_writer.py` verifies the complete BIN length and SHA-256 above before extracting either window. At the assumed original PCs it decodes `17f7ff1f` as `auipc a4,0x1ffff`, `230ea776` as `sb a0,1916(a4)`, and `15e9` as `c.bnez a0,0xc7e6`. The effective store address is `0x2000bf26`. It then decodes and executes the original `0xcd44` getter from the same BIN against the **same synthetic RAM**, in explicit writer-then-getter order without concurrent activity. Inputs include `0`, `1`, `0xff`, `0x100`, and high-bit values: the store truncates to a byte while the branch tests all 32 bits, so `0x100` stores zero but takes the branch. Ordered instruction/access traces, adjacent bytes, getter result, return address and registers are checked; in-memory mutations of each instruction, truncations and BIN identity failures are negative controls. The interpreter is deliberately restricted to these exact decoded instructions; it does not model an upstream caller or execute either branch destination.

A synthetic store-fault boundary stops at `0xc7ae` after the address calculation and store attempt, without a completed store or branch. It is not evidence of an actual hardware exception, trap state, permissions or RAM mapping. The 32-bit AUIPC at `0xc7aa` is only two-byte aligned; this model assumes the relevant compressed-instruction alignment and does not establish the processor's instruction-fetch or alignment behavior. Likewise, clearing bit zero of synthetic `ra` does not validate the return destination. This bounded sequence establishes neither reachability nor initialization, exclusive ownership, field meaning, asynchronous ordering or device behavior.

```text
python -B experiments/v4160-cd44-pure-c-next/test_writer.py
python -B -O experiments/v4160-cd44-pure-c-next/test_writer.py
```

## Independent writer/caller disassembly check

`test_writer_caller_rasm2.py` checks the complete original BIN length and SHA-256 above, then passes the two exclusive-end windows `0xcc8c–0xcca2` and `0xc7aa–0xc7b4` to the locally indexed `C:\Users\locky\Tools\radare2\bin\rasm2.exe` (RISC-V 32, with each assumed PC as origin). Its manually supplied instruction ledger compares addresses, sizes, mnemonics, operands and the absolute call and branch targets, including rasm2's unprefixed aliases for compressed instructions. Its original transcription provenance is not recorded; the ledger and rasm2 are not independently verified by this comparison. In-memory mutations go through the same check; target controls verify all other decoded fields remain unchanged and show expected and actual rows. Missing, failing, timed-out and malformed subprocess results fail closed. This checks static decoding, not execution, reachability or hardware behavior. It requires the indexed local rasm2; no network is used.

For reproducibility, the executable observed locally had SHA-256 `ec528e887466301b3c6699d212baed9b833e2fd6ad858ede556bc8d9b8c0a96d`; `rasm2 -v` reported `rasm2 6.2.4 +1 abi:152 @ windows-x86_64`, commit `485e5e205b190fc297a2a95a6f982ff5d9f54039`. These are observed identity, not a trust or provenance guarantee; the test does not pin them, and executable dependencies are not identified.

A manual target calculation from the little-endian BIN encodings, using RISC-V J-immediate and compressed CB-immediate bit layouts and signed PC-relative offsets, gives `eff0dfb0` (word `0xb0dff0ef`) at `0xcc9e`: offset `-0x4f4`, target `0xcc9e - 0x4f4 = 0xc7aa`; and `15e9` (halfword `0xe915`) at `0xc7b2`: offset `+0x34`, target `0xc7b2 + 0x34 = 0xc7e6`. These calculations corroborate the two ledger targets only; they do not independently establish the rest of the ledger or decoder correctness.

```text
python -B experiments/v4160-cd44-pure-c-next/test_writer_caller_rasm2.py
python -B -O experiments/v4160-cd44-pure-c-next/test_writer_caller_rasm2.py
```

## Controls, replay and limits

`review-normal/summary.json` and `review-optimized/summary.json` record real C11/C++17 compiles, links and negative controls, Python's optimization level and interpreter argv. A separately compiled `0x2000bf27` candidate is rejected by the same validation as the candidates; a real ELF linked at 0xcd48 is rejected at the expected address, with its build commands and artifact identities recorded; one-sided ELF code mutation is rejected by object/link consistency. The Python unit tests cover helper pin rejection, candidate validation, wrong load width, wrong return, short instructions and the PC-relative distinction. Both probe runs and all five tests passed under ordinary Python and Python `-O`; `-O` here is Python optimization, not a change to compiler `-Oz`. The older `normal/` and `optimized/` receipts predate these fixes and do not record the Python optimization level.

```text
python -I -B experiments/v4160-cd44-pure-c-next/probe.py NEW_NORMAL_DIRECTORY 0
python -I -B -O experiments/v4160-cd44-pure-c-next/probe.py NEW_OPTIMIZED_DIRECTORY 1
python -B experiments/v4160-cd44-pure-c-next/test_probe.py
python -B -O experiments/v4160-cd44-pure-c-next/test_probe.py
```

The integer-to-pointer conversion, memory mapping and volatile hardware behavior depend on the implementation and platform. Static instructions alone do not prove RAM validity, field meaning, fault behavior, asynchronous timing, all caller effects, a full firmware build, or device behavior. Neither original source nor BIN was modified; no device or network was used. Python, compiler resource headers, system libraries and environment are not pinned. No claims are made about other compilers or profiles.
