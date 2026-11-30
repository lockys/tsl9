/* Readable C for original v4.1.60 function at 0xE1A6..0xE20A (image base 0x8000).
 * A connection-activity timeout monitor. When gated in, it requires the link to be connected
 * (0xD052 == 4) and active (0x8202 != 0); otherwise it tail-calls the alert pattern 0x9508. When
 * connected, it reads a time value (0x81B0) and, if more than 1999 units have elapsed since the last
 * check (gp[272]), issues a command (0xD05C) and arms the conn-mode timer (0x9FC8); either way it
 * records the new time. Offline structural description only.
 *
 *   0xE1A6():
 *     if ((uint8)(gp[357] - 1) > 3) return;
 *     if (sub_d052() != 4)   tail pattern_9508();
 *     if (status_8202() == 0) tail pattern_9508();
 *     now = time_81b0();
 *     if ((uint32)(now - gp[272]) > 1999) { cmd_d05c(3, 15, 1); arm_9fc8(); }
 *     gp[272] = now;
 */
#include <stdint.h>

extern uint8_t  g_cfg357;   /* gp[357] */
extern uint32_t g_last272;  /* gp[272] */

typedef struct {
    uint32_t (*sub_d052)(void);     /* 0xD052 */
    uint32_t (*status_8202)(void);  /* 0x8202 */
    uint32_t (*time_81b0)(void);    /* 0x81B0 */
    void (*cmd_d05c)(uint32_t a, uint32_t b, uint32_t c);  /* 0xD05C */
    void (*arm_9fc8)(void);         /* 0x9FC8 */
    void (*pattern_9508)(void);     /* 0x9508 */
} timeout_env_t;

void activity_timeout_e1a6(const timeout_env_t *e) {
    if ((uint8_t)(g_cfg357 - 1u) > 3u) {
        return;
    }
    if (e->sub_d052() != 4u) {
        e->pattern_9508();    /* tail */
        return;
    }
    if (e->status_8202() == 0u) {
        e->pattern_9508();    /* tail */
        return;
    }
    uint32_t now = e->time_81b0();
    if ((uint32_t)(now - g_last272) > 1999u) {
        e->cmd_d05c(3, 15, 1);
        e->arm_9fc8();
    }
    g_last272 = now;
}
