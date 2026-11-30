/* Readable C for original v4.1.60 0x1509A (shared) and the frame-type handlers that funnel into it (image base
 * 0x8000). The shared tail 0x1509A is: 0x82A8(0, code, frame) -- emit the field group identified by `code`. Several
 * frame-type handlers set `code` then tail into it (verified by execution):
 *   Unconditional: 258->0, 306->1, 658->3, 692->4, 947->8, 978->11, 991->12, 1001->13, 1657->18.
 *   Conditional on (frame[3] & 3): 850 -> {0:6, 1:7, else return}.
 * (Some unconditional handlers, e.g. 947, do further work after the emit; only the shared emit step is modeled. Other
 * frame types, e.g. 962 and 1021, sub-dispatch on frame[3] in ways not reducible to this emit map and are left for a
 * later batch.)
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*emit_82a8)(uint32_t a0, uint32_t code, const void *frame);  /* 0x82A8 */
} fe_env_t;

/* 0x1509A */
void frame_emit(const fe_env_t *e, uint32_t code, const uint8_t *frame) {
    e->emit_82a8(0, code, frame);
}

void frame_handler_850(const fe_env_t *e, const uint8_t *f) {
    switch (f[3] & 3) { case 0: frame_emit(e, 6, f); return; case 1: frame_emit(e, 7, f); return; default: return; }
}
