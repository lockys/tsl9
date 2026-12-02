ENTRY(__tsl9v4160_image_entry)
SECTIONS {
  .text.tsl9v4160.image_entry 0x8000 : { KEEP(*(.text.tsl9v4160.image_entry)) }
  ASSERT(SIZEOF(.text.tsl9v4160.image_entry) == 4, "section-size")
  .rodata.tsl9v4160.vector_capture 0x8038 : { KEEP(*(.rodata.tsl9v4160.vector_capture)) }
  ASSERT(SIZEOF(.rodata.tsl9v4160.vector_capture) == 328, "section-size")
  .text.tsl9v4160.handler_8448 0x8448 : { KEEP(*(.text.tsl9v4160.handler_8448)) }
  ASSERT(SIZEOF(.text.tsl9v4160.handler_8448) == 78, "section-size")
  .text.tsl9v4160.handler_8498 0x8498 : { KEEP(*(.text.tsl9v4160.handler_8498)) }
  ASSERT(SIZEOF(.text.tsl9v4160.handler_8498) == 134, "section-size")
  .text.tsl9v4160.handler_979e 0x979e : { KEEP(*(.text.tsl9v4160.handler_979e)) }
  ASSERT(SIZEOF(.text.tsl9v4160.handler_979e) == 442, "section-size")
  .text.tsl9v4160.handler_12c24 0x12c24 : { KEEP(*(.text.tsl9v4160.handler_12c24)) }
  ASSERT(SIZEOF(.text.tsl9v4160.handler_12c24) == 52, "section-size")
  .text.tsl9v4160.handler_16fb6 0x16fb6 : { KEEP(*(.text.tsl9v4160.handler_16fb6)) }
  ASSERT(SIZEOF(.text.tsl9v4160.handler_16fb6) == 76, "section-size")
  .text.tsl9v4160.vector_loop_pool 0x18638 : { KEEP(*(.text.tsl9v4160.vector_loop_pool)) }
  ASSERT(SIZEOF(.text.tsl9v4160.vector_loop_pool) == 114, "section-size")
  .text.tsl9v4160.stub_18734 0x18734 : { KEEP(*(.text.tsl9v4160.stub_18734)) }
  ASSERT(SIZEOF(.text.tsl9v4160.stub_18734) == 4, "section-size")
  .text.tsl9v4160.stub_18738 0x18738 : { KEEP(*(.text.tsl9v4160.stub_18738)) }
  ASSERT(SIZEOF(.text.tsl9v4160.stub_18738) == 4, "section-size")
  .text.tsl9v4160.stub_1873c 0x1873c : { KEEP(*(.text.tsl9v4160.stub_1873c)) }
  ASSERT(SIZEOF(.text.tsl9v4160.stub_1873c) == 2, "section-size")
  .text.tsl9v4160.stub_1873e 0x1873e : { KEEP(*(.text.tsl9v4160.stub_1873e)) }
  ASSERT(SIZEOF(.text.tsl9v4160.stub_1873e) == 12, "section-size")
  .text.tsl9v4160.handler_19bd4 0x19bd4 : { KEEP(*(.text.tsl9v4160.handler_19bd4)) }
  ASSERT(SIZEOF(.text.tsl9v4160.handler_19bd4) == 28, "section-size")
  /DISCARD/ : { *(.comment) *(.note*) }
}
ASSERT((__tsl9v4160_ram0_address & 0xfff) == 0, "RAM0 page alignment")
