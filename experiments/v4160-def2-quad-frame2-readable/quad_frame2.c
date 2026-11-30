/* Readable C for original v4.1.60 0xDEF2..0xE0BA (image base 0x8000): second frame entry of the four-slot tracker
 * (slots 0 and 2), with two timed debounces, plus small helpers. Offline structural description only.
 * RAM: BF6A/BF6C slots 0/2 (pb), BF6F/BF71 (pa), BF74 + BF78 and BF75 + BF7C debounce state/time, BF69, BF80 cmd, BF68.. block. */
#include <stdint.h>

typedef struct {
    uint32_t (*debounce)(uint32_t x, uint32_t y, uint8_t *state, uint32_t *t0);   /* 0xD868 */
    void     (*cmd_request_25)(void);                               /* 0xDEEC */
    uint32_t (*flag_nonzero)(void);                                 /* 0xD3E8 */
    void     (*pend_set)(uint32_t v);                               /* 0xD3C6 */
    void     (*quad_update)(uint8_t *pa, uint8_t *pb, uint32_t v);  /* 0xD956 */
    uint32_t (*update)(uint8_t *slot, uint32_t val, uint32_t id_a, uint32_t id_b, uint32_t one, uint32_t two); /* 0xECA8 */
    void     (*cmd_request)(uint32_t v);                            /* 0xDEA0 tail */
    void     (*cmd_dispatch)(uint32_t v);                           /* 0xD810 tail */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);            /* *(0x40048) tail */
} q2_env_t;

typedef struct { uint8_t *bf6f, *bf6a, *bf71, *bf6c, *st_a, *st_b, *gp258, *gp259; uint32_t *t_a, *t_b; } q2_ram_t;

/* 0xDEF2 */
void quad_frame2(const q2_env_t *e, const q2_ram_t *r, uint32_t kind, uint32_t cfg5, const uint8_t *m) {
    int k78 = (uint8_t)(kind - 7u) <= 1u;
    uint32_t w = (uint32_t)(m[4] | (m[5] << 8)), lo = m[3] & 15u, hi = m[3] & 240u, y;
    y = (lo == 1u) ? (k78 ? (w >> 4) & 1u : (uint32_t)((w & 260u) != 0u)) : 0u;
    if (e->debounce((cfg5 >> 2) & 7u, y, r->st_a, r->t_a)) e->cmd_request_25();
    y = (hi == 16u) ? (k78 ? (w >> 5) & 1u : (w >> 3) & 1u) : 0u;
    if (e->debounce(cfg5 >> 5, y, r->st_b, r->t_b)) e->pend_set((e->flag_nonzero() ^ 1u) & 255u);
    e->quad_update(r->bf6f, r->bf6a, m[3] & 15u);
    e->quad_update(r->bf71, r->bf6c, m[3] >> 4);
    e->update(r->gp258, m[3] & 15u, 114, 115, 1, 2);
    e->update(r->gp259, m[3] >> 4, 122, 123, 1, 2);
}

uint32_t get_bf69(const uint8_t *b) { return *b; }                              /* 0xE038 */
void cmd_request_24(const q2_env_t *e) { e->cmd_request(24); }                  /* 0xE042 */
void cmd_26_now(const q2_env_t *e, uint8_t *cmd) { *cmd = 26; e->cmd_dispatch(0); }   /* 0xE048 */
/* 0xE058: bit mask of slots equal to 1: bit0 = slot0 (BF6A), bit1 = slot2 (BF6C), bit2 = slot1 (BF6B), bit3 = slot3 (BF6D). */
uint32_t slots_at_1(const uint8_t q[4]) {
    return (uint32_t)(q[0] == 1u) | ((q[2] == 1u) ? 2u : 0u) | ((q[1] == 1u) ? 4u : 0u) | ((q[3] == 1u) ? 8u : 0u);
}
void clear28(const q2_env_t *e, void *bf68) { e->fill(bf68, 0, 28); }           /* 0xE0A4 */
