/* Readable C for original v4.1.60 function at 0x9290..0x92B8 (image base 0x8000).
 * CRC-16/CCITT (XMODEM) per-byte update with polynomial 0x1021, MSB-first, no reflection.
 * Offline structural description only.
 *
 *   0x9290(crc, byte):
 *     crc ^= (byte << 8);
 *     for (8 bits) crc = (crc & 0x8000) ? (crc << 1) ^ 0x1021 : (crc << 1);   // all kept 16-bit
 *     return crc;
 */
#include <stdint.h>

#define CRC_POLY 0x1021u

uint16_t crc16_ccitt_update_9290(uint16_t crc, uint8_t byte) {
    crc ^= (uint16_t)(byte << 8);
    for (int i = 0; i < 8; i++) {
        if (crc & 0x8000u) {
            crc = (uint16_t)((crc << 1) ^ CRC_POLY);
        } else {
            crc = (uint16_t)(crc << 1);
        }
    }
    return crc;
}
