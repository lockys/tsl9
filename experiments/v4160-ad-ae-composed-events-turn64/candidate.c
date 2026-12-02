#include <stdint.h>

typedef struct { uint32_t known, value; } word;
typedef struct { uint32_t target, resume; word a0, a1, a2, a3; } event;
typedef struct { uint32_t phase, command, entry_a0, a2, a3; } state;

enum { READY, WAIT_92F2, READY_90B0, WAIT_90B0, READY_81AA,
       WAIT_81AA, READY_9EF0, WAIT_9EF0, READY_E20C, WAIT_E20C,
       READY_FINAL, WAIT_FINAL, DONE };
enum { REJECT, CALL, EXIT };

/* Fresh state; the caller must not fabricate or copy an in-flight invocation. */
void begin(state *s, uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    s->phase = READY; s->command = a1; s->entry_a0 = a0;
    s->a2 = a2; s->a3 = a3;
}

uint32_t request(state *s, event *e, uint32_t *exit_pc)
{
    event empty = { 0u, 0u, {0u, 0u}, {0u, 0u}, {0u, 0u}, {0u, 0u} };
    *e = empty; *exit_pc = 0u;
    if (s->phase == READY) {
        if (s->command != UINT32_C(0xad) && s->command != UINT32_C(0xae)) {
            s->phase = DONE; *exit_pc = UINT32_C(0x140ba); return EXIT;
        }
        e->target = UINT32_C(0x92f2);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14184) : UINT32_C(0x140f6);
        e->a0.known = 1u; e->a0.value = s->a2;
        e->a1.known = 1u; e->a1.value = s->a3 & UINT32_C(0xff);
        s->phase = WAIT_92F2;
    } else if (s->phase == READY_90B0) {
        e->target = UINT32_C(0x90b0);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14194) : UINT32_C(0x14104);
        e->a0.known = 1u; e->a0.value = UINT32_C(0x13f88);
        s->phase = WAIT_90B0;
    } else if (s->phase == READY_81AA) {
        e->target = UINT32_C(0x81aa);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14198) : UINT32_C(0x14108);
        s->phase = WAIT_81AA;
    } else if (s->phase == READY_9EF0) {
        e->target = UINT32_C(0x9ef0);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x141a0) : UINT32_C(0x14110);
        e->a0.known = 1u; e->a0.value = 0u;
        s->phase = WAIT_9EF0;
    } else if (s->phase == READY_E20C) {
        e->target = UINT32_C(0xe20c); e->resume = UINT32_C(0x14114);
        s->phase = WAIT_E20C;
    } else if (s->phase == READY_FINAL) {
        e->target = s->command == UINT32_C(0xad) ? UINT32_C(0x1400c) : UINT32_C(0x13f66);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x141aa) : UINT32_C(0x14120);
        e->a0.known = 1u; e->a0.value = s->entry_a0;
        e->a1.known = 1u; e->a1.value = s->command;
        if (s->command == UINT32_C(0xae)) { e->a2.known = 1u; e->a2.value = 1u; }
        s->phase = WAIT_FINAL;
    } else { return REJECT; }
    return CALL;
}

uint32_t resume(state *s, uint32_t target, uint32_t returned_a0, uint32_t *exit_pc)
{
    *exit_pc = 0u;
    if (s->phase == WAIT_92F2 && target == UINT32_C(0x92f2)) {
        if (returned_a0 != 0u) { s->phase = DONE; *exit_pc = UINT32_C(0x14098); return EXIT; }
        s->phase = READY_90B0;
    } else if (s->phase == WAIT_90B0 && target == UINT32_C(0x90b0)) {
        s->phase = READY_81AA;
    } else if (s->phase == WAIT_81AA && target == UINT32_C(0x81aa)) {
        s->phase = returned_a0 != 0u ? READY_9EF0 : READY_FINAL;
    } else if (s->phase == WAIT_9EF0 && target == UINT32_C(0x9ef0)) {
        s->phase = s->command == UINT32_C(0xae) ? READY_E20C : READY_FINAL;
    } else if (s->phase == WAIT_E20C && target == UINT32_C(0xe20c)) {
        s->phase = READY_FINAL;
    } else if (s->phase == WAIT_FINAL && target == (s->command == UINT32_C(0xad) ? UINT32_C(0x1400c) : UINT32_C(0x13f66))) {
        s->phase = DONE; *exit_pc = UINT32_C(0x14098); return EXIT;
    } else { return REJECT; }
    return CALL;
}
