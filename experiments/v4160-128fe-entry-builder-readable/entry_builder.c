/* Readable C for original v4.1.60 0x128FE..0x1299C (image base 0x8000): copies an input buffer (clamped to 112 bytes),
 * then walks it as 14 entries of four 16-bit values, scales each by 32, packs them into a small per-entry struct with
 * the entry index, and dispatches each through 0x18BA2. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);                 /* +72 */
    void (*copy)(void *dst, const void *src, uint32_t n);           /* +76 */
    void (*process_18ba2)(const void *entry);                       /* 0x18BA2 */
} eb_env_t;

typedef struct {
    uint16_t v[4];      /* +0  four 16-bit values, each (input << 5) */
    uint8_t  z0;        /* +8  */
    uint8_t  z1;        /* +9  */
    uint8_t  index;     /* +10 entry index 0..13 */
    uint8_t  one;       /* +11 = 1 */
    uint8_t  z2[4];     /* +12..15 = 0 */
    uint32_t one32;     /* +16 = 1 */
} eb_entry_t;           /* 20 bytes (the stack struct at sp+12) */

enum { ENTRY_COUNT = 14, BUF_SIZE = 112 };

void entry_builder(const eb_env_t *e, const uint8_t *src, uint32_t len) {
    uint8_t buf[BUF_SIZE];
    uint32_t n = (len > BUF_SIZE) ? BUF_SIZE : (len & 0xFF);

    e->fill(buf, 0, BUF_SIZE);
    e->copy(buf, src, n);

    const uint8_t *p = buf;
    for (uint8_t i = 0; i < ENTRY_COUNT; i++) {
        eb_entry_t ent = {{0}, 0, 0, 0, 0, {0, 0, 0, 0}, 0};
        ent.v[0] = (uint16_t)(((uint16_t)(p[0] | (p[1] << 8))) << 5);
        ent.v[1] = (uint16_t)(((uint16_t)(p[2] | (p[3] << 8))) << 5);
        ent.v[2] = (uint16_t)(((uint16_t)(p[4] | (p[5] << 8))) << 5);
        ent.v[3] = (uint16_t)(((uint16_t)(p[6] | (p[7] << 8))) << 5);
        ent.index = i;
        ent.one = 1;
        ent.one32 = 1;
        e->process_18ba2(&ent);
        p += 8;
    }
}
