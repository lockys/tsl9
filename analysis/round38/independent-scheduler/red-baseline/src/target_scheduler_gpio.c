#include "target_scheduler_gpio.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Native RV32 register, ROM, GP and GPIO ABI required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Readable C11/C++17 native instruction reconstruction; never call on the host.
 * ROM calls/tail calls remain opaque. Preserve full mode register, fresh GP reads,
 * register side effects and all post-RET tails. No invented SRAM allocation. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_scheduler_slots[];
#ifdef __cplusplus
}
#endif
static void tsl9_sgpio_register_9102(void) __asm__("tsl9_sgpio_register_9102") TSL9_NATIVE;
static void tsl9_sgpio_pin_init_9a02(void) __asm__("tsl9_sgpio_pin_init_9a02") TSL9_NATIVE;
static void tsl9_sgpio_config_18cdc(void) __asm__("tsl9_sgpio_config_18cdc") TSL9_NATIVE;
static void tsl9_sgpio_idle_9ace(void) __asm__("tsl9_sgpio_idle_9ace") TSL9_NATIVE;
static void tsl9_sgpio_expire_9ab0(void) __asm__("tsl9_sgpio_expire_9ab0") TSL9_NATIVE;

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_9b2c"))) void tsl9_gpio_status_init(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_9b14"))) void tsl9_gpio_status_toggle(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_sgpio_register_9102"))) void tsl9_sgpio_register_9102(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_sgpio_pin_init_9a02"))) void tsl9_sgpio_pin_init_9a02(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_sgpio_config_18cdc"))) void tsl9_sgpio_config_18cdc(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_sgpio_idle_9ace"))) void tsl9_sgpio_idle_9ace(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_sgpio_expire_9ab0"))) void tsl9_sgpio_expire_9ab0(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }
