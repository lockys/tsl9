/* Readable C for original v4.1.60 0x197BE..0x197EE (image base 0x8000): a fixed lifecycle-wrapper sequence.
 * Given a handle (a0) and a parameter (a2) — the incoming a1 is only forwarded to the first sub-call — it runs a
 * fixed five-step sequence of sub-calls and always returns 0:
 *   0x18E98(handle, a1); 0x18EC4(handle); 0x18EF2(handle, param); 0x18EB6(); 0x19764(1).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*step1_18e98)(uint32_t handle, uint32_t a1);   /* 0x18E98 */
    void (*step2_18ec4)(uint32_t handle);                /* 0x18EC4 */
    void (*step3_18ef2)(uint32_t handle, uint32_t param);/* 0x18EF2 */
    void (*step4_18eb6)(void);                           /* 0x18EB6 */
    void (*step5_19764)(uint32_t one);                   /* 0x19764 */
} lw_env_t;

uint32_t lifecycle_wrapper_197be(const lw_env_t *e, uint32_t handle, uint32_t a1, uint32_t param) {
    e->step1_18e98(handle, a1);
    e->step2_18ec4(handle);
    e->step3_18ef2(handle, param);
    e->step4_18eb6();
    e->step5_19764(1);
    return 0;
}
