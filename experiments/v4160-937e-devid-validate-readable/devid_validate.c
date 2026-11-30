/* Readable C for original v4.1.60 function at 0x937E..0x93A8 (image base 0x8000).
 * Device-id signature validation: it fetches the stored id word via 0x9E84, computes the device-id
 * signature via 0x9334, compares the computed signature against the stored checksum (the high 16
 * bits of the fetched word), and records the 1/0 validity flag in gp[167] (read by 0x81AA).
 * Offline structural description only.
 *
 *   0x937E():
 *     (stored_word, extra) = fetch_9e84();
 *     stored_checksum = (stored_word >> 16) & 0xFFFF;
 *     sig = devid_signature_9334();
 *     gp[167] = (stored_checksum == sig) ? 1 : 0;
 */
#include <stdint.h>

extern uint16_t devid_signature_9334(void);                 /* 0x9334 */
extern void     fetch_9e84(uint32_t *word, uint32_t *extra); /* 0x9E84 */
extern uint8_t  g_devid_valid;                              /* gp[167] */

void devid_validate_937e(void) {
    uint32_t stored_word, extra;
    fetch_9e84(&stored_word, &extra);
    uint16_t stored_checksum = (uint16_t)(stored_word >> 16);

    uint16_t sig = devid_signature_9334();

    g_devid_valid = (stored_checksum == sig) ? 1u : 0u;
}
