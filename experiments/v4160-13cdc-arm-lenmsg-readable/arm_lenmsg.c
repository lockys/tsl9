/* Readable C for original v4.1.60 0x13CDC..0x13D46 (image base 0x8000): allocates a length-prefixed message object of
 * (len + 1) bytes, stores `len` in byte 0, copies the caller's `len`-byte payload into bytes 1.., arms the
 * pending-clear trigger (0x135E6), then schedules the delivery callback 0x13EB4 with the object as context -- delay
 * 100 if the trigger fired, else 10. On success finalizes via provider +104 and returns the object; any
 * allocation/schedule failure returns 0. Offline structural description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    void   *(*alloc)(uint32_t n);                                       /* +112 */
    void   *(*copy)(void *dst, const void *src, uint32_t n);            /* +76 */
    void   *(*finalize)(void *obj);                                     /* +104 */
    int     (*arm_trigger)(void);                                       /* 0x135E6 */
    void   *(*schedule)(void (*fn)(void *), uint32_t a1, uint32_t delay, void *ctx);  /* 0x9124 */
    void    (*deliver)(void *ctx);                                      /* 0x13EB4 */
} al_env_t;

void *arm_length_message(const al_env_t *e, const void *payload, uint8_t len) {
    uint8_t *m = (uint8_t *)e->alloc((uint32_t)len + 1);
    if (m == NULL)
        return NULL;

    m[0] = len;                       /* length prefix */
    e->copy(m + 1, payload, len);     /* payload follows */

    uint32_t delay = e->arm_trigger() ? 100u : 10u;

    if (e->schedule(e->deliver, 0, delay, m) == NULL)
        return NULL;

    return e->finalize(m);            /* tail call provider +104 */
}
