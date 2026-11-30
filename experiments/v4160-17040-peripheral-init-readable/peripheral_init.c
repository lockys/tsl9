/* Readable C for original v4.1.60 0x17040..0x171B8 (image base 0x8000): the radio/UART peripheral init. It fills some
 * gp state, registers a handler, programs the baud divisor from gp[108], clears/initialises several RAM config blocks,
 * configures sub-blocks via helpers, and finally enables the handler. Offline structural description only.
 *
 * Ordered steps (sub-calls shown; raw MMIO bit-sets on the 0x40001000 block summarised):
 *   1. provider+72(&gp[360], 0, 3);                 // zero gp[360..362]
 *   2. gp[363] = (byte) provider+128(&0x16F00);     // register the 0x16F00 handler, cache its id
 *   3. 0x9A24(0x40010C00, 256, 24);                 // init a RAM block
 *   4. MMIO 0x40001000: clear [0x40000828]; [0x4000081C] |= 0x60; [0x40000820] |= 0x100;
 *   5. baud divisor: [0x4000082C] = gp[108] / 0x7A1200 - 1 (16-bit); [0x4000083C] = divisor >> 1;
 *      [0x40010800] |= 1;
 *   6. 0x9A24(0x40011000, 64, 72); 0x9A24(0x40011000, 128, 72);
 *   7. 0x1904A(2, 6); 0x1904A(2, 7);                // configure two channels
 *   8. 0x18E1C(&cfg);   cfg = {192, 0, 12, 1}        // apply a 4-word config
 *   9. [0x40010810] = 17;
 *  10. 0x9A24(0x40010800, 16, 16); 0x9A24(0x40010800, 1, 16); 0x9A24(0x40010800, 32, 24);
 *      0x9A24(0x40010800, 64, 72); 0x9A24(0x40010800, 128, 24);   // init the 0x40010800 blocks
 *  11. 0x196C4(0x40013000, &iocfg);  iocfg = {.., 260, .., 512, 16, 7}   // configure the I/O peripheral
 *  12. 0x1971E(0x40013000, 1);                      // enable it
 *  13. provider+80(gp[363], 1);                     // enable the registered handler
 */
#include <stdint.h>

#define BAUD_BASE 0x7A1200u

#define R_081C ((volatile uint16_t *)0x4000081Cu)
#define R_0820 ((volatile uint16_t *)0x40000820u)
#define R_0828 ((volatile uint16_t *)0x40000828u)
#define R_082C ((volatile uint16_t *)0x4000082Cu)
#define R_083C ((volatile uint16_t *)0x4000083Cu)
#define R_0800 ((volatile uint32_t *)0x40010800u)
#define R_0810 ((volatile uint32_t *)0x40010810u)

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);         /* provider +72 */
    uint32_t (*prov128)(void *handler);                      /* provider +128 */
    void (*prov80)(uint32_t id, uint32_t a1);                /* provider +80 */
    void (*blk9a24)(void *dst, uint32_t a1, uint32_t a2);    /* 0x9A24 block init */
    void (*cfg1904a)(uint32_t a0, uint32_t a1);              /* 0x1904A channel config */
    void (*apply18e1c)(const uint32_t *cfg);                 /* 0x18E1C */
    void (*io196c4)(uint32_t base, const void *iocfg);       /* 0x196C4 */
    void (*ioen1971e)(uint32_t base, uint32_t a1);           /* 0x1971E */
    void *handler_16f00;                                     /* &0x16F00 */
    uint8_t *gp360;                                          /* &gp[360] */
    uint8_t *gp363;                                          /* &gp[363] */
    uint32_t gp108;                                          /* gp[108] (baud source) */
} pi_env_t;

void peripheral_init_17040(const pi_env_t *e) {
    e->fill(e->gp360, 0, 3);
    *e->gp363 = (uint8_t)e->prov128(e->handler_16f00);

    e->blk9a24((void *)0x40010C00u, 256, 24);

    *R_0828 = 0;
    *R_081C = (uint16_t)(*R_081C | 0x60u);
    *R_0820 = (uint16_t)(*R_0820 | 0x100u);

    uint16_t divisor = (uint16_t)(e->gp108 / BAUD_BASE - 1u);
    *R_082C = divisor;
    *R_083C = (uint16_t)(divisor >> 1);
    *R_0800 |= 1u;

    e->blk9a24((void *)0x40011000u, 64, 72);
    e->blk9a24((void *)0x40011000u, 128, 72);

    e->cfg1904a(2, 6);
    e->cfg1904a(2, 7);

    uint32_t cfg[4] = {192, 0, 12, 1};
    e->apply18e1c(cfg);

    *R_0810 = 17;

    e->blk9a24((void *)0x40010800u, 16, 16);
    e->blk9a24((void *)0x40010800u, 1, 16);
    e->blk9a24((void *)0x40010800u, 32, 24);
    e->blk9a24((void *)0x40010800u, 64, 72);
    e->blk9a24((void *)0x40010800u, 128, 24);

    uint16_t iocfg[16] = {0};
    iocfg[1] = 260;   /* [sp+14] */
    iocfg[5] = 512;   /* [sp+22] */
    iocfg[6] = 16;    /* [sp+24] */
    iocfg[8] = 7;     /* [sp+28] */
    e->io196c4(0x40013000u, iocfg);
    e->ioen1971e(0x40013000u, 1);

    e->prov80(*e->gp363, 1);
}
