/* Readable C for original v4.1.60 functions 0x9EF0 and 0x9F12 (image base 0x8000).
 * Config mutators over the 8-byte flash config at 0x8077B00 (word0, word1), each followed by a
 * device-id re-validation (0x937E). Offline structural description only.
 *
 *   0x9EF0(sig): program the stored device-id checksum.
 *     read (word0, word1); set the high halfword of word0 (the checksum, byte offsets 2..3) = sig;
 *     write the block back (0x9E5C); re-validate (0x937E).
 *
 *   0x9F12(): normalize/repair the config.
 *     gp[169] = 0; read (word0, word1);
 *     if !(byte@offset1(word0) == 16 && byte@offset0(word1) == 0):
 *         set byte@offset1(word0) = 16, byte@offset0(word1) = 0, write back (0x9E5C);
 *     always re-validate (0x937E).
 */
#include <stdint.h>

extern void config_read_9e84(uint32_t *word0, uint32_t *word1);   /* 0x9E84 */
extern void config_write_9e5c(const void *src);                   /* 0x9E5C */
extern void devid_validate_937e(void);                            /* 0x937E */
extern uint8_t g_flag169;                                         /* gp[169] */

static void store_pair(uint8_t buf[8], uint32_t w0, uint32_t w1) {
    for (int k = 0; k < 4; k++) buf[k]     = (uint8_t)(w0 >> (8 * k));
    for (int k = 0; k < 4; k++) buf[4 + k] = (uint8_t)(w1 >> (8 * k));
}

void config_set_checksum_9ef0(uint32_t sig) {
    uint32_t w0, w1;
    config_read_9e84(&w0, &w1);
    uint8_t buf[8];
    store_pair(buf, w0, w1);
    buf[2] = (uint8_t)(sig);          /* halfword at offset 2 = sig (checksum = high half of word0) */
    buf[3] = (uint8_t)(sig >> 8);
    config_write_9e5c(buf);
    devid_validate_937e();
}

void config_normalize_9f12(void) {
    g_flag169 = 0;
    uint32_t w0, w1;
    config_read_9e84(&w0, &w1);
    uint8_t byte9 = (uint8_t)(w0 >> 8);    /* offset 1 of word0 */
    uint8_t wlow  = (uint8_t)(w1);         /* offset 0 of word1 */
    if (!(byte9 == 16u && wlow == 0u)) {
        uint8_t buf[8];
        store_pair(buf, w0, w1);
        buf[1] = 16u;                      /* byte@offset1(word0) = 16 */
        buf[4] = 0u;                       /* byte@offset0(word1) = 0  */
        config_write_9e5c(buf);
    }
    devid_validate_937e();
}
