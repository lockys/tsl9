/* Readable C for original v4.1.60 0x13B4C..0x13BA4 (image base 0x8000): allocates an object of `len` bytes, copies the
 * caller's source buffer into it, sends it via 0x8A56 with the caller's id and channel, then finalizes via provider
 * slot +104 and returns the object. Any allocation failure returns 0. Offline structural description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    void *(*alloc)(uint32_t n);                                      /* +112 */
    void *(*copy)(void *dst, const void *src, uint32_t n);          /* +76 */
    void  (*send)(uint32_t id, uint32_t channel, const void *buf, uint32_t len);  /* 0x8A56 */
    void *(*finalize)(void *obj);                                    /* +104 */
} cs_env_t;

void *copy_and_send(const cs_env_t *e, uint32_t id, uint32_t channel,
                    const void *src, uint32_t len) {
    void *obj = e->alloc(len);
    if (obj == NULL)
        return NULL;

    e->copy(obj, src, len);
    e->send(id, channel, obj, len);
    return e->finalize(obj);          /* tail call provider +104 */
}
