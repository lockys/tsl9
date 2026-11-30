/* Readable C for original v4.1.60 0x1811A..0x1819E (image base 0x8000): the status-notify / arm entry that feeds the
 * rotating dispatcher 0x1805A. Two entry points:
 *   0x1811A(set, clear, chain): computes mask = (~clear & [0x2000C925]) | set, then runs the body.
 *   0x18128(set, clear, chain, mask): takes the mask in register a5 (mask |= set), then runs the body.
 * Body:
 *   [0x2000C925].byte = mask;          // publish the flags byte read by 0x1805A
 *   [0x2000C926].byte = 0;             // reset the rotating-dispatch index
 *   if (clear != 0) 0x9454(2); else if (set != 0) 0x9454(300);   // kick a sub-handler
 *   if ((mask & 0xFF) == 0) { 0x90B0(&0x1805A); 0x18110(); }      // idle: register + poke
 *   else { 0x1805A(0); 0x9124(&0x1805A, 1, 8000, 0); }           // active: run now + reschedule
 *   if (chain != 0) tail-call 0x13D48();                          // optional chain
 * Offline structural description only. */
#include <stdint.h>

#define G_FLAGS ((volatile uint8_t *)0x2000C925u)
#define G_INDEX ((volatile uint8_t *)0x2000C926u)

typedef struct {
    void (*c9454)(uint32_t a0);                                         /* 0x9454 */
    void (*c1805a)(uint32_t a0);                                        /* 0x1805A (rotating dispatch) */
    void (*c9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3);  /* 0x9124 scheduler */
    void (*c90b0)(void *cb);                                            /* 0x90B0 (arm) */
    void (*c18110)(void);                                              /* 0x18110 */
    void (*c13d48)(void);                                             /* 0x13D48 (tail) */
    void *dispatch_1805a;                                             /* &0x1805A */
} na_env_t;

static void notify_arm_body(const na_env_t *e, uint32_t set, uint32_t clear, uint32_t chain, uint8_t mask) {
    *G_FLAGS = mask;
    *G_INDEX = 0;

    if (clear != 0)
        e->c9454(2);
    else if (set != 0)
        e->c9454(300);

    if (mask == 0) {
        e->c90b0(e->dispatch_1805a);
        e->c18110();
    } else {
        e->c1805a(0);
        e->c9124(e->dispatch_1805a, 1, 8000, 0);   /* 0x1F40 ticks */
    }

    if (chain != 0)
        e->c13d48();   /* tail call */
}

/* 0x1811A */
void notify_arm_1811a(const na_env_t *e, uint32_t set, uint32_t clear, uint32_t chain) {
    uint32_t mask = (~clear & (uint32_t)*G_FLAGS) | set;
    notify_arm_body(e, set, clear, chain, (uint8_t)(mask | set));
}

/* 0x18128 (secondary entry: mask supplied in a5) */
void notify_arm_18128(const na_env_t *e, uint32_t set, uint32_t clear, uint32_t chain, uint32_t mask) {
    notify_arm_body(e, set, clear, chain, (uint8_t)(mask | set));
}
