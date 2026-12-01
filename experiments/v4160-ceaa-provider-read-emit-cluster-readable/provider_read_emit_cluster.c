/* Readable C for original v4.1.60 functions 0xCEAA and 0xCEC0 (image base 0x8000).
 * Offline structural description only.
 *
 * 0xCEAA reads a 20-byte provider entry into the RAM buffer 0x2000BF24 via the provider table
 * read slot (0x40000 + 72). 0xCEC0 maps the 3-bit field (rec[4] >> 4) & 7 to an event code in
 * [57..64] and emits it via 0xEBAC with the RAM buffer 0x2000BF3C.
 *
 *   provider[+72](buf, 0, 20) : read entry (tail)
 *   0xEBAC(code, base, buf)   : event emit (tail)
 *
 *   0xCEAA(): tail provider_read(0x2000BF24, 0, 20);
 *   0xCEC0(rec): tail 0xEBAC(((rec[4] >> 4) & 7) + 57, 57, 0x2000BF3C);
 */
#include <stdint.h>

typedef uint32_t (*provfn3)(void *buf, uint32_t a1, uint32_t a2);
#define PROV_SLOT72 (*(provfn3 *)0x40048u)   /* 0x40000 + 72 : read entry */

extern uint32_t emit_ebac(uint32_t code, uint32_t base, void *buf);

uint32_t provider_read_ceaa(void) {
    return PROV_SLOT72((void *)0x2000BF24u, 0u, 20u);
}

uint32_t field_emit_cec0(const uint8_t *rec) {
    uint32_t code = ((rec[4] >> 4) & 7u) + 57u;
    return emit_ebac(code, 57u, (void *)0x2000BF3Cu);
}
