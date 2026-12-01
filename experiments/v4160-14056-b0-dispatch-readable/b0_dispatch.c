/* Readable C for the B0 (vehicle-status, cmd 0xB0=176) sub-command dispatch, v4.1.60.
 * Offline structural description only. Entry 0x14512 inside the 0x14056 dispatcher.
 *
 * rec[0] (0..4) selects a vehicle-status sub-handler through a 5-entry jump table of
 * self-relative offsets at 0x1A6A4; rec[0] > 4 returns. Sub-handler entries and their first
 * action (status-report builder 0x13BA6 with a selector, plus 0x12AD0 / provider reads):
 *   rec[0]==0 -> 0x1452E : report_13ba6(s1,0); x_12ad0(0)
 *   rec[0]==1 -> 0x1453E : report_13ba6(s1,3); x_12ad0(2)
 *   rec[0]==2 -> 0x1454A : report_13ba6(s1,3); then a provider status read + snapshot build
 *   rec[0]==3 -> 0x1473E : (status sub-handler)
 *   rec[0]==4 -> 0x14748 : (status sub-handler)
 *
 * B0 is the module's vehicle-status/telemetry request; the fields its reply carries
 * (gear/speed/SoC/odometer) are documented in experiments/v4160-tesla-vehicle-signals-readable.
 */
#include <stdint.h>

enum b0_sub { B0_SUB0 = 0, B0_SUB1, B0_SUB2, B0_SUB3, B0_SUB4, B0_IGNORE };

/* jump table of absolute sub-handler addresses (from 0x1A6A4 relative offsets). */
static const uint32_t b0_targets[5] = {0x1452e, 0x1453e, 0x1454a, 0x1473e, 0x14748};

enum b0_sub b0_dispatch_14512(const uint8_t *rec) {
    uint32_t sel = rec[0];
    if (sel > 4u) {
        return B0_IGNORE;          /* -> 0x14098 */
    }
    (void)b0_targets;              /* jr to b0_targets[sel] in firmware */
    return (enum b0_sub)sel;
}
