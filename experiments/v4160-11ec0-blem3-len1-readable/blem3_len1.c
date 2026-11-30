/* Readable C for original v4.1.60 0x11EC0..0x11EE2 (image base 0x8000): the BLE-M3 length-1 command (reached from the
 * 7-byte parser when packet[10] != 7). It accepts a 1-byte report of 32, derives a 32-bit id from the slot key with a
 * +5 low byte, then de-duplicates like the other commands. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*p88)(uint8_t hb, uint32_t a1, uint32_t a2);   /* +88 */
    void (*p92)(uint8_t hb, uint32_t a1);                /* +92 */
    void (*scan_11356)(uint32_t mode);                   /* 0x11356 */
} bl_env_t;

typedef struct {
    uint8_t hb; uint8_t pad[3]; uint32_t id; uint16_t z0; uint8_t confirmed; uint8_t busy;   /* RAM 0x2000BFC8.. */
} bl_stage_t;

void blem3_len1(const bl_env_t *e, bl_stage_t *s, const uint8_t *cmd, const uint8_t *key, uint8_t pkt10) {
    if (pkt10 != 1) return;
    if (cmd[0] != 32) return;
    {
        uint32_t id = ((uint32_t)key[0] << 24) | ((uint32_t)key[1] << 16) | ((uint32_t)key[2] << 8) | 5u;
        if (id == 0) return;
        if (s->busy == 0) {
            s->busy = 1;
            s->id = id;
            s->z0 = 0;
            s->confirmed = 0;
            e->p88(s->hb, 1, 480);
            e->p88(s->hb, 2, 640);
        } else if (s->id == id && s->confirmed == 0) {
            s->confirmed = 1;
            e->scan_11356(0);
            e->p92(s->hb, 1);
            e->p88(s->hb, 2, 640);
        } else {
            e->p88(s->hb, 2, 640);
        }
    }
}
