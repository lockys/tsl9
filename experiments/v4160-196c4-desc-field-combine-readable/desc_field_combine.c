/* Readable C for original v4.1.60 function at 0x196C4..0x1971C (image base 0x8000).
 * A descriptor-field combiner: it folds eight source halfwords into the destination's control
 * halfword (preserving three of its bits), clears a status bit in another destination field, and
 * copies one more halfword across. All 16-bit (halfword) register-style accesses; no sub-calls.
 * Offline structural description only.
 *
 *   0x196C4(dst, src):
 *     dst[0]  = (dst[0] & 0x3040) | (src[0]|src[2]|src[4]|src[6]|src[8]|src[10]|src[12]|src[14]);
 *     dst[28] &= ~0x800;        // clear bit 11
 *     dst[16] = src[16];
 */
#include <stdint.h>

#define KEEP_MASK 0x3040u   /* bits 6, 12, 13 preserved from the old dst[0] */
#define CLR_BIT   0x800u    /* bit 11 cleared in dst[28] */

void desc_field_combine_196c4(volatile uint16_t *dst, const volatile uint16_t *src) {
    uint16_t folded = (uint16_t)(src[0] | src[1] | src[2] | src[3] |
                                 src[4] | src[5] | src[6] | src[7]);  /* byte offsets 0,2,...,14 */
    dst[0] = (uint16_t)((dst[0] & KEEP_MASK) | folded);

    dst[14] = (uint16_t)(dst[14] & ~CLR_BIT);   /* byte offset 28 */

    dst[8] = src[8];                            /* byte offset 16 */
}
