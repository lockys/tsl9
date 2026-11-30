/* Readable C for original v4.1.60 function at 0xDA36..0xDA72 (image base 0x8000).
 * A connection-state checker gated on conn[6]: only acts when bit 7 is set; forwards to 0xFE1C with
 * 1 when called with a non-zero argument, otherwise checks bit 4 (and a sub-condition 0xD76C) to
 * decide whether to forward 0xFE1C(0) or just return. Offline structural description only.
 * conn = *(uint8_t**)(gp+84).
 *
 *   0xDA36(a0):
 *     c = conn[6];
 *     if ((c & 0x80) == 0) return;
 *     if (a0 != 0) tail sub_fe1c(1);
 *     else if ((c & 0x10) == 0) tail sub_fe1c(0);
 *     else if (sub_d76c() == 0) return;
 *     else tail sub_fe1c(0);
 */
#include <stdint.h>

extern uint8_t *g_conn;   /* *(uint8_t**)(gp+84) */

typedef struct {
    uint32_t (*sub_d76c)(void);   /* 0xD76C */
    void (*sub_fe1c)(uint32_t a); /* 0xFE1C */
} env_t;

void connstate_check_da36(const env_t *e, uint32_t a0) {
    uint8_t c = g_conn[6];
    if ((c & 0x80u) == 0u) {
        return;
    }
    if (a0 != 0u) {
        e->sub_fe1c(1);   /* tail */
    } else if ((c & 0x10u) == 0u) {
        e->sub_fe1c(0);   /* tail */
    } else if (e->sub_d76c() == 0u) {
        return;
    } else {
        e->sub_fe1c(0);   /* tail */
    }
}
