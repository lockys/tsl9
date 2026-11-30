/* Readable C for original v4.1.60 0x114F6..0x1152A and 0x1152C..0x11542 (image base 0x8000): store two parameters and
 * notify the provider; plus a bare notify variant. Offline structural description only.
 *   0x114F6(_, a1, a2): [0x2000BFD0].halfword = a1; [0x2000BFD2].byte = a2; 0x11356();
 *                       tail provider+88([0x2000BFC8], 2, 480);
 *   0x1152C():          tail provider+88([0x2000BFC8], 2, 480);   // same notify, no store / no 0x11356 */
#include <stdint.h>

#define G_HW ((volatile uint16_t *)0x2000BFD0u)
#define G_B  ((volatile uint8_t  *)0x2000BFD2u)
#define G_ID ((volatile uint8_t  *)0x2000BFC8u)

typedef struct {
    void (*c11356)(void);                                   /* 0x11356 */
    void (*prov88)(uint32_t id, uint32_t a1, uint32_t a2);  /* provider +88 (tail) */
} sn_env_t;

/* 0x114F6 */
void store_notify_114f6(const sn_env_t *e, uint16_t a1, uint8_t a2) {
    *G_HW = a1;
    *G_B = a2;
    e->c11356();
    e->prov88(*G_ID, 2, 480);   /* tail */
}

/* 0x1152C */
void notify_1152c(const sn_env_t *e) {
    e->prov88(*G_ID, 2, 480);   /* tail */
}
