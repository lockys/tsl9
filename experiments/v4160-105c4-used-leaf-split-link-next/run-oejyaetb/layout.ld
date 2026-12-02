PHDRS { evidence PT_NULL; }
SECTIONS {
 .out_target 0x105c4 : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_state_records_provider_105c4)) } :NONE
 .out_trampoline_b 0x107c6 : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_state_records_provider_107c6)) } :NONE
 .out_trampoline_a 0x1083c : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_external_1083c)) } :NONE
 .out_caller_a 0x10944 : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_external_10944)) } :NONE
 .out_tail 0x10bbe : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_state_records_block_10bbe)) } :NONE
 .out_caller_b 0x10bde : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_state_records_block_10bde)) } :NONE
 .out_neighbor 0x105d0 : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_state_records_provider_105d0)) } :NONE
 .out_neighbor_branch 0x105e8 : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_state_records_block_105e8)) } :NONE
 .out_neighbor_return 0x105e4 : SUBALIGN(1) { KEEP(*(.text.tsl9_feature_state_records_block_105e4)) } :NONE
 /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }
}
