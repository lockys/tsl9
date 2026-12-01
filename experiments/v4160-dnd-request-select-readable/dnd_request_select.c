/* Readable C for the DND (免打擾) pending-request selection in v4.1.60.
 * Offline structural description only.
 *
 * This is the request-code selector at 0xA2D2..0xA2E2, the tail inside the already-reconstructed
 * 0xA204 DND handler (see experiments/v4160-a204-indicator-readable). It maps the branch
 * classification and the DND "value" flag [gp+178] to the request code that is handed to the
 * command latch 0xB6EA. It mirrors the project's own DND model (experiments/tsl9-contract-model/
 * src/dnd_actions.c :: select_pending), de-abstracted into direct, named C.
 *
 *   g_dnd_value = [gp+178]  (0x200040B2): the DND toggle/parity flag for this request.
 *   branch: the DND classification selected earlier in 0xA204 (3 = one class, else another).
 *   return: the DND request code forwarded to latch 0xB6EA — one of {9,10,11,12}.
 *
 * NOTE ON NAMING: this is the TSL9 module's *internal* DND request machinery, grounded in the
 * firmware and the project's DND contract. It is NOT a decoded Tesla vehicle CAN-bus signal.
 * No public Tesla CAN signal map (e.g. opendbc / hypery11/flipper-tesla-fsd, which cover a
 * different direct-CAN device) is used to name these codes; doing so without a TSL9-specific
 * hardware spec would be unverified speculation the project forbids.
 */
#include <stdint.h>

extern uint8_t g_dnd_value;   /* [gp+178] = [0x200040B2] */

uint32_t dnd_request_code_a2d2(uint32_t branch) {
    uint32_t value = g_dnd_value;
    if (branch == 3u) {
        return value ? 10u : 12u;
    }
    return value ? 11u : 9u;
}
