/* Readable C for original v4.1.60 maintenance-field helpers 0xFA3C / 0xFA4A / 0xFA50 / 0xFA62
 * (image base 0x8000). Accessors and a change detector around the gp[276..] field block.
 * Offline structural description only. conn = the caller-supplied connection pointer (a0).
 *
 *   0xFA3C(): gp[277] = gp[276];                 // snapshot current -> previous (one byte)
 *   0xFA4A(): (uint16)gp[278] = 0;
 *   0xFA50(): tail provider+72(&gp[276], 0, 5);  // zero the 5-byte field block
 *   0xFA62(conn): f = (conn[4] >> 1) & 7;
 *                 if (gp[281] != f) { gp[281] = f; tail sub_fd6a(0); }
 */
#include <stdint.h>

extern uint8_t  g_gp276, g_gp277, g_gp281;   /* gp[276], gp[277], gp[281] */
extern uint16_t g_gp278;                      /* gp[278] */

typedef struct {
    void (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72 */
    void (*sub_fd6a)(uint32_t a);                             /* 0xFD6A */
} maint_env_t;

void snapshot_byte_fa3c(void) { g_gp277 = g_gp276; }

void clear_half_fa4a(void) { g_gp278 = 0; }

void zero_block_fa50(const maint_env_t *e, uint8_t *gp276) {
    e->fill_72(gp276, 0, 5);   /* tail */
}

void field3_change_fa62(const maint_env_t *e, const uint8_t *conn) {
    uint8_t f = (uint8_t)((conn[4] >> 1) & 7u);
    if (g_gp281 != f) {
        g_gp281 = f;
        e->sub_fd6a(0);   /* tail */
    }
}
