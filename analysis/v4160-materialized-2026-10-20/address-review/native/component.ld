OUTPUT_ARCH(riscv)
SECTIONS {
 .rodata.tsl9v4160.readonly_1ab34_view 0x1ab34 : { KEEP(*(.rodata.tsl9v4160.readonly_1ab34_view)) }
 ASSERT(SIZEOF(.rodata.tsl9v4160.readonly_1ab34_view)==3, "Only three proved bytes")
 /DISCARD/ : { *(.comment) *(.note.GNU-stack) }
}
