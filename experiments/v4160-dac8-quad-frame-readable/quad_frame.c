/* Readable C for original v4.1.60 0xDAC8..0xDBCC (image base 0x8000): frame entry that feeds the four-slot tracker
 * (quad.c, 0xD956). Offline structural description only.
 * RAM: BF6B/BF6D are slots 1 and 3 of the four-slot array (BF6A..BF6D) and are passed as the `pb` pointers, BF70/BF72 the
 * `pa` bytes, BF73 `n10`, BF69 `bit2`. GP+260/261 tracked slots for 0xECA8. */
#include <stdint.h>

typedef struct {
    void     (*quad_update)(uint8_t *pa, uint8_t *pb, uint32_t v);  /* 0xD956 */
    uint32_t (*update)(uint8_t *slot, uint32_t val, uint32_t id_a, uint32_t id_b, uint32_t one, uint32_t two); /* 0xECA8 */
    void     (*r18232)(uint32_t v);                                 /* 0x18232 */
    void     (*changed)(void);                                      /* 0x13C4E */
    void     (*event)(uint32_t code);                               /* 0x167A6 tail */
} qf_env_t;

typedef struct { uint8_t *bf70, *bf6b, *bf72, *bf6d, *n10, *bit2, *gp260, *gp261; } qf_ram_t;

void quad_frame(const qf_env_t *e, const qf_ram_t *r, uint32_t cfg1, const uint8_t *m) {
    e->quad_update(r->bf70, r->bf6b, m[3] & 15u);
    e->quad_update(r->bf72, r->bf6d, m[3] >> 4);
    if (e->update(r->gp260, m[3] & 15u, 116, 117, 1, 2) && (cfg1 & 24u) == 16u) {
        if (*r->gp260 == 1u) e->r18232(5);
        else if (*r->gp260 == 2u) e->r18232(6);
    }
    e->update(r->gp261, m[3] >> 4, 124, 125, 1, 2);
    uint32_t v = m[10] & 15u;
    if (*r->n10 != v) *r->n10 = (uint8_t)v;
    if (v - 1u > 3u) return;
    uint32_t b = (v != 2u);
    if (*r->bit2 == b) return;
    *r->bit2 = (uint8_t)b;
    e->changed();
    e->event((*r->bit2 == 0u) + 198u);
}
