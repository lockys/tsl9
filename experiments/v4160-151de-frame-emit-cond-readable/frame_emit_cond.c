/* Readable C for original v4.1.60 0x151DE (962), 0x1526E (1021), 0x1528A (1250), 0x1529C (1251) (image base 0x8000):
 * frame-type handlers that gate the shared field emit 0x82A8(0, code, frame) (0x1509A) on frame[3]:
 *   962 : switch (frame[3] & 3) { 0 -> emit 9; 1 -> emit 10; else -> process via 0xB730 (no emit) }.
 *         (The emit-9/10 paths continue into 0xB730/0xBD88 afterwards; only the emit step is modeled.)
 *   1021: if ((frame[3] & 7) == 0) emit 14; else return.
 *   1250: if ((frame[3] & 7) == 5) emit 16; else return.
 *   1251: if ((frame[3] & 7) == 5) emit 17; else return.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*emit_82a8)(uint32_t a0, uint32_t code, const void *frame);  /* 0x82A8 */
    void (*process_b730)(const void *frame);                           /* 0xB730 */
} fc_env_t;

void frame_handler_962(const fc_env_t *e, const uint8_t *f) {
    switch (f[3] & 3) {
    case 0: e->emit_82a8(0, 9, f); break;
    case 1: e->emit_82a8(0, 10, f); break;
    default: e->process_b730(f); return;
    }
    /* emit-9/10 paths fall through to further processing (0xB730/0xBD88) */
    e->process_b730(f);
}

void frame_handler_1021(const fc_env_t *e, const uint8_t *f) {
    if ((f[3] & 7) == 0) e->emit_82a8(0, 14, f);
}

void frame_handler_1250(const fc_env_t *e, const uint8_t *f) {
    if ((f[3] & 7) == 5) e->emit_82a8(0, 16, f);
}

void frame_handler_1251(const fc_env_t *e, const uint8_t *f) {
    if ((f[3] & 7) == 5) e->emit_82a8(0, 17, f);
}
