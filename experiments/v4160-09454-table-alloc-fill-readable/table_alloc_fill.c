/* Readable C for original v4.1.60 0x09454..0x094BC (image base 0x8000): allocate an (n+1)-entry parameter table, fill
 * the first n entries with a default 6-byte record, terminate it, and register it. For n <= 19 it allocates n+1 entries
 * via 0x9410, caches the pointer at 0x2000BECC, fills entries 0..n-1 with {3000, 40, 80} (three 16-bit fields each),
 * writes a 0 terminator into entry n's first field, and tail-calls 0x93AA to register the table. (n > 19 takes a
 * different path, not covered here.) Offline structural description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct { uint16_t a, b, c; } param_entry_t;   /* 6-byte record */

typedef struct {
    param_entry_t *(*alloc_9410)(uint32_t count);  /* 0x9410 */
    void (*register_93aa)(param_entry_t *table);    /* 0x93AA (tail) */
    param_entry_t **slot;                           /* &[0x2000BECC] */
} ta_env_t;

void table_alloc_fill_09454(const ta_env_t *e, uint8_t n) {
    if (n > 19)
        return;   /* n > 19 path omitted (structural) */

    param_entry_t *t = e->alloc_9410((uint8_t)(n + 1));
    *e->slot = t;
    if (t == 0)
        return;

    for (uint8_t i = 0; i < n; i++) {
        t[i].a = 3000;
        t[i].b = 40;
        t[i].c = 80;
    }
    t[n].a = 0;   /* terminator */

    e->register_93aa(t);   /* tail call */
}
