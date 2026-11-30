/* Readable C for original v4.1.60 0x12F18 / 0x12EE6 / 0x12F48 (image base 0x8000): a descriptor-init that hands off to
 * a flash/commit writer. Offline structural description only.
 *   0x12F18(): provider+72(0x2000C30C, 0, 256); [0x2000C30C+255] = 0x5A;  tail 0x12EE6();
 *   0x12EE6(): provider+76(buf, 0x2000C30C, 256); 0x9C0A(0x8077800, buf);   // copy preset block, commit to 0x8077800
 *   0x12F48(): provider+76(buf, 0x2000C594, 256); 0x9C0A(0x8077700, buf);   // copy preset block, commit to 0x8077700
 * The 0x8077xxx targets are in the flash/XIP region; 0x9C0A commits a 256-byte block there. */
#include <stdint.h>

#define DESC_30C ((volatile uint8_t *)0x2000C30Cu)

typedef struct {
    void (*fill)(void *dst, int val, uint32_t n);          /* provider +72 */
    void *(*copy)(void *dst, const void *src, uint32_t n); /* provider +76 */
    void (*commit_9c0a)(uint32_t dest, const void *buf);   /* 0x9C0A */
    void (*flash_12ee6)(void);                             /* 0x12EE6 (tail) */
} df_env_t;

/* 0x12F18 */
void desc_init_12f18(const df_env_t *e) {
    e->fill((void *)DESC_30C, 0, 256);
    DESC_30C[255] = 0x5A;
    e->flash_12ee6();   /* tail call */
}

/* 0x12EE6 */
void flash_commit_12ee6(const df_env_t *e) {
    uint8_t buf[256];
    e->copy(buf, (const void *)0x2000C30Cu, 256);
    e->commit_9c0a(0x8077800u, buf);
}

/* 0x12F48 */
void flash_commit_12f48(const df_env_t *e) {
    uint8_t buf[256];
    e->copy(buf, (const void *)0x2000C594u, 256);
    e->commit_9c0a(0x8077700u, buf);
}
