/* Readable C for original v4.1.60 0x8248..0x82D2 (base 0x8000). GP-relative RAM is abstracted as arguments. */
#include <stdint.h>

/* 8248 + 8256..: edge-triggered gate. pos in [lo,hi] and *flag==0 -> set *flag=1, call probe 0xD052;
 * probe==4 -> tail-call 0x167A6(arg). pos outside range and *flag!=0 -> clear *flag. */
typedef uint32_t (*probe_fn)(void);
typedef void (*tail_fn)(uint32_t);
void gate_8248(uint32_t pos, uint32_t lo, uint32_t hi, uint8_t *flag, uint32_t arg,
               probe_fn probe_d052, tail_fn tail_167a6) {
    if (pos < lo || hi < pos) { if (*flag) *flag = 0; return; }
    if (*flag) return;
    *flag = 1;
    if (probe_d052() == 4) tail_167a6(arg);
}

/* 828C: byte at (0x8000+0x828C+0x20004000-728) >= 4 */
uint32_t leaf_828c(uint8_t b) { return (uint32_t)!(b < 4); }

/* 829E: return byte */
uint32_t leaf_829e(uint8_t b) { return b; }

/* 82A8: provider = *(0x4004C) (tail call, a2=12). rec = table + idx*12 (table at 0x20004000+0x82B6-254).
 * dir==0: provider(rec, buf, 12) else provider(buf, rec, 12). */
typedef struct { uint32_t a0, a1, a2; } call3;
call3 leaf_82a8(uint32_t dir, uint32_t idx, uint32_t buf, uint32_t table) {
    uint32_t rec = table + idx * 12u;
    call3 c = { dir ? buf : rec, dir ? rec : buf, 12u };
    return c;
}
