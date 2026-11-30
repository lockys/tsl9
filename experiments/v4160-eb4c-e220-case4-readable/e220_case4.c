/* Readable C for original v4.1.60 0xE220 case 4 handler at 0xEB4C..0xEBA8 (image base 0x8000).
 * This is the case-4 body of the main dispatcher 0xE220 (reached via the jump table for index 4).
 * It runs a common pre-step (0x155D0(255)) and then branches on the dispatcher's sub-code `s0`
 * (the original a0): sub-code 55 schedules a 200-unit timer, 56 and 68 emit event codes 64/74 after
 * their handlers, and any other sub-code falls through to the shared tail 0xE736. Offline structural
 * description only.
 *
 *   case4(s0):
 *     pre_155d0(255);
 *     switch (s0) {
 *       case 55: tail scheduler_add_9124(&cb_fe08, 0, 200, 0);
 *       case 56: cleanup_c364(); tail dispatch_167a6(64);
 *       case 68: notify_ccc2();  tail dispatch_167a6(74);
 *       default: tail shared_e736();
 *     }
 */
#include <stdint.h>

extern void cb_fe08(void);    /* 0xFE08 scheduler callback */

typedef struct {
    void (*pre_155d0)(uint32_t a);
    void (*scheduler_add_9124)(void (*cb)(void), uint32_t f, uint32_t delay, uint32_t ctx);
    void (*cleanup_c364)(void);
    void (*notify_ccc2)(void);
    void (*dispatch_167a6)(uint32_t code);
    void (*shared_e736)(void);
} case4_env_t;

void e220_case4_eb4c(const case4_env_t *e, uint32_t s0) {
    e->pre_155d0(255);
    switch (s0) {
        case 55: e->scheduler_add_9124(&cb_fe08, 0, 200, 0); break;
        case 56: e->cleanup_c364(); e->dispatch_167a6(64); break;
        case 68: e->notify_ccc2();  e->dispatch_167a6(74); break;
        default: e->shared_e736(); break;
    }
}
