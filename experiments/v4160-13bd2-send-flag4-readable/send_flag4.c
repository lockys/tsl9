/* Readable C for original v4.1.60 0x13BD2..0x13C4C (image base 0x8000): if the pending-clear flag table[0]
 * (0x2000C794) is clear, send an 8-byte buffer (located at arg+3) via 0x8A56 (channel 209) for each table slot whose
 * id != 0xFFFE, flag (+5) == 4, and active (+4) != 0. Otherwise return immediately. Offline structural description
 * only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

typedef struct {
    void (*send)(uint32_t id, uint32_t channel, const void *buf, uint32_t len);  /* 0x8A56 */
} sf_env_t;

void send_flag4_slots(const sf_env_t *e, const slot_t *table,
                      const uint8_t *pending_flag, const uint8_t *arg) {
    if (*pending_flag != 0)
        return;

    const uint8_t *buf = arg + 3;   /* the 8-byte payload sits 3 bytes into the caller's argument */
    for (int s = 0; s < 2; s++) {
        const slot_t *ent = &table[s];
        if (ent->id != 0xFFFEu && ent->flag == 4 && ent->active != 0)
            e->send(ent->id, 209, buf, 8);
    }
}
