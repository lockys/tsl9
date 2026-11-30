/* Readable C for original v4.1.60 0x13EB4..0x13F34 (image base 0x8000): the delivery callback scheduled by 0x13CDC.
 * Given a length-prefixed message object (byte 0 = length, bytes 1.. = payload), send it to every active slot in the
 * table at RAM 0x2000C794 via send_dispatch (0x13E98) on channel 186, then finalize the object via provider +104.
 * A null object returns immediately. Offline structural description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

typedef struct {
    void  (*send_dispatch)(uint32_t id, uint32_t channel, const void *src, uint32_t len);  /* 0x13E98 */
    void *(*finalize)(void *obj);                                                          /* +104 */
} dl_env_t;

void *deliver_length_message(const dl_env_t *e, const slot_t *table, uint8_t *obj) {
    if (obj == NULL)
        return NULL;

    for (int s = 0; s < 2; s++) {
        const slot_t *ent = &table[s];
        if (ent->id != 0xFFFEu && ent->flag == 0 && ent->active != 0)
            e->send_dispatch(ent->id, 186, obj + 1, obj[0]);   /* obj[0]=len, obj+1=payload */
    }
    return e->finalize(obj);     /* tail call provider +104 */
}
