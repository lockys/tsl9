OUTPUT_ARCH(riscv)
ENTRY(__tsl9v4160_call_8a56)
SECTIONS { .text.tsl9_tx_composite 0x8A56 : { KEEP(*(.text.tsl9_tx_entry)) KEEP(*(.text.tsl9_tx_valid_body)) KEEP(*(.text.tsl9_tx_oversized_return)) } /DISCARD/ : { *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) } }
ASSERT(SIZEOF(.text.tsl9_tx_composite) == 280, "TX size mismatch")
