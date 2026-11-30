/* Readable C for original v4.1.60 device-config persistence cluster 0x9E84 / 0x9E5C / 0x9EA6 / 0x9EE0
 * (image base 0x8000). The config block is an 8-byte record in flash at 0x8077B00. Offline
 * structural description only.
 *
 *   0x9E84(word0, word1) : read the 8-byte config; return its first two words.
 *   0x9E5C(src)          : copy 8 bytes from src into a page buffer, write it to flash 0x8077B00
 *                          via the flash write sequence 0x9C0A.
 *   0x9EA6(val)          : ensure the config byte at offset 4 equals val; if not, set it and write
 *                          back, retrying up to 5 times with read-back verification. Returns 0 on
 *                          success, 1 if still mismatched after 5 attempts.
 *   0x9EE0()             : 0x9EA6(1); then tail-call 0x99E8(0).
 */
#include <stdint.h>

#define CONFIG_ADDR ((const void *)0x8077B00u)

typedef struct {
    void (*copy_76)(void *dst, const void *src, uint32_t len);   /* provider +76 */
    void (*flash_write_9c0a)(void *addr, const void *buf);        /* 0x9C0A */
} cfg_env_t;

void config_read_9e84(const cfg_env_t *e, uint32_t *word0, uint32_t *word1) {
    uint32_t buf[2];
    e->copy_76(buf, CONFIG_ADDR, 8);
    *word0 = buf[0];
    *word1 = buf[1];
}

void config_write_9e5c(const cfg_env_t *e, const void *src) {
    uint8_t page[256];
    e->copy_76(page, src, 8);
    e->flash_write_9c0a((void *)CONFIG_ADDR, page);
}

uint32_t config_set_byte4_9ea6(const cfg_env_t *e, uint8_t val) {
    for (int tries = 5; tries > 0; tries--) {
        uint32_t w0, w1;
        config_read_9e84(e, &w0, &w1);
        if ((uint8_t)(w1 & 0xFF) == val) {
            return 0;                          /* already matches */
        }
        uint8_t buf[8];
        for (int k = 0; k < 4; k++) buf[k]     = (uint8_t)(w0 >> (8 * k));
        for (int k = 0; k < 4; k++) buf[4 + k] = (uint8_t)(w1 >> (8 * k));
        buf[4] = val;                          /* overwrite the target byte */
        config_write_9e5c(e, buf);
    }
    return 1;                                  /* still mismatched after 5 tries */
}

extern uint32_t sub_99e8(uint32_t arg);   /* 0x99E8 */

uint32_t config_default_9ee0(const cfg_env_t *e) {
    config_set_byte4_9ea6(e, 1);
    return sub_99e8(0);        /* tail call */
}
