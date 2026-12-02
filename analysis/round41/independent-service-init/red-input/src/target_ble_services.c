#include "target_ble_services.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 GP, MMIO, ROM and callback ABI required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Offline reconstruction. No target execution/emulation or hardware operations.
 * ROM function signatures, callback lifetimes and RAM allocation remain unknown.
 * 112BE/11844/196B0 are opaque callback-address candidates only. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_ble_connections_36[];
extern unsigned char __tsl9_ble_service_state_12[];
extern unsigned char __tsl9_ble_service_state_24[];
extern void tsl9_internal_rcc_apb1_18e96(void);
extern void tsl9_internal_rtc_wait_18fc6(void);
extern void tsl9_runtime_unported_112be(void);
extern void tsl9_runtime_unported_11844(void);
extern void tsl9_runtime_unported_196b0(void);
#ifdef __cplusplus
}
#endif
static void tsl9_rtc_startup_198aa(void) __asm__("tsl9_rtc_startup_198aa") TSL9_NATIVE;
static void tsl9_rtc_startup_18dca(void) __asm__("tsl9_rtc_startup_18dca") TSL9_NATIVE;
static void tsl9_rtc_startup_18df2(void) __asm__("tsl9_rtc_startup_18df2") TSL9_NATIVE;
static void tsl9_rtc_startup_18e1a(void) __asm__("tsl9_rtc_startup_18e1a") TSL9_NATIVE;
static void tsl9_rtc_startup_18e2e(void) __asm__("tsl9_rtc_startup_18e2e") TSL9_NATIVE;
static void tsl9_rtc_startup_18e3a(void) __asm__("tsl9_rtc_startup_18e3a") TSL9_NATIVE;
static void tsl9_rtc_startup_18f74(void) __asm__("tsl9_rtc_startup_18f74") TSL9_NATIVE;
static void tsl9_rtc_startup_18f9c(void) __asm__("tsl9_rtc_startup_18f9c") TSL9_NATIVE;
static void tsl9_rtc_startup_1950c(void) __asm__("tsl9_rtc_startup_1950c") TSL9_NATIVE;
static void tsl9_rtc_startup_18f1a(void) __asm__("tsl9_rtc_startup_18f1a") TSL9_NATIVE;
static void tsl9_rtc_startup_18ef0(void) __asm__("tsl9_rtc_startup_18ef0") TSL9_NATIVE;
static void tsl9_rtc_startup_18f02(void) __asm__("tsl9_rtc_startup_18f02") TSL9_NATIVE;
static void tsl9_rtc_startup_18fee(void) __asm__("tsl9_rtc_startup_18fee") TSL9_NATIVE;

__asm__(".globl __tsl9_ble_connections_36\n.globl __tsl9_ble_service_state_12\n.globl __tsl9_ble_service_state_24\n.globl tsl9_internal_rcc_apb1_18e96\n.globl tsl9_internal_rtc_wait_18fc6\n.globl tsl9_runtime_unported_112be\n.globl tsl9_runtime_unported_11844\n.globl tsl9_runtime_unported_196b0\n");

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_12388"))) void tsl9_ble_services_init(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_1986a"))) void tsl9_rtc_startup_init(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_198aa"))) void tsl9_rtc_startup_198aa(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18dca"))) void tsl9_rtc_startup_18dca(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18df2"))) void tsl9_rtc_startup_18df2(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18e1a"))) void tsl9_rtc_startup_18e1a(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18e2e"))) void tsl9_rtc_startup_18e2e(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18e3a"))) void tsl9_rtc_startup_18e3a(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18f74"))) void tsl9_rtc_startup_18f74(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18f9c"))) void tsl9_rtc_startup_18f9c(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_1950c"))) void tsl9_rtc_startup_1950c(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18f1a"))) void tsl9_rtc_startup_18f1a(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18ef0"))) void tsl9_rtc_startup_18ef0(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18f02"))) void tsl9_rtc_startup_18f02(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_rtc_startup_18fee"))) void tsl9_rtc_startup_18fee(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }
