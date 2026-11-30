/* Readable C for original v4.1.60 0x1244E (image base 0x8000): the packet sub-type dispatch inside the inbound packet
 * handler (0x119C8 negative path). It routes on packet[4] to one of the inline command handlers. The large handler
 * bodies (types 1, 9, 11, and the string-match parser for 27/29) are separate batches; type 19 and the default are
 * reconstructed here. After the handler the caller runs the common exit (+300, +104). Offline structural description
 * only. */
#include <stdint.h>

typedef struct {
    void (*handler_cmd1)(uint8_t *packet, uint32_t idx);     /* 0x1227E */
    void (*handler_cmd9)(uint8_t *packet, uint32_t idx);     /* 0x12468 */
    void (*handler_cmd11)(uint8_t *packet, uint32_t idx);    /* 0x121BC */
    void (*handler_strmatch)(uint8_t *packet, uint32_t idx); /* 0x11A40 (types 27/29) */
    void (*conn_manage)(uint32_t idx, uint32_t flag);        /* 0x10EB2 */
} sd_env_t;

void packet_subtype_dispatch(const sd_env_t *e, uint8_t *packet, uint32_t idx) {
    switch (packet[4]) {
    case 1:
        e->handler_cmd1(packet, idx);
        break;
    case 9:
        e->handler_cmd9(packet, idx);
        break;
    case 11:
        e->handler_cmd11(packet, idx);
        break;
    case 19:
        e->conn_manage(idx, 1);
        break;
    case 27:
    case 29:
        e->handler_strmatch(packet, idx);
        break;
    default:
        break;      /* unknown sub-type: fall straight to the common exit */
    }
}
