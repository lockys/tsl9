/* Readable C for original v4.1.60 0x12BC8..0x12C1E (image base 0x8000): register an entry into the 32-slot table at
 * RAM 0x2000C038 (12-byte records). It scans for the first record with handle 0 (free), stores the handle, count and
 * flag, and copies `count` payload bytes. Full table -> no-op. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
} re_env_t;

typedef struct {
    uint16_t handle;    /* +0  0 = free slot */
    uint8_t  count;     /* +2  */
    uint8_t  data[8];   /* +3  */
    uint8_t  flag;      /* +11 */
} re_rec_t;             /* 12 bytes */

enum { TABLE_SIZE = 32 };

void register_entry(const re_env_t *e, re_rec_t *table, uint16_t handle, const void *src, uint8_t count, uint8_t flag) {
    for (int i = 0; i < TABLE_SIZE; i++) {
        if (table[i].handle != 0) continue;         /* occupied */
        table[i].handle = handle;
        table[i].count = count;
        e->copy(table[i].data, src, count);
        table[i].flag = flag;
        return;
    }
    /* table full: nothing registered */
}
