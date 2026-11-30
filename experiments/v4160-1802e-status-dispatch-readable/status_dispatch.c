/* Readable C for original v4.1.60 0x1802E..0x18058 (image base 0x8000): the status dispatcher that many wrappers
 * (0x180F0, 0x18110, 0x181D0, 0x1805A, ...) forward into. Given (status, code, overwrite):
 *   [0x2000C928].byte = code;          // record the latest code
 *   [0x2000C927].byte = 0;             // clear a pending-flag byte
 *   if (overwrite == 0) status |= [0x2000C92C];   // merge with the existing status bits
 *   [0x2000C92C].word = status;        // publish the status bitfield
 *   tail-call 0x17F80();               // notify
 * So callers either accumulate status bits (overwrite==0) or replace them wholesale (overwrite!=0).
 * The global addresses are PC-relative (auipc base = pc + 0x1FFF5000). Offline structural description only. */
#include <stdint.h>

#define G_CODE ((volatile uint8_t  *)0x2000C928u)
#define G_FLG0 ((volatile uint8_t  *)0x2000C927u)
#define G_STAT ((volatile uint32_t *)0x2000C92Cu)

typedef struct {
    void (*c17f80)(void);   /* 0x17F80 (tail notify) */
} sd_env_t;

void status_dispatch_1802e(const sd_env_t *e, uint32_t status, uint8_t code, uint32_t overwrite) {
    *G_CODE = code;
    *G_FLG0 = 0;
    if (overwrite == 0)
        status |= *G_STAT;
    *G_STAT = status;
    e->c17f80();
}
