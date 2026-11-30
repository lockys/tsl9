/* Readable C for original v4.1.60 0x1083C..0x1086E (image base 0x8000): call a function and, if it reports still-busy,
 * notify and schedule a retry; return the callee's result. Offline structural description only.
 *   r = cb(arg);
 *   if (r != 0) {                         // callee still busy
 *       0x820C(0);                        // notify
 *       0x9124(&0x107C0, 0, 2000, 0);     // schedule the state-reset handler after 2000 ticks
 *   }
 *   return r;
 * The scheduled address 0x107C0 is PC-relative (auipc 0x1085A - 154). */
#include <stdint.h>

typedef struct {
    void (*notify_820c)(uint32_t a0);              /* 0x820C */
    void (*schedule_9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3); /* 0x9124 */
    void *handler_107c0;                           /* &0x107C0 */
} cr_env_t;

uint32_t call_reschedule_1083c(const cr_env_t *e, uint32_t (*cb)(uint32_t), uint32_t arg) {
    uint32_t r = cb(arg);
    if (r != 0) {
        e->notify_820c(0);
        e->schedule_9124(e->handler_107c0, 0, 2000, 0);
    }
    return r;
}
