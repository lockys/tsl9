/* Readable C for original v4.1.60 0x13F88..0x14008 (image base 0x8000): the follow-up callback scheduled by the tick
 * handler 0x13DD4. For each active slot in the table at RAM 0x2000C794 (id != 0xFFFE, flag (+5) == 0, active (+4) != 0)
 * it sends the single byte value 2 on channel 175 via send_byte (0x13F66). Then it tail-calls 0x94EE with
 * (0x9508, 0, 1). Offline structural description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

typedef struct {
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);  /* 0x13F66 */
    void (*finish)(void *fn, uint32_t a1, uint32_t a2);            /* 0x94EE (tail) */
    void *fn_9508;                                                 /* 0x9508 */
} fu_env_t;

void followup(const fu_env_t *e, const slot_t *table) {
    for (int s = 0; s < 2; s++) {
        const slot_t *ent = &table[s];
        if (ent->id != 0xFFFEu && ent->flag == 0 && ent->active != 0)
            e->send_byte(ent->id, 175, 2);
    }
    e->finish(e->fn_9508, 0, 1);    /* tail call 0x94EE */
}
