/* Readable C for original v4.1.60 0x14D2E.. (image base 0x8000): a 7-way dispatcher keyed on the result of 0x829E().
 * The argument a0 is kept and the handler is chosen by 0x829E()'s return value (0..6); a value > 6 goes to 0x1549A:
 *   0 -> tail-call 0x10B60(arg) (reached at 0x14D52).
 *   1 -> handler 0x14D5E (frame-type switch).
 *   2 -> 0x153BA.   3 -> 0x153DA.   4 -> 0x153FA.   5 -> 0x1543A.   6 -> 0x1547A.
 * Only the dispatch decode is reconstructed here; the per-case handlers are reconstructed later. Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*select)(void);                       /* 0x829E */
    void (*case0)(uint32_t arg);                    /* 0x14D52 -> 0x10B60 */
    void (*case1)(uint32_t arg);                    /* 0x14D5E */
    void (*case2)(uint32_t arg);                    /* 0x153BA */
    void (*case3)(uint32_t arg);                    /* 0x153DA */
    void (*case4)(uint32_t arg);                    /* 0x153FA */
    void (*case5)(uint32_t arg);                    /* 0x1543A */
    void (*case6)(uint32_t arg);                    /* 0x1547A */
    void (*out_of_range)(uint32_t arg);             /* 0x1549A */
} d829_env_t;

void dispatch_829e(const d829_env_t *e, uint32_t arg) {
    uint32_t sel = e->select();
    switch (sel) {
    case 0: e->case0(arg); return;
    case 1: e->case1(arg); return;
    case 2: e->case2(arg); return;
    case 3: e->case3(arg); return;
    case 4: e->case4(arg); return;
    case 5: e->case5(arg); return;
    case 6: e->case6(arg); return;
    default: e->out_of_range(arg); return;
    }
}
