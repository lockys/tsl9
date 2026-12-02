#include "target_ble_dependencies.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 original-register entries required; never execute on host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Fixed server V4.1.00 executable code only. Preserve register state, stack read/write order and compressed calls/tails.
 * SP+7..10 prior reads feed a3/a4 across the call; do not remove them or zero
 * untouched record bytes. Numeric RAM relationships allocate no storage.
 * Physical ABI, record ownership, scheduler and transport success are unknown. */
#ifdef __cplusplus
extern "C" {
#endif
extern void tsl9_internal_timer_start_9388(void);
extern void tsl9_internal_timer_prepare_93ee(void);
extern void tsl9_runtime_unported_12864(void);
extern unsigned char __tsl9_feature_state_c91c[];
extern unsigned char __tsl9_timer_state[];
#ifdef __cplusplus
}
#endif

/* Original0x17a22..0x17a84: 29 instructions/98 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_17a22"))) void tsl9_runtime_unported_17a22(void)
{
    __asm__ volatile ("ret");
}

/* Original0x95ec..0x9636: 24 instructions/74 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_event_reference_95ec"))) void tsl9_event_reference_95ec(void)
{
    __asm__ volatile ("ret");
}
