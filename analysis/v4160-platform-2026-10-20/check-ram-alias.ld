/* Relocatable section-relative alias experiment; not a physical layout. */
SECTIONS {
 .bss.tsl9v4160.ram 0 : {
  KEEP(*(.bss.tsl9v4160.ram))
  __tsl9v4160_alias_probe = __tsl9v4160_ram + 0x7EBC;
 }
}
