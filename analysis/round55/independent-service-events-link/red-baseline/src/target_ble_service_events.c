#include "target_ble_service_events.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 only; never execute on the host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Static V4.1.00 event glue. ROM/GP ABI and deferred callbacks remain unproved.
 * No initialized data, lookup payloads, or replacement callees are embedded. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_ble_connections_36[];
extern unsigned char __tsl9_ble_service_state_12[];
extern unsigned char __tsl9_ble_service_state_24[];
extern unsigned char __tsl9_config_records[];
extern void tsl9_internal_rtc_select_1950c(void);
extern void tsl9_internal_scheduler_register_9102(void);
extern void tsl9_runtime_unported_13156(void);
extern void tsl9_runtime_unported_13cc8(void);
extern void tsl9_runtime_unported_15378(void);
#ifdef __cplusplus
}
#endif
static TSL9_NATIVE void tsl9_service_events_slot_10c16(void) __asm__("tsl9_service_events_slot_10c16");
static TSL9_NATIVE void tsl9_service_events_scan_10c48(void) __asm__("tsl9_service_events_scan_10c48");
static TSL9_NATIVE void tsl9_service_events_dispatch_111d2(void) __asm__("tsl9_service_events_dispatch_111d2");
static TSL9_NATIVE void tsl9_service_events_pending_133fa(void) __asm__("tsl9_service_events_pending_133fa");
static TSL9_NATIVE void tsl9_service_events_enqueue_13af0(void) __asm__("tsl9_service_events_enqueue_13af0");

static TSL9_NATIVE __attribute__((section(".text.tsl9_service_events_slot_10c16"))) void tsl9_service_events_slot_10c16(void){__asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");}

static TSL9_NATIVE __attribute__((section(".text.tsl9_service_events_scan_10c48"))) void tsl9_service_events_scan_10c48(void){__asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");}

static TSL9_NATIVE __attribute__((section(".text.tsl9_service_events_dispatch_111d2"))) void tsl9_service_events_dispatch_111d2(void){__asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");}

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_112be"))) void tsl9_runtime_unported_112be(void){__asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");}

static TSL9_NATIVE __attribute__((section(".text.tsl9_service_events_pending_133fa"))) void tsl9_service_events_pending_133fa(void){__asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");}

static TSL9_NATIVE __attribute__((section(".text.tsl9_service_events_enqueue_13af0"))) void tsl9_service_events_enqueue_13af0(void){__asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");}

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_196b0"))) void tsl9_runtime_unported_196b0(void){__asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");}

