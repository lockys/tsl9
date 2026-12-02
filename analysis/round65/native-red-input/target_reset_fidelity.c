#include "target_reset_fidelity.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 reset only; never host-execute this component"
#endif
/* Fixed V4.1.00 observed148B span, represented without duplicating existing
 * vector defaults1848C/18490:138B reset path plus private4B MRET at18488.
 * This is a native representation split, not recovered original symbols.
 * Preserve GP+136 endpoints, five CSR writes,4B clock JAL/ROM tail and
 * incidental registers. Linker stack_top/data/ROM providers remain unknown. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_data_start[];
extern unsigned char __tsl9_stack_top[];
extern unsigned char __tsl9_data_load[];
extern unsigned char __tsl9_bss_end[];
extern unsigned char __tsl9_vector_table[];
extern unsigned char __tsl9_runtime_entry[];
extern void sc_native_init(void);
extern unsigned char __tsl9_rom_entry[];
#ifdef __cplusplus
}
#endif
static void reset_mret65(void) __asm__("tsl9_reset_mret_18488");

__attribute__((naked,noinline,used,section(".text.tsl9_reset_entry")))
void tsl9_reset_entry(void) {
 __asm__ volatile(
  ".option push\n"
  ".option norelax\n"
  ".option nopic\n"
  ".option rvc\n"
  "ret\n"
  ".option pop\n"
 );
}

__attribute__((naked,noinline,used,section(".text.tsl9_reset_mret_18488")))
static void reset_mret65(void) {
 __asm__ volatile(
  ".option push\n"
  ".option norelax\n"
  ".option nopic\n"
  ".option rvc\n"
  "ret\n"
  ".option pop\n"
 );
}
