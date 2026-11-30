/* Readable C for original v4.1.60 0x16F00..0x16FB4 (image base 0x8000): a retry/commit handler keyed on bits of
 * `flags`, checked in order 2, 4, 1 (mutually exclusive):
 *   bit 2: bump retry counter gp[361]; when it exceeds 2, reset it and, if check(1)==0, commit(1); return flags ^ 2.
 *   bit 4: bump retry counter gp[362]; when it exceeds 2, reset it and, if check(2)==0, commit(2); return flags ^ 4.
 *   bit 1: if check(1) or check(2) is nonzero, send prov88(which, 1, 48); otherwise run 0x9AF0() and effect(0); return
 *          flags ^ 1.
 *   none of these bits: return 0.
 * check = 0x16E88, commit = 0x16DD4, effect = 0x12B24, prov88 = provider +88. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*check_16e88)(uint32_t which);     /* 0x16E88 */
    void (*commit_16dd4)(uint32_t which);        /* 0x16DD4 */
    void (*q_9af0)(void);                        /* 0x9AF0 */
    void (*effect_12b24)(uint32_t a0);           /* 0x12B24 */
    void (*prov88)(uint32_t a0, uint32_t a1, uint32_t a2);  /* provider +88 */
} rc_env_t;

/* c1 = &gp[361], c2 = &gp[362] */
uint32_t retry_commit_16f00(const rc_env_t *e, uint32_t which, uint32_t flags, uint8_t *c1, uint8_t *c2) {
    if (flags & 2) {
        uint8_t c = (uint8_t)(*c1 + 1);
        if (c > 2) {
            *c1 = 0;
            if (e->check_16e88(1) == 0)
                e->commit_16dd4(1);
        } else {
            *c1 = c;
        }
        return flags ^ 2u;
    }
    if (flags & 4) {
        uint8_t c = (uint8_t)(*c2 + 1);
        if (c > 2) {
            *c2 = 0;
            if (e->check_16e88(2) == 0)
                e->commit_16dd4(2);
        } else {
            *c2 = c;
        }
        return flags ^ 4u;
    }
    if (flags & 1) {
        if (e->check_16e88(1) != 0 || e->check_16e88(2) != 0) {
            e->prov88(which, 1, 48);
        } else {
            e->q_9af0();
            e->effect_12b24(0);
        }
        return flags ^ 1u;
    }
    return 0;
}
