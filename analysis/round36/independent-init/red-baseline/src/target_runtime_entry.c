#include "target_runtime_entry.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 Runtime entry required"
#endif
/* Deliberately wrong RED fixture. Never a final image. */
__attribute__((naked, used, section(".text.__tsl9_runtime_entry")))
void __tsl9_runtime_entry(void) { __asm__ volatile("mret"); }
static void entry_8180(void) __asm__("tsl9_entry_main_8180");
__attribute__((naked, used, section(".text.tsl9_entry_main_8180")))
static void entry_8180(void) { __asm__ volatile("mret"); }
static void entry_922e(void) __asm__("tsl9_entry_init_922e");
__attribute__((naked, used, section(".text.tsl9_entry_init_922e")))
static void entry_922e(void) { __asm__ volatile("mret"); }
static void entry_18588(void) __asm__("tsl9_entry_clock_update_18588");
__attribute__((naked, used, section(".text.tsl9_entry_clock_update_18588")))
static void entry_18588(void) { __asm__ volatile("mret"); }
static void entry_16d6e(void) __asm__("tsl9_entry_exti_consume_16d6e");
__attribute__((naked, used, section(".text.tsl9_entry_exti_consume_16d6e")))
static void entry_16d6e(void) { __asm__ volatile("mret"); }
static void entry_12a68(void) __asm__("tsl9_entry_can_consume_12a68");
__attribute__((naked, used, section(".text.tsl9_entry_can_consume_12a68")))
static void entry_12a68(void) { __asm__ volatile("mret"); }

