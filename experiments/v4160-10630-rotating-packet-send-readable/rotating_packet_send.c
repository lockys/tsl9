/* Readable C for original v4.1.60 0x10630..0x1069C (image base 0x8000): build and send a rotating table-driven packet.
 * It assembles a 12-byte packet on the stack from a lookup table (at 0x1A4F4, two 17-byte rows) selected by a flag,
 * indexes it with a rotating counter gp[328] (0..15), sends via 0x12A08, and advances the counter. The table row is
 * chosen by the flag byte [0x2000BFB8] (the one 0x1061C clears). Offline structural description only.
 *   row  = flag ? 17 : 0;                 // second row when the flag is set
 *   pkt[0:2] = 540;                        // fixed header (0x021C)
 *   pkt[2]   = 8;
 *   pkt[3]   = table[row];                 // row[0] = count/kind
 *   pkt[4:8] = 0; pkt[8] = 0;
 *   pkt[9]   = (idx << 4) & 0xFF;          // idx = gp[328]
 *   pkt[10]  = table[row + idx + 1];       // the idx-th table entry
 *   pkt[11]  = 0;
 *   0x12A08(&pkt);
 *   gp[328]  = (idx + 1) & 15;             // rotate 0..15 */
#include <stdint.h>

#define FLAG_BFB8 ((volatile uint8_t *)0x2000BFB8u)
#define TABLE ((const uint8_t *)0x1A4F4u)

typedef struct {
    void (*send_12a08)(const void *pkt);   /* 0x12A08 */
    uint8_t *gp328;                        /* &gp[328] rotating index */
} rps_env_t;

void rotating_packet_send_10630(const rps_env_t *e) {
    uint8_t idx = *e->gp328;
    int row = (*FLAG_BFB8 != 0) ? 17 : 0;

    uint8_t pkt[12] = {0};
    pkt[0] = 0x1C;  /* 540 = 0x021C, little-endian */
    pkt[1] = 0x02;
    pkt[2] = 8;
    pkt[3] = TABLE[row];
    pkt[9] = (uint8_t)((idx << 4) & 0xFF);
    pkt[10] = TABLE[row + idx + 1];

    e->send_12a08(pkt);

    *e->gp328 = (uint8_t)((idx + 1) & 15);
}
