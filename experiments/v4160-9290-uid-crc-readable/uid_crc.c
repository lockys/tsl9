/* Readable C for original v4.1.60 0x9290..0x93AA (image base 0x8000): chip-UID read, comparison and CRC-16 tag check.
 * Offline structural description only. */
#include <stdint.h>
#include <string.h>

typedef void (*copy_fn)(void *dst, const void *src, uint32_t len);       /* *(0x4004C) */

/* 0x9290: one CRC-16/XMODEM byte step (poly 0x1021). */
uint32_t crc16_step(uint32_t crc, uint32_t byte) {
    crc ^= byte << 8;
    for (int i = 0; i < 8; i++) {
        uint32_t carry = (crc & 0x8000u) != 0;
        crc = (crc << 1) & 0xFFFFu;
        if (carry) crc ^= 0x1021u;
    }
    return crc;
}

/* 0x92BA: 14-byte chip identity = 8 bytes @0x1FFFF7EC followed by 6 bytes @0x1FFFF7E8. */
void uid_read(copy_fn copy, uint8_t out[14], const uint8_t *src_7ec, const uint8_t *src_7e8) {
    copy(out, src_7ec, 8);
    copy(out + 8, src_7e8, 6);
}

/* 0x92F2: 0 when `len == 14` and the buffer equals the chip identity, else 1. */
uint32_t uid_mismatch(copy_fn copy, const uint8_t *buf, uint32_t len, const uint8_t *src_7ec, const uint8_t *src_7e8) {
    uint8_t uid[14];
    if (len != 14u) return 1;
    uid_read(copy, uid, src_7ec, src_7e8);
    for (int i = 0; i < 14; i++) if (buf[i] != uid[i]) return 1;
    return 0;
}

/* 0x9334: CRC over the first 12 identity bytes: crc = 0x5AA5; per byte b: sum += b; crc = step(crc,b);
 * crc = step(crc,sum & 0xFF); crc = step(crc, crc & 0xFF). Returns the 16-bit crc. */
uint32_t uid_crc(copy_fn copy, const uint8_t *src_7ec, const uint8_t *src_7e8) {
    uint8_t uid[14];
    uint32_t crc = 0x5AA5u, sum = 0;
    uid_read(copy, uid, src_7ec, src_7e8);
    for (int i = 0; i < 12; i++) {
        sum = (sum + uid[i]) & 0xFFu;
        crc = crc16_step(crc, uid[i]);
        crc = crc16_step(crc, sum);
        crc = crc16_step(crc, crc & 0xFFu);
    }
    return crc;
}

/* 0x937E: tag = u16 at byte offset 2 of the 8-byte record at 0x0807 7B00 (read by 0x9E84); GP+167 = (tag == uid_crc). */
uint8_t uid_tag_ok(copy_fn copy, const uint8_t record8[8], const uint8_t *src_7ec, const uint8_t *src_7e8) {
    uint32_t tag = (uint32_t)(record8[2] | (record8[3] << 8));
    return (uint8_t)(tag == uid_crc(copy, src_7ec, src_7e8));
}
