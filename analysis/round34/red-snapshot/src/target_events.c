#include "target_events.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Target event entries require RV32"
#endif
/* Deliberately wrong RED fixture. Never linked into a final image. */
__attribute__((naked, used, section(".text.tsl9_context_restore_irq")))
void tsl9_context_restore_irq(void) { __asm__ volatile("mret"); }
__attribute__((naked, used, section(".text.tsl9_exti_5_9_irq")))
void tsl9_exti_5_9_irq(void) { __asm__ volatile("mret"); }
__attribute__((naked, used, section(".text.tsl9_rtc_alarm_irq")))
void tsl9_rtc_alarm_irq(void) { __asm__ volatile("mret"); }
static void event_18bda(void) __asm__("tsl9_event_exti_clear_18bda");
__attribute__((naked, used, section(".text.tsl9_event_exti_clear_18bda")))
static void event_18bda(void) { __asm__ volatile("mret"); }
static void event_18fc6(void) __asm__("tsl9_event_rtc_wait_18fc6");
__attribute__((naked, used, section(".text.tsl9_event_rtc_wait_18fc6")))
static void event_18fc6(void) { __asm__ volatile("mret"); }
static void event_18fd6(void) __asm__("tsl9_event_rtc_clear_core_18fd6");
__attribute__((naked, used, section(".text.tsl9_event_rtc_clear_core_18fd6")))
static void event_18fd6(void) { __asm__ volatile("mret"); }
static void event_18fea(void) __asm__("tsl9_event_rtc_clear_18fea");
__attribute__((naked, used, section(".text.tsl9_event_rtc_clear_18fea")))
static void event_18fea(void) { __asm__ volatile("mret"); }

