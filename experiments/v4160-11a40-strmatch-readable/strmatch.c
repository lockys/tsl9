/* Readable C for original v4.1.60 0x11A40..0x123C4 (image base 0x8000): the sub-type 27/29 string-match command loop
 * inside the inbound packet handler. It matches the slot's 6-byte key against the 3x43 connection table at *(GP+92),
 * validates the matched record against the packet via 0x838E, then compares a 4-byte ROM tag ("khid"); on a tag match
 * it enters the main command parser (0x11A96), otherwise the alternate parser (0x123CA) when packet[10]==8. Both
 * parsers are separate batches. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);   /* +60: nonzero when the bytes match */
    void     (*p380)(uint16_t handle);                           /* +380 */
    uint32_t (*validate_838e)(uint16_t a0, uint32_t a1, uint8_t a2); /* 0x838E: 0 on success */
    void     (*main_parse)(uint8_t *packet, uint8_t *record);    /* 0x11A96 (separate batch) */
    void     (*alt_parse)(uint8_t *packet, uint8_t *record);     /* 0x123CA (separate batch) */
} sm_env_t;

typedef struct { uint16_t pad0; uint16_t handle; uint8_t key[6]; uint8_t rest[2]; } slot_t;

enum { TBL_STRIDE = 43, TBL_COUNT = 3 };
extern const uint8_t SM_ROM_TAG[4];
const uint8_t SM_ROM_TAG[4] = { 107, 104, 105, 100 };   /* "khid" */

static uint16_t u16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t u32(const uint8_t *p) { return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24); }

/* `cur` = *(0x2000BFDC). The caller runs the common exit (+300, +104) afterwards. */
void strmatch_handler(const sm_env_t *e, uint8_t *packet, const slot_t *slots, uint8_t *tbl, uint32_t idx,
                      uint32_t cur) {
    const slot_t *slot = &slots[idx];
    for (int j = 0; j < TBL_COUNT; j++) {
        uint8_t *rec = tbl + TBL_STRIDE * j;
        if (!e->p60(rec + 3, slot->key, 6)) continue;        /* this record's key does not match the slot */

        if (e->validate_838e((uint16_t)(u16(packet + 8) + 1u), u32(packet + 12), packet[10]) != 0)
            return;                                           /* validation failed -> exit */
        if (e->p60(SM_ROM_TAG, rec + 9, 4) == 0) {
            e->main_parse(packet, rec);                       /* "khid" tag -> main parser */
        } else if (packet[10] == 8) {
            e->alt_parse(packet, rec);                        /* alternate parser */
        }
        return;
    }
    /* no table record matched the slot key */
    if (!cur) e->p380(u16(packet + 2));
}
