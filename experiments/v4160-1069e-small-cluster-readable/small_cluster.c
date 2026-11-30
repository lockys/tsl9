/* Readable C for original v4.1.60 0x1069E / 0x106C0 (+0x106E0) / 0x106E8 (image base 0x8000): three small helpers.
 * Offline structural description only.
 *   0x1069E(ptr) : return (ptr[10] == 0xED00(ptr, 7)) ? 1 : 0.         // field matches a computed/expected value
 *   0x106C0(code): if ((int8_t)struct[8] >= 0) tail-call 0xEBAC(code, 82, &0x2000BFBC); else return.  struct = *(gp+84)
 *   0x106E0()    : 0x106C0(82).                                        // convenience entry with code 82
 *   0x106E8()    : if (0x828C() == 0) [0x2000BFB4]++.                  // bump a counter when the gate is clear */
#include <stdint.h>

#define EBAC_ARG ((void *)0x2000BFBCu)
#define COUNTER  ((volatile uint8_t *)0x2000BFB4u)

typedef struct {
    uint32_t (*c_ed00)(const void *ptr, uint32_t a1);     /* 0xED00 */
    void (*c_ebac)(uint32_t code, uint32_t a1, void *a2); /* 0xEBAC (tail) */
    uint32_t (*c_828c)(void);                             /* 0x828C */
    const int8_t *st8;    /* &struct[8], struct = *(gp+84) */
} sc_env_t;

/* 0x1069E */
uint32_t field_matches_1069e(const sc_env_t *e, const uint8_t *ptr) {
    return ptr[10] == e->c_ed00(ptr, 7);
}

/* 0x106C0 */
void gated_forward_106c0(const sc_env_t *e, uint32_t code) {
    if (*e->st8 >= 0)
        e->c_ebac(code, 82, EBAC_ARG);   /* tail call */
}

/* 0x106E0 */
void gated_forward_82_106e0(const sc_env_t *e) {
    gated_forward_106c0(e, 82);
}

/* 0x106E8 */
void gate_count_106e8(const sc_env_t *e) {
    if (e->c_828c() == 0)
        (*COUNTER)++;
}
