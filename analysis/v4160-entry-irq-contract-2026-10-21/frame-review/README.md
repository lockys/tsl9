# Independent readable frame-model review

PASS, no blocking finding. The reviewed model is a finite host frame-data contract for original `8448..8496` and `8498..851E`; it is not an IRQ implementation, ISA interpreter or physical return mechanism.

The checker independently decodes all29 compressed stack operands in each save/restore sequence from the original BIN. Register IDs are1 and4..31, offsets4..116. It verifies CSR804 set-mask32 before the frame+0 MEPC load/write, the two SP+128 operations, IRQ SP-128, exact MRET words, GP+384 address formation, and raw32-bit `84DA JALR a0` with link84DE. Those pieces partition both complete source bodies. It also reconstructs the same212 source bytes from the retained native `vector_native.c`, without compiling or executing that RV32 source. Six in-memory raw-operand mutations are rejected.

The C code matches this limited contract. 8448 assumes an inherited frame and does not save one. 8498 saves29 GPRs, leaves GP unsaved, does not save/restore MEPC, retains the raw callback value in a0 while clearing bit0 for the control target, and adds no NULL guard. After a synthetic callback returns, it uses live SP and fresh frame reads; callback changes are not replaced by an entry snapshot. Partial-known memory words propagate. HALT, TRANSFER, unknown addresses/targets and observation budgets retain the already effective prefix.

The parent final C11/C++17 receipts each record16 groups/1295 checks. Both actual x64 PE host executables, all six current source/document pins and the source-proof pins have been read back. `review.json.parent_receipts` contains the exact path/hash pair for each official receipt. These host EXEs are not original firmware artifacts.

The separate `independent_cases.c` was compiled with MSVC `/W4 /WX` against the unchanged parent C source in C11 and C++17 modes. Both fresh host runs passed11 groups/713 checks. They cover:

- Unknown bit0 versus an additional unknown target bit, preserving raw a0 while allowing only the determinable cleared target.
- Callback-produced unknown SP after29 stores, alternate live SP/frame, partial-known restored registers, and callback-modified MEPC/GP.
- Callback TRANSFER retaining memory/SP/GP effects without a restore.
- CSR_WRITE effect followed by HALT, and a failed later frame read preserving earlier restored words.
- Budgets before the first observation and at the callback, absent providers, uint32 address wrap, and a zero callback target without an invented guard.

Two interface questions are explicitly resolved by the final parent README. The budget counts provider observations, so earlier pure arithmetic or the RA=84DE assignment can precede a blocked callback observation. A valid synthetic callback preserves architectural gpr0 and engine control, while it may change GPR1..31, observed CSRs and synthetic memory. These are own-model constraints, not a proved resident callee ABI.

Read-only replay:

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-entry-irq-contract-2026-10-21/frame-review/check-review.py --check
```

To create additional independent synthetic receipts in this new review folder, use `verify-independent.ps1` and `verify-independent.ps1 -Cpp`. Replay needs the pinned workspace source/proof/artifact paths. The checker does not rerun host EXEs or original instructions. The final seal retains review sources, receipts, host artifacts and logs. No parent source/test, ROOT native, D or preceding seal is edited; no network, hardware, emulation or target execution occurs. Physical IRQ ABI, original frame producer and OTA readiness remain unproved.
