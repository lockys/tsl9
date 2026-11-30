/* Readable C for original v4.1.60 flash-controller ops at 0x18E90 / 0x18E98 / 0x18EB6 / 0x18EC4 (image base 0x8000).
 * These drive the on-chip flash/NVM controller at MMIO 0x40022000 and are the primitives 0x9C0A (and the lifecycle
 * wrapper 0x197BE) sequence. Offline structural description only.
 *   0x18E90(data) : [0x4002200C] = data;                       // load the data register
 *   0x18E98()     : unlock: write key 0x45670123 then 0xCDEF89AB to [0x40022004], then the same to [0x40022024];
 *   0x18EB6()     : [0x40022010] |= 0x8000;                     // set a control bit (lock/commit)
 *   0x18EC4(addr) : page operation at addr:
 *                     [0x40022010] |= 0x20000;                  // enable
 *                     [0x40022014] = addr & ~0xFF;              // page-aligned address
 *                     [0x40022010] |= 64;                       // start
 *                     while ([0x4002200C] & 1) ;                // wait until not busy
 *                     [0x40022010] &= ~0x20000;                 // disable */
#include <stdint.h>

#define FC_DATA ((volatile uint32_t *)0x4002200Cu)
#define FC_KEY  ((volatile uint32_t *)0x40022004u)
#define FC_KEY2 ((volatile uint32_t *)0x40022024u)
#define FC_CTRL ((volatile uint32_t *)0x40022010u)
#define FC_ADDR ((volatile uint32_t *)0x40022014u)

void flash_load_data_18e90(uint32_t data) {
    *FC_DATA = data;
}

void flash_unlock_18e98(void) {
    *FC_KEY  = 0x45670123u; *FC_KEY  = 0xCDEF89ABu;
    *FC_KEY2 = 0x45670123u; *FC_KEY2 = 0xCDEF89ABu;
}

void flash_set_commit_18eb6(void) {
    *FC_CTRL |= 0x8000u;
}

void flash_page_op_18ec4(uint32_t addr) {
    *FC_CTRL |= 0x20000u;
    *FC_ADDR = addr & 0xFFFFFF00u;
    *FC_CTRL |= 64u;
    while (*FC_DATA & 1u) {
        /* wait until the controller is no longer busy */
    }
    *FC_CTRL &= ~0x20000u;
}
