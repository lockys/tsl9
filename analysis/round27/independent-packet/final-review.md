# R27 independent review result

Selected A0 packet and GD adapter contracts pass the independent checks below. This does not establish a linked Runtime image, physical ROM ABI, hardware execution, or Bluetooth OTA acceptance.

## Original instruction evidence

`audit_contract.py` freshly decoded the fixed Runtime body `[0x13160,0x133fa)` and all 24 direct targets. Its 25 ranges contain 439 unique instructions, all matching canonical addr/size/bytes/opcode/type and actual BIN bytes. The same audit was repeated after the final source tests and produced identical evidence; both fixed-input hashes stayed unchanged. See [evidence.json](evidence.json) and the field/order/consumption analysis in [contract.md](contract.md).

## Actual independent checks

| Scope | C | C++ |
| --- | --- | --- |
| Packet synthetic host tests | 10 groups, 5168 checks, 0 failures | 10 groups, 5168 checks, 0 failures |
| GD adapter synthetic host tests | 6 groups, 484 checks, 0 failures | 6 groups, 484 checks, 0 failures |
| Reconstructed packet RV32 object | 4816 bytes | 5008 bytes |

The host drivers compile with MSVC `/W4 /WX`; the RV32 driver uses Clang `-ffreestanding -fno-builtin -Wall -Wextra -Werror`, rv32imac/ilp32 and no relaxation. Host executables contain only our reconstructed/test code. Neither fixed original image was executed or emulated. Exact source, verifier, compiler, executable and object hashes are recorded in [final-receipts.json](final-receipts.json) and [adapter-receipts.json](adapter-receipts.json).

Both native objects are ELF32 little endian RISC-V ET_REL, entry0, flags1. Only `rp_init` and `rp_run_a0` are global exports with C ABI. Both have zero undefined symbols and zero nonempty writable allocated sections. Two relocations, types26/27, refer to the defined readonly `leaves` symbol (`_ZL6leaves` in C++); these still require correct final linker placement. Independent ELF structure parsing and llvm-readelf agree.

C object SHA256: `50b27ea80f41023379dd482e5608eeb9d3e1f1716f9ca5fef4f8f3b16b23d047`.

C++ object SHA256: `07411bbe4252397b6e8759ec4d7cfca1082d7e162482be8197217b7552532ff4`.

## Findings and resolution

- N1: Clang initially rejected ambiguous getter-loop indentation under `-Werror`. The parent added explicit braces; warning flags remained enabled. Actual pre-fix diagnostics are in [native-N1-diagnostics.json](native-N1-diagnostics.json).
- N2: The initial native objects referenced undefined `memcpy` from compiler lowering of a large request-structure assignment. The parent replaced it with field/active-argument copying. Final native parsing and readelf show no undefined symbols. Actual pre-fix object hashes and undefined-symbol evidence are in [native-N2-diagnostics.json](native-N2-diagnostics.json).
- OUT completion: a returned provider could leave prior zero-filled output looking valid. RP API v2 requires an explicit `memory_effects=1` declaration for successful typed OUT operations, and independent no-op tests now HALT at the exact request site. This declaration is a provider contract, not an assertion that physical ROM was executed or verified. HALT/TRANSFER do not roll back partial output or preceding prefix.

The initial independently compiled stub RED was 9/275/168, then the expanded consumed-mask matrix RED was 10/325/193; the receipts preserve the exact earlier test revisions and are not claimed to describe the final source. See [red-receipt.json](red-receipt.json) and [matrix-red-receipt.json](matrix-red-receipt.json).

## Adapter ownership and flow review

The GD adapter borrows its original `stack/known` and `dependency_out/dependency_known` arrays directly. Every tested ROM OUT request aliases the expected GD buffer slice. After RP's local machine leaves scope, GD's saved `last_request.buffer` still points into the owning GD arrays. The reply points to that same GD frame and declares a bounded 76-byte span. Logical OUT argument0 stays unknown rather than pretending to contain a native SP.

Adapter tests use the same actual synthetic TF RAM object throughout. They verify low19 timer knowledge, partial identity/copy knowledge, exact RAM/ROM failure site/address/needed-mask, partial-copy HALT/TRANSFER with prefix retention, sticky transfer, and counts without double increments. The existing B0 branch additionally passed a no-connection construction/return smoke with zero replies; this is not a native B0 implementation claim.

The legacy GD provider's `GB_RETURNED` means it declares the requested output bytes and masks supplied. The adapter explicitly maps that existing host contract into RP's completion marker. It does not strengthen a provider's factual evidence about resident ROM or target hardware.

## Remaining native gates

Original RAM/config addresses, task/callback identities, actual linked function placement, physical ROM table and calling convention, interrupt/lifetime behavior, boot/init/linker/stack compatibility, image packaging and OTA acceptance remain separate requirements. The caller-owned diagnostic buffers and known sidecars are real C objects but are not proof of the original native stack layout. `8CFA` remains a typed synchronous reply boundary; the selected packet module does not establish its physical transport backend. No native BIN or hardware-ready claim follows from these tests.

No unresolved finding remains within the selected packet/GD-adapter review scope. The full user objective remains incomplete.
