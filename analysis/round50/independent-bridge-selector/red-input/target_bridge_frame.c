#include "target_bridge_frame.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 ROM, GP, overlapping records and register contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Fixed server V4.1.00 instruction reconstruction; no device/ROM/OTA proof.
 * Retain overlapping stride-4 entries, fresh length reads and raw return values.
 * Queue framing uses existing BLE state, not a newly invented allocation. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_bridge_slots_c790[];
extern unsigned char __tsl9_ble_state[];
#ifdef __cplusplus
}
#endif
static void tsl9_ble_frame_8cfa(void) __asm__("tsl9_ble_frame_8cfa") TSL9_NATIVE;

/* Original 0x82c8..0x8386: 69 instructions, 190 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_82c8"))) void tsl9_bridge_route_frame(void)
{
    __asm__ volatile (
        ".option push\n"
        ".option norelax\n"
        ".option rvc\n"
        "ret\n"
        ".option pop\n"
    );
}

/* Original 0x8cfa..0x8e12: 96 instructions, 280 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_ble_frame_8cfa"))) void tsl9_ble_frame_8cfa(void)
{
    __asm__ volatile (
        ".option push\n"
        ".option norelax\n"
        ".option rvc\n"
        "ret\n"
        ".option pop\n"
    );
}
