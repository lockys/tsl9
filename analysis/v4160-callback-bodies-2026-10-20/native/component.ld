ENTRY(__tsl9v4160_captured_body_f4d0)
SECTIONS {
  .text.tsl9v4160.callback_bodies_f4d0 0xf4d0 : { KEEP(*(.text.tsl9v4160.callback_bodies_f4d0)) }
  ASSERT(SIZEOF(.text.tsl9v4160.callback_bodies_f4d0) == 168, "capture-size")
  .text.tsl9v4160.callback_bodies_f578 0xf578 : { KEEP(*(.text.tsl9v4160.callback_bodies_f578)) }
  ASSERT(SIZEOF(.text.tsl9v4160.callback_bodies_f578) == 184, "capture-size")
 /DISCARD/ : { *(.comment) *(.note*) }
}
