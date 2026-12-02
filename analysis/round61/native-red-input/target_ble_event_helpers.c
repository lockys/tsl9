#include "target_ble_event_helpers.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 original-register entries required; never execute on host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Fixed server V4.1.00 executable code only. Preserve raw widths, fresh
 * provider access, ownership/order, compressed calls/tails and self-recursion.
 * Numeric RAM relationships do not allocate storage. 17A22 and95EC stay opaque.
 * Recursive termination, stack bound and physical ROM/IRQ ABI are unknown. */
#ifdef __cplusplus
extern "C" {
#endif
extern void tsl9_internal_ble_frame_8cfa(void);
extern void tsl9_internal_scheduler_register_9102(void);
extern void tsl9_internal_timer_start_9388(void);
extern void tsl9_internal_timer_prepare_93ee(void);
extern void tsl9_internal_settings_write_12ef6(void);
extern void tsl9_internal_ble_queue_route_13cac(void);
extern void tsl9_runtime_unported_17a22(void);
extern void tsl9_event_reference_95ec(void);
extern unsigned char __tsl9_config_records[];
extern unsigned char __tsl9_ble_service_state_24[];
extern unsigned char __tsl9_ble_connections_36[];
extern unsigned char __tsl9_feature_state_c91c[];
extern unsigned char __tsl9_timer_state[];
#ifdef __cplusplus
}
#endif
static TSL9_NATIVE void tsl9_ble_helper_10af6(void) __asm__("tsl9_ble_helper_10af6");
static TSL9_NATIVE void tsl9_ble_helper_17d52(void) __asm__("tsl9_ble_helper_17d52");

/* Original0x8386..0x843a: 68 instructions/180 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_8386"))) void tsl9_runtime_unported_8386(void)
{
    __asm__ volatile ("ret");
}

/* Original0x10bdc..0x10c16: 22 instructions/58 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_10bdc"))) void tsl9_runtime_unported_10bdc(void)
{
    __asm__ volatile ("ret");
}

/* Original0x10cfe..0x10d2e: 16 instructions/48 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_10cfe"))) void tsl9_runtime_unported_10cfe(void)
{
    __asm__ volatile ("ret");
}

/* Original0x10d2e..0x10f74: 207 instructions/582 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_10d2e"))) void tsl9_runtime_unported_10d2e(void)
{
    __asm__ volatile ("ret");
}

/* Original0x17dfa..0x17e26: 13 instructions/44 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_17dfa"))) void tsl9_runtime_unported_17dfa(void)
{
    __asm__ volatile ("ret");
}

/* Original0x94e6..0x952c: 23 instructions/70 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_event_reference_94e6"))) void tsl9_event_reference_94e6(void)
{
    __asm__ volatile ("ret");
}

/* Original0x10af6..0x10b5c: 40 instructions/102 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_ble_helper_10af6"))) void tsl9_ble_helper_10af6(void)
{
    __asm__ volatile ("ret");
}

/* Original0x17d52..0x17dfa: 53 instructions/168 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_ble_helper_17d52"))) void tsl9_ble_helper_17d52(void)
{
    __asm__ volatile ("ret");
}
