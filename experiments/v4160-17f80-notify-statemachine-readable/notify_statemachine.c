/* Readable C for original v4.1.60 0x17F80..0x1802C (image base 0x8000): the notify state machine kicked by the status
 * dispatcher 0x1802E. It is self-rescheduling and (at most) singly recursive. Globals live in the 0x2000C9xx state
 * region (PC-relative, base = pc + 0x1FFF5000). Offline structural description only.
 *   guard: if ([0x2000C932] != 0 || [0x2000C944] != 0) tail-call 0x9124(self, 0, 100, 0) and return (busy: retry later).
 *   body (both guards clear):
 *     [0x2000C920].word = [0x2000C92C].word;    // snapshot the status word
 *     0x17C4E();
 *     status = [0x2000C92C]; cnt = [0x2000C927].byte; code = [0x2000C928].byte;
 *     if (status != 0) {
 *         if (code <= cnt) { [0x2000C928]=3; [0x2000C927]=0; [0x2000C92C]=0; self(); }  // consume & recurse
 *         else            { 0x9124(self, 0, 100, 0); }                                   // reschedule
 *     } else if (cnt < code) { 0x9124(self, 0, 20, 0); }                                 // reschedule sooner
 *     [0x2000C927].byte = cnt + 1;               // advance the counter
 */
#include <stdint.h>

#define G_GUARD1 ((volatile uint8_t  *)0x2000C932u)
#define G_GUARD2 ((volatile uint8_t  *)0x2000C944u)
#define G_SNAP   ((volatile uint32_t *)0x2000C920u)
#define G_STATUS ((volatile uint32_t *)0x2000C92Cu)
#define G_CNT    ((volatile uint8_t  *)0x2000C927u)
#define G_CODE   ((volatile uint8_t  *)0x2000C928u)

typedef struct {
    void (*c9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3);  /* 0x9124 scheduler */
    void (*c17c4e)(void);                                               /* 0x17C4E */
    void *self_17f80;                                                   /* &0x17F80 */
} nsm_env_t;

void notify_statemachine_17f80(const nsm_env_t *e) {
    if (*G_GUARD1 != 0 || *G_GUARD2 != 0) {
        e->c9124(e->self_17f80, 0, 100, 0);   /* busy: retry later (tail) */
        return;
    }

    *G_SNAP = *G_STATUS;
    e->c17c4e();

    uint32_t status = *G_STATUS;
    uint8_t cnt = *G_CNT;
    uint8_t code = *G_CODE;

    if (status != 0) {
        if (code <= cnt) {
            *G_CODE = 3;
            *G_CNT = 0;
            *G_STATUS = 0;
            notify_statemachine_17f80(e);     /* consume and recurse once */
        } else {
            e->c9124(e->self_17f80, 0, 100, 0);
        }
    } else if (cnt < code) {
        e->c9124(e->self_17f80, 0, 20, 0);
    }

    *G_CNT = (uint8_t)(*G_CNT + 1);
}
