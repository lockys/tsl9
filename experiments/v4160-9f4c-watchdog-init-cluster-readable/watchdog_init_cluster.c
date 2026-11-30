/* Readable C for original v4.1.60 functions 0x9F4C / 0x9F74 / 0x9F7A (image base 0x8000).
 * Offline structural description only.
 *
 *   0x9F4C(): independent-watchdog (IWDG-style) init at 0x40003000:
 *     KR  = 0x5555;   // key: enable access to PR/RLR
 *     PR  = 3;        // prescaler
 *     RLR = 1500;     // reload value
 *     KR  = 0xAAAA;   // key: reload counter
 *     KR  = 0xCCCC;   // key: start the watchdog
 *     (The main super-loop 0x8180 then refreshes it by writing 0xAAAA to KR each pass.)
 *
 *   0x9F74(): gp[175] = 0;
 *
 *   0x9F7A(): set the connection-mode flag gp[172]:
 *     conn = *(void**)(gp+84);
 *     if ((conn[8] & 16) == 0) { gp[172] = 0; return; }
 *     s = status_8202();
 *     gp[172] = (s != 0) ? ((gp[354] ^ 1) & 1) : 0;
 */
#include <stdint.h>

typedef struct {
    volatile uint32_t KR;    /* +0 key register */
    volatile uint32_t PR;    /* +4 prescaler    */
    volatile uint32_t RLR;   /* +8 reload       */
} iwdg_t;

#define IWDG ((iwdg_t *)0x40003000u)

extern uint8_t  g_flag175;   /* gp[175] */
extern uint8_t  g_flag172;   /* gp[172] */
extern uint8_t  g_val354;    /* gp[354] */
extern uint8_t *g_conn;      /* *(uint8_t**)(gp+84) */

typedef struct { uint32_t (*status_8202)(void); } mode_env_t;

void watchdog_init_9f4c(void) {
    IWDG->KR  = 0x5555u;
    IWDG->PR  = 3u;
    IWDG->RLR = 1500u;
    IWDG->KR  = 0xAAAAu;
    IWDG->KR  = 0xCCCCu;
}

void clear_flag175_9f74(void) {
    g_flag175 = 0;
}

void set_conn_mode_flag_9f7a(const mode_env_t *e) {
    if ((g_conn[8] & 16u) == 0u) {
        g_flag172 = 0;
        return;
    }
    uint32_t s = e->status_8202();
    g_flag172 = (s != 0u) ? (uint8_t)((g_val354 ^ 1u) & 1u) : 0u;
}
