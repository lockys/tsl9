/* Readable C for original v4.1.60 flash page-program op at 0x18EF2..0x18F54 (image base 0x8000).
 * This is the data-write primitive the flash write sequence 0x9C0A (and lifecycle wrapper 0x197BE)
 * calls after 0x18E98/0x18E90(49)/0x18EC4(addr): it programs a 256-byte page into the flash-mapped
 * window at the page-aligned address, driving the on-chip flash controller at MMIO 0x40022000.
 * Offline structural description only.
 *
 *   0x18EF2(addr, buf):
 *     addr &= ~0xFF;                       // page-align the destination
 *     [0x40022010] |= 0x10000;             // program-enable
 *     while ([0x4002200C] & 1) ;           // wait: controller busy
 *     while ([0x4002200C] & 2) ;           // wait: write FIFO not ready
 *     for (off = 0; off != 256; off += 4)  // 64 words = one 256-byte page
 *         *(uint32_t*)(addr + off) = *(uint32_t*)(buf + off);  // store through the flash window
 *         while ([0x4002200C] & 2) ;       //   wait after each word
 *     [0x40022010] |= 0x200000;            // program-done
 *     while ([0x4002200C] & 1) ;           // wait: controller busy
 *     [0x40022010] &= ~0x10000;            // clear program-enable
 */
#include <stdint.h>

#define FC_STAT ((volatile uint32_t *)0x4002200Cu)   /* status: bit0 busy, bit1 FIFO-not-ready */
#define FC_CTRL ((volatile uint32_t *)0x40022010u)
#define FC_PE   0x10000u      /* program-enable control bit */
#define FC_PD   0x200000u     /* program-done control bit  */
#define PAGE    256u

void flash_page_write_18ef2(uint32_t addr, const uint32_t *buf) {
    addr &= 0xFFFFFF00u;                 /* page-align */
    volatile uint32_t *dst = (volatile uint32_t *)addr;

    *FC_CTRL |= FC_PE;
    while (*FC_STAT & 1u) { }            /* controller busy */
    while (*FC_STAT & 2u) { }            /* FIFO not ready   */

    for (uint32_t off = 0; off != PAGE; off += 4u) {
        dst[off >> 2] = buf[off >> 2];
        while (*FC_STAT & 2u) { }        /* wait after each programmed word */
    }

    *FC_CTRL |= FC_PD;
    while (*FC_STAT & 1u) { }            /* controller busy */
    *FC_CTRL &= ~FC_PE;
}
