/* Readable C for original v4.1.60 0x1040E..0x1043E (image base 0x8000): a three-condition guard that forwards to
 * 0x167A6 only when all checks pass. It preserves the argument across the checks:
 *   if (0x828C() != 0 && 0xD052() == 4 && 0x8202() == 0)
 *       return 0x167A6(arg);     // tail call
 *   else
 *       return;                  // any check fails -> do nothing
 * The checks short-circuit (0xD052/0x8202 only run if the earlier check passed). Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*c828c)(void);        /* 0x828C */
    uint32_t (*cd052)(void);        /* 0xD052 */
    uint32_t (*c8202)(void);        /* 0x8202 */
    void (*forward_167a6)(uint32_t arg);  /* 0x167A6 (tail) */
} gf_env_t;

void guarded_forward_1040e(const gf_env_t *e, uint32_t arg) {
    if (e->c828c() == 0)
        return;
    if (e->cd052() != 4)
        return;
    if (e->c8202() != 0)
        return;
    e->forward_167a6(arg);   /* tail call */
}
