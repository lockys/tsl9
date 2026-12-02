#include "target_ble_queue_callbacks.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 only; never execute on the host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* V4.1.00 raw register entries; ROM semantics and physical ABI remain unproved.
 * No initialized data, allocation layout or replacement target callees are embedded. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_config_records[];
extern void tsl9_internal_ble_frame_8cfa(void);
#ifdef __cplusplus
}
#endif
static TSL9_NATIVE void tsl9_ble_queue_copy_13960(void) __asm__("tsl9_ble_queue_copy_13960");
static TSL9_NATIVE void tsl9_ble_queue_route_13cac(void) __asm__("tsl9_ble_queue_route_13cac");

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_13156"))) void tsl9_runtime_unported_13156(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_ble_queue_copy_13960"))) void tsl9_ble_queue_copy_13960(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_ble_queue_route_13cac"))) void tsl9_ble_queue_route_13cac(void)
{
    __asm__ volatile ("ret");
}

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_13cc8"))) void tsl9_runtime_unported_13cc8(void)
{
    __asm__ volatile ("ret");
}
