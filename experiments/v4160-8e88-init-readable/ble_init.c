/* Readable C for original v4.1.60 0x8E88..0x9008 (image base 0x8000): BLE stack bring-up.
 * Every step is a call through the provider table at 0x40000 (or a direct ROM-image call); order is the original order.
 * Callback 0x8614 (connection/GATT event handler) is registered three times (ids kept at GP+157/148/152) and
 * 0x8C82 (advertising state dispatcher) once (id at GP+144). No call is executed here: `Env` supplies them. */
#include <stdint.h>

typedef struct {
    void     (*fill)(void *dst, uint32_t value, uint32_t len);          /* *(0x40048) */
    void     (*r416)(void);                                              /* *(0x401A0) */
    void     (*r428)(void);                                              /* *(0x401AC) */
    void     (*r448)(void);                                              /* *(0x401C0) */
    uint32_t (*register_cb)(uint32_t code_addr);                         /* *(0x40080) */
    void     (*notify)(uint32_t code, uint32_t len, const void *data);   /* *(0x40174) */
    void     (*set_param)(uint32_t which, uint32_t value);               /* *(0x40154) */
    void     (*cfg360)(uint32_t id, uint32_t len, const void *data);    /* *(0x40168) */
    void     (*r196)(void);                                              /* *(0x400C4) */
    void     (*r312)(uint32_t mask, void *gp128);                        /* *(0x40138) */
    void     (*r304)(void *gp, uint32_t n, uint32_t len, const void *rom); /* *(0x40130) */
    void     (*state)(uint32_t peer, uint32_t op);                       /* *(0x40050) */
    void     (*rom_199e2)(void), (*rom_19b16)(void), (*rom_907a)(void), (*rom_12506)(void), (*rom_175e8)(void);
    void     (*report)(uint8_t v);                                       /* 0x8B6E */
} env_t;

typedef struct { uint8_t id_144, id_148, id_152, id_157; uint16_t handle_150, handle_154; } init_state_t;

enum { CB_EVENT = 0x8614, CB_ADV = 0x8C82 };

/* cfg = config block (pointer word at GP+84); rom_table = signed bytes at 0x1AB34 indexed by cfg[7]&3 (3 = none). */
void ble_init(const env_t *e, init_state_t *s, const uint8_t *cfg, const int8_t rom_table[3],
              const uint8_t scan_response[13], const void *rom_19dfc,
              void *ram_22e0, void *gp, void *gp128, void *gp144) {
    uint16_t v1000 = 1000, v6 = 6;
    e->fill(ram_22e0, 0, 0x1000u - 1972u);
    e->rom_199e2(); e->rom_19b16(); e->rom_907a();
    e->r416(); e->r428(); e->r448();
    s->id_157 = (uint8_t)e->register_cb(CB_EVENT);
    e->notify(774u, 13u, scan_response);
    e->notify(785u, 2u, &v6);
    e->notify(786u, 2u, &v1000);
    e->set_param(3u, 160u); e->set_param(4u, 160u);
    e->report(1);
    uint32_t mode = cfg[7] & 3u;
    if (mode != 3u) e->set_param(25u, (uint16_t)(int16_t)rom_table[mode]);
    uint8_t zero = 0;
    e->cfg360(1024u, 1u, &zero);
    e->r196();
    s->id_148 = (uint8_t)e->register_cb(CB_EVENT); s->handle_150 = 0xFFFE;
    s->id_152 = (uint8_t)e->register_cb(CB_EVENT); s->handle_154 = 0xFFFE;
    e->r312(0xFFFFu, gp128);
    e->r304(gp, 4u, 16u, rom_19dfc);
    e->state(s->id_157, 8u);
    e->rom_12506(); e->rom_175e8();
    e->fill(gp144, 0, 3u);
    s->id_144 = (uint8_t)e->register_cb(CB_ADV);
}
