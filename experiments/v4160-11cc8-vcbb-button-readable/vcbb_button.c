/* Readable C for original v4.1.60 0x11CC8..0x11D24 (image base 0x8000): the VC-BB keyboard-device button parser. It
 * checks the name against "BT KeyBoard" (routing to the further device-name tree at 0x11D26), otherwise parses an
 * 8-byte button report whose id combines the slot key and two command bytes, then de-duplicates against the event
 * staging area exactly like the other commands. The further device tree and the non-8-byte fallback (0x11DCE) are
 * separate batches. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);   /* +60: match -> 0 */
    void     (*p88)(uint8_t hb, uint32_t a1, uint32_t a2);       /* +88 */
    void     (*p92)(uint8_t hb, uint32_t a1);                    /* +92 */
    void     (*scan_11356)(uint32_t mode);                       /* 0x11356 */
    void     (*more_devices)(uint8_t *name, const uint8_t *cmd, const uint8_t *key); /* 0x11D26 */
    void     (*other_fallback)(uint8_t *name, const uint8_t *cmd, const uint8_t *key); /* 0x11DCE */
} vb_env_t;

extern const uint8_t ROM_BTKBD[11];
const uint8_t ROM_BTKBD[11] = { 'B', 'T', ' ', 'K', 'e', 'y', 'B', 'o', 'a', 'r', 'd' };

typedef struct {
    uint8_t hb; uint8_t pad[3]; uint32_t id; uint16_t z0; uint8_t confirmed; uint8_t busy;   /* RAM 0x2000BFC8.. */
} vb_stage_t;

void vcbb_button_parse(const vb_env_t *e, vb_stage_t *s, uint8_t *name, const uint8_t *cmd, const uint8_t *key,
                       uint8_t pkt10) {
    if (e->p60(ROM_BTKBD, name, 11) == 0) {
        e->more_devices(name, cmd, key);                    /* "BT KeyBoard" -> more device names (separate batch) */
        return;
    }
    if (pkt10 != 8) {
        e->other_fallback(name, cmd, key);                  /* non-8-byte report (separate batch) */
        return;
    }
    if ((cmd[1] | cmd[3] | cmd[4] | cmd[5] | cmd[6] | cmd[7]) != 0) return;   /* reserved bytes must be zero */
    {
        uint32_t id = ((uint32_t)key[0] << 24) | ((uint32_t)key[1] << 16) | ((uint32_t)cmd[0] << 8) | cmd[2];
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
