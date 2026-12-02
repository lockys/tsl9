#include "target_rf_runtime.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 GP, RF, ROM and shared-state register contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Static reconstruction only. No target execution/emulation or hardware operation.
 * Original RF state base/addends are observations, not a proved new allocation.
 * ROM behavior, dynamic callback ABI/lifetime and caller payload bounds remain unverified. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_rf_state[];
#ifdef __cplusplus
}
#endif
static void tsl9_rf_complete_171c2(void) __asm__("tsl9_rf_complete_171c2") TSL9_NATIVE;
static void tsl9_rf_retry_17216(void) __asm__("tsl9_rf_retry_17216") TSL9_NATIVE;
static void tsl9_rf_task_1724a(void) __asm__("tsl9_rf_task_1724a") TSL9_NATIVE;
static void tsl9_rf_status_172c2(void) __asm__("tsl9_rf_status_172c2") TSL9_NATIVE;

__asm__(".globl __tsl9_rf_state\n");

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_complete_171c2"))) void tsl9_rf_complete_171c2(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_retry_17216"))) void tsl9_rf_retry_17216(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_task_1724a"))) void tsl9_rf_task_1724a(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_status_172c2"))) void tsl9_rf_status_172c2(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_1730e"))) void tsl9_rf_transmit(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_173bc"))) void tsl9_rf_init(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }
