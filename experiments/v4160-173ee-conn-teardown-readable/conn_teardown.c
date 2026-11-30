/* Readable C for original v4.1.60 0x173EE..0x17440 (image base 0x8000): a connection teardown for the state struct
 * at RAM 0x2000C7A0. Entry 0x173EE loads provider slot +92 into a register; the body then:
 *   provider+92([0x2000C7A0].byte, 2);   // notify with the connection id and reason code 2
 *   [0x2000C7A8].byte = 0;               // clear two flag bytes
 *   [0x2000C7A9].byte = 0;
 *   cb = [0x2000C7A4].word;              // pending completion callback
 *   if (cb != 0) { [0x2000C7A4] = 0; tail-call cb(handle); }   // clear then invoke
 *   else return;
 * The global addresses are PC-relative (base = pc + 0x1FFF5000). Offline structural description only. */
#include <stdint.h>

typedef void (*completion_fn)(uint32_t handle);

#define C_ID ((volatile uint8_t *)0x2000C7A0u)
#define C_CB ((completion_fn volatile *)0x2000C7A4u)
#define C_F8 ((volatile uint8_t *)0x2000C7A8u)
#define C_F9 ((volatile uint8_t *)0x2000C7A9u)

typedef struct {
    void (*prov92)(uint32_t id, uint32_t reason);  /* provider +92 */
} ct_env_t;

void conn_teardown_173ee(const ct_env_t *e, uint32_t handle) {
    e->prov92(*C_ID, 2);
    *C_F8 = 0;
    *C_F9 = 0;

    completion_fn cb = *C_CB;
    if (cb != 0) {
        *C_CB = 0;        /* clear the pending callback before invoking it */
        cb(handle);       /* tail call */
    }
}
