/* Readable C for original v4.1.60 0x14C7E.. and 0x14C8A.. (image base 0x8000):
 *   new_connection (0x14C7E): the command dispatcher's "id not found" path. Insert the id into a free slot
 *     (slot_table_op(id, 2) at 0x13E0E), schedule the tick handler 0x13DD4 after 300 ticks (0x9124), and reply
 *     send_byte(id, 168, 255) (0x13F66).
 *   slot_table_init (0x14C8A): clear the two-slot table at RAM 0x2000C794 -- fill 10 bytes with 0, then mark both
 *     slots empty (id = 0xFFFE, active = 0, flag = 0).
 * Offline structural description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;

typedef struct {
    void (*slot_table_op)(uint32_t id, uint32_t op);                              /* 0x13E0E */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3); /* 0x9124 */
    void (*tick_handler)(void);                                                   /* 0x13DD4 */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);                /* 0x13F66 */
    void (*fill)(void *dst, uint32_t v, uint32_t n);                              /* +72 */
} nc_env_t;

void new_connection(const nc_env_t *e, uint32_t id) {
    e->slot_table_op(id, 2);                 /* insert into a free slot */
    e->schedule(e->tick_handler, 0, 300, 0);
    e->send_byte(id, 168, 255);
}

void slot_table_init(const nc_env_t *e, uint8_t *table_base) {
    e->fill(table_base, 0, 10);
    slot_t *s0 = (slot_t *)(table_base + 2);
    slot_t *s1 = (slot_t *)(table_base + 6);
    s0->id = 0xFFFE; s0->active = 0; s0->flag = 0;
    s1->id = 0xFFFE; s1->active = 0; s1->flag = 0;
}
