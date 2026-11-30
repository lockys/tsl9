/* Readable C for original v4.1.60 register-I/O cluster near 0x19220 (image base 0x8000): four tiny helpers that
 * access the status/data registers of the peripheral at MMIO 0x40003000 (addressed here via negative offsets):
 *   0x19220  pair write : pre-call 0x1919C(); store (val>>16)&0xFFFF at 0x40002818 and val&0xFFFF at 0x4000281C;
 *                         tail-call 0x191AE(). (Sibling of 0x19248, but no &15 mask and different data regs.)
 *   0x19272  spin-wait  : poll the halfword at 0x40002804 until bit 5 (0x20) is set, then return.
 *   0x19282  clear bits : status[0x40002804] &= ~mask (16-bit).  0x19296 is an alternate entry that jumps here.
 * Offline structural description only (neutral register access). */
#include <stdint.h>

#define REG_STATUS ((volatile uint16_t *)0x40002804u)
#define REG_HI     ((volatile uint16_t *)0x40002818u)
#define REG_LO     ((volatile uint16_t *)0x4000281Cu)

typedef struct {
    void (*pre_1919c)(void);   /* 0x1919C */
    void (*post_191ae)(void);  /* 0x191AE (tail) */
} pw_env_t;

/* 0x19220 */
void reg_pair_write_19220(const pw_env_t *e, uint32_t val) {
    e->pre_1919c();
    *REG_HI = (uint16_t)((val >> 16) & 0xFFFFu);
    *REG_LO = (uint16_t)(val & 0xFFFFu);
    e->post_191ae();
}

/* 0x19272 */
void wait_ready_19272(void) {
    while ((*REG_STATUS & 0x20u) == 0) {
        /* spin until bit 5 (ready) is set */
    }
}

/* 0x19282 (0x19296 is an alias entry that jumps here) */
void status_clear_bits_19282(uint32_t mask) {
    *REG_STATUS = (uint16_t)(*REG_STATUS & (uint16_t)~mask);
}
