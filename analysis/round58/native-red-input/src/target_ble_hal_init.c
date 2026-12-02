#include "target_ble_hal_init.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 original-register entry required; never execute on the host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Fixed V4.1.00 HAL code only. Preserve original checks, three error loops,
 * fresh ROM/MMIO accesses, stack/callback and six-byte result-copy ordering.
 * Identity reader18CAA, version contents and three callback bodies stay opaque.
 * Addresses and raw config operands do not allocate RAM or prove ROM/hardware ABI. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_ble_lib_version_1a7a0[];
extern unsigned char __tsl9_ble_heap_2000418c[];
extern void tsl9_runtime_unported_18caa(void);
extern void tsl9_runtime_unported_194ee(void);
extern void tsl9_runtime_unported_19512(void);
extern void tsl9_runtime_unported_19544(void);
extern void tsl9_internal_rtc_select_1950c(void);
#ifdef __cplusplus
}
#endif
static TSL9_NATIVE void tsl9_hal_ahb_gate_18e5a(void) __asm__("tsl9_hal_ahb_gate_18e5a");

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_19736"))) void tsl9_runtime_unported_19736(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_ahb_gate_18e5a"))) void tsl9_hal_ahb_gate_18e5a(void)
{
    __asm__ volatile ("ret");
}
