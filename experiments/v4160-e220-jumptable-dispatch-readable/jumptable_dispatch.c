/* Readable C for original v4.1.60 function at 0xE220 (image base 0x8000) — TOP-LEVEL DISPATCH ONLY.
 * 0xE220 is the main command/notification dispatcher. It selects one of five case handlers from a
 * relative-offset jump table at 0x1A13C using the index argument, or falls through to the default
 * when the index exceeds 4. This reconstruction covers the jump-table routing (the five case bodies
 * are separate, larger handlers reached by the table and are out of scope here). Offline structural
 * description only.
 *
 * Jump table @0x1A13C (each entry is a signed 32-bit offset added to 0x1A13C):
 *   [0] 0xFFFF410A -> 0xE246   [1] 0xFFFF49FE -> 0xEB3A   [2] 0xFFFF4542 -> 0xE67E
 *   [3] 0xFFFF4810 -> 0xE94C   [4] 0xFFFF4A10 -> 0xEB4C
 */
#include <stdint.h>

/* the five case handlers reached through the table (addresses are their image offsets) */
extern void case_e246(uint32_t a0, uint32_t a1);   /* index 0 (has its own 2nd-level sub-table) */
extern void case_eb3a(uint32_t a0, uint32_t a1);   /* index 1 */
extern void case_e67e(uint32_t a0, uint32_t a1);   /* index 2 */
extern void case_e94c(uint32_t a0, uint32_t a1);   /* index 3 */
extern void case_eb4c(uint32_t a0, uint32_t a1);   /* index 4 */
extern void default_ebaa(void);                    /* index > 4 */

void dispatch_e220(uint32_t a0, uint32_t a1, uint32_t index) {
    switch (index) {
        case 0: case_e246(a0, a1); break;
        case 1: case_eb3a(a0, a1); break;
        case 2: case_e67e(a0, a1); break;
        case 3: case_e94c(a0, a1); break;
        case 4: case_eb4c(a0, a1); break;
        default: default_ebaa(); break;
    }
}
