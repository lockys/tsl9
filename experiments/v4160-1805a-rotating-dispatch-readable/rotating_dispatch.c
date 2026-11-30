/* Readable C for original v4.1.60 0x1805A..0x180EE (image base 0x8000): a rotating jump-table state machine. Each
 * call reads an index from the byte at 0x2000C926 and a flags byte at 0x2000C925, dispatches through a 6-entry jump
 * table (at 0x1AB04) to one of four cases, builds a status word `a0` by OR-ing per-case constants selected by the two
 * low flag bits, posts it via 0x1802E(a0, 200, 1), then advances the index: 0x2000C926 = (index + 1) % 6.
 * If the index is > 5 the status word is 0 (default), but the counter still advances. Offline structural description only.
 *   idx 0: bit0->0x110000, bit1->0x440000      idx 1: bit0->0x220000, bit1->0x880000
 *   idx 2,4: bit0->0x210000, bit1->0x840000    idx 3,5: bit0->0x120000, bit1->0x480000
 */
#include <stdint.h>

#define G_IDX ((volatile uint8_t *)0x2000C926u)
#define G_FLG ((volatile uint8_t *)0x2000C925u)

typedef struct {
    uint32_t (*c1802e)(uint32_t a0, uint32_t a1, uint32_t a2);  /* 0x1802E */
} rd_env_t;

/* per-index (bit0 constant, bit1 constant); indices 4,5 reuse 2,3 via the jump table */
static const uint32_t CASE_BIT0[6] = {0x110000u, 0x220000u, 0x210000u, 0x120000u, 0x210000u, 0x120000u};
static const uint32_t CASE_BIT1[6] = {0x440000u, 0x880000u, 0x840000u, 0x480000u, 0x840000u, 0x480000u};

void rotating_dispatch_1805a(const rd_env_t *e) {
    uint8_t idx = *G_IDX;
    uint8_t flags = *G_FLG;

    uint32_t status = 0;
    if (idx <= 5) {
        if (flags & 1u)
            status |= CASE_BIT0[idx];
        if (flags & 2u)
            status |= CASE_BIT1[idx];
    }

    e->c1802e(status, 200, 1);

    *G_IDX = (uint8_t)((idx + 1) % 6);
}
