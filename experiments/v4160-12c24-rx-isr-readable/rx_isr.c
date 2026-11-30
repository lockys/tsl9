/* Readable C for original v4.1.60 0x12C24..0x12C54 (image base 0x8000): the receive interrupt handler. When the sink
 * peripheral at 0x40006400 has data pending (status bits 0..1 set), it reads a packet (0x18D78) and registers it into
 * the 32-slot table via register_entry (0x12BC8). Ends with mret. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*hw_read)(uint32_t hw, uint32_t a1, void *buf);                     /* 0x18D78 */
    void (*register_entry)(uint16_t handle, const void *src, uint8_t count, uint8_t flag); /* 0x12BC8 */
} rx_env_t;

#define HW_ADDR 0x40006400u

void rx_isr(const rx_env_t *e, const volatile uint32_t *hw_status12 /* *(0x40006400+12) */) {
    if ((*hw_status12 & 3u) == 0) return;       /* nothing pending -> mret */

    uint8_t buf[32];
    e->hw_read(HW_ADDR, 0, buf);
    e->register_entry((uint16_t)(buf[0] | (buf[1] << 8)), buf + 11, buf[10], 0);
}
