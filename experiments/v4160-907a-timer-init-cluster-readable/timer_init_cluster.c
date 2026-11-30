/* Readable C for original v4.1.60 init helpers 0x9008 and 0x907A (image base 0x8000).
 * Offline structural description only.
 *
 *   0x9008(): sub_9250(); sub_8180(); return 0;     // two-stage init wrapper
 *
 *   0x907A(): timer subsystem init:
 *     provider+72(0x2000BE08, 0, 180);   // zero the 15-entry timer table (15 * 12 = 180 bytes)
 *     gp[166] = provider+128(&timer_fire_901a);  // register the timer-fire handler, save its id
 */
#include <stdint.h>

#define TIMER_TABLE ((void *)0x2000BE08u)
#define TIMER_TABLE_BYTES 180u          /* 15 entries * 12 */

extern void timer_fire_901a(uint32_t unused, uint32_t pending);  /* 0x901A */
extern uint8_t g_timer_handler_id;      /* gp[166] */

typedef struct {
    uint32_t (*sub_9250)(void);
    uint32_t (*sub_8180)(void);
    void     (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72  */
    uint32_t (*register_128)(void *handler);                      /* provider +128 */
} timer_init_env_t;

uint32_t init_stage_9008(const timer_init_env_t *e) {
    e->sub_9250();
    e->sub_8180();
    return 0;
}

void timer_subsystem_init_907a(const timer_init_env_t *e) {
    e->fill_72(TIMER_TABLE, 0, TIMER_TABLE_BYTES);
    g_timer_handler_id = (uint8_t)e->register_128((void *)&timer_fire_901a);
}
