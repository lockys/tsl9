/* Readable C for original v4.1.60 functions 0xFD3E, 0xFD5E and 0xFD64 (image base 0x8000).
 * Offline structural description only.
 *
 * 0xFD3E reads a 13-item record into a stack buffer via 0x82A8 and, if the record's byte[2]
 * flag is set, forwards the buffer to the handler 0xFBA2. 0xFD5E/0xFD64 are a setter/getter
 * pair over the byte [gp+288].
 *
 *   0x82A8(sel, count, out) : fill `out` with a record (sel=1, count=13)
 *   0xFBA2(rec)             : record handler
 *
 *   0xFD3E():
 *     uint8_t rec[28];
 *     query_82a8(1, 13, rec);
 *     if (rec[2] != 0) handle_fba2(rec);
 *
 *   0xFD5E(v): [gp+288] = v;
 *   0xFD64():  return [gp+288];
 */
#include <stdint.h>

extern uint8_t g_gp288;   /* [gp+288] = [0x20004120] */
extern uint32_t query_82a8(uint32_t sel, uint32_t count, uint8_t *out);
extern void     handle_fba2(uint8_t *rec);

void query_handle_fd3e(void) {
    uint8_t rec[28];
    query_82a8(1, 13, rec);
    if (rec[2] != 0u) {
        handle_fba2(rec);
    }
}

void set_gp288_fd5e(uint32_t v) {
    g_gp288 = (uint8_t)v;
}

uint32_t get_gp288_fd64(void) {
    return g_gp288;
}
