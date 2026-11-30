/* Readable C for original v4.1.60 0x126A0.. (image base 0x8000): a connection-event dispatcher keyed on packet[0].
 * It stores the handle, then routes packet[0]-1 (0..6) through the ROM jump table at 0x1A58C to one of five inline
 * handler bodies; sub-types 2 and 5 and the out-of-range default do nothing. Each handler does its own cleanup,
 * flag updates and tail-call; the handler bodies are separate batches. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*case0)(uint8_t *packet, uint32_t val16);     /* 0x126E8 */
    void (*case1)(uint8_t *packet, uint32_t val16);     /* 0x12712 */
    void (*case3)(uint8_t *packet, uint32_t val16);     /* 0x1272A */
    void (*case4)(uint8_t *packet, uint32_t val16);     /* 0x1273E */
    void (*case6)(uint8_t *packet, uint32_t val16);     /* 0x127EE */
} ed_env_t;

/* `handle` = a0, `packet` = a1, `val` = a2 (the handlers use a 16-bit (val-1)). */
void conn_event_dispatch(const ed_env_t *e, uint16_t handle, uint8_t *packet, uint32_t val, uint16_t *handle_bfda) {
    uint16_t v16 = (uint16_t)(val - 1u);
    *handle_bfda = handle;
    if ((uint8_t)(packet[0] - 1u) > 6u) return;
    switch (packet[0] - 1) {
    case 0: e->case0(packet, v16); break;
    case 1: e->case1(packet, v16); break;
    case 3: e->case3(packet, v16); break;
    case 4: e->case4(packet, v16); break;
    case 6: e->case6(packet, v16); break;
    case 2:
    case 5:
    default: break;                 /* 0x128CA / 0x128FC: no action */
    }
}
