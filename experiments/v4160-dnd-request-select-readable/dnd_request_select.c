/* Readable C for the complete DND (免打擾) pending-request selector in v4.1.60.
 * Offline structural description only.
 *
 * Request-code selection at 0xA26E..0xA2E2, inside the already-reconstructed 0xA204 DND handler
 * (experiments/v4160-a204-indicator-readable, verified). It mirrors the project's own DND model
 * (experiments/tsl9-contract-model/src/dnd_actions.c :: select_pending), de-abstracted into
 * direct, named C. The chosen request code is tail-forwarded to the command latch 0xB6EA.
 *
 * Named RAM fields (gp-relative, V4.1.60 offsets):
 *   g_dnd_branch  = [gp+180] (0x200040B4): request class; 0 = base, 3 = alternate, else other.
 *   g_dnd_blocked = [gp+174] (0x200040AE): when set on the base class, no request is issued.
 *   g_dnd_value   = [gp+178] (0x200040B2): the DND toggle/parity flag for this request.
 *
 * Request codes (TSL9-internal DND values forwarded to 0xB6EA):
 *   base class (branch==0):  value ? 3 : 1
 *   alternate  (branch==3):  value ? 10 : 12
 *   other      (branch!=0,3): value ? 11 : 9
 *
 * NAMING NOTE: these are the TSL9 module's internal DND request codes, grounded in the firmware
 * and the project DND contract — NOT decoded Tesla CAN-bus signals. No TSL9-specific Tesla CAN
 * spec exists; the public hypery11/flipper-tesla-fsd (opendbc) reference is a different
 * direct-CAN device with no DND signal, so it is not used to name these.
 */
#include <stdint.h>

extern uint8_t g_dnd_branch;    /* [gp+180] */
extern uint8_t g_dnd_blocked;   /* [gp+174] */
extern uint8_t g_dnd_value;     /* [gp+178] */

/* Returns 1 and sets *request when a request is issued; returns 0 (base class blocked) with no
 * request. Mirrors the firmware's tail to the 0xB6EA latch. */
int dnd_select_request_a26e(uint32_t *request) {
    uint32_t branch = g_dnd_branch;
    uint32_t value = g_dnd_value;
    if (branch == 0u) {
        if (g_dnd_blocked) {
            return 0;                       /* base class blocked -> no request */
        }
        *request = value ? 3u : 1u;
    } else if (branch == 3u) {
        *request = value ? 10u : 12u;
    } else {
        *request = value ? 11u : 9u;
    }
    return 1;
}
