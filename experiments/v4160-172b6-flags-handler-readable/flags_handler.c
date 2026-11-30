/* Readable C for original v4.1.60 0x172B6..0x1731E (image base 0x8000): the event handler registered by 0x173A2.
 * It dispatches on the low bits of `flags` and returns `flags` with the handled bit toggled off:
 *   - flags & 1: call 0x171DE(); read struct = *(gp+84); hi = struct[8] & 15; if (struct[3] & 15) == 15 and
 *                0x829E() == 1 then clamp hi to <= 3; call 0xA2EE(hi); return flags ^ 1.
 *   - else flags & 2: call 0x13D48(); return flags ^ 2.
 *   - else: return 0.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*c171de)(void);          /* 0x171DE */
    uint32_t (*c829e)(void);       /* 0x829E */
    void (*ca2ee)(uint32_t hi);    /* 0xA2EE */
    void (*c13d48)(void);          /* 0x13D48 */
    const uint8_t *const *gp84;    /* &gp[84]: *gp84 -> status struct */
} fh_env_t;

uint32_t flags_handler_172b6(const fh_env_t *e, uint32_t flags) {
    if (flags & 1u) {
        e->c171de();
        const uint8_t *st = *e->gp84;
        uint32_t hi = (uint32_t)(st[8] & 15);
        uint32_t typ = (uint32_t)(st[3] & 15);
        if (typ == 15) {
            if (e->c829e() == 1) {
                if (hi > 3)
                    hi = 3;
            }
        }
        e->ca2ee(hi);
        return flags ^ 1u;
    }
    if (flags & 2u) {
        e->c13d48();
        return flags ^ 2u;
    }
    return 0;
}
