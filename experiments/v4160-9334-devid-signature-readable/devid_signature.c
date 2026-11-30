/* Readable C for original v4.1.60 function at 0x9334..0x937C (image base 0x8000).
 * Computes a 16-bit signature over the device id: it assembles the 14-byte factory device id
 * (0x92BA) and folds its first 12 bytes through three CRC-16/CCITT (0x9290) steps per byte, mixing
 * in a running byte-sum. Offline structural description only.
 *
 *   crc = 0x5AA5; sum = 0;
 *   for (i = 0; i < 12; i++) {
 *       b = id[i];
 *       sum = (sum + b) & 0xFF;
 *       crc = crc16(crc, b);
 *       crc = crc16(crc, sum);
 *       crc = crc16(crc, crc & 0xFF);
 *   }
 *   return crc;
 */
#include <stdint.h>

#define SIG_INIT 0x5AA5u

extern uint16_t crc16_ccitt_update_9290(uint16_t crc, uint8_t byte);  /* 0x9290 */
extern void     device_id_build_92ba(uint8_t *dst);                  /* 0x92BA */

uint16_t devid_signature_9334(void) {
    uint8_t id[14];
    device_id_build_92ba(id);

    uint16_t crc = SIG_INIT;
    uint8_t  sum = 0;
    for (uint32_t i = 0; i < 12u; i++) {
        uint8_t b = id[i];
        sum = (uint8_t)(sum + b);
        crc = crc16_ccitt_update_9290(crc, b);
        crc = crc16_ccitt_update_9290(crc, sum);
        crc = crc16_ccitt_update_9290(crc, (uint8_t)(crc & 0xFF));
    }
    return crc;
}
