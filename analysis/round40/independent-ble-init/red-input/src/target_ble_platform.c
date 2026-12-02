#include "target_ble_platform.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 GP, ROM, callback and shared-data ABI required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Static reconstruction only. ROM calls and six unknown functions remain opaque.
 * Do not execute/emulate original or rebuilt target, radio, hardware or Flash.
 * 19A94 is an unbounded callback-data reference, not a guessed 16-byte table.
 * 19736/identity internals and protected dispatch are not analyzed. */
#ifdef __cplusplus
extern "C" {
#endif
extern void tsl9_runtime_unported_12388(void);
extern void tsl9_runtime_unported_173bc(void);
extern void tsl9_runtime_unported_19736(void);
extern void tsl9_runtime_unported_1986a(void);
extern void tsl9_runtime_unported_85e2(void);
extern void tsl9_runtime_unported_87c4(void);
extern unsigned char __tsl9_ble_state[];
extern unsigned char __tsl9_ble_service_callbacks[];
extern unsigned char __tsl9_scheduler_slots[];
#ifdef __cplusplus
}
#endif
static const unsigned char ble_advertising[13]
    __asm__("tsl9_ble_advertising_19a84")
    __attribute__((used, section(".rodata.tsl9_ble_advertising_19a84"), aligned(1))) =
    {0x02,0x01,0x06,0x03,0x02,0xf0,0xff,0x05,0x09,0x54,0x53,0x4c,0x39};
static void tsl9_ble_scheduler_init_9058(void) __asm__("tsl9_ble_scheduler_init_9058") TSL9_NATIVE;
static void tsl9_ble_scheduler_event_8ff8(void) __asm__("tsl9_ble_scheduler_event_8ff8") TSL9_NATIVE;
static void tsl9_ble_param_85c0(void) __asm__("tsl9_ble_param_85c0") TSL9_NATIVE;

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_8e82"))) void tsl9_ble_platform_init(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_ble_scheduler_init_9058"))) void tsl9_ble_scheduler_init_9058(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_ble_scheduler_event_8ff8"))) void tsl9_ble_scheduler_event_8ff8(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_ble_param_85c0"))) void tsl9_ble_param_85c0(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }
