/* Readable C for original v4.1.60 0x838E..0x8440 (image base 0x8000) and leaf 0x8440.
 * Sibling of 0x82D2: same 2-entry table walk and same provider/0x8A56 callees, but the payload comes
 * from arguments (value, src, len) and len is clamped to 30. */
#include <stdint.h>

typedef void (*copy_fn)(uint8_t *dst, const uint8_t *src, uint32_t n);                 /* *(0x4004C) */
typedef void (*send_fn)(uint32_t id, uint32_t kind, const uint8_t *hdr, uint32_t len); /* 0x8A56 */

/* Table entries: stride 4, read at +2 (u16 id, 0xFFFE unused), +4 (u8), +5 (u8, must be 2). They overlap. */
uint32_t func_838e(uint32_t value, const uint8_t *src, uint32_t len,
                   const uint8_t *table, copy_fn copy, send_fn send) {
    uint32_t result = 0;
    for (uint32_t i = 0; i < 2; i++) {
        const uint8_t *e = table + 4u * i;
        uint16_t id = (uint16_t)(e[2] | (e[3] << 8));
        if (id == 0xFFFE || e[5] != 2 || e[4] == 0) continue;
        uint32_t kind_byte = e[4];
        if (len > 30u) len = 30u;
        len &= 0xffu;
        uint8_t buf[2 + 30];
        /* original computes (value<<8)|(value>>8) with 32-bit shifts and stores its low 16 bits (little-endian) */
        uint32_t sw = (value << 8) | (value >> 8);
        buf[0] = (uint8_t)sw;
        buf[1] = (uint8_t)(sw >> 8);
        copy(buf + 2, src, len);
        send(id, 192, buf, len + 2u);
        result = kind_byte;
    }
    return result;
}

/* 8440: return byte at GP+364 */
uint8_t leaf_8440(uint8_t gp_364) { return gp_364; }
