/* Readable C for original v4.1.60 0x176A0..0x176F6 (image base 0x8000): a periodic retry handler. It calls 0x1753A
 * with fixed arguments (0xB562, 21, 15, &hw (hw=0x62B5), 2, callback 0x17666) to register/attempt an action. If that
 * returns nonzero it stops. Otherwise it bumps the retry counter gp[377]; while the counter is <= 4 it reschedules
 * itself (0x176A0) after 500 ticks via 0x9124. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*attempt_1753a)(uint32_t a0, uint32_t a1, uint32_t a2, const void *hwp, uint32_t a4, void *cb);  /* 0x1753A */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3);  /* 0x9124 */
    void (*self)(void);   /* 0x176A0 */
    void *cb_17666;       /* 0x17666 */
} rr_env_t;

/* counter = &gp[377] */
void retry_register_176a0(const rr_env_t *e, uint8_t *counter) {
    uint16_t hw = 0x62B5;
    if (e->attempt_1753a(0xB562, 21, 15, &hw, 2, e->cb_17666) != 0)
        return;
    *counter = (uint8_t)(*counter + 1);
    if (*counter > 4)
        return;
    e->schedule(e->self, 0, 500, 0);
}
