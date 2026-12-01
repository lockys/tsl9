/* Readable C for the command 0xB0 (176) vehicle-status sub-handler in v4.1.60.
 * Offline structural description only. Entry 0x144F8, inside the 0x14056 dispatcher.
 *
 * Command 0xB0 is the vehicle-status / telemetry request (the module's B0 aggregate; see
 * experiments/v4160-tesla-vehicle-signals-readable for the vehicle fields it surfaces). This
 * slice is the rec[0] == 1 sub-case; any other rec[0] falls through to the command's jump-table
 * dispatch at 0x14740.
 *
 *   s0 = record pointer (saved a2), s1 = handle (saved a0).
 *   0x13BA6(handle, sel) : status-report builder; 0x13C4E() : change-notify.
 *
 *   if (rec[0] == 1) { report_13ba6(s1, 1); notify_13c4e(); return; }
 *   else goto 0x14740 (jump-table dispatch for the other B0 sub-codes).
 */
#include <stdint.h>

extern void report_13ba6(uint32_t handle, uint32_t sel);
extern void notify_13c4e(void);

/* Returns 1 if handled here (rec[0]==1), 0 if it falls through to 0x14740. */
int cmd176_vehicle_status_144f8(uint32_t handle /*s1*/, const uint8_t *rec /*s0*/) {
    if (rec[0] == 1u) {
        report_13ba6(handle, 1u);
        notify_13c4e();
        return 1;
    }
    return 0;   /* -> 0x14740 */
}
