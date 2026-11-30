/* Readable C for original v4.1.60 0x13660..0x136CE (image base 0x8000): allocates a 12-byte message object, fills its
 * header (id, type 0xAB, a payload word from gp[96], and the constant 256), arms the pending-clear trigger (0x135E6),
 * then schedules the delivery callback 0x13F36 with the object as context -- delay 100 if the trigger fired, else 10.
 * On success it finalizes via provider slot +104 and returns the object; any allocation/schedule failure returns 0.
 * Offline structural description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    void   *(*alloc)(uint32_t n);                                       /* +112 */
    void   *(*finalize)(void *obj);                                     /* +104 */
    int     (*arm_trigger)(void);                                       /* 0x135E6 */
    void   *(*schedule)(void (*fn)(void *), uint32_t a1, uint32_t delay, void *ctx);  /* 0x9124 */
    void    (*deliver)(void *ctx);                                      /* 0x13F36 */
} am_env_t;

/* msg layout (12 bytes): +0 id(u16), +2 type(u8), +4 payload(u32), +8 flags(u16) */
void *arm_message(const am_env_t *e, uint16_t id, uint32_t gp96) {
    uint8_t *m = (uint8_t *)e->alloc(12);
    if (m == NULL)
        return NULL;

    *(uint16_t *)(m + 0) = id;
    m[2] = 0xAB;
    *(uint32_t *)(m + 4) = gp96;      /* payload word from gp[96] */
    *(uint16_t *)(m + 8) = 256;

    uint32_t delay = e->arm_trigger() ? 100u : 10u;

    if (e->schedule(e->deliver, 0, delay, m) == NULL)
        return NULL;                  /* schedule failed */

    return e->finalize(m);            /* tail call provider +104 */
}
