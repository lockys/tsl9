# Incoming caller and dispatcher entry: two-section diagnostic

This offline experiment compiles `incoming_protocol.c` and `ota_entry_14056.inc` as C and C++, retains only the caller section at `0x8a36` and the 66-byte entry section at `0x14056`, and links them at those addresses. The consumer name is a linker-created alias of the entry's section-backed symbol. The retained entry's external `tsl9_ota_entry_9c4a` is instead a numerical witness at `0x9c4a`.

The probe validates the full 76,800-byte reference BIN SHA-256, the caller's actual `R_RISCV_JAL` relocation at `0x8a48`, the final decoded JAL target and section-backed alias, and both complete retained sections against the BIN. The output has no `PT_LOAD` and is deleted with the temporary directory. Normal and `-O` tests each passed two tests, including controls for missing entry, wrong alias offset, altered caller or entry bytes, and a changed or extended BIN.

This does not link the other 84 dispatcher fragments or combine them with the 105c4 aggregate; it is not complete dispatcher, ABI, runtime or device validation and is not flashable. The numeric witness, BIN-offset mapping, compiler and source provenance remain assumptions. `--no-undefined` applies to retained sections; undefined symbols from discarded sections may remain in the ELF symbol table.
