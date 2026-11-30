/* Readable C for original v4.1.60 0x09C0A..0x09C48 (image base 0x8000): the flash/NVM write sequence used by the
 * descriptor committers 0x12EE6 / 0x12F48. It runs the flash-controller operation sequence atomically (interrupts
 * disabled). Offline structural description only.
 *   csrc mstatus, 136;          // disable interrupts
 *   0x18E98();                  // flash op: begin
 *   0x18E90(49);                // flash op: command 49
 *   0x18EC4(addr);              // flash op: set address
 *   0x18EF2(addr, buf);         // flash op: write data
 *   0x18EB6();                  // flash op: finish
 *   csrs mstatus, 136;          // re-enable interrupts */
#include <stdint.h>

#define IRQ_MASK 136u

typedef struct {
    void (*begin_18e98)(void);                      /* 0x18E98 */
    void (*cmd_18e90)(uint32_t cmd);                /* 0x18E90 */
    void (*addr_18ec4)(uint32_t addr);              /* 0x18EC4 */
    void (*write_18ef2)(uint32_t addr, const void *buf); /* 0x18EF2 */
    void (*finish_18eb6)(void);                     /* 0x18EB6 */
} fw_env_t;

static void irq_disable(void) { /* csrc mstatus, IRQ_MASK */ }
static void irq_enable(void)  { /* csrs mstatus, IRQ_MASK */ }

void flash_write_seq_09c0a(const fw_env_t *e, uint32_t addr, const void *buf) {
    irq_disable();
    e->begin_18e98();
    e->cmd_18e90(49);
    e->addr_18ec4(addr);
    e->write_18ef2(addr, buf);
    e->finish_18eb6();
    irq_enable();
}
