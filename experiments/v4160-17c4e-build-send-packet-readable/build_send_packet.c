/* Readable C for original v4.1.60 0x17C4E..0x17CB0 (image base 0x8000): build a small packet from a global and send it
 * via 0x12A08. It assembles a buffer on the stack and passes its address to 0x12A08:
 *   buf.half[0] = 1267 (0x04F3);        // fixed type/length word
 *   buf.byte[2] = [0x2000C924];         // G[4] (5th id byte)
 *   buf.byte[3..6] = [0x2000C920].word; // G[0..3] (little-endian)
 *   buf.byte[11] = 0;
 *   0x12A08(&buf);
 * The global G lives at RAM 0x2000C920 (PC-relative, auipc 0x17C5A - 826). Offline structural description only. */
#include <stdint.h>

#define G_WORD (*(volatile uint32_t *)0x2000C920u)   /* G[0..3] */
#define G_B4   (*(volatile uint8_t  *)0x2000C924u)   /* G[4] */

typedef struct {
    void (*send_12a08)(const void *buf);   /* 0x12A08 */
} bsp_env_t;

void build_send_packet_17c4e(const bsp_env_t *e) {
    uint8_t buf[16] = {0};
    uint32_t gw = G_WORD;

    buf[0] = 0xF3;             /* 1267 = 0x04F3, little-endian */
    buf[1] = 0x04;
    buf[2] = G_B4;             /* G[4] */
    buf[3] = (uint8_t)(gw & 0xFF);
    buf[4] = (uint8_t)((gw >> 8) & 0xFF);
    buf[5] = (uint8_t)((gw >> 16) & 0xFF);
    buf[6] = (uint8_t)((gw >> 24) & 0xFF);
    buf[11] = 0;

    e->send_12a08(buf);
}
