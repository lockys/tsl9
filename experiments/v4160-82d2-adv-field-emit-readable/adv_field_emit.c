/* Readable C for original v4.1.60 function at 0x82D2..0x838C (image base 0x8000).
 * A table-driven advertising/field emitter: it scans two descriptor-table entries (at
 * 0x2000C794, stride 4), and for each entry that matches the selection criteria it builds a 2-byte
 * header from the caller's descriptor, copies the descriptor payload into a scratch buffer, and
 * hands the assembled record to the emitter 0x8A56. It returns the type byte of the last matching
 * entry. Offline structural description only.
 *
 * Table entry fields (per index i, at 0x2000C794 + i*4): half@2 (key), byte@4 (type), byte@5 (kind).
 * Caller descriptor (a0): half@0, byte@2 (payload length), byte@11 (flags nibble), payload at +3.
 */
#include <stdint.h>
#include <stddef.h>

#define TABLE ((const volatile uint8_t *)0x2000C794u)
#define KEY_SENTINEL 0xFFFEu
#define KIND_MATCH   2u
#define MAX_LEN      8u

typedef struct {
    uint16_t half0;      /* +0  */
    uint8_t  length;     /* +2  payload length */
    uint8_t  pad[8];
    uint8_t  flags11;    /* +11 */
    uint8_t  payload[];  /* +3.. (overlaps; payload starts at byte offset 3) */
} adv_desc_t;

typedef struct {
    void (*copy_76)(void *dst, const void *src, uint32_t len);   /* provider +76 */
    void (*emit_8a56)(uint32_t key, uint32_t channel, const void *rec, uint32_t reclen);
} adv_env_t;

static uint16_t entry_half2(uint32_t i) {
    const volatile uint8_t *e = TABLE + i * 4;
    return (uint16_t)(e[2] | (e[3] << 8));
}

uint32_t adv_field_emit_82d2(const adv_env_t *env, const uint8_t *desc) {
    uint16_t desc_half0 = (uint16_t)(desc[0] | (desc[1] << 8));
    uint8_t  desc_len   = desc[2];
    uint8_t  desc_flags = desc[11];
    uint32_t result = 0;

    for (uint32_t i = 0; i < 2u; i++) {
        const volatile uint8_t *e = TABLE + i * 4;
        uint16_t key  = (uint16_t)(e[2] | (e[3] << 8));
        uint8_t  type = e[4];
        uint8_t  kind = e[5];

        if (key == KEY_SENTINEL) continue;
        if (kind != KIND_MATCH)  continue;
        if (type == 0)           continue;

        result = type;                 /* last passing entry's type byte */
        if (desc_len > MAX_LEN) continue;

        uint8_t rec[2 + 256];
        rec[1] = (uint8_t)(desc_half0 & 0xFF);
        rec[0] = (uint8_t)(((desc_half0 >> 8) | (desc_flags << 4)) & 0xFF);
        env->copy_76(&rec[2], desc + 3, desc_len);
        env->emit_8a56(entry_half2(i), 192, rec, (uint32_t)desc_len + 2u);
    }
    return result;
}
