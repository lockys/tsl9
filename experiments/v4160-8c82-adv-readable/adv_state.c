/* Readable C for original v4.1.60 0x8C82..0x8E18 (image base 0x8000): advertising/connection state-flag dispatcher.
 * flags (a1) holds pending requests; the lowest set bit among 0..5 is handled and cleared, the new flags are
 * returned (0 if no handled bit).  `peer` (a0) is the slot byte passed to the state provider *(0x40058).
 *   bit0 -> LED/state report 0, provider(peer, 2, 2)
 *   bit1 -> advertising payload 26B (flags 02 01 06, manufacturer 10 FF 54 45 <cnt> <b> BF AA FF FF*8, name 05 09 'TSL9'),
 *           notify(774, 26, payload), set_param(3, 40), set_param(4, 40), provider(peer, 4, 2)
 *   bit2 -> report 1, provider(peer, 8, interval) with interval 800 or 3200 (3200 if GP+146 != 0)
 *   bit3 -> report 0, provider(peer, 16, 2)
 *   bit4 -> scan response 13B (02 01 06 03 02 F0 FF 05 09 'T' 'S' 'L' '9'), set_param(3,160), set_param(4,160), provider(peer, 32, 2)
 *   bit5 -> if either connection slot is free (0xFFFE) report 1
 */
#include <stdint.h>

typedef struct {
    void (*notify)(uint32_t code, uint32_t len, const uint8_t *data);   /* *(0x40174) */
    void (*state)(uint32_t peer, uint32_t op, uint32_t arg);            /* *(0x40058) */
    void (*set_param)(uint32_t which, uint32_t value);                  /* *(0x40154) */
} adv_providers_t;

typedef struct {
    uint16_t handle[2];     /* GP+150, GP+154 (0xFFFE = free) */
    uint8_t  counter;       /* GP+140 (post-incremented into the payload) */
    uint8_t  byte_145;      /* GP+145 */
    uint8_t  slow_mode;     /* GP+146 */
} adv_state_t;

static const uint8_t SCAN_RESPONSE[13] = { 0x02,0x01,0x06, 0x03,0x02,0xF0,0xFF, 0x05,0x09,'T','S','L','9' };

static void report(const adv_providers_t *p, uint8_t v) { p->notify(773u, 1u, &v); }

uint32_t adv_dispatch(const adv_providers_t *p, adv_state_t *s, uint32_t peer, uint32_t flags) {
    if (flags & 1u) { report(p, 0); p->state(peer, 2u, 2u); return flags ^ 1u; }
    if (flags & 2u) {
        uint8_t pl[26] = { 0x02,0x01,0x06, 0x10,0xFF,0x54,0x45, 0,0, 0xBF,0xAA,0xFF,
                           0xFF,0xFF,0xFF,0xFF, 0xFF,0xFF,0xFF,0xFF, 0x05,0x09,'T','S','L','9' };
        pl[7] = s->counter++;
        pl[8] = s->byte_145;
        p->notify(774u, 26u, pl);
        p->set_param(3u, 40u); p->set_param(4u, 40u);
        p->state(peer, 4u, 2u);
        return flags ^ 2u;
    }
    if (flags & 4u) { report(p, 1); p->state(peer, 8u, s->slow_mode ? 3200u : 800u); return flags ^ 4u; }
    if (flags & 8u) { report(p, 0); p->state(peer, 16u, 2u); return flags ^ 8u; }
    if (flags & 16u) {
        p->notify(774u, 13u, SCAN_RESPONSE);
        p->set_param(3u, 160u); p->set_param(4u, 160u);
        p->state(peer, 32u, 2u);
        return flags ^ 16u;
    }
    if (flags & 32u) {
        if (s->handle[0] == 0xFFFE || s->handle[1] == 0xFFFE) report(p, 1);
        return flags ^ 32u;
    }
    return 0;
}
