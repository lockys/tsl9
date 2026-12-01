/* Consolidated readable DND (免打擾) feature interface for v4.1.60 — named state + call map.
 * Offline structural description only; a reading aid over the separately-verified slices.
 *
 * The TSL9 "免打擾 / Do Not Disturb" feature is an internal module behaviour (request-code
 * scheduling driven by connection link bytes). It is NOT a decoded Tesla CAN-bus signal.
 *
 * Named DND state (V4.1.60 gp offsets / RAM):
 *   g_dnd_gate    [gp+172]  immediate-dispatch gate
 *   g_dnd_blocked [gp+174]  base-class block flag
 *   g_dnd_value   [gp+178]  toggle/parity flag
 *   g_dnd_count   [gp+179]  repeat/debounce counter
 *   g_dnd_branch  [gp+180]  request class (0 base / 3 alternate / else other)
 *   g_dnd_pending [0x2000BF0C] latched pending request code
 *
 * Verified slices (each with its own rv.py differential test):
 *   0xA204 complete handler .......... v4160-dnd-handler-a204-readable        (120k cases)
 *   0xA234 branch-class from conn[4] .. v4160-dnd-conn-class-readable          (20k)
 *   0xA254 value sub-class from conn[9] v4160-dnd-value-subclass-readable      (30k)
 *   0xA26E request selector {1,3,9..12} v4160-dnd-request-select-readable      (40k)
 * Related verified DND machinery (prior work): 0xA2EE event, 0xA38E select,
 *   0xA3CC poll/retry callback, 0xA4EE orchestrator, 0xA476 code classifier.
 */
#include <stdint.h>

/* DND request codes forwarded to the command latch 0xB6EA. */
enum dnd_request {
    DND_REQ_BASE_OFF = 1, DND_REQ_BASE_ON = 3,
    DND_REQ_OTHER_OFF = 9, DND_REQ_ALT_ON = 10, DND_REQ_OTHER_ON = 11, DND_REQ_ALT_OFF = 12
};

extern void dnd_handler_a204(uint32_t raw);          /* complete handler (verified) */

/* Entry wrapper 0xA2EA: dnd_handler_a204(1). */
void dnd_entry_a2ea(void) { dnd_handler_a204(1u); }
