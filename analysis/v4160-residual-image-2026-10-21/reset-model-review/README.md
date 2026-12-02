# Independent readable reset model review

**PASS; no blocking findings.** The six model files under `experiments/tsl9-v4160-reset-contract/` are independently hash-bound to both final actual C11/C++17 receipts. The two inspected PE x64 host executables were replayed, each exit0 with five groups/459,392 checks. No compiler or original target was executed by this review.

Original ID2966 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` binds reset `[186AA,18734)`138B and initializer `[1AB60,1ABE0)`128B. The checker decodes the actual AUIPC/ADDI pairs, compressed increments/immediates, load/store operands, unsigned loop branches, CSR instructions and JAL targets. The source-map must match those derived facts. Six in-memory source-map mutations are rejected; these are metadata-comparator negatives, not compiled model mutants or target runs.

The readable implementation preserves this source sequence:

1.32 live source-word reads, each immediately followed by its destination store at GP20004000; partial known masks propagate unchanged.
2.8758 zero-word stores over `[20004080,2000C958)`.
3.BC0 WRITE31,804 WRITE3,MSTATUS **SET**1888,MTVEC WRITE803B.
4.Explicit clock-provider request1874A. Only ordinary return permits MEPC WRITE9008, then the unconditional source handoff40000.

There are8829 normal provider operations. HALT/TRANSFER/budget boundaries retain previous effects. Source mutation before the next read is visible, and clock mutation of copied RAM remains visible. No snapshot reset, register preservation, physical RAM validity or atomic rollback is invented. A terminal RC_TRANSFER/RC_ROM_BOUNDARY is an analysis stop at the original JALx0, not a successful physical reset or resident acceptance.

The tests cover13 selected cut positions for both HALT and TRANSFER (26 cases), observation budgets0/64/8828, missing provider, live mutations and partial known data. They do not test every possible8829 cut. The CSR test provider records request operands and distinguishes SET from WRITE; it does not model real CSR state or measure hardware old-bit preservation. Clock/ROM implementation, original ABI/IRQ state and GP contents at later registration remain open.

Recompute this review, including actual synthetic host replay:

```powershell
python -B apk-analysis/tsl9-v4160-residual-image-2026-10-21/reset-model-review/audit_current.py --check
```

`--check` reads the six fixed files, firmware/source-map, receipts/PE/compiler hashes and sealed members, runs only the two already-built synthetic host tests, and compares `review.json` byte-for-byte. It does not write reports, invoke the compiler, execute/emulate firmware, access hardware/network or modify ROOT/D/earlier seals. Synthetic check counts are not recovered functionality or physical OTA evidence.
