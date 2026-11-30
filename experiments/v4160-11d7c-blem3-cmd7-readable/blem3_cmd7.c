/* Readable C for original v4.1.60 0x11D7C..0x11DCC (image base 0x8000): the BLE-M3 7-byte command parser. It accepts
 * a report of length 7 matching "07 07 70 07 F4 02 .. 01" (cmd[6]==1), derives a 32-bit id from the slot key, then
 * de-duplicates against the event staging area like the other commands. Other report lengths (0x11EC0) and the two
 * other cmd[2]/cmd[4] variants (0x11E3E, 0x11E78) are separate batches. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*p88)(uint8_t hb, uint32_t a1, uint32_t a2);       /* +88 */
    void (*p92)(uint8_t hb, uint32_t a1);                    /* +92 */
    void (*scan_11356)(uint32_t mode);                       /* 0x11356 */
    void (*other_lengths)(const uint8_t *cmd, const uint8_t *key); /* 0x11EC0 (pkt10 != 7) */
    void (*cmd2_other)(const uint8_t *cmd, const uint8_t *key);    /* 0x11E3E (cmd[2] != 112) */
    void (*cmd4_other)(const uint8_t *cmd, const uint8_t *key);    /* 0x11E78 (cmd[4]/cmd[5] mismatch) */
} bm_env_t;

typedef struct {
    uint8_t hb; uint8_t pad[3]; uint32_t id; uint16_t z0; uint8_t confirmed; uint8_t busy;   /* RAM 0x2000BFC8.. */
} bm_stage_t;

void blem3_cmd7(const bm_env_t *e, bm_stage_t *s, const uint8_t *cmd, const uint8_t *key, uint8_t pkt10) {
    if (pkt10 != 7) { e->other_lengths(cmd, key); return; }
    if (cmd[0] != 7 || cmd[1] != 7 || cmd[6] != 1) return;
    if (cmd[2] != 112) { e->cmd2_other(cmd, key); return; }     /* 'p' */
    if (cmd[3] != 7) return;
    if (cmd[4] != 244 || cmd[5] != 2) { e->cmd4_other(cmd, key); return; }
    {
        uint32_t id = ((uint32_t)key[0] << 24) | ((uint32_t)key[1] << 16) | ((uint32_t)key[2] << 8);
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
