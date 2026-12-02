#include "target_rf_queue.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 GP, RF queue, ROM and scheduler register contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Offline static reconstruction. No target execution or hardware operation.
 * Queue/lookup/layout and ROM/callback contracts are explicit dependencies.
 * Partial stack writes, full-width arguments and fresh reads must remain exact. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_scheduler_slots[];
extern unsigned char __tsl9_rf_queue[];
extern const unsigned char __tsl9_rf_queue_lookup[];
extern void tsl9_rf_transmit_register_entry(void) __asm__("tsl9_runtime_unported_1730e");
extern void tsl9_scheduler_register_internal(void) __asm__("tsl9_internal_scheduler_register_9102");
extern void tsl9_queue_unported_c612(void) __asm__("tsl9_runtime_unported_c612");
#ifdef __cplusplus
}
#endif
static void tsl9_scheduler_cancel_908e(void) __asm__("tsl9_scheduler_cancel_908e") TSL9_NATIVE;
static void tsl9_rf_queue_complete_1743a(void) __asm__("tsl9_rf_queue_complete_1743a") TSL9_NATIVE;
static void tsl9_rf_queue_handshake_17474(void) __asm__("tsl9_rf_queue_handshake_17474") TSL9_NATIVE;
static void tsl9_rf_queue_task_174cc(void) __asm__("tsl9_rf_queue_task_174cc") TSL9_NATIVE;
static void tsl9_rf_queue_empty_frame_176cc(void) __asm__("tsl9_rf_queue_empty_frame_176cc") TSL9_NATIVE;
static void tsl9_rf_queue_frame_1771c(void) __asm__("tsl9_rf_queue_frame_1771c") TSL9_NATIVE;
static void tsl9_rf_queue_select_1775e(void) __asm__("tsl9_rf_queue_select_1775e") TSL9_NATIVE;
static void tsl9_rf_queue_start_17966(void) __asm__("tsl9_rf_queue_start_17966") TSL9_NATIVE;
static void tsl9_rf_queue_enable_17998(void) __asm__("tsl9_rf_queue_enable_17998") TSL9_NATIVE;

/* RED test scaffold, not reconstructed production behavior: 0x908e. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_scheduler_cancel_908e"))) void tsl9_scheduler_cancel_908e(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x1743a. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_queue_complete_1743a"))) void tsl9_rf_queue_complete_1743a(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x17474. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_queue_handshake_17474"))) void tsl9_rf_queue_handshake_17474(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x174cc. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_queue_task_174cc"))) void tsl9_rf_queue_task_174cc(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x17650. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_17650"))) void tsl9_rf_queue_enqueue(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x176cc. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_queue_empty_frame_176cc"))) void tsl9_rf_queue_empty_frame_176cc(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x1771c. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_queue_frame_1771c"))) void tsl9_rf_queue_frame_1771c(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x1775e. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_queue_select_1775e"))) void tsl9_rf_queue_select_1775e(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x17966. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_queue_start_17966"))) void tsl9_rf_queue_start_17966(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x17998. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_rf_queue_enable_17998"))) void tsl9_rf_queue_enable_17998(void)
{
    __asm__ volatile ("ret\n");
}

/* RED test scaffold, not reconstructed production behavior: 0x179ca. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_179ca"))) void tsl9_rf_queue_init(void)
{
    __asm__ volatile ("ret\n");
}
