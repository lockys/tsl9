/* Readable C for original v4.1.60 0x18440..0x18486 (image base 0x8000): a state-reset routine around 0x17C4E.
 * It unconditionally clears two globals in the 0x2000C9xx slot/state region and runs 0x17C4E(); if a gate flag is set
 * and the caller passed the "mode 2" bit, it additionally clears the gate and re-runs 0x17C4E (tail call).
 * The global addresses are PC-relative (auipc base = pc + 0x1FFF4000). Offline structural description only.
 *   unconditional: [0x2000C932].b = 0; [0x2000C920].w = 0; 0x17C4E();
 *   if [0x2000C944].b != 0 and (flags & 2): [0x2000C944].b = 0; [0x2000C920].w = 0; tailcall 0x17C4E();
 */
#include <stdint.h>

#define BYTE_932 ((volatile uint8_t  *)0x2000C932u)
#define WORD_920 ((volatile uint32_t *)0x2000C920u)
#define GATE_944 ((volatile uint8_t  *)0x2000C944u)

typedef struct {
    void (*c17c4e)(void);   /* 0x17C4E */
} sr_env_t;

void state_reset_18440(const sr_env_t *e, uint32_t flags) {
    *BYTE_932 = 0;
    *WORD_920 = 0;
    e->c17c4e();

    if (*GATE_944 != 0 && (flags & 2u)) {
        *GATE_944 = 0;
        *WORD_920 = 0;
        e->c17c4e();   /* tail call */
    }
}
