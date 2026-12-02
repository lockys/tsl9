#include "target_identity_reader.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 identity reader only; never host execute"
#endif
__attribute__((naked,noinline,used,section(".text.tsl9_runtime_unported_18caa")))
void tsl9_identity_reader_native(uint8_t *output6 __attribute__((unused))) {
 __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

