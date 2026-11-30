/* Readable C for original v4.1.60 0x12A6E and 0x12AA0 (image base 0x8000): two reset/mode helpers for the 14-entry
 * output system. Both first run the reset 0x1070A, then branch on their argument. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*reset_1070a)(void);           /* 0x1070A */
    void (*process_18ba2)(const void *); /* 0x18BA2 */
    void (*alt_16c72)(void);             /* 0x16C72 */
    void (*clear_14)(void);              /* 0x129C4 */
    void (*alt_16dac)(void);             /* 0x16DAC */
} mr_env_t;

typedef struct {
    uint8_t  b[12];     /* +0..11 = 0 */
    uint8_t  one;       /* +12 = 1 */
    uint8_t  z[3];      /* +13..15 = 0 */
    uint32_t one32;     /* +16 = 1 */
} mr_entry_t;           /* 20 bytes */

/* 0x12A6E: when `flag` is zero, dispatch a single "enable" entry; otherwise take the alternate path. */
void mode_set(const mr_env_t *e, uint32_t flag) {
    e->reset_1070a();
    if (flag) {
        e->alt_16c72();
        return;
    }
    {
        mr_entry_t ent = {{0}, 1, {0, 0, 0}, 1};
        e->process_18ba2(&ent);
    }
}

/* 0x12AA0: when `flag` is zero, clear all 14 entries; otherwise take the alternate path. */
void mode_clear(const mr_env_t *e, uint32_t flag) {
    e->reset_1070a();
    if (flag) e->alt_16dac();       /* tail call */
    else      e->clear_14();        /* tail call */
}
