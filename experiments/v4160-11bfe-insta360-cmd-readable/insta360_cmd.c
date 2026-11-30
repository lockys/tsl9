/* Readable C for original v4.1.60 0x11BFE..0x11CC6 (image base 0x8000): the Insta360 branch of the command parser.
 * It compares the name field against "VC-BBx" (routing keyboard-style devices to a separate handler), otherwise
 * parses a fixed "ff 02 40 01" command carrying a 32-bit id from the slot key, with de-duplication against the event
 * staging area. The keyboard-device handler (0x11CC8) is a separate batch. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);   /* +60: match -> 0 */
    void     (*p88)(uint8_t hb, uint32_t a1, uint32_t a2);       /* +88 */
    void     (*p92)(uint8_t hb, uint32_t a1);                    /* +92 */
    void     (*scan_11356)(uint32_t mode);                       /* 0x11356 */
    void     (*keyboard_parse)(uint8_t *name, const uint8_t *cmd, const uint8_t *key); /* 0x11CC8 */
} ic_env_t;

extern const uint8_t ROM_VCBB[5];
const uint8_t ROM_VCBB[5] = { 'V', 'C', '-', 'B', 'B' };

typedef struct {        /* RAM 0x2000BFC8.. */
    uint8_t  hb;        /* +0  (0x2000BFC8) */
    uint8_t  pad[3];
    uint32_t id;        /* +4  (0x2000BFCC) */
    uint16_t z0;        /* +8  (0x2000BFD0) */
    uint8_t  confirmed; /* +10 (0x2000BFD2) */
    uint8_t  busy;      /* +11 (0x2000BFD3) */
} ic_stage_t;

void insta360_cmd_parse(const ic_env_t *e, ic_stage_t *s, uint8_t *name, const uint8_t *cmd, const uint8_t *key,
                        uint8_t pkt10) {
    if (e->p60(ROM_VCBB, name, 5) == 0) {
        e->keyboard_parse(name, cmd, key);                  /* VC-BBx keyboard devices -> separate batch */
        return;
    }
    if (pkt10 != 4) return;
    if (cmd[0] != 0xFF || cmd[1] != 0x02 || cmd[2] != 0x40 || cmd[3] != 0x01) return;
    {
        uint32_t id = ((uint32_t)key[0] << 24) | ((uint32_t)key[1] << 16) | ((uint32_t)key[2] << 8) | key[3];
        if (id == 0) return;
        if (s->busy == 0) {
            s->busy = 1;
            s->id = id;
            s->z0 = 0;
            s->confirmed = 0;
            e->p88(s->hb, 1, 480);
            e->p88(s->hb, 2, 640);
        } else if (s->id == id && s->confirmed == 0) {      /* same command seen again -> confirm */
            s->confirmed = 1;
            e->scan_11356(0);
            e->p92(s->hb, 1);
            e->p88(s->hb, 2, 640);
        } else {
            e->p88(s->hb, 2, 640);                          /* different id or already confirmed */
        }
    }
}
