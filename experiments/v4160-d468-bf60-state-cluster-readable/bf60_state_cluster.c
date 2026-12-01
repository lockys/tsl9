/* Readable C for original v4.1.60 functions 0xD468, 0xD472, 0xD47C, 0xD4E0, 0xD4EA and 0xD4F4
 * (image base 0x8000). Offline structural description only.
 *
 * A state block at 0x2000BF60..0x2000BF66 fed from an incoming record by the change detector
 * 0xD47C, with getters for each field and a provider read that refills the 0x2000BF5C area.
 *
 *   provider[+72](buf, 0, n) : read entry (tail), 0x13C4E() : change-notify (tail)
 *
 *   0xD468(): return *(u16*)0x2000BF60;
 *   0xD472(): return *(u16*)0x2000BF62;
 *   0xD47C(rec):
 *     code = (rec[8] == 255) ? (((rec[6] & 7) << 4) | (rec[5] >> 4)) : (rec[9] & 127);
 *     val  = ((rec[4] & 3) << 8) | rec[3];
 *     if (*(u8*)0x2000BF64 == code && *(u16*)0x2000BF66 == val) return;   // unchanged
 *     *(u8*)0x2000BF64 = code; *(u16*)0x2000BF66 = val; tail 0x13C4E;
 *   0xD4E0(): return *(u8*)0x2000BF64;       // the code field
 *   0xD4EA(): return *(u16*)0x2000BF66;      // the val field
 *   0xD4F4(): tail provider_read(0x2000BF5C, 0, 12);
 */
#include <stdint.h>

typedef uint32_t (*provfn3)(void *buf, uint32_t a1, uint32_t a2);
#define PROV_SLOT72 (*(provfn3 *)0x40048u)
#define HW60 (*(volatile uint16_t *)0x2000BF60u)
#define HW62 (*(volatile uint16_t *)0x2000BF62u)
#define B64  (*(volatile uint8_t  *)0x2000BF64u)
#define HW66 (*(volatile uint16_t *)0x2000BF66u)

extern uint32_t notify_13c4e(void);

uint32_t get_hw60_d468(void) { return HW60; }
uint32_t get_hw62_d472(void) { return HW62; }

uint32_t change_detect_d47c(const uint8_t *rec) {
    uint32_t code = (rec[8] == 255u)
                        ? (uint32_t)(((rec[6] & 7u) << 4) | (rec[5] >> 4))
                        : (uint32_t)(rec[9] & 127u);
    uint32_t val = (uint32_t)(((rec[4] & 3u) << 8) | rec[3]);
    if (B64 == (uint8_t)code && HW66 == (uint16_t)val) {
        return 0;
    }
    B64 = (uint8_t)code;
    HW66 = (uint16_t)val;
    return notify_13c4e();
}

uint32_t get_code_d4e0(void) { return B64; }
uint32_t get_val_d4ea(void)  { return HW66; }

uint32_t provider_read12_d4f4(void) {
    return PROV_SLOT72((void *)0x2000BF5Cu, 0u, 12u);
}
