/* Readable C for original v4.1.60 functions 0xD272, 0xD2EE, 0xD314, 0xD322, 0xD3C6 and 0xD3E8
 * (image base 0x8000). Offline structural description only.
 *
 * A small state block around 0x2000BF5C: a halfword flag at 0x2000BF5C (low byte written by
 * 0xD2EE) with two boolean projections (0xD314, 0xD322), plus byte flags at 0x2000BF5E/5F.
 *
 *   provider[+72](buf, 0, n) : read entry (tail), 0x9792(on) : profile-select,
 *   0x13D48(a0) : deferred work (tail)
 *
 *   0xD272(): tail provider_read(0x2000BF48, 0, 19);
 *   0xD2EE(on): *(u8*)0x2000BF5C = on; p9792(*(u16*)0x2000BF5C != 0); tail 0x13D48(0);
 *   0xD314(): return (*(u16*)0x2000BF5C != 0);
 *   0xD322(): return (*(u16*)0x2000BF5C != 0) << 1;
 *   0xD3C6(on): p9792(on); *(u8*)0x2000BF5E = (on == 0) ? 2 : 1;
 *   0xD3E8(): return (*(u8*)0x2000BF5F != 0);
 */
#include <stdint.h>

typedef uint32_t (*provfn3)(void *buf, uint32_t a1, uint32_t a2);
#define PROV_SLOT72 (*(provfn3 *)0x40048u)   /* 0x40000 + 72 */
#define HW5C (*(volatile uint16_t *)0x2000BF5Cu)
#define B5C  (*(volatile uint8_t  *)0x2000BF5Cu)
#define B5E  (*(volatile uint8_t  *)0x2000BF5Eu)
#define B5F  (*(volatile uint8_t  *)0x2000BF5Fu)

extern void     select_9792(uint32_t on);
extern uint32_t deferred_13d48(uint32_t a0);

uint32_t provider_read19_d272(void) {
    return PROV_SLOT72((void *)0x2000BF48u, 0u, 19u);
}

uint32_t flag_set_notify_d2ee(uint32_t on) {
    B5C = (uint8_t)on;
    select_9792(HW5C != 0u);
    return deferred_13d48(0);
}

uint32_t flag_get_d314(void) {
    return HW5C != 0u;
}

uint32_t flag_get_x2_d322(void) {
    return (uint32_t)(HW5C != 0u) << 1;
}

void flag_set_d3c6(uint32_t on) {
    select_9792(on);
    B5E = (on == 0u) ? 2u : 1u;
}

uint32_t flag_get_d3e8(void) {
    return B5F != 0u;
}
