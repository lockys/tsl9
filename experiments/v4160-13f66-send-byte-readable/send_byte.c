/* Readable C for original v4.1.60 0x13F66..0x13F7C and 0x13F7E..0x13F86 (image base 0x8000): single-byte send
 * helpers. send_byte stores one byte on the stack and hands it to copy_and_send (0x13B4C) with length 1. send_byte_189
 * is a thin wrapper that calls send_byte with channel 189. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void *(*copy_and_send)(uint32_t id, uint32_t channel, const void *src, uint32_t len);  /* 0x13B4C */
} sb_env_t;

/* 0x13F66: send a single byte `val` on `channel`. */
void send_byte(const sb_env_t *e, uint32_t id, uint32_t channel, uint8_t val) {
    uint8_t b = val;
    e->copy_and_send(id, channel, &b, 1);
}

/* 0x13F7E: send a single byte `val` on the fixed channel 189. */
void send_byte_189(const sb_env_t *e, uint32_t id, uint8_t val) {
    send_byte(e, id, 189, val);   /* tail call 0x13F66 */
}
