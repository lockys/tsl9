/* Readable C for original v4.1.60 0x13E98..0x13EB2 (image base 0x8000): dispatches a send. If both the source pointer
 * and the length are nonzero, it tail-calls copy_and_send (0x13B4C), which allocates an object, copies the payload in,
 * and sends it; otherwise it tail-calls the raw sender (0x8A56) directly with the same arguments. Offline structural
 * description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    void  (*send)(uint32_t id, uint32_t channel, const void *buf, uint32_t len);          /* 0x8A56 */
    void *(*copy_and_send)(uint32_t id, uint32_t channel, const void *src, uint32_t len); /* 0x13B4C */
} sd_env_t;

void send_dispatch(const sd_env_t *e, uint32_t id, uint32_t channel, const void *src, uint32_t len) {
    if (src != NULL && len != 0)
        e->copy_and_send(id, channel, src, len);   /* has payload: allocate + copy + send */
    else
        e->send(id, channel, src, len);            /* no payload: send directly */
}
