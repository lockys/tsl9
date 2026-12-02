#include "target_rf_timer.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 GP, ROM, Timer/RF and SRAM contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Offline static reconstruction; never execute as host code.
 * Preserve raw32 gates, low-byte/halfword stores, unsigned arithmetic and fresh reads.
 * Timer state is shared; new state/callback addresses remain explicit UND references.
 * The 1049A self-reference has explicit standard HI20/LO12 relocations. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_timer_state[];
extern unsigned char __tsl9_state_bfb4[];
extern void tsl9_shared_timer_stop_entry(void) __asm__("tsl9_internal_timer_stop_93cc");
extern void tsl9_shared_gate_entry(void) __asm__("tsl9_internal_gate_8214");
extern void tsl9_shared_cancel_entry(void) __asm__("tsl9_internal_scheduler_cancel_908e");
extern void tsl9_shared_gpio_setup_entry(void) __asm__("tsl9_internal_gpio_setup_9a02");
extern void tsl9_shared_scheduler_register_entry(void) __asm__("tsl9_internal_scheduler_register_9102");
extern void tsl9_runtime_unported_13b5c(void);
extern void tsl9_runtime_unported_170e2(void);
#ifdef __cplusplus
}
#endif
static void tsl9_rf_flag_81aa(void) __asm__("tsl9_rf_flag_81aa") TSL9_NATIVE;
static void tsl9_rf_enabled_843a(void) __asm__("tsl9_rf_enabled_843a") TSL9_NATIVE;
static void tsl9_timer_start_9388(void) __asm__("tsl9_timer_start_9388") TSL9_NATIVE;
static void tsl9_timer_prepare_93ee(void) __asm__("tsl9_timer_prepare_93ee") TSL9_NATIVE;
static void tsl9_timer_mode_9770(void) __asm__("tsl9_timer_mode_9770") TSL9_NATIVE;
static void tsl9_rf_flag_9edc(void) __asm__("tsl9_rf_flag_9edc") TSL9_NATIVE;
static void tsl9_rf_cancel_1049a(void) __asm__("tsl9_rf_cancel_1049a") TSL9_NATIVE;
static void tsl9_rf_schedule_16f4a(void) __asm__("tsl9_rf_schedule_16f4a") TSL9_NATIVE;
static void tsl9_rf_control_17048(void) __asm__("tsl9_rf_control_17048") TSL9_NATIVE;

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_flag_81aa"))) void tsl9_rf_flag_81aa(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_enabled_843a"))) void tsl9_rf_enabled_843a(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_timer_start_9388"))) void tsl9_timer_start_9388(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_timer_prepare_93ee"))) void tsl9_timer_prepare_93ee(void)
{
    __asm__ volatile ("ret");
}

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_9432"))) void tsl9_timer_schedule(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_timer_mode_9770"))) void tsl9_timer_mode_9770(void)
{
    __asm__ volatile ("ret");
}

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_9936"))) void tsl9_timer_initialize(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_flag_9edc"))) void tsl9_rf_flag_9edc(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_cancel_1049a"))) void tsl9_rf_cancel_1049a(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_schedule_16f4a"))) void tsl9_rf_schedule_16f4a(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_control_17048"))) void tsl9_rf_control_17048(void)
{
    __asm__ volatile ("ret");
}

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_17176"))) void tsl9_rf_initialize(void)
{
    __asm__ volatile ("ret");
}
