/* Readable C for original v4.1.60 functions 0xCCC2 / 0xCCF6 / 0xCD44 / 0xCD4E / 0xCD58
 * (image base 0x8000). Connection notification-state helpers around 0x2000BF24..0x2000BF2C.
 * Offline structural description only. conn = *(uint8_t**)(gp+84).
 *
 *   0xCCC2(): if ([0x2000BF26] != 0) { stream_stop_cc8c(0, 0); tail field_adapter_f688(0, 0); }
 *             else if ([0x2000BF25] != 0) [0x2000BF25] = 0;
 *   0xCCF6(): if (status_8202() == 0) tail 0xCCC2();
 *             else if ((conn[7] & 0x30) == 0x10 && (uint8)(gp[357]-1) <= 3) [0x2000BF25] ^= 1;
 *   0xCD44(): return (uint8)[0x2000BF26];
 *   0xCD4E(): return (uint8)[0x2000BF27];
 *   0xCD58(a0, a1): [0x2000BF2B] = a0; [0x2000BF2C] = a1;
 */
#include <stdint.h>

extern uint8_t  g_bf25, g_bf26, g_bf27, g_bf2b, g_bf2c;
extern uint8_t *g_conn;    /* *(uint8_t**)(gp+84) */
extern uint8_t  g_cfg357;  /* gp[357] */

typedef struct {
    void (*stream_stop_cc8c)(uint32_t a0, uint32_t a1);   /* 0xCC8C */
    void (*field_adapter_f688)(uint32_t a0, uint32_t a1); /* 0xF688 */
    uint32_t (*status_8202)(void);                        /* 0x8202 */
    void (*dispatch_ccc2)(void);                          /* 0xCCC2 */
} nst_env_t;

void notify_cond_ccc2(const nst_env_t *e) {
    if (g_bf26 != 0u) {
        e->stream_stop_cc8c(0, 0);
        e->field_adapter_f688(0, 0);   /* tail */
    } else if (g_bf25 != 0u) {
        g_bf25 = 0;
    }
}

void idle_toggle_ccf6(const nst_env_t *e) {
    if (e->status_8202() == 0u) {
        e->dispatch_ccc2();            /* tail */
        return;
    }
    if ((g_conn[7] & 0x30u) == 0x10u && (uint8_t)(g_cfg357 - 1u) <= 3u) {
        g_bf25 ^= 1u;
    }
}

uint32_t get_bf26_cd44(void) { return g_bf26; }
uint32_t get_bf27_cd4e(void) { return g_bf27; }

void set_pair_cd58(uint32_t a0, uint32_t a1) {
    g_bf2b = (uint8_t)a0;
    g_bf2c = (uint8_t)a1;
}
