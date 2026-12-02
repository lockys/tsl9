ENTRY(__tsl9v4160_call_9250)
SECTIONS {
  .text.tsl9v4160.core_flow_8180 0x8180 : { KEEP(*(.text.tsl9v4160.core_flow_8180)) }
  ASSERT(SIZEOF(.text.tsl9v4160.core_flow_8180) == 42, "section-size")
  .text.tsl9v4160.core_flow_9250 0x9250 : { KEEP(*(.text.tsl9v4160.core_flow_9250)) }
  ASSERT(SIZEOF(.text.tsl9v4160.core_flow_9250) == 64, "section-size")
  .text.tsl9v4160.core_flow_17bf6 0x17bf6 : { KEEP(*(.text.tsl9v4160.core_flow_17bf6)) }
  ASSERT(SIZEOF(.text.tsl9v4160.core_flow_17bf6) == 88, "section-size")
  /DISCARD/ : { *(.comment) *(.note*) }
}
