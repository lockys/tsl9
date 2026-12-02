#include "target_peripherals.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 peripheral entries required"
#endif
/* Deliberately wrong six-body RED fixture, never a linked image. */
__attribute__((naked, used, section(".text.tsl9_can_rx0_irq")))
void tsl9_can_rx0_irq(void) { __asm__ volatile("mret"); }
static void periph_18acc(void) __asm__("tsl9_periph_can_capture_18acc");
__attribute__((naked, used, section(".text.tsl9_periph_can_capture_18acc")))
static void periph_18acc(void) { __asm__ volatile("mret"); }
static void periph_129d8(void) __asm__("tsl9_periph_can_enqueue_129d8");
__attribute__((naked, used, section(".text.tsl9_periph_can_enqueue_129d8")))
static void periph_129d8(void) { __asm__ volatile("mret"); }
__attribute__((naked, used, section(".text.tsl9_timer3_irq")))
void tsl9_timer3_irq(void) { __asm__ volatile("mret"); }
static void periph_81b0(void) __asm__("tsl9_periph_clock_81b0");
__attribute__((naked, used, section(".text.tsl9_periph_clock_81b0")))
static void periph_81b0(void) { __asm__ volatile("mret"); }
static void periph_93cc(void) __asm__("tsl9_periph_timer_stop_93cc");
__attribute__((naked, used, section(".text.tsl9_periph_timer_stop_93cc")))
static void periph_93cc(void) { __asm__ volatile("mret"); }

