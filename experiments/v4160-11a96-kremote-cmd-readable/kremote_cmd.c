/* Readable C for original v4.1.60 0x11A96..0x11B84 (image base 0x8000): the main command parser reached after the
 * "khid" tag match. It identifies the connected device by the name string stored in the connection record (compared
 * against "KRemote" and "Insta360 GPS Remote"), and for a plain KRemote parses a fixed "fc ef fe 86 00 03 01" command
 * carrying a 32-bit id, latching it into the event staging area and pinging the scan. The Insta360 branch is a
 * separate batch. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);   /* +60: nonzero when the bytes differ (match -> 0) */
    void     (*p88)(uint8_t hb, uint32_t a1, uint32_t a2);       /* +88 */
    void     (*scan_11356)(uint32_t mode);                       /* 0x11356 */
    void     (*insta360_parse)(uint8_t *name, const uint8_t *cmd, const uint8_t *key); /* 0x11BFE */
} kc_env_t;

extern const uint8_t ROM_KREMOTE[7];
extern const uint8_t ROM_INSTA360[19];
const uint8_t ROM_KREMOTE[7]   = { 'K', 'R', 'e', 'm', 'o', 't', 'e' };
const uint8_t ROM_INSTA360[19] = { 'I', 'n', 's', 't', 'a', '3', '6', '0', ' ', 'G', 'P', 'S', ' ', 'R', 'e', 'm', 'o', 't', 'e' };

/* staging area at RAM 0x2000BFC8.. (same block event_store uses) */
typedef struct {
    uint8_t  hb;            /* 0x2000BFC8 */
    uint8_t  pad[3];
    uint32_t id;            /* 0x2000BFCC */
    uint16_t z0;            /* 0x2000BFD0 */
    uint8_t  z1;            /* 0x2000BFD2 */
    uint8_t  busy;          /* 0x2000BFD3 */
} kc_stage_t;

/* `name` = record+9 (device name), `cmd` = *(packet+12) payload, `key` = slot[idx]+4, `pkt10` = packet[10]. */
void kremote_cmd_parse(const kc_env_t *e, kc_stage_t *s, uint8_t *name, const uint8_t *cmd, const uint8_t *key,
                       uint8_t pkt10) {
    if (e->p60(ROM_KREMOTE, name, 7) != 0) return;          /* not a KRemote device */
    if (e->p60(ROM_INSTA360, name, 19) == 0) {
        e->insta360_parse(name, cmd, key);                  /* Insta360 variant -> separate batch */
        return;
    }
    /* plain KRemote: expect a 9-byte packet carrying "fc ef fe 86 00 03 01 .." */
    if (pkt10 != 9) return;
    if (cmd[0] != 0xFC || cmd[1] != 0xEF || cmd[2] != 0xFE || cmd[3] != 0x86
        || cmd[4] != 0x00 || cmd[5] != 0x03 || cmd[6] != 0x01) return;
    {
        uint32_t id = ((uint32_t)key[0] << 24) | ((uint32_t)key[1] << 16) | ((uint32_t)key[2] << 8)
                    | (uint8_t)(cmd[7] + cmd[8]);
        if (id == 0) return;
        if (s->busy == 0) {
            s->busy = cmd[6];       /* = 1 */
            s->id = id;
            s->z0 = 0;
            s->z1 = 0;
            e->scan_11356(0);
        }
        e->p88(s->hb, 2, 480);
    }
}
