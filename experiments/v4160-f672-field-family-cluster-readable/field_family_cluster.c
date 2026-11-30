/* Readable C for original v4.1.60 characteristic-field family members at 0xF672 / 0xF67E / 0xF6B0 /
 * 0xF6E2 / 0xF714 / 0xF688 (image base 0x8000). These are per-field accessors and adapters around
 * the shared change handler 0xF47E. Offline structural description only.
 *
 *   0xF672(v): [0x2000BF98] = v; tail sub_9792();     // a field setter + notify
 *   0xF67E()  : return [0x2000BF98];                   // field checkers (state getters)
 *   0xF6B0()  : return [0x2000BF9D];
 *   0xF6E2()  : return [0x2000BF9F];
 *   0xF714()  : return [0x2000BFA2];
 *   0xF688(newval, notify): tail field_change_handler_f47e(
 *                 flagptr=0x2000BFA1, stateptr=0x2000BF9D, newval, notify, mode=[0x2000BF9F], cb=0xF4D0);
 */
#include <stdint.h>

extern uint8_t g_bf98, g_bf9d, g_bf9f, g_bfa2;   /* field state bytes */
extern void    sub_9792(void);
extern void    field_change_handler_f47e(uint8_t *flagptr, uint8_t *stateptr, uint32_t newval,
                                         uint32_t notify, uint32_t mode, void (*cb)(uint32_t));
extern void    field_cb_f4d0(uint32_t);

void     field_set_f672(uint32_t v) { g_bf98 = (uint8_t)v; sub_9792(); }
uint32_t field_get_f67e(void) { return g_bf98; }
uint32_t field_get_f6b0(void) { return g_bf9d; }
uint32_t field_get_f6e2(void) { return g_bf9f; }
uint32_t field_get_f714(void) { return g_bfa2; }

void field_adapter_f688(uint32_t newval, uint32_t notify) {
    field_change_handler_f47e((uint8_t *)0x2000BFA1u, (uint8_t *)0x2000BF9Du,
                              newval, notify, g_bf9f, &field_cb_f4d0);   /* tail */
}
