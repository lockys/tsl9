/* Readable C for the C0 CAN-receive actions STOP (0x147AE) and RECEIVE-ALL (0x147C6), v4.1.60.
 * Offline structural description only. These are the action bodies the 0xC0 dispatch
 * (experiments/v4160-14056-cmd192-can-stream-readable) jumps to. s1 = handle.
 *
 *   0x13BA6(handle, sel) : status-report builder
 *   0x820C(idx)          : config-slot clear ([gp+193+idx]=0 for idx<=2)
 *   0x1074C(a0)          : CAN receive subsystem stop
 *   0x12A6E(slot)        : CAN receive-enable for stream slot 0/1/2
 *
 *   STOP (C0 00):         report_13ba6(s1,0); cfg_slot_clear_820c(0); can_rx_stop_1074c(0);
 *   RECEIVE-ALL (C0 01):  report_13ba6(s1,2); can_rx_enable_12a6e(0); (1); (2);
 */
#include <stdint.h>

extern void report_13ba6(uint32_t handle, uint32_t sel);
extern void cfg_slot_clear_820c(uint32_t idx);
extern void can_rx_stop_1074c(uint32_t a0);
extern void can_rx_enable_12a6e(uint32_t slot);

void can_rx_stop_147ae(uint32_t handle /*s1*/) {
    report_13ba6(handle, 0u);
    cfg_slot_clear_820c(0u);
    can_rx_stop_1074c(0u);
}

void can_rx_receive_all_147c6(uint32_t handle /*s1*/) {
    report_13ba6(handle, 2u);
    can_rx_enable_12a6e(0u);
    can_rx_enable_12a6e(1u);
    can_rx_enable_12a6e(2u);
}
