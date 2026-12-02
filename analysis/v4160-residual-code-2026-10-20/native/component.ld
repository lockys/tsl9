ENTRY(__tsl9v4160_call_9ae4)
SECTIONS {
 .text.tsl9v4160.residual_code_9ae4 0x9ae4 : { KEEP(*(.text.tsl9v4160.residual_code_9ae4)) }
 ASSERT(SIZEOF(.text.tsl9v4160.residual_code_9ae4) == 12, "capture-size")
 .text.tsl9v4160.residual_code_f666 0xf666 : { KEEP(*(.text.tsl9v4160.residual_code_f666)) }
 ASSERT(SIZEOF(.text.tsl9v4160.residual_code_f666) == 12, "capture-size")
 /DISCARD/ : { *(.comment) *(.note*) }
}
