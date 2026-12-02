#include "target_irq.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error These IRQ entries are RV32-only, never host substitutes.
#endif
/* Preimplementation test stub, deliberately fails original-byte verification. */
__attribute__((naked,noreturn,used,section(".text.tsl9_ble_bb")))
void tsl9_ble_bb_irq(void){__asm__ volatile("mret");}
__attribute__((naked,noreturn,used,section(".text.tsl9_ble_lle")))
void tsl9_ble_lle_irq(void){__asm__ volatile("mret");}
