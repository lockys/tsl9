/* Readable C for original v4.1.60 0x10870..0x108D6 (image base 0x8000): map a frame's type bits to an action code,
 * optionally arm a 600-tick timer, and forward the code to 0x106C0. Entry 0x10870 loads ptr[3]; 0x10874 is the
 * prologue. Offline structural description only.
 *   type = ptr[3];
 *   if      (type & 16) code = 83;
 *   else if (type & 4)  code = 84;
 *   else if (type & 64) code = 85;
 *   else if (type & 1)  code = 86;
 *   else if (ptr[4] & 1) code = 87;
 *   else { code = 82; return 0x106C0(82); }          // no timer for the default type
 *   0x9124(&0x106E0, 0, 600, 0);                      // arm the follow-up timer (all coded types except 82)
 *   return 0x106C0(code);                             // forward the code (tail) */
#include <stdint.h>

typedef struct {
    void (*schedule_9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3); /* 0x9124 */
    void (*forward_106c0)(uint32_t code);  /* 0x106C0 (tail) */
    void *cb_106e0;                        /* &0x106E0 */
} ft_env_t;

void frametype_code_10870(const ft_env_t *e, const uint8_t *ptr) {
    uint8_t type = ptr[3];
    uint32_t code;
    int sched = 1;

    if (type & 16)       code = 83;
    else if (type & 4)   code = 84;
    else if (type & 64)  code = 85;
    else if (type & 1)   code = 86;
    else if (ptr[4] & 1) code = 87;
    else { code = 82; sched = 0; }

    if (sched)
        e->schedule_9124(e->cb_106e0, 0, 600, 0);
    e->forward_106c0(code);   /* tail call */
}
