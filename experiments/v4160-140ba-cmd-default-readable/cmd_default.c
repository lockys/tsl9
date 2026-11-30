/* Readable C for original v4.1.60 0x140BA.. default path of the main command dispatcher (image base 0x8000): reached
 * for any opcode that is not one of the special-cased ones. It looks the command's id up in the two-slot table at RAM
 * 0x2000C794 (slot 0 id at +2, slot 1 id at +6):
 *   - id not found in either slot -> far handler at 0x14C7E (new-connection path, reconstructed later).
 *   - id found but that slot is inactive (active byte +4/+8 == 0) -> schedule the tick handler 0x13DD4 (delay 300) and
 *     reply with send_byte(id, 168, 255) (0x13F66).
 *   - id found and the slot is active -> fall into the second-level opcode switch at 0x141D6 (reconstructed later).
 * Only this routing layer is reconstructed here. Offline structural description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

typedef struct {
    void (*new_connection)(void);                                                /* 0x14C7E (far, not-found) */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3); /* 0x9124 */
    void (*tick_handler)(void);                                                   /* 0x13DD4 */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);                /* 0x13F66 */
    void (*second_level)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);  /* 0x141D6 */
} cdef_env_t;

void cmd_default(const cdef_env_t *e, uint32_t id, uint32_t opcode, void *ptr, uint32_t val,
                 const slot_t *table) {
    int i;
    if ((uint32_t)table[0].id == id)
        i = 0;
    else if ((uint32_t)table[1].id == id)
        i = 1;
    else {
        e->new_connection();              /* id not in table */
        return;
    }

    if (table[i].active == 0) {
        e->schedule(e->tick_handler, 0, 300, 0);
        e->send_byte(id, 168, 255);       /* inactive slot: nak */
        return;
    }

    e->second_level(id, opcode, ptr, val);   /* active slot: run the per-opcode command */
}
