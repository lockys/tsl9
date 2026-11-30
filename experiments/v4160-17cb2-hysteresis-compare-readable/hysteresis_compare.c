/* Readable C for original v4.1.60 0x17CB2..0x17CF2 (image base 0x8000): a hysteresis comparator used to debounce a
 * value against a threshold and record the crossing direction. Arguments:
 *   flag  (a0) - &pending-flag byte;  mode (a1);  word (a2) - &status word;  mask_hi (a3), mask_lo (a4);
 *   value (a5);  thr (a6).
 * Logic:
 *   if (*flag == 0) return;                         // nothing pending
 *   if (|value - thr| > 5) {                        // moved beyond the +/-5 hysteresis band
 *       if (mode != 0) { *flag = (value > thr);  if (value >  thr) *word |= mask_hi; }
 *       else           { *flag = (value <= thr); if (value <= thr) *word |= mask_lo; }
 *   } else {
 *       *flag = 0;                                  // within band: clear the pending flag
 *   }
 * The band test is implemented as the unsigned compare (value - thr + 5) > 10. Offline structural description only. */
#include <stdint.h>

void hysteresis_compare_17cb2(uint8_t *flag, uint32_t mode, uint32_t *word,
                              uint32_t mask_hi, uint32_t mask_lo, uint32_t value, uint32_t thr) {
    if (*flag == 0)
        return;

    uint32_t d = value - thr + 5u;   /* unsigned */
    if (d > 10u) {
        if (mode != 0) {
            *flag = (uint8_t)(value > thr);
            if (value > thr)
                *word |= mask_hi;
        } else {
            *flag = (uint8_t)(value <= thr);
            if (value <= thr)
                *word |= mask_lo;
        }
    } else {
        *flag = 0;
    }
}
