/* Readable C for original v4.1.60 0x12AA0..0x12AB8 and 0x12ABE..0x12ACC (image base 0x8000): two conditional
 * forwarders. Offline structural description only.
 *   0x12AA0(arg): 0x1070A();                                        // subsystem init
 *                 if (arg == 0) tail 0x129C4(0); else tail 0x16DAC(arg);
 *   0x12ABE(a0, a1, a2): if (a0 == 0) tail 0x128FE(a1, a2); else tail 0x16CC4(a0, a1, a2, 0); */
#include <stdint.h>

typedef struct {
    void (*init_1070a)(void);                        /* 0x1070A */
    void (*c129c4)(uint32_t a0);                     /* 0x129C4 */
    void (*c16dac)(uint32_t a0);                     /* 0x16DAC */
    void (*c128fe)(uint32_t a0, uint32_t a1);        /* 0x128FE */
    void (*c16cc4)(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3); /* 0x16CC4 */
} fw_env_t;

/* 0x12AA0 */
void init_then_forward_12aa0(const fw_env_t *e, uint32_t arg) {
    e->init_1070a();
    if (arg == 0)
        e->c129c4(0);        /* tail */
    else
        e->c16dac(arg);      /* tail */
}

/* 0x12ABE */
void forward_12abe(const fw_env_t *e, uint32_t a0, uint32_t a1, uint32_t a2) {
    if (a0 == 0)
        e->c128fe(a1, a2);          /* tail */
    else
        e->c16cc4(a0, a1, a2, 0);   /* tail */
}
