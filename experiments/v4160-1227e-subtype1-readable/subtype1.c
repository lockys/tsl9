/* Readable C for original v4.1.60 0x1227E..0x12290 (image base 0x8000): the packet sub-type 1 handler inside the
 * inbound packet handler. When the packet carries an 18-byte length marker it drives the connection-record manager;
 * then the caller runs the common exit. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*conn_manage)(uint32_t idx, uint32_t flag);        /* 0x10EB2 */
} s1_env_t;

/* packet[4] == 1. `idx` is the matched slot index. */
void subtype1_handler(const s1_env_t *e, const uint8_t *packet, uint32_t idx) {
    if (packet[8] != 18) return;
    e->conn_manage(idx, 0);
}
