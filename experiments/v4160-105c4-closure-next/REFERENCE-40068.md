# V1.31 reference slot 0x40068: bounded static evidence

This is an offline **public SDK reference candidate**, not a dump of the installed TSL9 ROM, nor a provider implementation or CPU emulator. The local carrier `analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin` maps file offset 0 to flash 0x40000, has 191078 bytes, and SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`. It must already exist; no download or substitute is used. At file offset 0x68 bytes `ba 31 04 00` decode little-endian to 0x431ba. The prior [message API study](../tsl9-resident-message-api/README.md) identifies slot13 as candidate `tmos_msg_deallocate`, based on the saved SDK header; this script does not independently verify that header.

`reference_40068.py` checks the entire 78-byte [0x431ba,0x43208) body against a per-instruction byte ledger and verifies contiguous instruction boundaries. It decodes branch displacements, the AUIPC/JALR pair and the return encoding, after strict full-carrier length/hash validation. This is an exact-match bounded static check, not a general disassembler or an independent proof of all instruction semantics. Its private `_inspect_bytes` deliberately bypasses identity only for mutation tests; it must not be used to authenticate a carrier. Unknown or changed bytes fail closed. FENCE.I and any other platform-specific effects are **not executed or simulated**.

| Address | Static interpretation / boundary |
|---|---|
| 0x431ba–0x431ce | 16-byte frame; save registers; read 0x4002420c, write zero, FENCE.I. MMIO/IRQ effects unknown. |
| 0x431d2 | `bnez a0, 0x431e4`; zero falls through to restore MMIO, set a0=5, common epilogue. |
| 0x431e4–0x431ec | `lbu a4,-2(a0)`; compare with 255; equal branch to 0x431f8. |
| 0x431f0–0x431f6 | restore MMIO, set a0=4, jump 0x431da. |
| 0x431f8/0x431fc | AUIPC/JALR external call target 0x20000110; normal return continues at 0x43200. Callee body/effects are not part of this evidence. |
| 0x43200–0x43206 | after assumed normal callee return, set a0=0, restore MMIO, jump 0x431da. |
| 0x431da–0x431e2 | restore registers/frame and `ret`. This is the only local return instruction. |

The return values and MMIO restore descriptions are static path interpretations, conditional on the accesses succeeding and the external callee returning; they do not establish that a free actually occurred, IRQ semantics, callee preservation, or hardware behavior. The candidate uses incoming a0 unchanged as the external-call argument on the equal branch; no safety or ownership validation is shown beyond the byte check. The preceding allocator study describes a payload at underlying pointer +8 and marker at payload−2; that does not prove every pointer with byte 0xff there was allocated by it.

## Comparison with scheduler 0x91b4

The existing [entry probe](ENTRY-9124-PARTIAL.md) reports that, on its first-match nonzero slot+8 path, 0x91b4 reads target from `[0x40068]` and passes the slot+8 **value** in a0; in its stated entry scenario a1/a2/a3 are 0/0x107c0/15. The probe stops before JALR and does not prove the resident target identity. Therefore, *if* the installed slot actually resolves to this candidate and no intervening fault occurs, the call selects the non-NULL branch: the value must support a readable byte at `a0-2`; `0xff` selects the external helper boundary, any other byte selects local return 4. A nonzero integer alone does not prove mapped memory, correct allocation provenance, ownership, lifetime, alignment, successful release, or return. Candidate NULL return 5 is not reachable from that particular nonzero call path under these assumptions. Other callers/aliases and other initial conditions are not generalized here. The separate [state8 study](../tsl9-resident-state8-service/README.md) is also candidate-only and does not close this pointer provenance gap.

## Reproduce

From `experiments/v4160-105c4-closure-next`:

```sh
python -B reference_40068.py
python -B -m unittest -v test_reference_40068
python -B -O -m unittest -v test_reference_40068
```

Tests require the real carrier even for mutation cases; absence fails setup. In-memory mutations cover the slot, both conditional branches, both jumps, return, both call instructions, load, and fence: strict identity and separately the byte ledger reject each. Truncation and missing-file behavior are checked. No test executes target instructions or touches hardware; no BIN or existing source is modified.
