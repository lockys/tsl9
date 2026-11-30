/* Readable C for original v4.1.60 0x1070A..0x10748 (image base 0x8000): a subsystem init/reset. It runs two sub-inits,
 * zeroes a 12-byte state block, runs another init, and arms two handlers. Offline structural description only.
 *   0x10032();                                   // sub-init
 *   0x1061C();                                   // clear flag + re-arm (reconstructed in v4160-105d0-*)
 *   provider+72(&0x2000BFB8, 0, 12);             // zero the 12-byte state block
 *   0x9AF0();                                    // sub-init
 *   0x90B0(&0x9B36);                             // arm handler 1
 *   0x90B0(&0x107C0);                            // arm handler 2 (tail)
 * Both handler addresses are PC-relative. */
#include <stdint.h>

typedef struct {
    void (*c10032)(void);                          /* 0x10032 */
    void (*c1061c)(void);                          /* 0x1061C */
    void (*fill)(void *dst, int val, uint32_t n);  /* provider +72 */
    void (*c9af0)(void);                           /* 0x9AF0 */
    void (*arm_90b0)(void *cb);                    /* 0x90B0 */
    uint8_t *state_bfb8;                           /* &0x2000BFB8 */
    void *handler1_9b36;                           /* &0x9B36 */
    void *handler2_107c0;                          /* &0x107C0 */
} si2_env_t;

void subsystem_init2_1070a(const si2_env_t *e) {
    e->c10032();
    e->c1061c();
    e->fill(e->state_bfb8, 0, 12);
    e->c9af0();
    e->arm_90b0(e->handler1_9b36);
    e->arm_90b0(e->handler2_107c0);   /* tail call */
}
