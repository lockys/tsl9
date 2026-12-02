#include "target_board_init.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "This module requires the original RV32 register/CSR/MMIO ABI."
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Readable native instruction reconstruction in C11/C++17.
 * No embedded firmware array, dummy call target, memory allocation, or clock guess.
 * Exact original register side effects, instruction widths and MMIO ordering matter.
 * Helpers use the original assembly a0=mask/a1=enable ABI; they are private.
 */
static void tsl9_board_rcc_apb2_enable_18e78(void) __asm__("tsl9_board_rcc_apb2_enable_18e78") TSL9_NATIVE;
static void tsl9_board_rcc_apb1_enable_18e96(void) __asm__("tsl9_board_rcc_apb1_enable_18e96") TSL9_NATIVE;
static void tsl9_board_rcc_apb2_reset_18eb4(void) __asm__("tsl9_board_rcc_apb2_reset_18eb4") TSL9_NATIVE;
static void tsl9_board_rcc_apb1_reset_18ed2(void) __asm__("tsl9_board_rcc_apb1_reset_18ed2") TSL9_NATIVE;

TSL9_NATIVE void tsl9_board_clock_irq_init(void) { __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

TSL9_NATIVE void tsl9_board_delay_calibrate(void) { __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

TSL9_NATIVE void tsl9_board_watchdog_init(void) { __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE void tsl9_board_rcc_apb2_enable_18e78(void) { __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE void tsl9_board_rcc_apb1_enable_18e96(void) { __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE void tsl9_board_rcc_apb2_reset_18eb4(void) { __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE void tsl9_board_rcc_apb1_reset_18ed2(void) { __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }
