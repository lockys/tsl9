/* Readable C for original v4.1.60 functions 0x8E18 and 0x8E6A (image base 0x8000).
 * Offline structural description only.
 *
 *   0x8E18(): re-register each active advertising set. If the advertising key gp[150] != 0xFFFE,
 *             call provider+380(gp[150]); if the scan-response key gp[154] != 0xFFFE, call
 *             provider+380(gp[154]) (tail).
 *
 *   0x8E6A(v145, v146): gp[145] = v145; gp[146] = v146; tail provider+88(gp[144], 1, 2).
 */
#include <stdint.h>

#define FREE 0xFFFEu

extern uint16_t g_adv_key;    /* gp[150] */
extern uint16_t g_scan_key;   /* gp[154] */
extern uint8_t  g_cfg144;     /* gp[144] */
extern uint8_t  g_cfg145;     /* gp[145] */
extern uint8_t  g_cfg146;     /* gp[146] */

typedef struct {
    void (*restart_380)(uint32_t key);                     /* provider +380 */
    void (*post_88)(uint32_t handle, uint32_t ev, uint32_t arg);  /* provider +88 */
} adv_restart_env_t;

void adv_restart_8e18(const adv_restart_env_t *e) {
    if (g_adv_key != FREE) {
        e->restart_380(g_adv_key);
    }
    if (g_scan_key != FREE) {
        e->restart_380(g_scan_key);
    }
}

void cfg_set_post_8e6a(const adv_restart_env_t *e, uint32_t v145, uint32_t v146) {
    g_cfg145 = (uint8_t)v145;
    g_cfg146 = (uint8_t)v146;
    e->post_88(g_cfg144, 1, 2);
}
