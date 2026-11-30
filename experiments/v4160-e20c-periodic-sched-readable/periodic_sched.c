/* Readable C for original v4.1.60 function at 0xE20C..0xE21E (image base 0x8000).
 * A scheduler thunk that arms the 1-second periodic maintenance task 0xE0BA (the dispatcher that
 * polls all the connection/characteristic state-change handlers each pass). Offline structural
 * description only.
 *
 *   0xE20C(): tail scheduler_add_9124(&periodic_maint_e0ba, 0, 1000, 0);
 */
#include <stdint.h>

extern void periodic_maint_e0ba(void);   /* 0xE0BA */

typedef struct {
    void (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
} sched_env_t;

void periodic_sched_e20c(const sched_env_t *e) {
    e->scheduler_add_9124(&periodic_maint_e0ba, 0, 1000, 0);   /* tail */
}
