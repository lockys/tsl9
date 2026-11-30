/* Readable C for original v4.1.60 0x1299E and 0x129C4 (image base 0x8000): a preset loader and a clear-all helper for
 * the 14-entry dispatch built on 0x18BA2 / 0x128FE. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*load_19bf0)(void *dst, const void *src, uint32_t n);     /* 0x19BF0: copy/unpack */
    void (*entry_builder)(const void *buf, uint32_t len);          /* 0x128FE */
    void (*process_18ba2)(const void *entry);                      /* 0x18BA2 */
} pc_env_t;

#define ROM_PRESET 0x19CA8u     /* 96-byte preset table */

typedef struct {
    uint16_t v[4];      /* all zero in clear-all */
    uint8_t  z0, z1, index, one;
    uint8_t  z2[4];
    uint32_t one32;
} pc_entry_t;           /* 20 bytes */

enum { ENTRY_COUNT = 14, PRESET_LEN = 96 };

/* 0x1299E: load the 96-byte ROM preset into a stack buffer, then run it through the 14-entry builder. */
void preset_load_process(const pc_env_t *e) {
    uint8_t buf[96];
    e->load_19bf0(buf, (const void *)ROM_PRESET, PRESET_LEN);
    e->entry_builder(buf, PRESET_LEN);
}

/* 0x129C4: dispatch 14 all-zero entries (clear every channel). */
void clear_14(const pc_env_t *e) {
    for (uint8_t i = 0; i < ENTRY_COUNT; i++) {
        pc_entry_t ent = {{0, 0, 0, 0}, 0, 0, i, 1, {0, 0, 0, 0}, 1};
        e->process_18ba2(&ent);
    }
}
