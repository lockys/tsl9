/* Readable C for original v4.1.60 0x1074C..0x107BE (image base 0x8000): a connection state-change handler. It runs a
 * teardown/reset sequence, records the new state, and conditionally (re)arms timers. Offline structural description only.
 *   0xD272(); 0xB0FC(); 0x820C(0); 0x10032();     // teardown / reset sub-calls
 *   [0x2000BFB4] = 0;                              // clear the rotating counter (shared with 0x106E8/0x10630)
 *   [0x2000BFB5] = (uint8_t)state;                 // store the new connection state
 *   0x12B24();
 *   if (state != 0) 0x9124(&0x9B36, 1, 500, 0);    // arm the signal handler after 500 ticks
 *   0x13D48();
 *   if (state == 6) 0x9124(&0x10630, 1, 20, 0);    // arm the rotating packet sender after 20 ticks (tail)
 * The scheduled addresses are PC-relative (0x9B36 and 0x10630 are the handlers 0x1070A set up / the packet sender). */
#include <stdint.h>

#define G_COUNTER ((volatile uint8_t *)0x2000BFB4u)
#define G_STATE   ((volatile uint8_t *)0x2000BFB5u)

typedef struct {
    void (*cd272)(void);           /* 0xD272 */
    void (*cb0fc)(void);           /* 0xB0FC */
    void (*c820c)(uint32_t a0);    /* 0x820C */
    void (*c10032)(void);          /* 0x10032 */
    void (*c12b24)(void);          /* 0x12B24 */
    void (*c13d48)(void);          /* 0x13D48 */
    void (*schedule_9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3); /* 0x9124 */
    void *handler_9b36;            /* &0x9B36 */
    void *sender_10630;            /* &0x10630 */
} cs_env_t;

void conn_statechange_1074c(const cs_env_t *e, uint32_t state) {
    e->cd272();
    e->cb0fc();
    e->c820c(0);
    e->c10032();

    *G_COUNTER = 0;
    *G_STATE = (uint8_t)state;

    e->c12b24();
    if (state != 0)
        e->schedule_9124(e->handler_9b36, 1, 500, 0);
    e->c13d48();
    if (state == 6)
        e->schedule_9124(e->sender_10630, 1, 20, 0);   /* tail */
}
