/* Readable C for original v4.1.60 0x17002..0x1703E (image base 0x8000): processes pending-action bits in gp[360].
 * If bit 0 is set, clear it, call 0x16B0A(1) and clear gp[361]. Then (re-reading gp[360]) if bit 1 is set, clear it,
 * call 0x16B0A(2) and clear gp[362]. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*handle_16b0a)(uint32_t which);  /* 0x16B0A */
} pp_env_t;

/* flags = &gp[360]; aux1 = &gp[361]; aux2 = &gp[362] */
void process_pending_17002(const pp_env_t *e, uint8_t *flags, uint8_t *aux1, uint8_t *aux2) {
    if (*flags & 1) {
        *flags = (uint8_t)(*flags & ~1);
        e->handle_16b0a(1);
        *aux1 = 0;
    }
    if (*flags & 2) {
        *flags = (uint8_t)(*flags & ~2);
        e->handle_16b0a(2);
        *aux2 = 0;
    }
}
