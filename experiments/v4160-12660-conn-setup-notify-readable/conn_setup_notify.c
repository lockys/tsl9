/* Readable C for original v4.1.60 0x12660..0x1269E (image base 0x8000): a connection setup + notify. It raises a flag,
 * runs the slot-scan 0x10DCC, sets/clears two state fields, then notifies the provider. Offline structural description
 * only.
 *   [0x2000BFE0] = 1;              // raise a busy/active flag
 *   0x10DCC();                     // scan the connection slots
 *   [0x2000BFC9] = 1;              // mark this slot active
 *   [0x2000BFD3] = 0;              // clear a sub-field
 *   provider+88([0x2000BFC8], 4, 32000);   // notify (id, selector 4, value 32000) (tail) */
#include <stdint.h>

#define FLAG_BFE0 ((volatile uint8_t *)0x2000BFE0u)
#define G_ID      ((volatile uint8_t *)0x2000BFC8u)   /* id base; +1 active flag, +11 sub-field */

typedef struct {
    void (*scan_10dcc)(void);                               /* 0x10DCC */
    void (*prov88)(uint32_t id, uint32_t a1, uint32_t a2);  /* provider +88 (tail) */
} csn_env_t;

void conn_setup_notify_12660(const csn_env_t *e) {
    *FLAG_BFE0 = 1;
    e->scan_10dcc();
    G_ID[1] = 1;
    G_ID[11] = 0;
    e->prov88(G_ID[0], 4, 32000);   /* tail */
}
