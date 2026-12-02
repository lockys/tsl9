/* Synthetic origin0x1000; ET_REL assertions do not prove final VMA/LMA. */
SECTIONS
{
  .text 0x3000 : { *(.text.old_user) *(.text.new_user) }
  .rodata.union 0x1000 : ALIGN(1)
  {
    KEEP(*(.rodata.new_prefix))
    KEEP(*(.rodata.old_a))
    KEEP(*(.rodata.new_gap))
    KEEP(*(.rodata.old_b))
    KEEP(*(.rodata.new_suffix))
  }
  .rodata.guard 0x2000 : ALIGN(1) { KEEP(*(.rodata.old_guard)) }
  /DISCARD/ : { *(.comment) *(.note.GNU-stack) }
}
ASSERT(SIZEOF(.rodata.union) == 24, "union must contain each synthetic origin byte once")
ASSERT(fixture_old_a == ADDR(.rodata.union)+4, "old_a origin changed")
ASSERT(fixture_old_b == ADDR(.rodata.union)+16, "old_b origin changed")
ASSERT(fixture_new_union == ADDR(.rodata.union), "new union origin changed")
ASSERT(fixture_new_view == ADDR(.rodata.union)+8, "new view origin changed")
