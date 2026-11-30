/* Readable C for original v4.1.60 function at 0xE0BA..0xE1A2 (image base 0x8000).
 * The periodic (1 Hz) maintenance dispatcher scheduled by 0xE20C. It runs eight unconditional
 * maintenance handlers, then fourteen "check -> follow-up" pairs where each checker reports whether
 * a state changed and, if so, a follow-up handler is invoked. It finishes by tail-calling the
 * deferred-work entry 0x13D48. Offline structural description only.
 */
#include <stdint.h>

typedef struct {
    /* unconditional handlers */
    void (*h_bd00)(uint32_t);
    void (*h_fa3c)(void);
    void (*h_fd6a)(uint32_t);
    void (*h_fa4a)(void);
    void (*h_fafe)(void);
    void (*h_f838)(void);
    void (*h_b5c6)(void);
    void (*h_b242)(void);
    /* check -> follow-up pairs */
    uint32_t (*c_8440)(void);   void (*f_17344)(uint32_t, uint32_t);
    uint32_t (*c_a968)(void);   void (*f_a6aa)(void);
    uint32_t (*c_d314)(void);   void (*f_d2ee)(uint32_t);
    uint32_t (*c_181c4)(void);  void (*f_1811a)(uint32_t, uint32_t, uint32_t);
    uint32_t (*c_c35a)(void);   void (*f_bd6e)(uint32_t);
    uint32_t (*c_cd44)(void);   void (*f_cc8c)(uint32_t, uint32_t);
    uint32_t (*c_f7d2)(void);   void (*f_f796)(uint32_t, uint32_t);
    uint32_t (*c_f6b0)(void);   void (*f_f688)(uint32_t, uint32_t);
    uint32_t (*c_f714)(void);   void (*f_f6ec)(uint32_t, uint32_t);
    uint32_t (*c_f78c)(void);   void (*f_f750)(uint32_t, uint32_t);
    uint32_t (*c_f6e2)(void);   void (*f_f6ba)(uint32_t, uint32_t);
    uint32_t (*c_f746)(void);   void (*f_f71e)(uint32_t, uint32_t);
    uint32_t (*c_cc82)(void);   void (*f_cc78)(uint32_t);
    uint32_t (*c_f67e)(void);   void (*f_f672)(uint32_t);
    void (*tail_13d48)(uint32_t);
} maint_env_t;

void periodic_maint_e0ba(const maint_env_t *e) {
    e->h_bd00(0);
    e->h_fa3c();
    e->h_fd6a(0);
    e->h_fa4a();
    e->h_fafe();
    e->h_f838();
    e->h_b5c6();
    e->h_b242();

    if (e->c_8440())  e->f_17344(0, 0);
    if (e->c_a968())  e->f_a6aa();
    if (e->c_d314())  e->f_d2ee(0);
    if (e->c_181c4()) e->f_1811a(0, 3, 1);
    if (e->c_c35a())  e->f_bd6e(0);
    if (e->c_cd44())  e->f_cc8c(0, 0);
    if (e->c_f7d2())  e->f_f796(0, 0);
    if (e->c_f6b0())  e->f_f688(0, 0);
    if (e->c_f714())  e->f_f6ec(0, 0);
    if (e->c_f78c())  e->f_f750(0, 0);
    if (e->c_f6e2())  e->f_f6ba(0, 0);
    if (e->c_f746())  e->f_f71e(0, 0);
    if (e->c_cc82())  e->f_cc78(0);
    if (e->c_f67e())  e->f_f672(0);

    e->tail_13d48(0);   /* tail */
}
