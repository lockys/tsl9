/* Readable C for original v4.1.60 leaf helpers 0x10556 / 0x1056E / 0x1059C / 0x105C4 (image base 0x8000): the signal
 * magnitude and three frame-descriptor predicates. Offline structural description only.
 *   0x10556()      : return abs((int16) gp[320]) as a 16-bit value (branchless (x^(x>>31)) - (x>>31)).
 *   0x1056E(ptr)   : return 1 iff ptr[3] in {9,10} and the halfwords ptr[4] and ptr[6] are 0 and ptr[8] == 0.
 *   0x1059C(ptr)   : return 1 iff ptr[3]==0 and the halfwords ptr[4], ptr[6], ptr[8] are 0 and ptr[10] == 0.
 *   0x105C4(ptr)   : return 1 iff ptr[3] == 4.
 * The two multi-field predicates test whether a frame descriptor is "empty"/default for two frame layouts. */
#include <stdint.h>

extern volatile int16_t gp320;   /* gp[320] signal level */

/* 0x10556 */
uint16_t signal_abs_10556(void) {
    int16_t v = gp320;
    return (uint16_t)(v < 0 ? -v : v);
}

/* 0x1056E */
uint32_t desc_is_empty_a_1056e(const uint8_t *ptr) {
    if ((uint8_t)(ptr[3] - 9) > 1)        /* ptr[3] not in {9,10} */
        return 0;
    uint16_t h4 = (uint16_t)(ptr[4] | (ptr[5] << 8));
    uint16_t h6 = (uint16_t)(ptr[6] | (ptr[7] << 8));
    if (h4 != 0 || h6 != 0)
        return 0;
    return ptr[8] == 0;
}

/* 0x1059C */
uint32_t desc_is_empty_b_1059c(const uint8_t *ptr) {
    if (ptr[3] != 0)
        return 0;
    uint16_t h4 = (uint16_t)(ptr[4] | (ptr[5] << 8));
    uint16_t h6 = (uint16_t)(ptr[6] | (ptr[7] << 8));
    uint16_t h8 = (uint16_t)(ptr[8] | (ptr[9] << 8));
    if (h4 != 0 || h6 != 0 || h8 != 0)
        return 0;
    return ptr[10] == 0;
}

/* 0x105C4 */
uint32_t desc_type_is_4_105c4(const uint8_t *ptr) {
    return ptr[3] == 4;
}
