/* Readable C for original v4.1.60 0x12506..0x12640 (image base 0x8000): the BLE service initialisation. It clears the
 * handler state, registers the two inbound packet handlers (0x119C8 and 0x11442) through the provider table at
 * 0x40000, configures four parameters and five attributes, and initialises the 3-entry slot table with the free
 * marker 0xFFFE. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void     (*fill)(void *dst, uint32_t v, uint32_t n);                     /* +72 */
    uint8_t  (*register_handler)(uint32_t handler_addr);                     /* +128 */
    void     (*configure)(uint32_t a0, uint32_t a1);                         /* +340 */
    void     (*set_attr)(uint32_t attr, uint32_t len, const void *buf);      /* +360 */
    void     (*p196)(void);                                                  /* +196 */
    void     (*p200)(uint8_t handler_id);                                    /* +200 */
    void     (*p80)(uint8_t handler_id, uint32_t a1);                        /* +80 */
} si_env_t;

typedef struct { uint8_t b0; uint8_t b1; uint16_t handle; uint8_t rest[8]; } slot_t;   /* 12 bytes */

enum { HANDLER_PACKET = 0x119C8, HANDLER_EVENT = 0x11442, FREE_MARK = 0xFFFE };

/* `st_bfd4` = RAM 0x2000BFD4 (handler-state block, +6 is a 16-bit handle), `slots` = RAM 0x2000BFEC,
 * `st_bfc8` = RAM 0x2000BFC8 (event staging). */
void service_init(const si_env_t *e, uint8_t *st_bfd4, slot_t *slots, uint8_t *st_bfc8) {
    uint8_t cfg[8];     /* mirrors the stack config bytes at sp+8..15 */

    e->fill(st_bfd4, 0, 24);
    e->fill(slots, 0, 36);
    *(uint16_t *)(st_bfd4 + 6) = (uint16_t)FREE_MARK;
    st_bfd4[0] = e->register_handler(HANDLER_PACKET);       /* 0x119C8 */

    e->configure(2, 80);
    e->configure(7, 6);
    e->configure(8, 160);
    e->configure(13, 100);

    cfg[0] = 2; cfg[1] = 1; cfg[2] = 3; cfg[3] = 1;         /* sp+8..11 */
    cfg[4] = 0; cfg[5] = 0; cfg[6] = 0; cfg[7] = 0;         /* sp+12..15 (a 32-bit zero) */
    e->set_attr(1039, 4, &cfg[4]);
    e->set_attr(1032, 1, &cfg[0]);
    e->set_attr(1033, 1, &cfg[1]);
    e->set_attr(1034, 1, &cfg[2]);
    e->set_attr(1037, 1, &cfg[3]);

    for (int i = 0; i < 3; i++) {
        slots[i].b0 = 0x80;
        slots[i].handle = (uint16_t)FREE_MARK;
    }
    e->p196();
    e->p200(st_bfd4[0]);
    e->p80(st_bfd4[0], 1);

    e->fill(st_bfc8, 0, 12);
    st_bfc8[0] = e->register_handler(HANDLER_EVENT);        /* 0x11442 */
}
