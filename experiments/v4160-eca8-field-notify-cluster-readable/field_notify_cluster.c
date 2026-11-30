/* Readable C for original v4.1.60 functions 0xECA8 and 0xED00 (image base 0x8000).
 * Offline structural description only.
 *
 *   0xECA8(slot, val, code_a, code_b, a, b): set a 2-state field and notify on change.
 *     if (val != a && val != b) return 0;        // val must be one of the two valid states
 *     enabled = feature_enabled_828c();
 *     if (!enabled) { *slot = val; return 0; }    // store but don't notify
 *     if (*slot == val) return 0;                 // unchanged
 *     *slot = val;
 *     dispatch_167a6(val == a ? code_a : code_b); // notify with the per-state event code
 *     return enabled;
 *
 *   0xED00(buf, skip): length-prefixed byte-sum checksum, skipping one index.
 *     sum = (buf[0] + buf[1]) & 0xFF;             // the two bytes of the leading halfword
 *     for (i = 0; i < buf[2]; i++)                // buf[2] = payload length
 *         if (i != skip) sum = (sum + buf[3 + i]) & 0xFF;
 *     return sum;
 */
#include <stdint.h>

extern uint32_t feature_enabled_828c(void);   /* 0x828C */
extern void     dispatch_167a6(uint32_t code); /* 0x167A6 */

uint32_t field_set_notify_eca8(volatile uint8_t *slot, uint32_t val,
                               uint32_t code_a, uint32_t code_b, uint32_t a, uint32_t b) {
    if (val != a && val != b) {
        return 0;
    }
    uint32_t enabled = feature_enabled_828c();
    if (enabled == 0) {
        *slot = (uint8_t)val;
        return 0;
    }
    if (*slot == (uint8_t)val) {
        return 0;
    }
    *slot = (uint8_t)val;
    dispatch_167a6((val == a) ? code_a : code_b);
    return enabled;
}

uint32_t buf_checksum_ed00(const uint8_t *buf, uint32_t skip) {
    uint8_t sum = (uint8_t)(buf[0] + buf[1]);
    uint32_t len = buf[2];
    for (uint32_t i = 0; i < len; i++) {
        if (i != skip) {
            sum = (uint8_t)(sum + buf[3 + i]);
        }
    }
    return sum;
}
