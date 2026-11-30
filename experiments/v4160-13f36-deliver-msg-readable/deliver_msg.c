/* Readable C for original v4.1.60 0x13F36..0x13F64 (image base 0x8000): the delivery callback scheduled by the 12-byte
 * message builders (0x13660/0x136D0/0x13740). Unpacks the message object's header and hands it to send_dispatch
 * (0x13E98): id = msg[0] (u16), channel = msg[2] (type byte), src = msg[4] (payload word), len = msg[8] (u16, the 256
 * constant). Then finalizes the object via provider +104. A null object returns immediately. Offline structural
 * description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    void  (*send_dispatch)(uint32_t id, uint32_t channel, const void *src, uint32_t len);  /* 0x13E98 */
    void *(*finalize)(void *obj);                                                          /* +104 */
} dm_env_t;

/* msg layout (12 bytes): +0 id(u16), +2 type(u8), +4 payload(u32), +8 flags(u16) */
void *deliver_message(const dm_env_t *e, uint8_t *msg) {
    if (msg == NULL)
        return NULL;

    uint16_t id      = (uint16_t)(msg[0] | (msg[1] << 8));
    uint8_t  type    = msg[2];
    uint32_t payload = (uint32_t)msg[4] | ((uint32_t)msg[5] << 8) |
                       ((uint32_t)msg[6] << 16) | ((uint32_t)msg[7] << 24);
    uint16_t flags   = (uint16_t)(msg[8] | (msg[9] << 8));

    e->send_dispatch(id, type, (const void *)(uintptr_t)payload, flags);
    return e->finalize(msg);     /* tail call provider +104 */
}
