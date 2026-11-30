/* Readable C for original v4.1.60 leaves 0x81AA..0x8246 (image base 0x8000).
 * GP = global pointer register value; g(off) is the byte at GP+off. State is explicit, no hardware access. */
#include <stdint.h>

typedef struct {
    uint8_t  gp_a7;          /* GP+167 */
    uint8_t  gp_c1[3];       /* GP+193..195 : per-slot byte, indexed 0..2 */
    const uint8_t *cfg;      /* word at GP+84: pointer to config block */
    uint8_t  ram_0x20000000_rel[3]; /* bytes read by the three auipc leaves (addresses supplied by caller) */
} ctx_t;

/* 81AA: return byte at GP+167 */
uint8_t leaf_81aa(const ctx_t *c) { return c->gp_a7; }

/* 81B0: call provider (word at 0x4007C) -> v; return v*10 >> 4  (v*10/16) */
uint32_t leaf_81b0(uint32_t provider_result) { return (provider_result * 10u) >> 4; }

/* 81CA: same scaled by 1000 */
uint32_t leaf_81ca(uint32_t provider_result) { return ((provider_result * 10u) >> 4) * 1000u; }

/* 81DE: config byte 5, low 2 bits, plus 1 -> 1..4 */
uint32_t leaf_81de(const ctx_t *c) { return (uint32_t)((c->cfg[5] & 3u) + 1u); }

/* 820C: clear slot[idx] when idx <= 2 (slot bytes at GP+193+idx) */
void leaf_820c(ctx_t *c, uint32_t idx) { if (idx <= 2u) c->gp_c1[idx] = 0; }

/* 821E: 0 if cfg[4] bit3 set or idx>2; else slot[idx] < 3 */
uint32_t leaf_821e(const ctx_t *c, uint32_t idx) {
    if (c->cfg[4] & 8u) return 0;
    if (idx > 2u) return 0;
    return c->gp_c1[idx] < 3u;
}
