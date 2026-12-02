#include "target_ble_event_handler.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original-register RV32 entry required; never execute on host."
#endif
/* Fixed server V4.1.00 code only. Preserve event priority, raw32 return,
 * all fresh indirect ROM accesses, message ownership and original bounds.
 * Referenced flash contents and five callees remain genuine dependencies.
 * Numeric RAM offsets neither allocate storage nor establish physical ABI. */
#ifdef __cplusplus
extern "C" {
#endif
extern void tsl9_runtime_unported_8386(void);
extern void tsl9_internal_scheduler_register_9102(void);
extern void tsl9_runtime_unported_10bdc(void);
extern void tsl9_internal_service_events_scan_10c48(void);
extern void tsl9_runtime_unported_10cfe(void);
extern void tsl9_runtime_unported_10d2e(void);
extern void tsl9_internal_service_events_dispatch_111d2(void);
extern void tsl9_runtime_unported_17dfa(void);
extern void tsl9_event_reference_94e6(void);
extern unsigned char __tsl9_ble_service_state_12[];
extern unsigned char __tsl9_ble_service_state_24[];
extern unsigned char __tsl9_ble_connections_36[];
extern unsigned char __tsl9_ble_event_ro_1a240[];
extern unsigned char __tsl9_ble_event_ro_1a248[];
extern unsigned char __tsl9_ble_event_ro_1a250[];
extern unsigned char __tsl9_ble_event_ro_1a264[];
extern unsigned char __tsl9_ble_event_ro_1a26c[];
extern unsigned char __tsl9_ble_event_ro_1a278[];
extern unsigned char __tsl9_ble_event_ro_1a280[];
extern unsigned char __tsl9_ble_event_ro_1a288[];
extern unsigned char __tsl9_ble_event_ro_1a298[];
extern unsigned char __tsl9_ble_event_ro_1a2a0[];
extern unsigned char __tsl9_ble_event_ro_1a2ac[];
extern unsigned char __tsl9_ble_event_ro_1a2b4[];
extern unsigned char __tsl9_ble_event_ro_1a2c0[];
extern unsigned char __tsl9_ble_event_ro_1a2c4[];
extern unsigned char __tsl9_ble_event_ro_1a2d0[];
extern unsigned char __tsl9_ble_event_ro_1a300[];
extern unsigned char __tsl9_ble_event_ro_1a30c[];
#ifdef __cplusplus
}
#endif

/* Original0x11844..0x12388: 915 instructions/2884 bytes. */
__attribute__((naked,noinline,used,section(".text.tsl9_runtime_unported_11844"))) void tsl9_runtime_unported_11844(void)
{
    __asm__ volatile ("ret");
}
